from analyzer import (
    WORDS,
    count_messages,
    mean_measurement,
    parse_words,
    restore_words,
)


def test_sample_words():
    records = parse_words(WORDS)
    assert mean_measurement(records) == 12.0
    assert count_messages(records) == {
        "0x7FC00001": 2,
        "0x7FC00002": 1,
        "0xFFC00001": 1,
    }
    assert restore_words(records) == WORDS


def test_arbitrary_nan_types():
    # Проверяем quiet/signaling, разные знаки и крайние значения payload
    nan_words = [
        0x7F800001,  # минимальный +sNaN
        0xFF800001,  # минимальный -sNaN
        0x7FC00000,  # стандартный +qNaN
        0xFFC00000,  # стандартный -qNaN
        0x7FFFFFFF,  # максимальный +qNaN
        0xFFFFFFFF,  # максимальный -qNaN
        0x7FA12345,  # произвольный payload
        0x7FA12345,  # повтор
    ]
    records = parse_words(nan_words)
    counts = count_messages(records)
    assert len(counts) == 7
    assert counts["0x7FA12345"] == 2
    assert counts["0x7F800001"] == 1
    assert counts["0xFF800001"] == 1
    assert restore_words(records) == nan_words


def test_boundary_finite_values():
    # +0.0, -0.0, субнормальные и максимальные конечные числа
    words = [
        0x00000000,  # +0.0
        0x80000000,  # -0.0
        0x00000001,  # мин. положительное субнормальное
        0x807FFFFF,  # мин. (по модулю макс.) отрицательное субнормальное
        0x7F7FFFFF,  # макс. конечное +
        0xFF7FFFFF,  # макс. конечное -
    ]
    records = parse_words(words)
    assert count_messages(records) == {}
    # +max и -max компенсируют друг друга, среднее около 0
    mean_val = mean_measurement(records)
    assert abs(mean_val) < 1e-38
    assert restore_words(records) == words


def test_no_measurements_and_empty():
    only_msgs = parse_words([0x7FC00001, 0xFFC00002])
    assert count_messages(only_msgs) == {"0x7FC00001": 1, "0xFFC00002": 1}
    assert restore_words(only_msgs) == [0x7FC00001, 0xFFC00002]

    for empty_or_no_meas in (only_msgs, parse_words([])):
        raised = False
        try:
            mean_measurement(empty_or_no_meas)
        except ValueError:
            raised = True
        assert raised


def test_invalid_words():
    for bad in ([0x7F800000], [0xFF800000], [-1], [0x100000000]):
        raised = False
        try:
            parse_words(bad)
        except ValueError:
            raised = True
        assert raised


def main():
    tests = [
        ("Исходные слова WORDS (среднее, подсчёт, восстановление)", test_sample_words),
        ("Любые типы NaN (qNaN, sNaN, знак, payload)", test_arbitrary_nan_types),
        ("Граничные конечные числа (+0, -0, субнормальные, max)", test_boundary_finite_values),
        ("Последовательность без измерений и пустой список", test_no_measurements_and_empty),
        ("Отклонение бесконечностей и некорректных слов", test_invalid_words),
    ]
    for idx, (title, fn) in enumerate(tests, start=1):
        fn()
        print(f"[OK] Тест {idx}: {title}")
    print(f"\nУспешно пройдено тестов: {len(tests)} из {len(tests)}")


if __name__ == "__main__":
    main()
