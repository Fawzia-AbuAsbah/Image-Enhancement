
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiments.experiment_1 import (
    load_image,
    evaluate_image,
    benchmark_method,
    format_metric
)

from src.intensity import validate_image

from src.frequency_filters import (
    frequency_filter,
    ringing_demo
)


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"

OUTPUT_DIR = (
    ROOT_DIR
    / "outputs"
    / "fawzia"
    / "experiments"
    / "experiment_3"
)

RUNTIME_REPEATS = 5


# 1. Validate kernel size
def validate_kernel_size(kernel_size):

    if not isinstance(
        kernel_size, (int, np.integer)
    ):
        raise ValueError(
            "Kernel size must be an integer."
        )

    if kernel_size < 3 or kernel_size % 2 == 0:
        raise ValueError(
            "Kernel size must be odd and >= 3."
        )


# 2. Mean filter
def mean_filter(image, kernel_size=3):

    validate_image(image)
    validate_kernel_size(kernel_size)

    return cv2.blur(
        image,
        (kernel_size, kernel_size)
    )


# 3. Median filter
def median_filter(image, kernel_size=3):

    validate_image(image)
    validate_kernel_size(kernel_size)

    return cv2.medianBlur(
        image,
        kernel_size
    )


# 4. Gaussian spatial filter
def gaussian_filter(image, kernel_size=3):

    validate_image(image)
    validate_kernel_size(kernel_size)

    return cv2.GaussianBlur(
        image,
        (kernel_size, kernel_size),
        sigmaX=0
    )


# 5. Calculate gradient magnitude
def gradient_magnitude(image):

    validate_image(image)

    image_float = image.astype(np.float64)

    gx = cv2.Sobel(
        image_float,
        cv2.CV_64F,
        1, 0,
        ksize=3
    )

    gy = cv2.Sobel(
        image_float,
        cv2.CV_64F,
        0, 1,
        ksize=3
    )

    return np.sqrt(gx**2 + gy**2)


# 6. Edge preservation metric
def edge_preservation(reference, processed):

    if reference.shape != processed.shape:
        raise ValueError(
            "Image shapes must match."
        )

    ref_gradient = gradient_magnitude(
        reference
    ).ravel()

    proc_gradient = gradient_magnitude(
        processed
    ).ravel()

    ref_centered = (
        ref_gradient - ref_gradient.mean()
    )

    proc_centered = (
        proc_gradient - proc_gradient.mean()
    )

    denominator = np.sqrt(
        np.sum(ref_centered**2)
        * np.sum(proc_centered**2)
    )

    if denominator < 1e-12:

        if np.allclose(
            ref_gradient,
            proc_gradient
        ):
            return 1.0

        return 0.0

    correlation = (
        np.sum(
            ref_centered * proc_centered
        ) / denominator
    )

    return float(
        np.clip(correlation, -1, 1)
    )


# 7. Get a background ROI
def get_background_roi(image):

    validate_image(image)

    height, width = image.shape

    # Bottom-right blank region
    roi = image[
        int(height * 0.80):
        int(height * 0.95),
        int(width * 0.70):
        int(width * 0.95)
    ]

    if roi.size == 0:
        raise ValueError(
            "Background ROI is empty."
        )

    return roi


# 8. Calculate background noise
def background_noise_std(image):

    roi = get_background_roi(image)

    return float(
        np.std(
            roi.astype(np.float64)
        )
    )


# 9. Noise reduction percentage
def noise_reduction_percentage(
    baseline_std,
    processed_std
):

    if baseline_std < 1e-12:

        # Undefined when baseline contains
        # no measurable background noise
        return np.nan

    return float(
        (
            1.0
            - processed_std / baseline_std
        ) * 100.0
    )


# 10. Evaluate all metrics
def evaluate_filter(
    reference,
    processed,
    baseline_noise
):

    metrics = evaluate_image(
        reference,
        processed
    )

    noise_std = background_noise_std(
        processed
    )

    metrics.update({
        "edge_correlation":
            edge_preservation(
                reference,
                processed
            ),

        "background_noise_std":
            noise_std,

        "noise_reduction_percent":
            noise_reduction_percentage(
                baseline_noise,
                noise_std
            )
    })

    return metrics


# 11. Define filtering configurations
def get_methods():

    methods = []

    spatial_filters = [
        ("mean", mean_filter),
        ("median", median_filter),
        ("gaussian_spatial", gaussian_filter)
    ]

    for name, function in spatial_filters:

        for kernel_size in [3, 5, 7]:

            methods.append({
                "name":
                    f"{name}_k{kernel_size}",

                "domain":
                    "Spatial",

                "family":
                    name,

                "parameter":
                    kernel_size,

                "function":
                    lambda image,
                    f=function,
                    k=kernel_size:
                    f(image, k)
            })

    for filter_type in [
        "ideal_lowpass",
        "gaussian_lowpass"
    ]:

        for cutoff in [40, 80, 160]:

            methods.append({
                "name":
                    f"{filter_type}_d{cutoff}",

                "domain":
                    "Frequency",

                "family":
                    filter_type,

                "parameter":
                    cutoff,

                "function":
                    lambda image,
                    f=filter_type,
                    d=cutoff:
                    frequency_filter(
                        image, d, f
                    )
            })

    return methods


