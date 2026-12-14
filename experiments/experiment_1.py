
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
import evaluation as ev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from skimage.metrics import (
    peak_signal_noise_ratio,
    structural_similarity
)

from src.intensity import (
    gamma_correction,
    contrast_stretching
)

from src.histogram import histogram_equalization


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"

OUTPUT_DIR = (
    ROOT_DIR
    / "outputs"
    / "fawzia"
    / "experiments"
    / "experiment_1"
)

RUNTIME_REPEATS = 5


# 1. Load grayscale image
def load_image(path):

    image = cv2.imread(
        str(path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise FileNotFoundError(
            f"Cannot read image: {path}"
        )

    return image


# 2. Calculate evaluation metrics
def evaluate_image(reference, processed):

    if reference.shape != processed.shape:
        raise ValueError(
            "Reference and processed shapes must match."
        )

    # Share the document metrics without narrowing this historical wrapper's
    # broader NumPy/scikit-image inputs or changing its small-image errors.
    if (type(reference) is np.ndarray and type(processed) is np.ndarray
            and reference.dtype == processed.dtype == np.uint8
            and reference.ndim == 2 and min(reference.shape) >= 7):
        metrics = ev.evaluate_image(reference, processed)
        return {key: metrics[key] for key in ("mse", "psnr", "ssim")}

    # Compatibility path: preserve legacy dtype/dimensionality semantics,
    # error messages, and arithmetic outside the shared document contract.
    psnr = peak_signal_noise_ratio(
        reference,
        processed,
        data_range=255
    )

    ssim = structural_similarity(
        reference,
        processed,
        data_range=255
    )

    difference = (
        reference.astype(np.float64)
        - processed.astype(np.float64)
    )

    mse = float(
        np.mean(difference ** 2)
    )

    return {
        "mse": mse,
        "psnr": float(psnr),
        "ssim": float(ssim)
    }


# 3. Measure processing runtime
def benchmark_method(
    method,
    image,
    repeats=RUNTIME_REPEATS
):

    if repeats < 1:
        raise ValueError(
            "Repeats must be at least one."
        )

    # Warm-up execution
    processed = method(image)

    execution_times = []

    for _ in range(repeats):

        start = perf_counter()

        processed = method(image)

        elapsed_ms = (
            perf_counter() - start
        ) * 1000

        execution_times.append(
            elapsed_ms
        )

    runtime_ms = float(
        np.median(execution_times)
    )

    return processed, runtime_ms


# 4. Define enhancement configurations
def get_methods():

    methods = []

    for gamma in [0.5, 0.8, 1.0, 1.5, 2.0]:

        methods.append({
            "name": f"gamma_{gamma}",
            "category": "Gamma Correction",
            "parameter": gamma,
            "function": (
                lambda image, g=gamma:
                gamma_correction(image, g)
            )
        })

    methods.append({
        "name": "contrast_stretching",
        "category": "Contrast Stretching",
        "parameter": "Min-Max",
        "function": contrast_stretching
    })

    methods.append({
        "name": "histogram_equalization",
        "category": "Histogram Equalization",
        "parameter": "NumPy",
        "function": histogram_equalization
    })

    return methods


# 5. Save processed image
def save_image(image, path):

    if not cv2.imwrite(str(path), image):

        raise IOError(
            f"Could not save image: {path}"
        )


# 6. Format metric values for visualization
def format_metric(value):

    if np.isposinf(value):
        return "inf"

    return f"{value:.4f}"


# 7. Save visual comparison
def save_visual_comparison(
    reference,
    image_results,
    output_path
):

    fig, axes = plt.subplots(
        3, 3,
        figsize=(14, 16)
    )

    axes = axes.ravel()

    axes[0].imshow(
        reference,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0].set_title(
        "Clean Reference"
    )

    axes[0].axis("off")

    for index, result in enumerate(
        image_results, start=1
    ):

        ax = axes[index]

        ax.imshow(
            result["image"],
            cmap="gray",
            vmin=0,
            vmax=255
        )

        psnr = format_metric(
            result["psnr"]
        )

        ssim = format_metric(
            result["ssim"]
        )

        ax.set_title(
            f'{result["name"]}\n'
            f"PSNR: {psnr} dB\n"
            f"SSIM: {ssim}",
            fontsize=10
        )

        ax.axis("off")

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 8. Save metric comparison charts
def save_metric_charts(
    results,
    output_path
):

    methods = results["method"].tolist()

    metrics = [
        ("psnr", "PSNR (dB)"),
        ("ssim", "SSIM"),
        ("runtime_ms", "Runtime (ms)")
    ]

    fig, axes = plt.subplots(
        3, 1,
        figsize=(13, 12)
    )

    for ax, (column, title) in zip(
        axes, metrics
    ):

        values = results[
            column
        ].to_numpy(dtype=float)

        finite_values = values[
            np.isfinite(values)
        ]

        # Display infinite PSNR explicitly
        display_values = values.copy()

        if np.any(np.isposinf(values)):

            cap = (
                max(finite_values) + 5
                if len(finite_values)
                else 100
            )

            display_values[
                np.isposinf(values)
            ] = cap

        colors = [
            "gray" if name == "baseline"
            else "steelblue"
            for name in methods
        ]

        bars = ax.bar(
            methods,
            display_values,
            color=colors
        )

        ax.set_title(title)

        ax.tick_params(
            axis="x",
            rotation=25
        )

        ax.grid(
            axis="y",
            alpha=0.2
        )

        if column in ["psnr", "ssim"]:

            baseline = values[0]

            if np.isfinite(baseline):

                ax.axhline(
                    baseline,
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
            elif column == "ssim":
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
                fontsize=8
            )

        ax.margins(y=0.15)

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 9. Run a controlled experiment on one image
def run_experiment(
    reference,
    degraded,
    image_name,
    output_dir
):

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    baseline = evaluate_image(
        reference,
        degraded
    )

    rows = [{
        "image": image_name,
        "method": "baseline",
        "category": "No Processing",
        "parameter": "None",
        **baseline,
        "runtime_ms": 0.0,
        "delta_psnr": 0.0,
        "delta_ssim": 0.0
    }]

    image_results = [{
        "name": "Degraded Baseline",
        "image": degraded,
        **baseline
    }]

    print(f"\nImage: {image_name}")

    print(
        f'  Baseline: '
        f'PSNR={baseline["psnr"]:.4f}, '
        f'SSIM={baseline["ssim"]:.4f}'
    )

    for method in get_methods():

        processed, runtime_ms = (
            benchmark_method(
                method["function"],
                degraded
            )
        )

        metrics = evaluate_image(
            reference,
            processed
        )

        delta_psnr = (
            metrics["psnr"]
            - baseline["psnr"]
        )

        delta_ssim = (
            metrics["ssim"]
            - baseline["ssim"]
        )

        row = {
            "image": image_name,
            "method": method["name"],
            "category": method["category"],
            "parameter": method["parameter"],
            **metrics,
            "runtime_ms": runtime_ms,
            "delta_psnr": delta_psnr,
            "delta_ssim": delta_ssim
        }

        rows.append(row)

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
            f'Time={runtime_ms:.2f} ms'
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

    save_metric_charts(
        results,
        output_dir /
        "metric_comparison.png"
    )

    return results


# 10. Generate best-method summary
def summarize_results(results):

    summary = []

    for image_name, group in results.groupby(
        "image", sort=False
    ):

        best_psnr = group.loc[
            group["psnr"].idxmax()
        ]

        best_ssim = group.loc[
            group["ssim"].idxmax()
        ]

        processed_only = group[
            group["method"] != "baseline"
        ]

        fastest = processed_only.loc[
            processed_only[
                "runtime_ms"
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

            "fastest_processing_method":
                fastest["method"],

            "fastest_runtime_ms":
                fastest["runtime_ms"]
        })

    return pd.DataFrame(summary)


# 11. Main experiment
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    reference = load_image(
        SAMPLE_DIR / "clean_document.png"
    )

    image_names = [
        "dark_document.png",
        "low_contrast_document.png",
        "uneven_illumination.png",
        "noisy_document.png"
    ]

    all_results = []

    for image_name in image_names:

        degraded = load_image(
            SAMPLE_DIR / image_name
        )

        image_stem = Path(
            image_name
        ).stem

        results = run_experiment(
            reference,
            degraded,
            image_name,
            OUTPUT_DIR / image_stem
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

    summary = summarize_results(
        combined
    )

    summary.to_csv(
        OUTPUT_DIR / "best_methods.csv",
        index=False
    )

    print("\nBest Methods Summary")

    print(
        summary.to_string(index=False)
    )

    print(
        f"\nTotal evaluated configurations: "
        f"{len(combined)}"
    )

    print(
        "\nExperiment 1 completed successfully!"
    )

    print(
        f"Results saved to: {OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
