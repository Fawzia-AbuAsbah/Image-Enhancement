"""Synthetic contract checks only; no dataset paths or historical output writes."""
from pathlib import Path
import runpy

import numpy as np
import pytest

import degradation as dg
import evaluation as ev
import spatial_filters as sf
from app_services import image_io
from src.frequency_filters import (
    apply_frequency_filter, create_filter_mask, frequency_filter, inverse_fft,
)
from src.histogram import histogram_equalization
from src.intensity import contrast_stretching, gamma_correction, validate_image
from src.validation import validate_finite_real, validate_grayscale_image


@pytest.mark.parametrize("kind", ["pixel", "rectangle", "strided", "readonly"])
def test_valid_images_are_not_copied_or_changed(kind):
    if kind == "pixel":
        image = np.array([[255]], dtype=np.uint8)
    else:
        image = np.arange(60, dtype=np.uint8).reshape(6, 10)
        if kind == "strided":
            image = image[::-1, ::2]
        elif kind == "readonly":
            image.flags.writeable = False
    before = image.copy()
    pointer = image.__array_interface__["data"]
    base, strides, writable = image.base, image.strides, image.flags.writeable
    assert validate_grayscale_image(image) is None
    assert validate_image(image) is None
    assert image.__array_interface__["data"] == pointer
    assert image.base is base and image.strides == strides
    assert image.flags.writeable == writable
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize("shape", [(), (4,), (0, 3), (3, 0), (0, 0), (2, 3, 1), (2, 3, 3), (2, 3, 4), (1, 1, 1, 1)])
def test_invalid_image_shapes(shape):
    with pytest.raises(ValueError, match="nonempty 2D grayscale"):
        validate_grayscale_image(np.zeros(shape, dtype=np.uint8))


@pytest.mark.parametrize("dtype", [np.float32, np.float64, np.int8, np.int16, np.uint16, np.int64, np.bool_, np.complex128, object])
def test_invalid_image_dtypes(dtype):
    with pytest.raises(TypeError, match="uint8 NumPy array"):
        validate_grayscale_image(np.zeros((2, 3), dtype=dtype))


@pytest.mark.parametrize("image", [None, [[0, 255]], [0, 255], 127, "image", b"image"])
def test_non_numpy_images(image):
    with pytest.raises(TypeError, match="uint8 NumPy array"):
        validate_grayscale_image(image)


def test_error_name_and_type_before_shape():
    with pytest.raises(TypeError, match="reference must be a uint8 NumPy array"):
        validate_grayscale_image(np.zeros((0, 0, 3), dtype=float), name="reference")


@pytest.mark.parametrize("value", [0, -3, 2.5, np.int8(-2), np.int64(3), np.uint64(4), np.float16(.5), np.float32(.5), np.float64(.5)])
def test_finite_scalar_types(value):
    # No conversion: the helper returns None, and the caller retains its scalar.
    original_type = type(value)
    assert validate_finite_real(value, name="parameter") is None
    assert type(value) is original_type


BAD_TYPES = [True, False, np.bool_(True), "1", None, 1j, [1], np.array(1.), np.array([1.]), np.array([1., 2.])]


@pytest.mark.parametrize("value", BAD_TYPES)
def test_non_scalar_or_non_real_parameters(value):
    with pytest.raises(TypeError, match="parameter must be a real number"):
        validate_finite_real(value, name="parameter")


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, np.float32(np.nan), np.float64(np.inf)])
def test_nonfinite_parameters(value):
    with pytest.raises(ValueError, match="parameter must be finite"):
        validate_finite_real(value, name="parameter")


@pytest.mark.parametrize("operation", [gamma_correction, lambda x, p: create_filter_mask(x.shape, p, "gaussian_lowpass")], ids=["gamma", "cutoff"])
@pytest.mark.parametrize("value", BAD_TYPES)
def test_gamma_and_cutoff_reject_invalid_scalar_types(operation, value):
    with pytest.raises(TypeError, match="must be a real number"):
        operation(np.zeros((3, 5), dtype=np.uint8), value)


@pytest.mark.parametrize("operation,message", [(gamma_correction, "Gamma must be positive and finite."),
    (lambda x, p: create_filter_mask(x.shape, p, "ideal_lowpass"), "Cutoff must be positive and finite.")], ids=["gamma", "cutoff"])
@pytest.mark.parametrize("value", [0, -1, np.nan, np.inf, -np.inf])
def test_gamma_and_cutoff_keep_legacy_value_errors(operation, message, value):
    with pytest.raises(ValueError) as exc:
        operation(np.zeros((3, 5), dtype=np.uint8), value)
    assert str(exc.value) == message


