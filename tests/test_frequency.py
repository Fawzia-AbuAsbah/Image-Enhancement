
import numpy as np
import pytest
import cv2

from src.frequency_filters import (
    forward_fft,
    inverse_fft,
    magnitude_spectrum,
    distance_matrix,
    create_filter_mask,
    apply_frequency_filter,
    to_uint8,
    highpass_visualization,
    frequency_filter,
    save_image,
    save_original_spectrum,
    save_comparison,
    ringing_demo
)


FILTER_TYPES = [
    "ideal_lowpass",
    "ideal_highpass",
    "gaussian_lowpass",
    "gaussian_highpass"
]


@pytest.fixture
def sample_image():
    rng = np.random.default_rng(42)

    return rng.integers(
        0, 256,
        size=(64, 64),
        dtype=np.uint8
    )


# 1. FFT Tests

def test_fft_shape(sample_image):
    spectrum = forward_fft(sample_image)

    assert spectrum.shape == sample_image.shape


def test_fft_complex_output(sample_image):
    spectrum = forward_fft(sample_image)

    assert np.iscomplexobj(spectrum)


def test_fft_reconstruction(sample_image):
    result = inverse_fft(
        forward_fft(sample_image)
    )

    assert np.allclose(
        result,
        sample_image,
        atol=1e-10,
        rtol=0
    )


def test_fft_odd_image_dimensions():
    image = np.arange(
        35, dtype=np.uint8
    ).reshape(5, 7)

    result = inverse_fft(
        forward_fft(image)
    )

    assert np.allclose(
        result, image,
        atol=1e-10,
        rtol=0
    )


def test_centered_dc_component(sample_image):
    spectrum = forward_fft(sample_image)

    rows, cols = sample_image.shape

    dc = spectrum[
        rows // 2,
        cols // 2
    ]

    assert np.isclose(
        dc, sample_image.sum()
    )


def test_constant_image_spectrum():
    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    spectrum = forward_fft(image)

    assert np.count_nonzero(
        np.abs(spectrum) > 1e-8
    ) == 1


# 2. Magnitude Spectrum Tests

def test_magnitude_shape(sample_image):
    spectrum = forward_fft(sample_image)

    magnitude = magnitude_spectrum(
        spectrum
    )

    assert magnitude.shape == sample_image.shape


def test_magnitude_nonnegative(sample_image):
    magnitude = magnitude_spectrum(
        forward_fft(sample_image)
    )

    assert np.all(magnitude >= 0)
    assert np.all(np.isfinite(magnitude))


def test_magnitude_known_value():
    spectrum = np.array([
        [3 + 4j]
    ])

    result = magnitude_spectrum(
        spectrum
    )

    assert np.isclose(
        result[0, 0],
        np.log1p(5)
    )


# 3. Distance Matrix Tests

def test_distance_matrix_shape():
    result = distance_matrix((5, 7))

    assert result.shape == (5, 7)


def test_distance_matrix_center():
    result = distance_matrix((5, 7))

    assert result[2, 3] == 0


def test_distance_matrix_known_value():
    result = distance_matrix((5, 7))

    assert np.isclose(
        result[0, 0],
        np.sqrt(13)
    )


# 4. Frequency Mask Tests

@pytest.mark.parametrize(
    "filter_type", FILTER_TYPES
)
def test_mask_shape(filter_type):
    mask = create_filter_mask(
        (64, 64),
        10,
        filter_type
    )

    assert mask.shape == (64, 64)


@pytest.mark.parametrize(
    "filter_type", FILTER_TYPES
)
def test_mask_value_range(filter_type):
    mask = create_filter_mask(
        (64, 64),
        10,
        filter_type
    )

    assert np.all(mask >= 0)
    assert np.all(mask <= 1)


def test_ideal_lowpass_mask():
    mask = create_filter_mask(
        (64, 64),
        10,
        "ideal_lowpass"
    )

    assert mask[32, 32] == 1
    assert mask[32, 42] == 1
    assert mask[32, 43] == 0

    assert set(np.unique(mask)) == {0, 1}


