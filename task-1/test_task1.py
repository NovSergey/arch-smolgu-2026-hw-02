from part_a import FORMATS_A, Float12, round_to_format_a
from part_b import FORMATS_B, ExplicitFloat12, all_non_negative, round_to_format_b


def brute_round_a(fmt, num, den):
    s = 1 if num < 0 else 0
    a = abs(num)
    e_max = fmt.max_e - 1

    m_n, m_d = Float12(fmt, 0, e_max, fmt.max_f).to_ratio()
    p_n, p_d = Float12(fmt, 0, e_max, fmt.max_f - 1).to_ratio()

    
    delta_n = m_n * p_d - p_n * m_d
    delta_d = m_d * p_d
    ovf_n = m_n * 2 * delta_d + delta_n * m_d
    ovf_d = 2 * m_d * delta_d
    if a * ovf_d >= ovf_n * den:
        return Float12(fmt, s, fmt.max_e, 0)

    best_e, best_f = 0, 0
    best_dist_n, best_dist_d = a, den

    for e in range(0, e_max + 1):
        for f_val in range(0, fmt.max_f + 1):
            if e == 0 and f_val == 0:
                continue
            vn, vd = Float12(fmt, 0, e, f_val).to_ratio()
            dist_n = abs(a * vd - vn * den)
            dist_d = den * vd
            cmp = dist_n * best_dist_d - best_dist_n * dist_d
            if cmp < 0:
                best_e, best_f = e, f_val
                best_dist_n, best_dist_d = dist_n, dist_d
            elif cmp == 0 and (f_val % 2 == 0) and (best_f % 2 == 1):
                best_e, best_f = e, f_val

    return Float12(fmt, s, best_e, best_f)


def test_part_a_basics():
    fmt = FORMATS_A["A"]
    assert Float12(fmt, 0, 0, 0).kind() == "zero"
    assert str(Float12(fmt, 0, 0, 0)) == "+0"
    assert str(Float12(fmt, 1, 0, 0)) == "-0"
    assert Float12(fmt, 0, 0, 1).kind() == "subnormal"
    assert str(Float12(fmt, 1, 0, 3)) == "-3 * 2^-10"
    assert Float12(fmt, 0, 3, 1).kind() == "normal"
    assert str(Float12(fmt, 0, 3, 1)) == "257 * 2^-8"
    assert Float12(fmt, 0, 7, 0).kind() == "inf"
    assert str(Float12(fmt, 0, 7, 0)) == "+inf"
    assert str(Float12(fmt, 1, 7, 0)) == "-inf"
    assert Float12(fmt, 0, 7, 5).kind() == "nan"
    assert str(Float12(fmt, 0, 7, 5)) == "NaN"


def test_part_a_compare():
    fmt = FORMATS_A["B"]
    p0 = Float12(fmt, 0, 0, 0)
    m0 = Float12(fmt, 1, 0, 0)
    assert p0 == m0
    assert not (p0 < m0)
    assert not (p0 > m0)

    one = Float12(fmt, 0, 15, 0)
    next_one = Float12(fmt, 0, 15, 1)
    minus_one = Float12(fmt, 1, 15, 0)
    assert minus_one < p0 < one < next_one

    nan = Float12(fmt, 0, fmt.max_e, 1)
    assert not (nan == nan)
    assert not (nan < one)
    assert not (nan > one)


def test_part_a_negative_zero():
    for fmt in FORMATS_A.values():
        un, ud = Float12(fmt, 0, 0, 1).to_ratio()
        assert str(round_to_format_a(fmt, -un, ud * 4)) == "-0"
        assert str(round_to_format_a(fmt, -un, ud * 2)) == "-0"
        r = round_to_format_a(fmt, -3 * un, ud * 4)
        assert r.s == 1 and r.e == 0 and r.f == 1