# 12. Save processed image
def save_image(image, path):

    if not cv2.imwrite(str(path), image):

        raise IOError(
            f"Could not save image: {path}"
        )


# 13. Save visual comparisons
def save_visual_comparison(
    reference,
    image_results,
    output_path
):

    fig, axes = plt.subplots(
        5, 4,
        figsize=(16, 20)
    )

    axes = axes.ravel()

    for ax in axes:
        ax.axis("off")

    axes[0].imshow(
        reference,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0].set_title(
        "Clean Reference"
    )

    for index, result in enumerate(
        image_results,
        start=1
    ):

        ax = axes[index]

        ax.imshow(
            result["image"],
            cmap="gray",
            vmin=0,
            vmax=255
        )

        ax.set_title(
            f'{result["name"]}\n'
            f'PSNR: '
            f'{format_metric(result["psnr"])}\n'
            f'SSIM: {result["ssim"]:.4f}',
            fontsize=9
        )

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=120
    )

    plt.close(fig)


# 14. Save detail crops
def save_detail_comparison(
    reference,
    image_results,
    output_path
):

    height, width = reference.shape

    def crop(image):

        return image[
            int(height * 0.04):
            int(height * 0.36),

            int(width * 0.04):
            int(width * 0.65)
        ]

    fig, axes = plt.subplots(
        5, 4,
        figsize=(16, 15)
    )

    axes = axes.ravel()

    for ax in axes:
        ax.axis("off")

    axes[0].imshow(
        crop(reference),
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0].set_title("Clean Reference")

    for index, result in enumerate(
        image_results,
        start=1
    ):

        axes[index].imshow(
            crop(result["image"]),
            cmap="gray",
            vmin=0,
            vmax=255
        )

        axes[index].set_title(
            f'{result["name"]}\n'
            f'Edge: '
            f'{result["edge_correlation"]:.4f}',
            fontsize=9
        )

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 15. Save numerical comparison charts
def save_metric_charts(
    results,
    output_path
):

    metrics = [
        ("psnr", "PSNR (dB)"),
        ("ssim", "SSIM"),
        ("edge_correlation",
         "Edge Gradient Correlation"),
        ("background_noise_std",
         "Background Noise Standard Deviation"),
        ("runtime_ms",
         "Median Runtime (ms)")
    ]

    fig, axes = plt.subplots(
        5, 1,
        figsize=(16, 19)
    )

    colors = [
        "gray" if domain == "Baseline"
        else "steelblue" if domain == "Spatial"
        else "seagreen"
        for domain in results["domain"]
    ]

    names = results["method"].tolist()

    for ax, (column, title) in zip(
        axes, metrics
    ):

        values = results[
            column
        ].to_numpy(dtype=float)

        display_values = values.copy()

        finite = values[
            np.isfinite(values)
        ]

        if np.any(np.isposinf(values)):

            cap = (
                finite.max() + 5
                if len(finite)
                else 100
            )

            display_values[
                np.isposinf(values)
            ] = cap

        bars = ax.bar(
            names,
            display_values,
            color=colors
        )

        ax.set_title(title)

        ax.tick_params(
            axis="x",
            rotation=35,
            labelsize=8
        )

        if (
            column != "runtime_ms"
            and np.isfinite(values[0])
        ):

            ax.axhline(
                values[0],
                color="darkorange",
                linestyle="--",
                label="Baseline"
            )

            ax.legend()

        for bar, value in zip(
            bars, values
        ):

            if np.isposinf(value):
                label = "inf"
            elif column in [
                "ssim",
                "edge_correlation"
            ]:
                label = f"{value:.4f}"
            else:
                label = f"{value:.2f}"

            ax.annotate(
                label,
                (
                    bar.get_x()
                    + bar.get_width() / 2,
                    bar.get_height()
                ),
                ha="center",
                va="bottom",
                fontsize=7
            )

        ax.grid(
            axis="y",
            alpha=0.2
        )

        ax.margins(y=0.18)

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=120
    )

    plt.close(fig)


