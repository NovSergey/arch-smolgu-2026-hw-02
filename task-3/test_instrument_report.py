import warnings
import numpy as np

from instrument_report import instrument_report


def test_nan_inf_filtering_and_order():
    ref = np.array([1.0, np.nan, 2.0, np.inf, -np.inf, 4.0], dtype=np.float64)
    meas = np.array([1.0, 5.0, np.nan, 3.0, 4.0, 6.0], dtype=np.float64)
    res = instrument_report(ref, meas)
    assert res["count"] == 2
    assert res["mean_error"] == 1.0
    assert np.isclose(res["rmse"], np.sqrt(2.0))
    assert res["std_error"] == 1.0
    assert np.allclose(res["normalized_errors"], np.array([0.0, 0.5]))
    assert list(res["signs"]) == ["+", "+"]

    assert instrument_report(np.array([np.nan, np.inf]), np.array([1.0, 2.0])) is None
    assert instrument_report(np.array([], dtype=np.float64), np.array([], dtype=np.float64)) is None


def test_int64_precision_and_no_overflow():
    ref = np.array([2**53, 2**53 + 2], dtype=np.int64)
    meas = np.array([2**53 + 1, 2**53 + 3], dtype=np.int64)
    res = instrument_report(ref, meas, atol=0.0, rtol=0.0)
    assert res["count"] == 2
    assert res["mean_error"] == 1.0
    assert res["rmse"] == 1.0
    assert res["std_error"] == 0.0
    assert res["matched_fraction"] == 0.0

    # Разные знаки у границ int64 не переполняются
    res_ext = instrument_report(np.array([-2**62], dtype=np.int64), np.array([2**62], dtype=np.int64))
    assert res_ext["mean_error"] == float(2**63)


def test_float32_and_large_float64_mean():
    ref32 = np.array([0.0, 0.0], dtype=np.float32)
    meas32 = np.array([1e30, 1e30], dtype=np.float32)
    res32 = instrument_report(ref32, meas32)
    assert np.isfinite(res32["mean_error"])
    assert res32["std_error"] == 0.0

    ref64 = np.array([0.0, 0.0], dtype=np.float64)
    meas64 = np.array([1e308, 1e308], dtype=np.float64)
    res64 = instrument_report(ref64, meas64)
    assert res64["mean_error"] == 1e308
    assert res64["rmse"] == 1e308
    assert res64["std_error"] == 0.0


def test_variance_cancellation_and_square_overflow():
    res = instrument_report(np.array([0.0, 0.0]), np.array([1e9 + 1.0, 1e9 + 2.0]))
    assert res["mean_error"] == 1e9 + 1.5
    assert np.isclose(res["std_error"], 0.5, atol=1e-12)

    res_big = instrument_report(np.array([0.0, 0.0]), np.array([1e200, 3e200]))
    assert np.isclose(res_big["mean_error"], 2e200)
    assert np.isclose(res_big["rmse"], np.sqrt(5.0) * 1e200)
    assert np.isclose(res_big["std_error"], 1e200)

    # Асимметричный случай на границе float64 (отклонение +1.98e308 > DBL_MAX при расцентровке)
    ref_asym = np.zeros(100, dtype=np.float64)
    meas_asym = np.r_[np.full(99, -1e308), 1e308]
    res_asym = instrument_report(ref_asym, meas_asym)
    assert np.isclose(res_asym["mean_error"], -9.8e307)
    assert res_asym["rmse"] == 1e308
    assert np.isclose(res_asym["std_error"], np.sqrt(0.0396) * 1e308)


def test_matched_additive_and_zero_reference():
    res = instrument_report(np.array([1.0, 0.0]), np.array([1.55, 0.0]), atol=0.5, rtol=0.1)
    assert res["matched_fraction"] == 1.0

    res_huge = instrument_report(np.array([1e308]), np.array([1e308]), atol=0.0, rtol=10.0)
    assert res_huge["matched_fraction"] == 1.0


def test_signed_zeros_and_zero_scale():
    res1 = instrument_report(np.array([0.0]), np.array([-0.0]))
    assert list(res1["signs"]) == ["-"]
    assert np.signbit(res1["normalized_errors"][0])

    res2 = instrument_report(np.array([1e300, 0.0]), np.array([1e300, -1e-30]))
    assert list(res2["signs"]) == ["+", "-"]
    assert res2["normalized_errors"][1] == 0.0 and np.signbit(res2["normalized_errors"][1])

    res3 = instrument_report(np.array([-0.0, 0.0]), np.array([-2.0, 3.0]))
    assert np.array_equal(res3["normalized_errors"], np.array([-2.0, 3.0]))
    assert list(res3["signs"]) == ["-", "+"]


def test_inputs_unchanged_and_dtypes():
    for dt in (np.int64, np.float32, np.float64):
        ref = np.array([1, 2, 3], dtype=dt)
        meas = np.array([1, 3, 2], dtype=dt)
        ref_copy = ref.copy()
        meas_copy = meas.copy()
        res = instrument_report(ref, meas, atol=0.5, rtol=0.0)
        assert res["count"] == 3
        assert np.array_equal(ref, ref_copy)
        assert np.array_equal(meas, meas_copy)


def main():
    tests = [
        ("Исключение NaN/inf, пустые массивы и порядок элементов", test_nan_inf_filtering_and_order),
        ("Точность больших int64 (> 2^53) и отсутствие переполнения", test_int64_precision_and_no_overflow),
        ("float32 и большие float64 при вычислении среднего", test_float32_and_large_float64_mean),
        ("Устойчивость std_error и масштабирование квадратов в RMSE", test_variance_cancellation_and_square_overflow),
        ("Условие matched (atol + rtol * |ref|) и нулевые эталоны", test_matched_additive_and_zero_reference),
        ("Знаковые нули (-0.0) и единичный масштаб при нулевых эталонах", test_signed_zeros_and_zero_scale),
        ("Неизменяемость входов и поддержка int64/float32/float64", test_inputs_unchanged_and_dtypes),
    ]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for idx, (title, fn) in enumerate(tests, start=1):
            fn()
            print(f"[OK] Тест {idx}: {title}")
        assert len(caught) == 0, f"Неожиданные предупреждения: {[str(w.message) for w in caught]}"
    print(f"\nУспешно пройдено тестов: {len(tests)} из {len(tests)} (предупреждений: 0)")


if __name__ == "__main__":
    main()