def test_ideal_highpass_mask():
    mask = create_filter_mask(
        (64, 64),
        10,
        "ideal_highpass"
    )

    assert mask[32, 32] == 0
    assert mask[32, 42] == 0
    assert mask[32, 43] == 1


def test_gaussian_lowpass_known_value():
    mask = create_filter_mask(
        (64, 64),
        10,
        "gaussian_lowpass"
    )

    assert mask[32, 32] == 1

    assert np.isclose(
        mask[32, 42],
        np.exp(-0.5)
    )


def test_gaussian_highpass_known_value():
    mask = create_filter_mask(
        (64, 64),
        10,
        "gaussian_highpass"
    )

    assert mask[32, 32] == 0

    assert np.isclose(
        mask[32, 42],
        1 - np.exp(-0.5)
    )


@pytest.mark.parametrize(
    "family", ["ideal", "gaussian"]
)
def test_complementary_masks(family):
    low = create_filter_mask(
        (64, 64),
        10,
        f"{family}_lowpass"
    )

    high = create_filter_mask(
        (64, 64),
        10,
        f"{family}_highpass"
    )

    assert np.allclose(low + high, 1)


@pytest.mark.parametrize(
    "family", ["ideal", "gaussian"]
)
def test_cutoff_effect(family):
    small = create_filter_mask(
        (64, 64),
        5,
        f"{family}_lowpass"
    )

    large = create_filter_mask(
        (64, 64),
        15,
        f"{family}_lowpass"
    )

    assert np.all(large >= small)
    assert large.sum() > small.sum()


@pytest.mark.parametrize(
    "cutoff", [0, -10, np.nan, np.inf]
)
def test_invalid_cutoff(cutoff):
    with pytest.raises(ValueError):
        create_filter_mask(
            (64, 64),
            cutoff,
            "ideal_lowpass"
        )


def test_invalid_filter_type():
    with pytest.raises(ValueError):
        create_filter_mask(
            (64, 64),
            10,
            "unknown_filter"
        )


# 5. Filtering Tests

@pytest.mark.parametrize(
    "filter_type",
    ["ideal_lowpass", "gaussian_lowpass"]
)
def test_lowpass_constant_image(filter_type):
    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    raw, _, _ = apply_frequency_filter(
        image, 5, filter_type
    )

    assert np.allclose(
        raw, image,
        atol=1e-8,
        rtol=0
    )


@pytest.mark.parametrize(
    "filter_type",
    ["ideal_highpass", "gaussian_highpass"]
)
def test_highpass_removes_constant(filter_type):
    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    raw, _, _ = apply_frequency_filter(
        image, 5, filter_type
    )

    assert np.allclose(
        raw, 0,
        atol=1e-8,
        rtol=0
    )


@pytest.mark.parametrize(
    "filter_type",
    ["ideal_highpass", "gaussian_highpass"]
)
def test_highpass_zero_mean(
    sample_image, filter_type
):
    raw, _, _ = apply_frequency_filter(
        sample_image, 10, filter_type
    )

    assert abs(raw.mean()) < 1e-8


@pytest.mark.parametrize(
    "family", ["ideal", "gaussian"]
)
def test_complementary_reconstruction(
    sample_image, family
):
    low, _, _ = apply_frequency_filter(
        sample_image,
        10,
        f"{family}_lowpass"
    )

    high, _, _ = apply_frequency_filter(
        sample_image,
        10,
        f"{family}_highpass"
    )

    assert np.allclose(
        low + high,
        sample_image,
        atol=1e-8,
        rtol=0
    )


@pytest.mark.parametrize(
    "filter_type", FILTER_TYPES
)
def test_filter_output_properties(
    sample_image, filter_type
):
    result = frequency_filter(
        sample_image,
        10,
        filter_type
    )

    assert result.shape == sample_image.shape
    assert result.dtype == np.uint8
    assert result.min() >= 0
    assert result.max() <= 255


