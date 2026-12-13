"""Synthetic checks independent of the generated image collection."""
import cv2
import numpy as np
import pytest

import spatial_filters as sf

FILTERS = [sf.mean_filter, sf.median_filter, sf.gaussian_filter, sf.mean_filter_from_scratch]
BORDERS = {"reflect101": cv2.BORDER_REFLECT_101, "replicate": cv2.BORDER_REPLICATE,
           "zero": cv2.BORDER_CONSTANT}


@pytest.mark.parametrize("fn", FILTERS)
def test_filter_contract(fn):
    a = np.arange(240, dtype=np.uint8).reshape(12, 20)[::-1, ::2]
    before = a.copy()
    a.flags.writeable = False
    for k in (1, 3, 5, 7):
        b = fn(a, k)
        assert b.shape == a.shape and b.dtype == np.uint8
        assert not np.shares_memory(a, b)
        np.testing.assert_array_equal(b, fn(before, k))
        if k == 1:
            np.testing.assert_array_equal(b, before)
        for shape in [(1, 1), (1, 3), (4, 1), (9, 5)]:
            c = np.full(shape, 207, np.uint8)
            np.testing.assert_array_equal(fn(c, k), c)
    np.testing.assert_array_equal(a, before)
    for bad in (True, -1, 0, 2, 3.5, "5"):
        with pytest.raises((TypeError, ValueError)):
            fn(a, bad)


@pytest.mark.parametrize("fn", FILTERS + [lambda a: sf.convolve2d_from_scratch(a, [[1]])])
def test_invalid_images(fn):
    for shape in [(0, 3), (2, 0), (3,), (3, 4, 1), ()]:
        with pytest.raises(ValueError):
            fn(np.zeros(shape, np.uint8))
    for bad in (None, [[0]], np.zeros((2, 3)), np.zeros((3, 1), np.int16)):
        with pytest.raises(TypeError):
            fn(bad)


def test_conversion():
    raw = np.array([[-7.5, 0.5, 1.5, 2.5, 254.7, 300.0]])
    before = raw.copy()
    out = sf.response_to_uint8(raw)
    assert out.dtype == np.uint8
    np.testing.assert_array_equal(out, [[0, 0, 2, 2, 255, 255]])
    np.testing.assert_array_equal(raw, before)
    with pytest.raises(ValueError):
        sf.response_to_uint8(np.array([[np.nan]]))


def test_hand_mean():
    a = np.arange(1, 10, dtype=np.uint8).reshape(3, 3)
    # At top left: [5 4 5; 2 1 2; 5 4 5] sums to 33.
    for fn in (sf.mean_filter, sf.mean_filter_from_scratch):
        assert fn(a)[0, 0] == 4
        assert fn(a)[1, 1] == 5


def test_median_rank_and_replicated_corners():
    a = np.array([[1, 7, 8], [3, 9, 5], [2, 4, 6]], np.uint8)
    assert sf.median_filter(a)[1, 1] == 5
    # Replicated corner has four 1s, two 3s, two 7s and a 9.
    assert sf.median_filter(a)[0, 0] == 3
    a = np.full((11, 11), 37, np.uint8)
    a[5, 5] = 255
    for k in (3, 5, 7):
        np.testing.assert_array_equal(sf.median_filter(a, k), 37)


@pytest.mark.parametrize("k", [3, 5, 7])
def test_gaussian(k):
    a = np.zeros((13, 15), np.uint8)
    a[6, 7] = a[0, 1] = 255
    for s in (0.0, 1.25):
        weights = sf.gaussian_weights(k, s)
        assert weights.shape == (k, k) and np.isclose(weights.sum(), 1)
        np.testing.assert_array_equal(weights, weights[::-1, ::-1])
        b = sf.gaussian_filter(a, k, s)
        assert 0 < b[6, 8] < b[6, 7] < 255
        ref = cv2.GaussianBlur(a, (k, k), s, sigmaY=s, borderType=cv2.BORDER_REFLECT_101)
        np.testing.assert_array_equal(b, ref)
    assert not np.array_equal(sf.gaussian_filter(a, k), sf.gaussian_filter(a, k, 1.25))


