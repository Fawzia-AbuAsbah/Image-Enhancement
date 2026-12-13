
import numpy as np
import pandas as pd
import pytest
import cv2

from experiments.experiment_3 import (
    validate_kernel_size,
    mean_filter,
    median_filter,
    gaussian_filter,
    gradient_magnitude,
    edge_preservation,
    get_background_roi,
    background_noise_std,
    noise_reduction_percentage,
    evaluate_filter,
    get_methods,
    run_experiment,
    summarize_results,
    summarize_domains
)


@pytest.fixture
def reference_image():

    image = np.full(
        (64, 64), 255,
        dtype=np.uint8
    )

    image[8:30, 10:40] = 0

    return image


@pytest.fixture
def noisy_image(reference_image):

    rng = np.random.default_rng(42)

    noise = rng.normal(
        0, 20,
        reference_image.shape
    )

    noisy = (
        reference_image.astype(np.float64)
        + noise
    )

    return np.clip(
        np.rint(noisy), 0, 255
    ).astype(np.uint8)


SPATIAL_FILTERS = [
    mean_filter,
    median_filter,
    gaussian_filter
]


# 1. Kernel validation

@pytest.mark.parametrize(
    "kernel_size", [3, 5, 7]
)
def test_valid_kernel_size(kernel_size):

    validate_kernel_size(kernel_size)


@pytest.mark.parametrize(
    "kernel_size", [0, 1, 2, 4, -3, 3.5]
)
def test_invalid_kernel_size(kernel_size):

    with pytest.raises(ValueError):

        validate_kernel_size(kernel_size)


# 2. Spatial filtering

@pytest.mark.parametrize(
    "method", SPATIAL_FILTERS
)
def test_spatial_filter_properties(
    noisy_image, method
):

    original = noisy_image.copy()

    result = method(
        noisy_image, 3
    )

    assert result.shape == noisy_image.shape
    assert result.dtype == np.uint8

    assert result.min() >= 0
    assert result.max() <= 255

    assert np.array_equal(
        noisy_image, original
    )


@pytest.mark.parametrize(
    "method", SPATIAL_FILTERS
)
def test_constant_image_preserved(method):

    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    result = method(image, 3)

    assert np.array_equal(result, image)


def test_mean_filter_known_value():

    image = np.zeros(
        (5, 5), dtype=np.uint8
    )

    image[2, 2] = 90

    result = mean_filter(image, 3)

    assert result[2, 2] == 10


def test_median_removes_impulse():

    image = np.full(
        (5, 5), 100,
        dtype=np.uint8
    )

    image[2, 2] = 255

    result = median_filter(image, 3)

    assert result[2, 2] == 100


def test_gaussian_matches_opencv(noisy_image):

    result = gaussian_filter(
        noisy_image, 3
    )

    expected = cv2.GaussianBlur(
        noisy_image,
        (3, 3),
        sigmaX=0
    )

    assert np.array_equal(
        result, expected
    )


# 3. Gradient and edge preservation

def test_gradient_constant_image():

    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    gradient = gradient_magnitude(image)

    assert np.allclose(gradient, 0)


def test_gradient_properties(reference_image):

    gradient = gradient_magnitude(
        reference_image
    )

    assert gradient.shape == reference_image.shape

    assert np.all(gradient >= 0)

    assert np.any(gradient > 0)

    assert np.all(np.isfinite(gradient))


def test_identical_edge_correlation(
    reference_image
):

    result = edge_preservation(
        reference_image,
        reference_image.copy()
    )

    assert np.isclose(result, 1.0)


def test_edge_correlation_range(
    reference_image,
    noisy_image
):

    result = edge_preservation(
        reference_image,
        noisy_image
    )

    assert -1 <= result <= 1


def test_edge_shape_mismatch():

    reference = np.zeros(
        (16, 16), dtype=np.uint8
    )

    processed = np.zeros(
        (20, 20), dtype=np.uint8
    )

    with pytest.raises(ValueError):

        edge_preservation(
            reference, processed
        )


def test_constant_edge_maps():

    image = np.full(
        (32, 32), 100,
        dtype=np.uint8
    )

    assert edge_preservation(
        image, image.copy()
    ) == 1.0


def test_missing_edges(reference_image):

    constant = np.full(
        reference_image.shape,
        255,
        dtype=np.uint8
    )

    assert edge_preservation(
        reference_image,
        constant
    ) == 0.0


# 4. Background ROI and noise metrics

def test_background_roi(reference_image):

    roi = get_background_roi(
        reference_image
    )

    assert roi.size > 0

    assert np.all(roi == 255)


def test_background_roi_coordinates():

    image = np.arange(
        10000,
        dtype=np.int64
    ).reshape(100, 100).astype(np.uint8)

    result = get_background_roi(image)

    expected = image[80:95, 70:95]

    assert np.array_equal(
        result, expected
    )


def test_clean_background_noise(
    reference_image
):

    result = background_noise_std(
        reference_image
    )

    assert result == 0.0


def test_noisy_background_std(noisy_image):

    result = background_noise_std(
        noisy_image
    )

    assert result > 0


def test_noise_reduction_known_value():

    result = noise_reduction_percentage(
        20, 5
    )

    assert np.isclose(result, 75.0)


