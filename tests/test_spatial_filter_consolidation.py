"""Independent regression oracles for the historical Experiment 3 adapters."""
import inspect
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pytest

import spatial_filters as sf
from experiments import experiment_3 as exp

NAMES = ("mean_filter", "median_filter", "gaussian_filter")


def legacy(name, image, k):
    if name == "mean_filter":
        return cv2.blur(image, (k, k))
    if name == "median_filter":
        return cv2.medianBlur(image, k)
    return cv2.GaussianBlur(image, (k, k), sigmaX=0)


@pytest.mark.parametrize("name", NAMES)
def test_adapter_contract_and_delegation(name):
    fn = getattr(exp, name)
    assert str(inspect.signature(fn)) == "(image, kernel_size=3)"
    image = np.arange(30, dtype=np.uint8).reshape(5, 6)
    with patch.object(sf, name, wraps=getattr(sf, name)) as spy:
        for k, message in [(1, "odd"), (4, "odd"), (True, "odd"), (3.0, "integer")]:
            with pytest.raises(ValueError, match=message):
                fn(image, k)
        for invalid, message in [(None, "NumPy"), (image.astype(float), "uint8"),
                                 (image[:0], "empty"), (image[:, :, None], "grayscale")]:
            with pytest.raises(ValueError, match=message):
                fn(invalid, 2)
        spy.assert_not_called()
        np.testing.assert_array_equal(fn(image), legacy(name, image, 3))
        spy.assert_called_once()
        np.testing.assert_array_equal(fn(image, np.int64(9)), legacy(name, image, 9))


@pytest.mark.parametrize("name", NAMES)
def test_small_and_strided_borders(name):
    grid = np.arange(99, dtype=np.uint8).reshape(9, 11)
    grid[0, 0] = 255
    for image in (grid[:1], grid[:, :1], grid[:2, :2], grid[::-1, ::2], grid*0+87):
        before = image.copy()
        image.flags.writeable = False
        for k in (3, 5, 7):
            out = getattr(exp, name)(image, k)
            np.testing.assert_array_equal(out, legacy(name, image, k), strict=True)
            assert not np.shares_memory(image, out)
            np.testing.assert_array_equal(image, before)


def test_full_resolution_historical_dispatch():
    path = Path(__file__).resolve().parents[1] / "dataset/development/clean/dev_clean_002.png"
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), -1)
    before = image.copy()
    methods = [m for m in exp.get_methods() if m["domain"] == "Spatial"]
    assert len(methods) == 9
    for method in methods:
        name = method["family"].replace("_spatial", "") + "_filter"
        expected = legacy(name, image, method["parameter"])
        np.testing.assert_array_equal(method["function"](image), expected, strict=True)
        np.testing.assert_array_equal(image, before)


def test_explicit_sigma_remains_canonical_only():
    image = np.zeros((13, 15), np.uint8)
    image[0, 1] = 255
    for k in (3, 5, 7):
        auto = exp.gaussian_filter(image, k)
        explicit = sf.gaussian_filter(image, k, sigma=0.5)
        assert not np.array_equal(auto, explicit)
        np.testing.assert_array_equal(explicit, cv2.GaussianBlur(image, (k, k), 0.5))