def test_part_a_rounding_vs_bruteforce():
    for fmt in FORMATS_A.values():
        e_max = fmt.max_e - 1
        sample_e = sorted({0, 1, 2, fmt.bias, e_max - 1, e_max})
        for e in sample_e:
            for f_val in (0, 1, 2, 3, fmt.max_f - 1, fmt.max_f):
                if e == 0 and f_val == 0:
                    continue
                vn, vd = Float12(fmt, 0, e, f_val).to_ratio()
                # Проверяем само число и сдвиги около него
                for kn, kd in [(1, 1), (1000, 1001), (1001, 1000)]:
                    for sign in (1, -1):
                        got = round_to_format_a(fmt, sign * vn * kn, vd * kd)
                        exp = brute_round_a(fmt, sign * vn * kn, vd * kd)
                        assert (got.s, got.e, got.f) == (exp.s, exp.e, exp.f)

        # Проверяем середины рядом с единицей (чётный F -> вниз, нечётный -> вверх)
        a0 = Float12(fmt, 0, fmt.bias, 0).to_ratio()
        a1 = Float12(fmt, 0, fmt.bias, 1).to_ratio()
        a2 = Float12(fmt, 0, fmt.bias, 2).to_ratio()
        mid1_n = a0[0] * a1[1] + a1[0] * a0[1]
        mid1_d = 2 * a0[1] * a1[1]
        assert round_to_format_a(fmt, mid1_n, mid1_d).f == 0

        mid2_n = a1[0] * a2[1] + a2[0] * a1[1]
        mid2_d = 2 * a1[1] * a2[1]
        assert round_to_format_a(fmt, mid2_n, mid2_d).f == 2

        # Проверяем точный порог переполнения
        m_n, m_d = Float12(fmt, 0, e_max, fmt.max_f).to_ratio()
        p_n, p_d = Float12(fmt, 0, e_max, fmt.max_f - 1).to_ratio()
        ovf_n = m_n * 2 * p_d + (m_n * p_d - p_n * m_d) * m_d
        ovf_d = 2 * m_d * p_d
        assert str(round_to_format_a(fmt, ovf_n, ovf_d)) == "+inf"
        assert str(round_to_format_a(fmt, -ovf_n, ovf_d)) == "-inf"


def test_part_b_validation():
    q = FORMATS_B["quaternary"]
    b = FORMATS_B["binary"]
    assert ExplicitFloat12(q, 0, 0, 0).kind() == "zero"
    assert ExplicitFloat12(q, 0, 0, 31).kind() == "subnormal"
    assert ExplicitFloat12(q, 0, 0, 32).kind() == "normal"
    assert ExplicitFloat12(b, 0, 0, 63).kind() == "subnormal"
    assert ExplicitFloat12(b, 0, 0, 64).kind() == "normal"

    for bad in [(q, 0, 1, 31), (b, 0, 1, 63)]:
        raised = False
        try:
            ExplicitFloat12(*bad)
        except ValueError:
            raised = True
        assert raised


def test_part_b_rounding_and_overflow():
    q = FORMATS_B["quaternary"]
    b = FORMATS_B["binary"]

    assert str(ExplicitFloat12(q, 0, 7, 32)) == "32 * 2^-5"
    assert str(ExplicitFloat12(b, 0, 7, 64)) == "64 * 2^-6"
    assert str(ExplicitFloat12(q, 1, 0, 0)) == "-0"
    assert ExplicitFloat12(q, 0, 0, 0) == ExplicitFloat12(q, 1, 0, 0)

    # Середина между 1 и следующим числом должна округляться к 1
    items = all_non_negative(q)
    for i, item in enumerate(items):
        n, d = item.to_ratio()
        if n == d:
            n2, d2 = items[i + 1].to_ratio()
            mid_n = n * d2 + n2 * d
            mid_d = 2 * d * d2
            assert round_to_format_b(q, mid_n, mid_d) == ExplicitFloat12(q, 0, 7, 32)
            assert round_to_format_b(q, -mid_n, mid_d) == ExplicitFloat12(q, 1, 7, 32)
            break

    # Отрицательная половина минимального числа -> -0
    un, ud = items[1].to_ratio()
    assert str(round_to_format_b(q, -un, ud * 2)) == "-0"

    # 1000 влезает в четверичный, но переполняет двоичный
    assert round_to_format_b(q, 1000, 1).to_ratio() == (1000, 1)
    ovf = False
    try:
        round_to_format_b(b, 1000, 1)
    except OverflowError:
        ovf = True
    assert ovf

    # 1/1000000
    assert str(round_to_format_b(q, 1, 1_000_000)) == "1 * 2^-19"
    assert str(round_to_format_b(b, 1, 1_000_000)) == "+0"


def main():
    tests = [
        ("Часть А: классы и печать", test_part_a_basics),
        ("Часть А: сравнение (+0 == -0, NaN)", test_part_a_compare),
        ("Часть А: округление в -0", test_part_a_negative_zero),
        ("Часть А: округление и пороги (сверка с перебором)", test_part_a_rounding_vs_bruteforce),
        ("Часть Б: допустимые поля и классы", test_part_b_validation),
        ("Часть Б: округление, ничьи к меньшему модулю и OverflowError", test_part_b_rounding_and_overflow),
    ]
    for idx, (title, fn) in enumerate(tests, start=1):
        fn()
        print(f"[OK] Тест {idx}: {title}")
    print(f"\nУспешно пройдено тестов: {len(tests)} из {len(tests)}")


if __name__ == "__main__":
    main()
