
import numpy as np
import pytest
import cv2

from src.histogram import (
    calculate_histogram,
    calculate_pdf,
    calculate_cdf,
    build_mapping,
    histogram_equalization,
    histogram_equalization_opencv,
    compare_implementations,
    save_image,
    save_mapping_data,
    save_comparison,
    save_distribution_plots
)


@pytest.fixture
def sample_image():
    return np.array([
        [50,  50, 100, 100],
        [50, 100, 100, 150],
        [100, 150, 150, 200],
        [150, 200, 200, 200]
    ], dtype=np.uint8)


# 1. Histogram tests

def test_histogram_length(sample_image):
    histogram = calculate_histogram(sample_image)

    assert len(histogram) == 256


def test_histogram_known_counts(sample_image):
    histogram = calculate_histogram(sample_image)

    assert histogram[50] == 3
    assert histogram[100] == 5
    assert histogram[150] == 4
    assert histogram[200] == 4


def test_histogram_total(sample_image):
    histogram = calculate_histogram(sample_image)

    assert histogram.sum() == sample_image.size


# 2. PDF tests

def test_pdf_sum(sample_image):
    histogram = calculate_histogram(sample_image)
    pdf = calculate_pdf(histogram)

    assert np.isclose(pdf.sum(), 1.0)


def test_pdf_known_values(sample_image):
    histogram = calculate_histogram(sample_image)
    pdf = calculate_pdf(histogram)

    assert np.isclose(pdf[50], 3 / 16)
    assert np.isclose(pdf[100], 5 / 16)
    assert np.isclose(pdf[150], 4 / 16)
    assert np.isclose(pdf[200], 4 / 16)


def test_empty_histogram():
    histogram = np.zeros(256, dtype=np.int64)

    with pytest.raises(ValueError):
        calculate_pdf(histogram)


# 3. CDF tests

def test_cdf_final_value(sample_image):
    histogram = calculate_histogram(sample_image)
    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)

    assert np.isclose(cdf[-1], 1.0)


def test_cdf_monotonic(sample_image):
    histogram = calculate_histogram(sample_image)
    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)

    assert np.all(np.diff(cdf) >= 0)


def test_cdf_known_values(sample_image):
    histogram = calculate_histogram(sample_image)
    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)

    assert np.isclose(cdf[50], 0.1875)
    assert np.isclose(cdf[100], 0.5)
    assert np.isclose(cdf[150], 0.75)
    assert np.isclose(cdf[200], 1.0)


# 4. Intensity mapping tests

def test_mapping_known_values(sample_image):
    histogram = calculate_histogram(sample_image)
    mapping = build_mapping(histogram)

    assert mapping[50] == 0
    assert mapping[100] == 98
    assert mapping[150] == 177
    assert mapping[200] == 255


def test_mapping_length(sample_image):
    histogram = calculate_histogram(sample_image)
    mapping = build_mapping(histogram)

    assert len(mapping) == 256


def test_mapping_monotonic(sample_image):
    histogram = calculate_histogram(sample_image)
    mapping = build_mapping(histogram)

    assert np.all(
        np.diff(mapping.astype(np.int16)) >= 0
    )


def test_mapping_data_type(sample_image):
    histogram = calculate_histogram(sample_image)
    mapping = build_mapping(histogram)

    assert mapping.dtype == np.uint8


# 5. Histogram equalization tests

def test_equalization_known_result(sample_image):
    expected = np.array([
        [0,   0,  98,  98],
        [0,  98,  98, 177],
        [98, 177, 177, 255],
        [177, 255, 255, 255]
    ], dtype=np.uint8)

    result = histogram_equalization(sample_image)

    assert np.array_equal(result, expected)


def test_equalization_output_range(sample_image):
    result = histogram_equalization(sample_image)

    assert result.min() == 0
    assert result.max() == 255


def test_equalization_shape(sample_image):
    result = histogram_equalization(sample_image)

    assert result.shape == sample_image.shape


def test_equalization_data_type(sample_image):
    result = histogram_equalization(sample_image)

    assert result.dtype == np.uint8