@pytest.mark.parametrize("value", [1, 1., np.int64(1), np.float32(1), np.float64(1)])
def test_numpy_parameter_support(value):
    x = np.arange(15, dtype=np.uint8).reshape(3, 5)
    np.testing.assert_array_equal(gamma_correction(x, value), x)
    np.testing.assert_array_equal(create_filter_mask(x.shape, value, "gaussian_lowpass"),
                                  create_filter_mask(x.shape, 1, "gaussian_lowpass"))


@pytest.mark.parametrize("image,message", [
    (None, "Image must be a NumPy array."),
    (np.zeros((2, 3, 3), dtype=np.float64), "Image must be grayscale."),
    (np.zeros((0, 0), dtype=np.float64), "Image must have uint8 data type."),
    (np.zeros((0, 0), dtype=np.uint8), "Image must not be empty."),
])
def test_legacy_intensity_wrapper_order(image, message):
    with pytest.raises(ValueError) as exc:
        validate_image(image)
    assert str(exc.value) == message


@pytest.mark.parametrize("check,message", [
    (sf._validate, "image must be a nonempty 2D grayscale array"),
    (dg._check, "image must be a nonempty two-dimensional grayscale array"),
    (lambda x: ev._image(x, "reference"), "reference must be a nonempty 2D grayscale image"),
    (image_io.frozen, "Expected a nonempty 8-bit grayscale image within size limits."),
])
def test_specialized_wrapper_messages(check, message):
    with pytest.raises(ValueError) as exc:
        check(np.empty((0, 3), np.uint8))
    assert str(exc.value) == message


OPERATIONS = [gamma_correction, contrast_stretching, histogram_equalization,
              lambda x: frequency_filter(x, 2, "gaussian_lowpass"), sf.mean_filter,
              sf.median_filter, sf.gaussian_filter, sf.mean_filter_from_scratch, *dg.METHODS.values()]


@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("shape", [(1, 1), (1, 7), (7, 1), (5, 9)])
def test_public_image_operations_accept_readonly_strided_images(operation, shape):
    h, w = shape
    storage = np.arange(h*w*2, dtype=np.uint8).reshape(h, w*2)
    image = storage[::-1, ::2]
    image.flags.writeable = False
    before = storage.copy()
    result = operation(image)
    assert result.shape == image.shape and result.dtype == np.uint8
    assert not np.shares_memory(image, result)
    np.testing.assert_array_equal(storage, before)


def test_application_limits_stay_separate(monkeypatch):
    image = np.zeros((3, 5), dtype=np.uint8)
    monkeypatch.setattr(image_io, "PIXELS", 10)
    validate_grayscale_image(image)
    with pytest.raises(ValueError, match="within size limits"):
        image_io.frozen(image)


def test_application_snapshot_is_an_immutable_copy():
    image = np.arange(12, dtype=np.uint8).reshape(3, 4)[:, ::-1]
    result = image_io.frozen(image)
    assert not result.flags.writeable and result.flags.c_contiguous
    assert not np.shares_memory(result, image)
    np.testing.assert_array_equal(result, image)


def test_numerical_primitives_keep_their_own_contracts():
    image = np.arange(15, dtype=np.uint8).reshape(3, 5)
    raw, mask, spectrum = apply_frequency_filter(image, 2, "ideal_highpass")
    assert raw.dtype == mask.dtype == np.float64 and np.iscomplexobj(spectrum)
    np.testing.assert_array_equal(inverse_fft(spectrum), raw)
    response = sf.convolve2d_from_scratch(image, [[-.5]])
    np.testing.assert_array_equal(response, image.astype(float)*-.5)
    assert response.dtype == np.float64 and (response < 0).any()
    assert sf.response_to_uint8(response).dtype == np.uint8


def test_image_validation_precedes_parameter_validation():
    with pytest.raises(ValueError, match="Image must be a NumPy array"):
        gamma_correction(None, True)


def test_intensity_supports_direct_script_imports(monkeypatch):
    # Simulate the script directory on sys.path without running its output-writing main.
    script = Path(__file__).resolve().parents[1] / "src/intensity.py"
    monkeypatch.syspath_prepend(str(script.parent))
    namespace = runpy.run_path(str(script), run_name="contract_import_only")
    image = np.array([[0, 128, 255]], dtype=np.uint8)
    np.testing.assert_array_equal(namespace["gamma_correction"](image, 1), image)