def test_original_not_modified(sample_image):
    original = sample_image.copy()

    frequency_filter(
        sample_image,
        10,
        "gaussian_lowpass"
    )

    assert np.array_equal(
        sample_image, original
    )


# 6. Output Conversion Tests

def test_uint8_clipping():
    raw = np.array([
        [-20, 0, 100, 255, 300]
    ], dtype=np.float64)

    result = to_uint8(raw)

    expected = np.array([
        [0, 0, 100, 255, 255]
    ], dtype=np.uint8)

    assert np.array_equal(result, expected)


def test_highpass_zero_visualization():
    raw = np.zeros((5, 5))

    result = highpass_visualization(raw)

    assert np.all(result == 128)


def test_highpass_signed_visualization():
    raw = np.array([
        [-100, 0, 100]
    ], dtype=np.float64)

    result = highpass_visualization(raw)

    expected = np.array([
        [1, 128, 255]
    ], dtype=np.uint8)

    assert np.array_equal(result, expected)


# 7. Input Validation Tests

def test_invalid_color_image():
    image = np.zeros(
        (32, 32, 3),
        dtype=np.uint8
    )

    with pytest.raises(ValueError):
        forward_fft(image)


def test_invalid_data_type():
    image = np.zeros(
        (32, 32),
        dtype=np.float64
    )

    with pytest.raises(ValueError):
        forward_fft(image)


def test_empty_image():
    image = np.empty(
        (0, 0), dtype=np.uint8
    )

    with pytest.raises(ValueError):
        forward_fft(image)


# 8. Ringing Effect Tests

def test_ideal_lowpass_ringing():
    image = np.full(
        (256, 256),
        64,
        dtype=np.uint8
    )

    image[64:192, 64:192] = 192

    raw, _, _ = apply_frequency_filter(
        image,
        12,
        "ideal_lowpass"
    )

    assert raw.min() < 64
    assert raw.max() > 192


def test_gaussian_lowpass_no_significant_overshoot():
    image = np.full(
        (256, 256),
        64,
        dtype=np.uint8
    )

    image[64:192, 64:192] = 192

    raw, _, _ = apply_frequency_filter(
        image,
        12,
        "gaussian_lowpass"
    )

    assert raw.min() >= 64 - 1e-6
    assert raw.max() <= 192 + 1e-6


# 9. Output File Tests

def test_save_image(tmp_path, sample_image):
    path = tmp_path / "filtered.png"

    save_image(sample_image, path)

    assert path.exists()

    loaded = cv2.imread(
        str(path),
        cv2.IMREAD_GRAYSCALE
    )

    assert np.array_equal(
        loaded, sample_image
    )


def test_save_original_spectrum(
    tmp_path, sample_image
):
    path = tmp_path / "spectrum.png"

    save_original_spectrum(
        sample_image, path
    )

    assert path.exists()
    assert path.stat().st_size > 0


def test_save_comparison(
    tmp_path, sample_image
):
    raw, mask, filtered_spectrum = (
        apply_frequency_filter(
            sample_image,
            10,
            "gaussian_lowpass"
        )
    )

    processed = to_uint8(raw)

    path = tmp_path / "comparison.png"

    save_comparison(
        sample_image,
        processed,
        mask,
        filtered_spectrum,
        "gaussian_lowpass",
        10,
        path
    )

    assert path.exists()
    assert path.stat().st_size > 0


def test_ringing_demo_outputs(tmp_path):
    ringing_demo(tmp_path)

    expected_files = [
        "original.png",
        "ideal_lowpass.png",
        "gaussian_lowpass.png",
        "ringing_comparison.png"
    ]

    for filename in expected_files:
        path = tmp_path / filename

        assert path.exists()
        assert path.stat().st_size > 0
