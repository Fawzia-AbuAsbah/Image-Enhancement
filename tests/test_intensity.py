
import numpy as np
import pytest

from src.intensity import (
    validate_image,
    gamma_correction,
    contrast_stretching,
    get_histogram,
    save_image,
    save_comparison
)


@pytest.fixture
def sample_image():
    return np.array([
        [0, 64, 128],
        [192, 200, 255]
    ], dtype=np.uint8)


# Gamma Correction Tests

def test_gamma_identity(sample_image):
    result = gamma_correction(sample_image, 1.0)

    assert np.array_equal(result, sample_image)


def test_gamma_brightening(sample_image):
    result = gamma_correction(sample_image, 0.5)

    assert np.all(result >= sample_image)
    assert np.any(result > sample_image)


def test_gamma_darkening(sample_image):
    result = gamma_correction(sample_image, 2.0)

    assert np.all(result <= sample_image)
    assert np.any(result < sample_image)


def test_gamma_known_value():
    image = np.array([[102]], dtype=np.uint8)

    result = gamma_correction(image, 0.5)

    assert result[0, 0] == 161


def test_gamma_boundary_values():
    image = np.array([[0, 255]], dtype=np.uint8)

    result = gamma_correction(image, 0.5)

    assert np.array_equal(result, image)


@pytest.mark.parametrize(
    "gamma",
    [0, -1, np.nan, np.inf, -np.inf]
)
def test_invalid_gamma(sample_image, gamma):
    with pytest.raises(ValueError):
        gamma_correction(sample_image, gamma)


# Contrast Stretching Tests

def test_contrast_stretching_range():
    image = np.array([
        [85, 100],
        [150, 174]
    ], dtype=np.uint8)

    result = contrast_stretching(image)

    assert result.min() == 0
    assert result.max() == 255


def test_contrast_stretching_known_values():
    image = np.array([
        [50, 100, 150]
    ], dtype=np.uint8)

    result = contrast_stretching(image)

    expected = np.array([
        [0, 128, 255]
    ], dtype=np.uint8)

    assert np.array_equal(result, expected)


def test_contrast_stretching_full_range(sample_image):
    result = contrast_stretching(sample_image)

    assert np.array_equal(result, sample_image)


def test_constant_image():
    image = np.full(
        (5, 5), 100, dtype=np.uint8
    )

    result = contrast_stretching(image)

    assert np.array_equal(result, image)
    assert result is not image


# Output Properties

def test_output_shape(sample_image):
    gamma_result = gamma_correction(
        sample_image, 0.5
    )

    stretch_result = contrast_stretching(
        sample_image
    )

    assert gamma_result.shape == sample_image.shape
    assert stretch_result.shape == sample_image.shape


def test_output_data_type(sample_image):
    gamma_result = gamma_correction(
        sample_image, 0.5
    )

    stretch_result = contrast_stretching(
        sample_image
    )

    assert gamma_result.dtype == np.uint8
    assert stretch_result.dtype == np.uint8


def test_original_image_not_modified(sample_image):
    original = sample_image.copy()

    gamma_correction(sample_image, 0.5)
    contrast_stretching(sample_image)

    assert np.array_equal(
        sample_image, original
    )


# Input Validation Tests

def test_valid_image(sample_image):
    validate_image(sample_image)


def test_invalid_image_type():
    with pytest.raises(ValueError):
        validate_image([[0, 255]])


def test_invalid_color_image():
    image = np.zeros(
        (10, 10, 3), dtype=np.uint8
    )

    with pytest.raises(ValueError):
        validate_image(image)


def test_invalid_data_type():
    image = np.zeros(
        (10, 10), dtype=np.float64
    )

    with pytest.raises(ValueError):
        validate_image(image)


def test_empty_image():
    image = np.empty(
        (0, 0), dtype=np.uint8
    )

    with pytest.raises(ValueError):
        validate_image(image)


# Histogram and Output Tests

def test_histogram_total(sample_image):
    histogram = get_histogram(sample_image)

    assert len(histogram) == 256
    assert histogram.sum() == sample_image.size


def test_save_image(tmp_path, sample_image):
    path = tmp_path / "processed.png"

    save_image(sample_image, path)

    assert path.exists()
    assert path.stat().st_size > 0


def test_save_comparison(tmp_path, sample_image):
    processed = gamma_correction(
        sample_image, 0.5
    )

    path = tmp_path / "comparison.png"

    save_comparison(
        sample_image,
        processed,
        "Gamma Test",
        path
    )

    assert path.exists()
    assert path.stat().st_size > 0
