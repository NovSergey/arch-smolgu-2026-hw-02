import math

from part_a import FORMATS_A, Float12, round_to_format_a
from part_b import FORMATS_B, ExplicitFloat12, all_non_negative, round_to_format_b


def reduce_ratio(n, d):
    if d < 0:
        n, d = -n, -d
    g = math.gcd(abs(n), d)
    return n // g, d // g


def sub_ratio(r1, r2):
    n1, d1 = r1
    n2, d2 = r2
    return reduce_ratio(n1 * d2 - n2 * d1, d1 * d2)


def mid_ratio(r1, r2):
    n1, d1 = r1
    n2, d2 = r2
    return reduce_ratio(n1 * d2 + n2 * d1, 2 * d1 * d2)


def div_ratio(r1, r2):
    n1, d1 = r1
    n2, d2 = r2
    return reduce_ratio(n1 * d2, d1 * n2)


def fmt_ratio(r):
    n, d = reduce_ratio(r[0], r[1])
    if d == 1:
        return str(n)
    return f"{n}/{d} (~{n / d:.6g})"


def run_part_a():
    print("=== ЧАСТЬ А ===")
    for name, fmt in FORMATS_A.items():
        print(f"\nФормат {name} (e={fmt.e_bits}, f={fmt.f_bits}, B={fmt.bias}):")

        min_pos = Float12(fmt, 0, 0, 1)
        max_sub = Float12(fmt, 0, 0, fmt.max_f)
        min_norm = Float12(fmt, 0, 1, 0)
        e_max = fmt.max_e - 1
        max_fin = Float12(fmt, 0, e_max, fmt.max_f)
        prev_max = Float12(fmt, 0, e_max, fmt.max_f - 1)

        # 1. Диапазон и соседи единицы
        one = Float12(fmt, 0, fmt.bias, 0)
        left_one = Float12(fmt, 0, fmt.bias - 1, fmt.max_f)
        right_one = Float12(fmt, 0, fmt.bias, 1)
        d_left = sub_ratio(one.to_ratio(), left_one.to_ratio())
        d_right = sub_ratio(right_one.to_ratio(), one.to_ratio())

        print("1) Диапазон и соседи единицы:")
        print(f"   мин. положительное: {min_pos} = {fmt_ratio(min_pos.to_ratio())}")
        print(f"   мин. нормальное:    {min_norm} = {fmt_ratio(min_norm.to_ratio())}")
        print(f"   макс. конечное:     {max_fin} = {fmt_ratio(max_fin.to_ratio())}")
        print(f"   сосед 1 слева:      {left_one} (шаг {fmt_ratio(d_left)})")
        print(f"   сосед 1 справа:     {right_one} (шаг {fmt_ratio(d_right)})")

        # 2. Окрестность нуля
        un, ud = min_pos.to_ratio()
        print("2) Окрестность нуля:")
        for label, kn, kd in [("u/4", 1, 4), ("u/2", 1, 2), ("3u/4", 3, 4)]:
            rp = round_to_format_a(fmt, un * kn, ud * kd)
            rm = round_to_format_a(fmt, -un * kn, ud * kd)
            print(f"   +{label} -> {rp} | -{label} -> {rm}")

        # 3. Граница нормальных чисел
        prev_sub = Float12(fmt, 0, 0, fmt.max_f - 1)
        next_norm = Float12(fmt, 0, 1, 1)
        s_left = sub_ratio(max_sub.to_ratio(), prev_sub.to_ratio())
        s_mid = sub_ratio(min_norm.to_ratio(), max_sub.to_ratio())
        s_right = sub_ratio(next_norm.to_ratio(), min_norm.to_ratio())
        print("3) Граница нормальных чисел:")
        print(f"   макс. субнормальное: {max_sub}, мин. нормальное: {min_norm}")
        print(f"   шаг слева: {fmt_ratio(s_left)}")
        print(f"   шаг на границе: {fmt_ratio(s_mid)}")
        print(f"   шаг справа: {fmt_ratio(s_right)}")

        # 4. Ровно посередине
        a0 = Float12(fmt, 0, fmt.bias, 0)
        a1 = Float12(fmt, 0, fmt.bias, 1)
        a2 = Float12(fmt, 0, fmt.bias, 2)
        m_down = mid_ratio(a0.to_ratio(), a1.to_ratio())
        m_up = mid_ratio(a1.to_ratio(), a2.to_ratio())
        r_down = round_to_format_a(fmt, m_down[0], m_down[1])
        r_up = round_to_format_a(fmt, m_up[0], m_up[1])
        print("4) Ровно посередине:")
        print(f"   между (E={a0.e},F={a0.f}) и (E={a1.e},F={a1.f}): {fmt_ratio(m_down)} -> {r_down} (F={r_down.f})")
        print(f"   между (E={a1.e},F={a1.f}) и (E={a2.e},F={a2.f}): {fmt_ratio(m_up)} -> {r_up} (F={r_up.f})")

        # 5. Потерянная единица
        lost_k = None
        for k in range(200):
            x1 = round_to_format_a(fmt, 2 ** k, 1)
            x2 = round_to_format_a(fmt, 2 ** k + 1, 1)
            if x1.is_finite() and x2.is_finite() and x1 == x2:
                lost_k = k
                break
        if lost_k is None:
            print("5) Потерянная единица: не найдена (переполнение наступает раньше)")
        else:
            print(f"5) Потерянная единица: k = {lost_k} (2^{lost_k} = {2 ** lost_k})")

        # 6. Переполнение
        delta = sub_ratio(max_fin.to_ratio(), prev_max.to_ratio())
        thresh = reduce_ratio(
            max_fin.to_ratio()[0] * 2 * delta[1] + delta[0] * max_fin.to_ratio()[1],
            2 * max_fin.to_ratio()[1] * delta[1],
        )
        # Наименьшее целое
        first_ovf = (thresh[0] + thresh[1] - 1) // thresh[1]
        print("6) Переполнение:")
        print(f"   порог = {fmt_ratio(thresh)}")
        print(f"   {first_ovf - 1} -> {round_to_format_a(fmt, first_ovf - 1, 1)}")
        print(f"   {first_ovf} -> {round_to_format_a(fmt, first_ovf, 1)}")


