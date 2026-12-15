class FormatB:
    def __init__(self, name, base, m_min_norm, frac_shift):
        self.name = name
        self.base = base              # 4 или 2
        self.m_min_norm = m_min_norm  # 32 или 64
        self.frac_shift = frac_shift  # 5 или 6
        self.bias = 7
        self.max_e = 15
        self.max_m = 127

    def power_of_two(self, e):
        if self.base == 4:
            return 2 * (e - self.bias) - self.frac_shift
        return (e - self.bias) - self.frac_shift


FORMATS_B = {
    "quaternary": FormatB("quaternary", base=4, m_min_norm=32, frac_shift=5),
    "binary": FormatB("binary", base=2, m_min_norm=64, frac_shift=6),
}


class ExplicitFloat12:
    def __init__(self, fmt, s, e, m):
        if s not in (0, 1):
            raise ValueError("Знак S должен быть 0 или 1")
        if not (0 <= e <= fmt.max_e):
            raise ValueError("Порядок E должен быть от 0 до 15")
        if not (0 <= m <= fmt.max_m):
            raise ValueError("Мантисса M должна быть от 0 до 127")
        if e > 0 and m < fmt.m_min_norm:
            raise ValueError(
                f"Недопустимое сочетание полей для {fmt.name}: E={e}, M={m}"
            )

        self.fmt = fmt
        self.s = s
        self.e = e
        self.m = m

    def kind(self):
        if self.e == 0 and self.m == 0:
            return "zero"
        if self.e == 0 and self.m < self.fmt.m_min_norm:
            return "subnormal"
        return "normal"

    def to_ratio(self):
        if self.m == 0:
            return 0, 1
        n = -self.m if self.s == 1 else self.m
        p = self.fmt.power_of_two(self.e)
        if p >= 0:
            return n * (2 ** p), 1
        return n, 2 ** (-p)

    def __str__(self):
        if self.m == 0:
            return "-0" if self.s == 1 else "+0"
        n = -self.m if self.s == 1 else self.m
        p = self.fmt.power_of_two(self.e)
        return f"{n} * 2^{p}"

    def __repr__(self):
        return f"ExplicitFloat12({self.fmt.name}, S={self.s}, E={self.e}, M={self.m})"

    def _compare(self, other):
        if not isinstance(other, ExplicitFloat12):
            raise TypeError("Сравнивать можно только с ExplicitFloat12")
        if self.fmt.name != other.fmt.name:
            raise ValueError("Нельзя сравнивать числа разных форматов")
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
        if not isinstance(other, ExplicitFloat12) or self.fmt.name != other.fmt.name:
            return False
        return self._compare(other) == 0

    def __lt__(self, other):
        return self._compare(other) < 0

    def __le__(self, other):
        return self._compare(other) <= 0

    def __gt__(self, other):
        return self._compare(other) > 0

    def __ge__(self, other):
        return self._compare(other) >= 0


def all_non_negative(fmt):
    items = []
    for m in range(0, fmt.max_m + 1):
        items.append(ExplicitFloat12(fmt, 0, 0, m))
    for e in range(1, fmt.max_e + 1):
        for m in range(fmt.m_min_norm, fmt.max_m + 1):
            items.append(ExplicitFloat12(fmt, 0, e, m))
    return items


def round_to_format_b(fmt, num, den):
    if den <= 0:
        raise ValueError("Знаменатель должен быть положительным")
    if num == 0:
        return ExplicitFloat12(fmt, 0, 0, 0)

    s = 1 if num < 0 else 0
    a = abs(num)
    b = den

    items = all_non_negative(fmt)
    max_num, max_den = items[-1].to_ratio()

    if a * max_den > max_num * b:
        raise OverflowError("Значение больше максимального представимого")

    for i in range(len(items) - 1):
        left = items[i]
        right = items[i + 1]
        ln, ld = left.to_ratio()
        rn, rd = right.to_ratio()

        if a * ld == ln * b:
            return ExplicitFloat12(fmt, s, left.e, left.m)
        if a * rd == rn * b:
            return ExplicitFloat12(fmt, s, right.e, right.m)

        if ln * b < a * ld and a * rd < rn * b:
            dist_left_n = a * ld - ln * b
            dist_left_d = b * ld
            dist_right_n = rn * b - a * rd
            dist_right_d = b * rd

            # При равных расстояниях выбираем меньший модуль (left)
            if dist_left_n * dist_right_d <= dist_right_n * dist_left_d:
                return ExplicitFloat12(fmt, s, left.e, left.m)
            return ExplicitFloat12(fmt, s, right.e, right.m)

    return ExplicitFloat12(fmt, s, items[-1].e, items[-1].m)
