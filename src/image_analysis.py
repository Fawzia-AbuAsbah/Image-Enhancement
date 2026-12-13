
from pathlib import Path
import json

import cv2
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"
OUTPUT_DIR = ROOT_DIR / "outputs" / "fawzia" / "analysis"


# 1. Load a grayscale image
def load_image(image_path):
    image = cv2.imread(
        str(image_path),
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise ValueError(f"Cannot read image: {image_path}")

    return image


# 2. Analyze image properties
def analyze_image(image):
    height, width = image.shape

    return {
        "height": height,
        "width": width,
        "total_pixels": int(image.size),
        "data_type": str(image.dtype),
        "bit_depth": image.dtype.itemsize * 8,
        "minimum_intensity": int(np.min(image)),
        "maximum_intensity": int(np.max(image)),
        "intensity_range": int(
            np.max(image) - np.min(image)
        ),
        "mean_intensity": float(np.mean(image)),
        "standard_deviation": float(np.std(image)),
        "unique_intensities": int(
            len(np.unique(image))
        )
    }


# 3. Calculate histogram from scratch
def calculate_histogram(image):
    histogram = np.bincount(
        image.ravel(),
        minlength=256
    )

    return histogram


# 4. Get pixel neighborhood
def get_neighborhood(image, row, col, connectivity=4):

    height, width = image.shape

    if not (0 <= row < height and 0 <= col < width):
        raise ValueError("Invalid pixel coordinates.")

    if connectivity == 4:
        offsets = [
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1)
        ]

    elif connectivity == 8:
        offsets = [
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1),           (0, 1),
            (1, -1),  (1, 0),  (1, 1)
        ]

    else:
        raise ValueError("Connectivity must be 4 or 8.")

    neighbors = []

    for dr, dc in offsets:

        new_row = row + dr
        new_col = col + dc

        if (
            0 <= new_row < height
            and 0 <= new_col < width
        ):
            neighbors.append(
                (new_row, new_col)
            )

    return neighbors


# 5. Find adjacent pixels using intensity set V
def get_adjacency(
    image,
    row,
    col,
    connectivity=4,
    valid_values=range(0, 128)
):

    neighbors = get_neighborhood(
        image,
        row,
        col,
        connectivity
    )

    valid_values = set(valid_values)

    center_value = int(image[row, col])

    if center_value not in valid_values:
        return []

    adjacent_pixels = []

    for r, c in neighbors:

        if int(image[r, c]) in valid_values:
            adjacent_pixels.append((r, c))

    return adjacent_pixels