def run_part_b():
    print("\n=== ЧАСТЬ Б ===")
    for name, fmt in FORMATS_B.items():
        items = all_non_negative(fmt)
        min_pos = ExplicitFloat12(fmt, 0, 0, 1)
        min_norm = ExplicitFloat12(fmt, 0, 0, fmt.m_min_norm)
        max_val = ExplicitFloat12(fmt, 0, 15, 127)
        total_vals = 1 + 2 * (len(items) - 1)

        print(f"\nФормат {name} (base={fmt.base}):")
        print(f"1) мин. положительное: {min_pos} = {fmt_ratio(min_pos.to_ratio())}")
        print(f"   мин. нормальное:    {min_norm} = {fmt_ratio(min_norm.to_ratio())}")
        print(f"   макс. конечное:     {max_val} = {fmt_ratio(max_val.to_ratio())}")
        print(f"   всего различных значений: {total_vals}")

        print("2) Ближайший больший сосед для 1, 2, 3, 4, 8, 16:")
        for x in (1, 2, 3, 4, 8, 16):
            for i, item in enumerate(items):
                n, d = item.to_ratio()
                if n == x * d:
                    nb = items[i + 1]
                    abs_step = sub_ratio(nb.to_ratio(), (x, 1))
                    rel_step = div_ratio(abs_step, (x, 1))
                    print(
                        f"   x={x:2d} -> {nb} (E={nb.e}, M={nb.m}), "
                        f"абс. шаг = {fmt_ratio(abs_step)}, отн. шаг = {fmt_ratio(rel_step)} ({rel_step[0]/rel_step[1]:.4%})"
                    )
                    break

        print("3) Округление 1/10, 1/3, 1000, 1/1000000:")
        for num, den in [(1, 10), (1, 3), (1000, 1), (1, 1_000_000)]:
            label = str(num) if den == 1 else f"{num}/{den}"
            try:
                res = round_to_format_b(fmt, num, den)
                rn, rd = res.to_ratio()
                err = sub_ratio((rn, rd), (num, den))
                abs_err = (abs(err[0]), err[1])
                rel_err = div_ratio(abs_err, (num, den))
                print(
                    f"   {label} -> {res} = {fmt_ratio((rn, rd))}, "
                    f"абс. ошибка = {fmt_ratio(abs_err)}, отн. ошибка = {rel_err[0]/rel_err[1]:.4%}"
                )
            except OverflowError:
                print(f"   {label} -> OverflowError (больше максимума)")

        print("4) Деление минимального нормального на 2:")
        cur = min_norm
        step = 0
        print(f"   шаг {step}: {cur} ({cur.kind()}, E={cur.e}, M={cur.m})")
        while cur.m != 0:
            n, d = cur.to_ratio()
            cur = round_to_format_b(fmt, n, d * 2)
            step += 1
            print(f"   шаг {step}: {cur} ({cur.kind()}, E={cur.e}, M={cur.m})")
        print(f"   итого делений: {step}")


if __name__ == "__main__":
    run_part_a()
    run_part_b()
