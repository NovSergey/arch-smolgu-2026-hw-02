class FormatA:
    def __init__(self, name, e_bits, f_bits):
        self.name = name
        self.e_bits = e_bits
        self.f_bits = f_bits
        self.bias = 2 ** (e_bits - 1) - 1
        self.max_e = 2 ** e_bits - 1
        self.max_f = 2 ** f_bits - 1


FORMATS_A = {
    "A": FormatA("A", 3, 8),
    "B": FormatA("B", 5, 6),
    "C": FormatA("C", 7, 4),
}


class Float12:
    def __init__(self, fmt, s, e, f):
        if s not in (0, 1):
            raise ValueError("Знак S должен быть 0 или 1")
        if not (0 <= e <= fmt.max_e):
            raise ValueError("Порядок E вышел за допустимые границы")
        if not (0 <= f <= fmt.max_f):
            raise ValueError("Дробная часть F вышла за допустимые границы")

        self.fmt = fmt
        self.s = s
        self.e = e
        self.f = f

    def kind(self):
        if self.e == 0:
            if self.f == 0:
                return "zero"
            return "subnormal"
        if self.e == self.fmt.max_e:
            if self.f == 0:
                return "inf"
            return "nan"
        return "normal"

    def is_finite(self):
        return self.kind() in ("zero", "subnormal", "normal")

    def to_ratio(self):
        cls = self.kind()
        if cls == "zero":
            return 0, 1
        if cls == "subnormal":
            n = self.f
            p = 1 - self.fmt.bias - self.fmt.f_bits
        elif cls == "normal":
            n = 2 ** self.fmt.f_bits + self.f
            p = self.e - self.fmt.bias - self.fmt.f_bits
        else:
            raise ValueError("Бесконечность и NaN нельзя перевести в обычную дробь")

        if self.s == 1:
            n = -n

        if p >= 0:
            return n * (2 ** p), 1
        return n, 2 ** (-p)

    def __str__(self):
        cls = self.kind()
        if cls == "zero":
            return "-0" if self.s == 1 else "+0"
        if cls == "inf":
            return "-inf" if self.s == 1 else "+inf"
        if cls == "nan":
            return "NaN"

        if cls == "normal":
            n = 2 ** self.fmt.f_bits + self.f
            p = self.e - self.fmt.bias - self.fmt.f_bits
        else:
            n = self.f
            p = 1 - self.fmt.bias - self.fmt.f_bits

        if self.s == 1:
            n = -n
        return f"{n} * 2^{p}"

    def __repr__(self):
        return f"Float12({self.fmt.name}, S={self.s}, E={self.e}, F={self.f})"

    def _compare(self, other):
        if not isinstance(other, Float12):
            raise TypeError("Сравнивать можно только с Float12")
        if self.fmt.name != other.fmt.name:
            raise ValueError("Нельзя сравнивать числа разных форматов")
        if self.kind() == "nan" or other.kind() == "nan":
            return None

        if self.kind() == "inf" and other.kind() == "inf":
            if self.s == other.s:
                return 0
            return -1 if self.s == 1 else 1
        if self.kind() == "inf":
            return -1 if self.s == 1 else 1
        if other.kind() == "inf":
            return 1 if other.s == 1 else -1

        n1, d1 = self.to_ratio()
        n2, d2 = other.to_ratio()
        left = n1 * d2
        right = n2 * d1
        if left < right:
            return -1
        if left > right:
            return 1
        return 0

    def __eq__(self, other):
        if not isinstance(other, Float12) or self.fmt.name != other.fmt.name:
            return False
        return self._compare(other) == 0

    def __lt__(self, other):
        c = self._compare(other)
        return c is not None and c < 0

    def __le__(self, other):
        c = self._compare(other)
        return c is not None and c <= 0

    def __gt__(self, other):
        c = self._compare(other)
        return c is not None and c > 0

    def __ge__(self, other):
        c = self._compare(other)
        return c is not None and c >= 0


def _floor_log2(num, den):
    k = num.bit_length() - den.bit_length()
    if k >= 0:
        if num < den * (2 ** k):
            k -= 1
    else:
        if num * (2 ** (-k)) < den:
            k -= 1
    return k


def _round_ties_to_even(num, den):
    q, r = divmod(num, den)
    if 2 * r > den:
        return q + 1
    if 2 * r < den:
        return q
    # На границе выбираем чётное целое
    if q % 2 == 1:
        return q + 1
    return q


def round_to_format_a(fmt, num, den):
    if den <= 0:
        raise ValueError("Знаменатель должен быть положительным")
    if num == 0:
        return Float12(fmt, 0, 0, 0)

    s = 1 if num < 0 else 0
    a = abs(num)
    b = den

    f = fmt.f_bits
    bias = fmt.bias
    e_max = fmt.max_e - 1

    # Порог переполнения
    ovf_mant = 2 ** (f + 2) - 1
    ovf_shift = e_max - bias - f - 1
    if ovf_shift >= 0:
        is_overflow = a >= b * ovf_mant * (2 ** ovf_shift)
    else:
        is_overflow = a * (2 ** (-ovf_shift)) >= b * ovf_mant

    if is_overflow:
        return Float12(fmt, s, fmt.max_e, 0)

    # Субнормальная область
    if a * (2 ** (bias - 1)) < b:
        k = _round_ties_to_even(a * (2 ** (bias + f - 1)), b)
        if k == 0:
            return Float12(fmt, s, 0, 0)
        if k == 2 ** f:
            return Float12(fmt, s, 1, 0)
        return Float12(fmt, s, 0, k)

    # Нормальная область
    k = _floor_log2(a, b)
    e = k + bias
    shift = f - k
    if shift >= 0:
        m = _round_ties_to_even(a * (2 ** shift), b)
    else:
        m = _round_ties_to_even(a, b * (2 ** (-shift)))

    if m == 2 ** (f + 1):
        e += 1
        frac = 0
    else:
        frac = m - (2 ** f)

    if e >= fmt.max_e:
        return Float12(fmt, s, fmt.max_e, 0)
    return Float12(fmt, s, e, frac)