def test_original_not_modified(sample_image):
    original = sample_image.copy()

    histogram_equalization(sample_image)

    assert np.array_equal(sample_image, original)


@pytest.mark.parametrize("value", [0, 100, 255])
def test_constant_image(value):
    image = np.full(
        (10, 10), value, dtype=np.uint8
    )

    result = histogram_equalization(image)

    assert np.array_equal(result, image)


def test_single_pixel():
    image = np.array([[120]], dtype=np.uint8)

    result = histogram_equalization(image)

    assert np.array_equal(result, image)


def test_uniform_intensity_distribution():
    image = np.arange(
        256, dtype=np.uint8
    ).reshape(16, 16)

    result = histogram_equalization(image)

    assert np.array_equal(result, image)


# 6. OpenCV comparison tests

def test_opencv_known_example(sample_image):
    custom = histogram_equalization(sample_image)
    reference = cv2.equalizeHist(sample_image)

    assert np.array_equal(custom, reference)


@pytest.mark.parametrize("seed", [42, 100, 2026])
def test_opencv_random_images(seed):
    rng = np.random.default_rng(seed)

    image = rng.integers(
        0, 256,
        size=(128, 128),
        dtype=np.uint8
    )

    custom = histogram_equalization(image)
    reference = cv2.equalizeHist(image)

    difference = np.abs(
        custom.astype(np.int16)
        - reference.astype(np.int16)
    )

    # Allow a one-level rounding difference
    assert difference.max() <= 1


def test_opencv_constant_image():
    image = np.full(
        (10, 10), 100, dtype=np.uint8
    )

    custom = histogram_equalization(image)
    reference = histogram_equalization_opencv(image)

    assert np.array_equal(custom, reference)


def test_comparison_metrics(sample_image):
    custom, reference, difference, metrics = (
        compare_implementations(sample_image)
    )

    assert metrics["identical"] is True
    assert metrics["max_absolute_difference"] == 0
    assert metrics["mean_absolute_difference"] == 0
    assert metrics["different_pixels"] == 0
    assert metrics["total_pixels"] == 16
    assert metrics["matching_percentage"] == 100.0

    assert np.all(difference == 0)


# 7. Input validation tests

def test_invalid_color_image():
    image = np.zeros(
        (10, 10, 3), dtype=np.uint8
    )

    with pytest.raises(ValueError):
        histogram_equalization(image)


def test_invalid_data_type():
    image = np.zeros(
        (10, 10), dtype=np.float64
    )

    with pytest.raises(ValueError):
        histogram_equalization(image)


def test_empty_image():
    image = np.empty(
        (0, 0), dtype=np.uint8
    )

    with pytest.raises(ValueError):
        histogram_equalization(image)


def test_invalid_input_type():
    with pytest.raises(ValueError):
        histogram_equalization([[0, 255]])


# 8. Output file tests

def test_save_image(tmp_path, sample_image):
    path = tmp_path / "equalized.png"

    result = histogram_equalization(sample_image)

    save_image(result, path)

    assert path.exists()
    assert path.stat().st_size > 0

    loaded = cv2.imread(
        str(path), cv2.IMREAD_GRAYSCALE
    )

    assert np.array_equal(loaded, result)


def test_save_mapping_data(tmp_path, sample_image):
    path = tmp_path / "mapping.csv"

    save_mapping_data(sample_image, path)

    assert path.exists()

    lines = path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 257

    assert lines[0] == (
        "Intensity,Histogram,PDF,CDF,Mapped_Intensity"
    )


def test_save_comparison(tmp_path, sample_image):
    path = tmp_path / "comparison.png"

    custom = histogram_equalization(sample_image)
    reference = histogram_equalization_opencv(
        sample_image
    )

    save_comparison(
        sample_image,
        custom,
        reference,
        path
    )

    assert path.exists()
    assert path.stat().st_size > 0


def test_save_distribution_plots(
    tmp_path,
    sample_image
):
    path = tmp_path / "distributions.png"

    save_distribution_plots(
        sample_image,
        path
    )

    assert path.exists()
    assert path.stat().st_size > 0