def test_bad_sigma():
    for s in (-0.1, np.nan, np.inf, -np.inf, None, True, "0"):
        with pytest.raises((TypeError, ValueError)):
            sf.gaussian_filter(np.zeros((1, 1), np.uint8), 1, s)


def test_asymmetric_hand_convolution():
    a = np.arange(1, 10, dtype=np.uint8).reshape(3, 3)
    h = np.array([[0, 1, 2], [0, 0, 0], [0, 0, -1]])
    h.flags.writeable = False
    b = sf.convolve2d_from_scratch(a, h, padding="zero")
    np.testing.assert_array_equal(b, [[4, 13, 16], [7, 21, 23], [0, -4, -5]])
    assert b[1, 1] == 21 and (a*h).sum() == -1
    assert b.dtype == np.float64 and not np.shares_memory(a, b)


def test_signed_fractional_no_normalization():
    a = np.array([[1, 255]], np.uint8)
    for scale in (0, 1, -0.5, 3):
        b = sf.convolve2d_from_scratch(a, [[scale]])
        np.testing.assert_array_equal(b, a.astype(float) * scale)


@pytest.mark.parametrize("mode,expected", [
    ("reflect101", [50, 70, 80]), ("replicate", [40, 70, 100]), ("zero", [30, 70, 60])
])
def test_boundary_examples(mode, expected):
    a = np.array([[10, 20, 40]], np.uint8)
    k = np.ones((1, 3))
    np.testing.assert_array_equal(sf.convolve2d_from_scratch(a, k, padding=mode), [expected])
    np.testing.assert_array_equal(sf.convolve2d_from_scratch(a.T, k.T, padding=mode).T, [expected])


@pytest.mark.parametrize("mode", BORDERS)
def test_rectangular_against_opencv(mode):
    rng = np.random.default_rng(42)
    for rows, cols in [(1, 1), (1, 4), (3, 1), (2, 3), (131, 14)]:
        a = rng.integers(0, 256, (rows, 2*cols), dtype=np.uint8)[:, ::-2]
        before = a.copy()
        a.flags.writeable = False
        for size in [(1, 7), (5, 1), (3, 5), (7, 5)]:
            h = rng.uniform(-1, 1, size)
            b = sf.convolve2d_from_scratch(a, h, padding=mode)
            ref = cv2.filter2D(a, cv2.CV_64F, h[::-1, ::-1], borderType=BORDERS[mode])
            np.testing.assert_allclose(b, ref, rtol=0, atol=1e-10)
            assert b.shape == a.shape and b.dtype == np.float64
        np.testing.assert_array_equal(a, before)


def test_kernel_validation():
    a = np.ones((2, 3), np.uint8)
    for bad in (1, [], [1, 2, 3], np.empty((1, 0)), np.ones((2, 3)), np.ones((3, 4)),
                np.ones((3, 3, 1)), [[np.nan]], [[np.inf]], [[1j]], [["1"]], [[True]]):
        with pytest.raises((TypeError, ValueError)):
            sf.convolve2d_from_scratch(a, bad)
    with pytest.raises(ValueError):
        sf.convolve2d_from_scratch(a, [[1]], padding="wrap")


@pytest.mark.parametrize("k", [3, 5, 7])
def test_exact_mean(k):
    rng = np.random.default_rng(42)
    impulse = np.zeros((9, 11), np.uint8)
    impulse[4, 5] = impulse[0, 1] = 255
    images = [rng.integers(0, 256, shape, dtype=np.uint8)
              for shape in [(1, 1), (1, 3), (4, 1), (2, 2), (135, 97)]]
    for a in [impulse, *images]:
        np.testing.assert_array_equal(sf.mean_filter_from_scratch(a, k), sf.mean_filter(a, k))
