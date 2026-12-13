
import numpy as np
import pandas as pd
import pytest

from experiments.experiment_1 import (
    load_image,
    evaluate_image,
    benchmark_method,
    get_methods,
    run_experiment,
    summarize_results,
    format_metric
)


@pytest.fixture
def reference_image():

    image = np.full(
        (32, 32), 255, dtype=np.uint8
    )

    image[8:24, 12:20] = 0

    return image


@pytest.fixture
def degraded_image(reference_image):

    return (
        reference_image.astype(np.float64)
        * 0.4
    ).astype(np.uint8)


# 1. Evaluation metrics

def test_identical_images(reference_image):

    with np.errstate(divide="ignore"):

        metrics = evaluate_image(
            reference_image,
            reference_image.copy()
        )

    assert metrics["mse"] == 0
    assert np.isposinf(metrics["psnr"])
    assert np.isclose(metrics["ssim"], 1.0)


def test_known_mse_and_psnr():

    reference = np.zeros(
        (16, 16), dtype=np.uint8
    )

    processed = np.full(
        (16, 16), 10, dtype=np.uint8
    )

    result = evaluate_image(
        reference, processed
    )

    expected_psnr = 10 * np.log10(
        255**2 / 100
    )

    assert result["mse"] == 100

    assert np.isclose(
        result["psnr"],
        expected_psnr
    )


def test_mismatched_image_shapes():

    reference = np.zeros(
        (16, 16), dtype=np.uint8
    )

    processed = np.zeros(
        (20, 20), dtype=np.uint8
    )

    with pytest.raises(ValueError):

        evaluate_image(reference, processed)


def test_restoration_improves_metrics(
    reference_image,
    degraded_image
):

    baseline = evaluate_image(
        reference_image,
        degraded_image
    )

    with np.errstate(divide="ignore"):

        restored = evaluate_image(
            reference_image,
            reference_image.copy()
        )

    assert restored["psnr"] > baseline["psnr"]
    assert restored["ssim"] > baseline["ssim"]
    assert restored["mse"] < baseline["mse"]


# 2. Runtime benchmarking

def test_benchmark_runtime(reference_image):

    result, runtime = benchmark_method(
        lambda image: image.copy(),
        reference_image,
        repeats=3
    )

    assert np.array_equal(
        result, reference_image
    )

    assert runtime >= 0
    assert np.isfinite(runtime)


def test_benchmark_execution_count(reference_image):

    calls = []

    def method(image):

        calls.append(1)

        return image.copy()

    benchmark_method(
        method,
        reference_image,
        repeats=5
    )

    # Five measured executions and one warm-up
    assert len(calls) == 6


def test_invalid_runtime_repeats(reference_image):

    with pytest.raises(ValueError):

        benchmark_method(
            lambda image: image.copy(),
            reference_image,
            repeats=0
        )


# 3. Method configurations

def test_method_count_and_names():

    methods = get_methods()

    names = {
        method["name"]
        for method in methods
    }

    assert len(methods) == 7

    assert names == {
        "gamma_0.5",
        "gamma_0.8",
        "gamma_1.0",
        "gamma_1.5",
        "gamma_2.0",
        "contrast_stretching",
        "histogram_equalization"
    }


def test_gamma_identity_method(reference_image):

    methods = get_methods()

    method = next(
        method for method in methods
        if method["name"] == "gamma_1.0"
    )

    result = method["function"](
        reference_image
    )

    assert np.array_equal(
        result, reference_image
    )


# 4. Results summary

def test_best_methods_summary():

    results = pd.DataFrame([
        {
            "image": "sample.png",
            "method": "baseline",
            "psnr": 15,
            "ssim": 0.6,
            "runtime_ms": 0
        },
        {
            "image": "sample.png",
            "method": "gamma_0.5",
            "psnr": 25,
            "ssim": 0.8,
            "runtime_ms": 10
        },
        {
            "image": "sample.png",
            "method": "contrast_stretching",
            "psnr": 30,
            "ssim": 0.9,
            "runtime_ms": 8
        }
    ])

    summary = summarize_results(results)

    row = summary.iloc[0]

    assert row["best_psnr_method"] == (
        "contrast_stretching"
    )

    assert row["best_ssim_method"] == (
        "contrast_stretching"
    )

    assert row["fastest_processing_method"] == (
        "contrast_stretching"
    )


def test_baseline_can_be_best():

    results = pd.DataFrame([
        {
            "image": "sample.png",
            "method": "baseline",
            "psnr": 30,
            "ssim": 0.9,
            "runtime_ms": 0
        },
        {
            "image": "sample.png",
            "method": "histogram_equalization",
            "psnr": 10,
            "ssim": 0.3,
            "runtime_ms": 5
        }
    ])

    summary = summarize_results(results)

    row = summary.iloc[0]

    assert row["best_psnr_method"] == "baseline"
    assert row["best_ssim_method"] == "baseline"

    assert row["fastest_processing_method"] == (
        "histogram_equalization"
    )


# 5. Formatting and error handling

def test_metric_formatting():

    assert format_metric(np.inf) == "inf"

    assert format_metric(0.123456) == "0.1235"


def test_missing_image(tmp_path):

    with pytest.raises(FileNotFoundError):

        load_image(
            tmp_path / "missing.png"
        )


# 6. Full experiment integration test

def test_complete_experiment(
    tmp_path,
    reference_image,
    degraded_image
):

    original = degraded_image.copy()

    with np.errstate(divide="ignore"):

        results = run_experiment(
            reference_image,
            degraded_image,
            "sample.png",
            tmp_path
        )

    # Baseline and seven processing methods
    assert len(results) == 8

    assert results.iloc[0]["method"] == (
        "baseline"
    )

    assert results.iloc[0]["delta_psnr"] == 0
    assert results.iloc[0]["delta_ssim"] == 0

    baseline = results.iloc[0]

    gamma_identity = results.loc[
        results["method"] == "gamma_1.0"
    ].iloc[0]

    assert np.isclose(
        gamma_identity["psnr"],
        baseline["psnr"]
    )

    assert np.isclose(
        gamma_identity["ssim"],
        baseline["ssim"]
    )

    stretched = results.loc[
        results["method"] == "contrast_stretching"
    ].iloc[0]

    assert np.isposinf(stretched["psnr"])

    assert np.isclose(
        stretched["ssim"], 1.0
    )

    # Input image must remain unchanged
    assert np.array_equal(
        degraded_image, original
    )

    # Verify generated files
    assert len(
        list(tmp_path.iterdir())
    ) == 10

    assert (
        tmp_path / "metrics.csv"
    ).exists()

    assert (
        tmp_path / "visual_comparison.png"
    ).exists()

    assert (
        tmp_path / "metric_comparison.png"
    ).exists()

    saved_results = pd.read_csv(
        tmp_path / "metrics.csv"
    )

    assert len(saved_results) == 8