def test_noise_increase():

    result = noise_reduction_percentage(
        10, 15
    )

    assert np.isclose(result, -50.0)


def test_zero_baseline_noise():

    result = noise_reduction_percentage(
        0, 0
    )

    assert np.isnan(result)


# 5. Evaluation metrics

def test_evaluate_filter_metrics(
    reference_image,
    noisy_image
):

    baseline_noise = background_noise_std(
        noisy_image
    )

    result = evaluate_filter(
        reference_image,
        noisy_image,
        baseline_noise
    )

    expected_keys = {
        "mse",
        "psnr",
        "ssim",
        "edge_correlation",
        "background_noise_std",
        "noise_reduction_percent"
    }

    assert set(result.keys()) == expected_keys

    assert result["mse"] > 0

    assert np.isfinite(result["psnr"])

    assert np.isclose(
        result["noise_reduction_percent"],
        0.0
    )


def test_evaluate_identical_images(
    reference_image
):

    with np.errstate(divide="ignore"):

        result = evaluate_filter(
            reference_image,
            reference_image.copy(),
            0
        )

    assert result["mse"] == 0

    assert np.isposinf(result["psnr"])

    assert np.isclose(result["ssim"], 1.0)

    assert np.isclose(
        result["edge_correlation"], 1.0
    )

    assert np.isnan(
        result["noise_reduction_percent"]
    )


# 6. Method configurations

def test_method_configurations():

    methods = get_methods()

    assert len(methods) == 15

    names = {
        method["name"]
        for method in methods
    }

    assert len(names) == 15

    spatial = [
        method for method in methods
        if method["domain"] == "Spatial"
    ]

    frequency = [
        method for method in methods
        if method["domain"] == "Frequency"
    ]

    assert len(spatial) == 9
    assert len(frequency) == 6


def test_all_methods_execute(noisy_image):

    original = noisy_image.copy()

    for method in get_methods():

        result = method["function"](
            noisy_image
        )

        assert result.shape == noisy_image.shape

        assert result.dtype == np.uint8

    assert np.array_equal(
        noisy_image, original
    )


# 7. Summary calculations

@pytest.fixture
def example_results():

    return pd.DataFrame([
        {
            "image": "sample.png",
            "method": "baseline",
            "domain": "Baseline",
            "psnr": 20,
            "ssim": 0.5,
            "edge_correlation": 0.98,
            "background_noise_std": 15,
            "runtime_ms": 0
        },
        {
            "image": "sample.png",
            "method": "median_k3",
            "domain": "Spatial",
            "psnr": 25,
            "ssim": 0.8,
            "edge_correlation": 0.95,
            "background_noise_std": 6,
            "runtime_ms": 0.5
        },
        {
            "image": "sample.png",
            "method": "gaussian_lowpass_d80",
            "domain": "Frequency",
            "psnr": 23,
            "ssim": 0.9,
            "edge_correlation": 0.8,
            "background_noise_std": 2,
            "runtime_ms": 100
        }
    ])


def test_best_methods_summary(
    example_results
):

    summary = summarize_results(
        example_results
    )

    row = summary.iloc[0]

    assert row["best_psnr_method"] == (
        "median_k3"
    )

    assert row["best_ssim_method"] == (
        "gaussian_lowpass_d80"
    )

    assert row["best_edge_method"] == (
        "baseline"
    )

    assert row["lowest_noise_method"] == (
        "gaussian_lowpass_d80"
    )

    assert row["fastest_method"] == (
        "median_k3"
    )


def test_domain_summary(example_results):

    summary = summarize_domains(
        example_results
    )

    assert len(summary) == 2

    assert set(summary["domain"]) == {
        "Spatial",
        "Frequency"
    }

    spatial = summary.loc[
        summary["domain"] == "Spatial"
    ].iloc[0]

    frequency = summary.loc[
        summary["domain"] == "Frequency"
    ].iloc[0]

    assert spatial["best_psnr"] == 25

    assert frequency["best_ssim"] == 0.9

    assert spatial["median_runtime_ms"] == 0.5

    assert frequency["median_runtime_ms"] == 100


# 8. Complete experiment integration test

def test_complete_experiment(
    tmp_path,
    reference_image,
    noisy_image
):

    original = noisy_image.copy()

    results = run_experiment(
        reference_image,
        noisy_image,
        "sample.png",
        tmp_path
    )

    # Baseline + 15 filtering configurations
    assert len(results) == 16

    assert results.iloc[0]["method"] == (
        "baseline"
    )

    assert len(
        results[
            results["domain"] == "Spatial"
        ]
    ) == 9

    assert len(
        results[
            results["domain"] == "Frequency"
        ]
    ) == 6

    assert np.array_equal(
        noisy_image, original
    )

    assert (
        tmp_path / "metrics.csv"
    ).exists()

    assert (
        tmp_path / "visual_comparison.png"
    ).exists()

    assert (
        tmp_path / "detail_comparison.png"
    ).exists()

    assert (
        tmp_path / "metric_comparison.png"
    ).exists()

    # 15 images + CSV + 3 comparison figures
    assert len(
        list(tmp_path.iterdir())
    ) == 19

    saved = pd.read_csv(
        tmp_path / "metrics.csv"
    )

    assert len(saved) == 16
