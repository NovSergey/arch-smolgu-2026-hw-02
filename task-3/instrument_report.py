import numpy as np


def instrument_report(reference, measured, atol=1e-8, rtol=1e-5):
    reference = np.asarray(reference)
    measured = np.asarray(measured)

    valid = np.isfinite(reference) & np.isfinite(measured)
    reference = reference[valid]
    measured = measured[valid]

    if len(reference) == 0:
        return None

    if reference.dtype == np.int64:
        # Вычитаем в uint64, чтобы не потерять точность > 2^53 и не переполнить int64.
        hi = np.maximum(measured, reference)
        lo = np.minimum(measured, reference)
        abs_diff = hi.astype(np.uint64) - lo.astype(np.uint64)
        error = np.where(
            measured < reference,
            -abs_diff.astype(np.float64),
            abs_diff.astype(np.float64),
        )
        abs_error = abs_diff.astype(np.float64)
        abs_ref = np.where(
            reference < 0,
            np.zeros_like(reference, dtype=np.uint64) - reference.astype(np.uint64),
            reference.astype(np.uint64),
        ).astype(np.float64)
    else:
        reference = reference.astype(np.float64)
        measured = measured.astype(np.float64)
        error = measured - reference
        abs_error = np.abs(error)
        abs_ref = np.abs(reference)

    # Масштабируем перед возведением в квадрат, чтобы избежать переполнения.
    max_err = float(np.max(abs_error))
    if max_err == 0.0:
        mean_error = 0.0
        rmse = 0.0
        std_error = 0.0
    elif np.isinf(max_err):
        mean_error = float(np.mean(error, dtype=np.float64))
        rmse = float("inf")
        std_error = float("nan")
    else:
        scaled = error / max_err
        rmse = max_err * float(np.sqrt(np.mean(scaled * scaled, dtype=np.float64)))

        if max_err > 1e300 / len(error):
            mean_scaled = float(np.mean(scaled, dtype=np.float64))
            mean_error = max_err * mean_scaled
            centered_scaled = scaled - mean_scaled
            std_error = max_err * float(
                np.sqrt(np.mean(centered_scaled * centered_scaled, dtype=np.float64))
            )
        else:
            mean_error = float(np.mean(error, dtype=np.float64))
            centered = error - mean_error
            max_c = float(np.max(np.abs(centered)))
            if max_c == 0.0:
                std_error = 0.0
            else:
                c_norm = centered / max_c
                std_error = max_c * float(np.sqrt(np.mean(c_norm * c_norm, dtype=np.float64)))

    if rtol <= 1.0:
        matched = (abs_error <= atol) | ((abs_error - atol) <= rtol * abs_ref)
    else:
        matched = (abs_error <= atol) | (((abs_error - atol) / rtol) <= abs_ref)

    scale = float(np.max(abs_ref))
    if scale == 0.0:
        scale = 1.0

    normalized = error / scale
    signs = np.where(np.signbit(normalized), "-", "+")

    return {
        "count": len(error),
        "mean_error": mean_error,
        "rmse": rmse,
        "std_error": std_error,
        "matched_fraction": float(np.mean(matched)),
        "normalized_errors": normalized,
        "signs": signs,
    }