# 6. Save image and histogram analysis
def save_analysis(image, image_name, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    statistics = analyze_image(image)
    histogram = calculate_histogram(image)

    # Save statistics as JSON
    json_path = output_dir / f"{image_name}_stats.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(statistics, file, indent=4)

    # Save histogram values as CSV
    histogram_data = np.column_stack(
        (np.arange(256), histogram)
    )

    np.savetxt(
        output_dir / f"{image_name}_histogram.csv",
        histogram_data,
        delimiter=",",
        header="Intensity,Pixel_Count",
        comments="",
        fmt="%d"
    )

    # Save image and histogram figure
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    axes[0].imshow(
        image,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0].set_title("Input Image")
    axes[0].axis("off")

    axes[1].bar(
        np.arange(256),
        histogram,
        color="steelblue",
        width=1
    )

    axes[1].set_title("Intensity Histogram")
    axes[1].set_xlabel("Intensity Value")
    axes[1].set_ylabel("Number of Pixels")
    axes[1].set_xlim(0, 255)

    fig.suptitle(image_name)
    fig.tight_layout()

    fig.savefig(
        output_dir / f"{image_name}_analysis.png",
        dpi=150
    )

    plt.close(fig)

    return statistics


# 7. Neighborhood and adjacency demonstration
def adjacency_demo():

    example = np.array([
        [200, 30, 180],
        [40,  20, 210],
        [10, 220,  50]
    ], dtype=np.uint8)

    row, col = 1, 1

    valid_values = range(0, 128)

    print("\nNeighborhood and Adjacency Example")
    print(example)

    print("Center pixel:", example[row, col])

    print(
        "4-Neighborhood:",
        get_neighborhood(example, row, col, 4)
    )

    print(
        "8-Neighborhood:",
        get_neighborhood(example, row, col, 8)
    )

    print(
        "4-Adjacency:",
        get_adjacency(
            example, row, col, 4, valid_values
        )
    )

    print(
        "8-Adjacency:",
        get_adjacency(
            example, row, col, 8, valid_values
        )
    )



def analyze_document_neighborhood(
    image,
    output_dir,
    threshold=127
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Find dark pixels inside the image
    candidates = np.argwhere(
        image[1:-1, 1:-1] <= threshold
    ) + 1

    if len(candidates) == 0:
        raise ValueError("No suitable dark pixels found.")

    # Prefer a pixel near a text edge
    row, col = candidates[0]

    for r, c in candidates:
        region = image[r-1:r+2, c-1:c+2]

        if np.any(region > threshold):
            row, col = r, c
            break

    row, col = int(row), int(col)

    # Extract a 3x3 neighborhood
    patch = image[
        row-1:row+2,
        col-1:col+2
    ]

    valid_values = range(threshold + 1)

    adjacent_4 = get_adjacency(
        patch, 1, 1, 4, valid_values
    )

    adjacent_8 = get_adjacency(
        patch, 1, 1, 8, valid_values
    )

    results = {
        "center_row": row,
        "center_column": col,
        "center_intensity": int(image[row, col]),
        "threshold": threshold,
        "neighborhood": patch.tolist(),
        "4_adjacency_local": adjacent_4,
        "8_adjacency_local": adjacent_8
    }

    with open(
        output_dir / "document_adjacency.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=4)

    # Visualize both adjacency types
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))

    for ax, adjacent, title in [
        (axes[0], adjacent_4, "4-Adjacency"),
        (axes[1], adjacent_8, "8-Adjacency")
    ]:
        ax.imshow(
            patch,
            cmap="gray",
            vmin=0,
            vmax=255
        )

        for r in range(3):
            for c in range(3):

                value = int(patch[r, c])

                ax.text(
                    c, r, str(value),
                    ha="center",
                    va="center",
                    color="white" if value < 128 else "black",
                    fontsize=13
                )

                if (r, c) == (1, 1):
                    color = "blue"
                elif (r, c) in adjacent:
                    color = "lime"
                else:
                    continue

                rectangle = plt.Rectangle(
                    (c-0.5, r-0.5),
                    1, 1,
                    fill=False,
                    edgecolor=color,
                    linewidth=3
                )

                ax.add_patch(rectangle)

        ax.set_title(title)
        ax.set_xticks([])
        ax.set_yticks([])

    fig.tight_layout()

    fig.savefig(
        output_dir / "document_adjacency.png",
        dpi=150
    )

    plt.close(fig)

    print("\nDocument Neighborhood:")
    print(patch)
    print("Center coordinates:", (row, col))
    print("4-Adjacency (local):", adjacent_4)
    print("8-Adjacency (local):", adjacent_8)

    return results


# 8. Run analysis on all sample images
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    image_paths = sorted(SAMPLE_DIR.glob("*.png"))

    if not image_paths:
        raise FileNotFoundError(
            "No sample images found."
        )

    for image_path in image_paths:

        image = load_image(image_path)

        statistics = save_analysis(
            image,
            image_path.stem,
            OUTPUT_DIR
        )

        print(f"\nImage: {image_path.name}")

        for key, value in statistics.items():
            print(f"  {key}: {value}")

    # Demonstrate adjacency using a small matrix
    adjacency_demo()

    # Analyze adjacency on the document image
    clean_image = load_image(
        SAMPLE_DIR / "clean_document.png"
    )

    analyze_document_neighborhood(
        clean_image,
        OUTPUT_DIR
    )

    print("\nImage analysis completed successfully!")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