# 16. Run experiment on one image
def run_experiment(
    reference,
    input_image,
    image_name,
    output_dir
):

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    baseline_noise = background_noise_std(
        input_image
    )

    baseline = evaluate_filter(
        reference,
        input_image,
        baseline_noise
    )

    rows = [{
        "image": image_name,
        "method": "baseline",
        "domain": "Baseline",
        "family": "None",
        "parameter": "None",
        **baseline,
        "runtime_ms": 0.0
    }]

    image_results = [{
        "name": "Baseline",
        "image": input_image,
        **baseline
    }]

    print(f"\nImage: {image_name}")

    print(
        f'  Baseline: '
        f'PSNR={baseline["psnr"]:.4f}, '
        f'SSIM={baseline["ssim"]:.4f}, '
        f'Noise STD={baseline_noise:.4f}'
    )

    for method in get_methods():

        processed, runtime = benchmark_method(
            method["function"],
            input_image,
            repeats=RUNTIME_REPEATS
        )

        metrics = evaluate_filter(
            reference,
            processed,
            baseline_noise
        )

        rows.append({
            "image": image_name,

            "method": method["name"],

            "domain": method["domain"],

            "family": method["family"],

            "parameter": method["parameter"],

            **metrics,

            "runtime_ms": runtime
        })

        image_results.append({
            "name": method["name"],
            "image": processed,
            **metrics
        })

        save_image(
            processed,
            output_dir /
            f'{method["name"]}.png'
        )

        print(
            f'  {method["name"]}: '
            f'PSNR={metrics["psnr"]:.4f}, '
            f'SSIM={metrics["ssim"]:.4f}, '
            f'Edge={metrics["edge_correlation"]:.4f}, '
            f'Noise STD='
            f'{metrics["background_noise_std"]:.4f}, '
            f'Time={runtime:.2f} ms'
        )

    results = pd.DataFrame(rows)

    results.to_csv(
        output_dir / "metrics.csv",
        index=False
    )

    save_visual_comparison(
        reference,
        image_results,
        output_dir /
        "visual_comparison.png"
    )

    save_detail_comparison(
        reference,
        image_results,
        output_dir /
        "detail_comparison.png"
    )

    save_metric_charts(
        results,
        output_dir /
        "metric_comparison.png"
    )

    return results


# 17. Summarize best methods
def summarize_results(results):

    summary = []

    for image_name, group in results.groupby(
        "image",
        sort=False
    ):

        processed = group[
            group["method"] != "baseline"
        ]

        best_psnr = group.loc[
            group["psnr"].idxmax()
        ]

        best_ssim = group.loc[
            group["ssim"].idxmax()
        ]

        best_edge = group.loc[
            group["edge_correlation"].idxmax()
        ]

        fastest = processed.loc[
            processed["runtime_ms"].idxmin()
        ]

        lowest_noise = processed.loc[
            processed[
                "background_noise_std"
            ].idxmin()
        ]

        summary.append({
            "image": image_name,

            "best_psnr_method":
                best_psnr["method"],

            "best_psnr":
                best_psnr["psnr"],

            "best_ssim_method":
                best_ssim["method"],

            "best_ssim":
                best_ssim["ssim"],

            "best_edge_method":
                best_edge["method"],

            "best_edge_correlation":
                best_edge["edge_correlation"],

            "lowest_noise_method":
                lowest_noise["method"],

            "lowest_noise_std":
                lowest_noise[
                    "background_noise_std"
                ],

            "fastest_method":
                fastest["method"],

            "fastest_runtime_ms":
                fastest["runtime_ms"]
        })

    return pd.DataFrame(summary)


# 18. Summarize best methods by domain
def summarize_domains(results):

    summary = []

    processed = results[
        results["domain"] != "Baseline"
    ]

    for (image_name, domain), group in (
        processed.groupby(
            ["image", "domain"]
        )
    ):

        best_psnr = group.loc[
            group["psnr"].idxmax()
        ]

        best_ssim = group.loc[
            group["ssim"].idxmax()
        ]

        summary.append({
            "image": image_name,

            "domain": domain,

            "best_psnr_method":
                best_psnr["method"],

            "best_psnr":
                best_psnr["psnr"],

            "best_ssim_method":
                best_ssim["method"],

            "best_ssim":
                best_ssim["ssim"],

            "median_runtime_ms":
                float(
                    group["runtime_ms"].median()
                )
        })

    return pd.DataFrame(summary)


# 19. Main experiment
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    reference = load_image(
        SAMPLE_DIR / "clean_document.png"
    )

    # Verify the selected reference ROI
    reference_roi = get_background_roi(
        reference
    )

    if np.any(reference_roi != 255):

        raise ValueError(
            "Reference background ROI "
            "is not completely white."
        )

    image_names = [
        "noisy_document.png",
        "clean_document.png"
    ]

    all_results = []

    for image_name in image_names:

        input_image = load_image(
            SAMPLE_DIR / image_name
        )

        results = run_experiment(
            reference,
            input_image,
            image_name,
            OUTPUT_DIR /
            Path(image_name).stem
        )

        all_results.append(results)

    combined = pd.concat(
        all_results,
        ignore_index=True
    )

    combined.to_csv(
        OUTPUT_DIR / "all_results.csv",
        index=False
    )

    summary = summarize_results(combined)

    summary.to_csv(
        OUTPUT_DIR / "best_methods.csv",
        index=False
    )

    domain_summary = summarize_domains(
        combined
    )

    domain_summary.to_csv(
        OUTPUT_DIR / "domain_summary.csv",
        index=False
    )

    # Reuse the ringing experiment
    ringing_demo(
        OUTPUT_DIR / "ringing_demo"
    )

    print("\nBest Methods Summary")

    print(
        summary.to_string(index=False)
    )

    print("\nDomain Comparison Summary")

    print(
        domain_summary.to_string(index=False)
    )

    print(
        f"\nTotal evaluated configurations: "
        f"{len(combined)}"
    )

    print(
        "\nExperiment 3 completed successfully!"
    )

    print(
        f"Results saved to: {OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
