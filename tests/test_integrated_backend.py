"""Phase 3G regression for the shared positive finite FFT cutoff contract."""
from decimal import Decimal, localcontext

import numpy as np
import pytest

from app_services import frequency, pipeline
from src import frequency_filters as ff


@pytest.mark.parametrize("cutoff", [4.0, 1e-200, 1e200])
@pytest.mark.parametrize("method", ["gaussian_lowpass", "gaussian_highpass"])
def test_gaussian_dc_at_finite_cutoffs(method, cutoff):
    # A constant has only DC. Its low-pass gain is one and high-pass gain
    # is zero for every finite positive cutoff, independent of bandwidth.
    image = np.full((8, 8), 137, dtype=np.uint8)
    original = image.copy()
    if method == "gaussian_lowpass":
        stage = pipeline.Stage("lp", method, parameters={"cutoff": cutoff})
        result = pipeline.run(image, [stage])
        assert not result.error, result.error
        np.testing.assert_array_equal(result.final, original, strict=True)
    else:
        diagnostic = frequency.analyze_highpass(image, cutoff, method)
        assert np.isfinite(diagnostic.mask).all()
        assert diagnostic.mask[4, 4] == 0.0
        assert np.isfinite(diagnostic.filtered_spectrum).all()
        np.testing.assert_array_equal(diagnostic.signed_response, np.zeros(image.shape))
    np.testing.assert_array_equal(image, original)


LIMITS = np.finfo(np.float64)
BOUNDARIES = (np.sqrt(LIMITS.tiny), np.sqrt(LIMITS.max / 2), np.sqrt(LIMITS.max))
EXTREMES = [LIMITS.smallest_subnormal, LIMITS.tiny, 1e-200, 1e200, LIMITS.max]
EXTREMES += [v for b in BOUNDARIES for v in (np.nextafter(b, 0), b, np.nextafter(b, np.inf))]


@pytest.mark.filterwarnings("error::RuntimeWarning")
@pytest.mark.parametrize("cutoff", EXTREMES + [0.1, 1., 4., 80.])
def test_gaussian_reference_and_response(cutoff):
    # Decimal uses exact integer squared distances and a wider exponent range.
    # At these extreme scales the rounded weights are exactly binary.
    image = np.arange(64, dtype=np.uint8).reshape(8, 8) * 2
    snapshot = image.copy()
    with localcontext() as ctx:
        ctx.prec = 70
        divisor = 2 * Decimal.from_float(float(cutoff)) ** 2
        reference = np.array([[float((-Decimal(i*i + j*j) / divisor).exp())
                               for j in range(-4, 4)] for i in range(-4, 4)])
    with np.errstate(all="raise"):
        low = ff.create_filter_mask(image.shape, cutoff, "gaussian_lowpass")
        high = frequency.analyze_highpass(image, cutoff, "gaussian_highpass")
        stage = pipeline.Stage("l", "gaussian_lowpass", parameters={"cutoff": cutoff})
        result = pipeline.run(image, [stage])
        constant = np.full_like(image, 137)
        np.testing.assert_array_equal(pipeline.run(constant, [stage]).final, constant)
        dc = frequency.analyze_highpass(constant, cutoff, "gaussian_highpass")
        assert not dc.signed_response.any()
    assert not result.error and low[4, 4] == 1 and high.mask[4, 4] == 0
    assert np.all((0 <= low) & (low <= 1))
    np.testing.assert_array_equal(high.mask, 1 - low)
    for a in (high.original_spectrum, high.filtered_spectrum, high.original_log_magnitude,
              high.filtered_log_magnitude, high.signed_response, high.visualization):
        assert np.isfinite(a).all()
    # Ordinary exp and the rounded Euclidean distance incur floating error.
    np.testing.assert_allclose(low, reference, rtol=0, atol=4*np.finfo(float).eps)
    assert result.final.shape == image.shape and result.final.dtype == np.uint8
    if cutoff in EXTREMES:
        np.testing.assert_array_equal(low, reference)
        expected = image if reference.all() else np.full_like(image, 63)
        np.testing.assert_array_equal(result.final, expected)
        np.testing.assert_allclose(high.signed_response, image.astype(float)-expected,
                                   rtol=0, atol=4*np.finfo(float).eps*image.max())
    np.testing.assert_array_equal(image, snapshot)
