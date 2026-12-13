
from pathlib import Path
import csv
import json

import cv2
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.intensity import validate_image


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"
OUTPUT_DIR = ROOT_DIR / "outputs" / "fawzia" / "histogram"


# 1. Calculate histogram using NumPy
def calculate_histogram(image):

    validate_image(image)

    return np.bincount(
        image.ravel(),
        minlength=256
    )


# 2. Calculate PDF
def calculate_pdf(histogram):

    total_pixels = histogram.sum()

    if total_pixels == 0:
        raise ValueError("Histogram must not be empty.")

    return histogram.astype(np.float64) / total_pixels


# 3. Calculate CDF
def calculate_cdf(pdf):

    return np.cumsum(pdf)


# 4. Build intensity mapping
def build_mapping(histogram):

    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)

    nonzero_indices = np.flatnonzero(histogram)

    # Constant image: preserve original intensity
    if len(nonzero_indices) == 1:

        return np.arange(256, dtype=np.uint8)

    cdf_min = cdf[nonzero_indices[0]]

    mapping = (
        (cdf - cdf_min)
        / (1.0 - cdf_min)
    ) * 255.0

    mapping = np.clip(
        np.rint(mapping),
        0,
        255
    ).astype(np.uint8)

    return mapping


# 5. Histogram equalization from scratch
def histogram_equalization(image):

    validate_image(image)

    histogram = calculate_histogram(image)

    mapping = build_mapping(histogram)

    # Apply the mapping to every pixel
    equalized = mapping[image]

    return equalized


# 6. OpenCV histogram equalization
def histogram_equalization_opencv(image):

    validate_image(image)

    return cv2.equalizeHist(image)


# 7. Compare custom and OpenCV implementations
def compare_implementations(image):

    custom = histogram_equalization(image)

    opencv = histogram_equalization_opencv(image)

    difference = np.abs(
        custom.astype(np.int16)
        - opencv.astype(np.int16)
    )

    results = {
        "identical": bool(
            np.array_equal(custom, opencv)
        ),
        "max_absolute_difference": int(
            difference.max()
        ),
        "mean_absolute_difference": float(
            difference.mean()
        ),
        "different_pixels": int(
            np.count_nonzero(difference)
        ),
        "total_pixels": int(image.size),
        "matching_percentage": float(
            np.mean(custom == opencv) * 100
        )
    }

    return custom, opencv, difference, results


# 8. Save image safely
def save_image(image, path):

    if not cv2.imwrite(str(path), image):
        raise IOError(f"Could not save image: {path}")


# 9. Save histogram mapping data
def save_mapping_data(image, output_path):

    histogram = calculate_histogram(image)
    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)
    mapping = build_mapping(histogram)

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Intensity",
            "Histogram",
            "PDF",
            "CDF",
            "Mapped_Intensity"
        ])

        for k in range(256):

            writer.writerow([
                k,
                int(histogram[k]),
                float(pdf[k]),
                float(cdf[k]),
                int(mapping[k])
            ])


# 10. Save comparison figures
def save_comparison(
    original,
    custom,
    opencv,
    output_path
):

    fig, axes = plt.subplots(
        2, 3,
        figsize=(15, 9)
    )

    images = [
        original,
        custom,
        opencv
    ]

    titles = [
        "Original Image",
        "NumPy Equalization",
        "OpenCV Equalization"
    ]

    histograms = [
        calculate_histogram(image)
        for image in images
    ]

    max_count = max(
        histogram.max()
        for histogram in histograms
    )

    for i in range(3):

        axes[0, i].imshow(
            images[i],
            cmap="gray",
            vmin=0,
            vmax=255
        )

        axes[0, i].set_title(titles[i])
        axes[0, i].axis("off")

        axes[1, i].bar(
            np.arange(256),
            histograms[i],
            width=1,
            color=[
                "steelblue",
                "seagreen",
                "darkorange"
            ][i]
        )

        axes[1, i].set_title(
            f"{titles[i]} Histogram"
        )

        axes[1, i].set_xlim(0, 255)

        axes[1, i].set_ylim(
            0, max_count * 1.05
        )

        axes[1, i].set_xlabel("Intensity")
        axes[1, i].set_ylabel("Pixel Count")

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 11. Save PDF, CDF and mapping curves
def save_distribution_plots(
    image,
    output_path
):

    histogram = calculate_histogram(image)
    pdf = calculate_pdf(histogram)
    cdf = calculate_cdf(pdf)
    mapping = build_mapping(histogram)

    fig, axes = plt.subplots(
        1, 3,
        figsize=(15, 4)
    )

    axes[0].bar(
        np.arange(256),
        pdf,
        width=1,
        color="steelblue"
    )

    axes[0].set_title("PDF")
    axes[0].set_ylabel("Probability")

    axes[1].plot(
        np.arange(256),
        cdf,
        color="seagreen"
    )

    axes[1].set_title("CDF")
    axes[1].set_ylim(0, 1.05)

    axes[2].plot(
        np.arange(256),
        mapping,
        color="darkorange"
    )

    axes[2].set_title("Intensity Mapping")
    axes[2].set_ylabel("Output Intensity")
    axes[2].set_ylim(0, 255)

    for ax in axes:

        ax.set_xlim(0, 255)
        ax.set_xlabel("Input Intensity")
        ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 12. Run demonstration
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    image_paths = sorted(
        SAMPLE_DIR.glob("*.png")
    )

    if not image_paths:
        raise FileNotFoundError(
            "No sample images found."
        )

    summary = []

    for image_path in image_paths:

        image = cv2.imread(
            str(image_path),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            raise ValueError(
                f"Cannot read image: {image_path}"
            )

        image_dir = (
            OUTPUT_DIR / image_path.stem
        )

        image_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        custom, opencv, difference, results = (
            compare_implementations(image)
        )

        save_image(
            custom,
            image_dir / "equalized_numpy.png"
        )

        save_image(
            opencv,
            image_dir / "equalized_opencv.png"
        )

        save_image(
            difference.astype(np.uint8),
            image_dir / "difference.png"
        )

        save_mapping_data(
            image,
            image_dir / "mapping_data.csv"
        )

        save_comparison(
            image,
            custom,
            opencv,
            image_dir / "comparison.png"
        )

        save_distribution_plots(
            image,
            image_dir / "distribution_plots.png"
        )

        with open(
            image_dir / "comparison_metrics.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                results,
                file,
                indent=4
            )

        summary.append({
            "image": image_path.name,
            **results
        })

        print(f"\nImage: {image_path.name}")

        print(
            f"  Original range: "
            f"{image.min()} - {image.max()}"
        )

        print(
            f"  Equalized range: "
            f"{custom.min()} - {custom.max()}"
        )

        for key, value in results.items():

            print(f"  {key}: {value}")

    # Save overall comparison results
    with open(
        OUTPUT_DIR / "comparison_summary.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(summary[0].keys())
        )

        writer.writeheader()
        writer.writerows(summary)

    print("\nHistogram equalization completed!")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
