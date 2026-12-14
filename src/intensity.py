
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .validation import validate_finite_real, validate_grayscale_image
else:  # Preserve direct execution: python src/intensity.py.
    from validation import validate_finite_real, validate_grayscale_image

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"
OUTPUT_DIR = ROOT_DIR / "outputs" / "fawzia" / "intensity"


# 1. Validate the input image
def validate_image(image):
    """Backward-compatible wrapper preserving legacy ValueError messages/order."""
    try:
        validate_grayscale_image(image)
    except TypeError:
        if not isinstance(image, np.ndarray):
            raise ValueError("Image must be a NumPy array.") from None
        if image.ndim != 2:
            raise ValueError("Image must be grayscale.") from None
        raise ValueError("Image must have uint8 data type.") from None
    except ValueError:
        if image.ndim != 2:
            raise ValueError("Image must be grayscale.") from None
        raise ValueError("Image must not be empty.") from None


# 2. Gamma correction
def gamma_correction(image, gamma=1.0):

    validate_image(image)

    try:
        validate_finite_real(gamma, name="gamma")
    except ValueError:
        raise ValueError("Gamma must be positive and finite.") from None
    if gamma <= 0:
        raise ValueError("Gamma must be positive and finite.")

    # Normalize pixel values to [0, 1]
    normalized = image.astype(np.float64) / 255.0

    # Apply the power-law transformation
    corrected = np.power(normalized, gamma)

    # Return to the intensity range [0, 255]
    result = np.rint(corrected * 255.0)

    return np.clip(result, 0, 255).astype(np.uint8)


# 3. Contrast stretching
def contrast_stretching(image):

    validate_image(image)

    image_float = image.astype(np.float64)

    r_min = np.min(image_float)
    r_max = np.max(image_float)

    # Handle constant images
    if r_max == r_min:
        return image.copy()

    # Apply min-max intensity transformation
    stretched = (
        (image_float - r_min)
        / (r_max - r_min)
    ) * 255.0

    return np.clip(
        np.rint(stretched), 0, 255
    ).astype(np.uint8)


# 4. Calculate histogram
def get_histogram(image):

    return np.bincount(
        image.ravel(),
        minlength=256
    )


# 5. Save comparison figure
def save_comparison(
    original,
    processed,
    title,
    output_path
):

    fig, axes = plt.subplots(
        2, 2,
        figsize=(12, 10)
    )

    # Original image
    axes[0, 0].imshow(
        original,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0, 0].set_title("Original Image")
    axes[0, 0].axis("off")

    # Processed image
    axes[0, 1].imshow(
        processed,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0, 1].set_title(title)
    axes[0, 1].axis("off")

    # Original histogram
    axes[1, 0].bar(
        np.arange(256),
        get_histogram(original),
        color="steelblue",
        width=1
    )

    axes[1, 0].set_title("Original Histogram")

    # Processed histogram
    axes[1, 1].bar(
        np.arange(256),
        get_histogram(processed),
        color="seagreen",
        width=1
    )

    axes[1, 1].set_title("Processed Histogram")

    # Use the same histogram axes for fair comparison
    max_count = max(
        get_histogram(original).max(),
        get_histogram(processed).max()
    )

    for ax in axes[1]:

        ax.set_xlim(0, 255)
        ax.set_ylim(0, max_count * 1.05)
        ax.set_xlabel("Intensity Value")
        ax.set_ylabel("Pixel Count")

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 6. Save processed image
def save_image(image, path):

    if not cv2.imwrite(str(path), image):
        raise IOError(f"Could not save image: {path}")


# 7. Run demonstrations
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    gamma_values = [
        0.5,
        0.8,
        1.0,
        1.5,
        2.0
    ]

    image_names = [
        "dark_document.png",
        "low_contrast_document.png",
        "uneven_illumination.png"
    ]

    for image_name in image_names:

        image_path = SAMPLE_DIR / image_name

        image = cv2.imread(
            str(image_path),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            raise FileNotFoundError(
                f"Cannot read image: {image_path}"
            )

        image_stem = image_path.stem

        image_output_dir = OUTPUT_DIR / image_stem

        image_output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        print(f"\nProcessing: {image_name}")

        # Gamma correction experiments
        for gamma in gamma_values:

            corrected = gamma_correction(
                image,
                gamma
            )

            filename = f"gamma_{gamma}"

            save_image(
                corrected,
                image_output_dir / f"{filename}.png"
            )

            save_comparison(
                image,
                corrected,
                f"Gamma Correction: {gamma}",
                image_output_dir /
                f"{filename}_comparison.png"
            )

            print(
                f"  Gamma {gamma}: "
                f"Min={corrected.min()}, "
                f"Max={corrected.max()}, "
                f"Mean={corrected.mean():.2f}"
            )

        # Contrast stretching
        stretched = contrast_stretching(image)

        save_image(
            stretched,
            image_output_dir /
            "contrast_stretched.png"
        )

        save_comparison(
            image,
            stretched,
            "Contrast Stretching",
            image_output_dir /
            "contrast_stretching_comparison.png"
        )

        print(
            f"  Contrast Stretching: "
            f"Min={stretched.min()}, "
            f"Max={stretched.max()}, "
            f"Mean={stretched.mean():.2f}"
        )

    print("\nIntensity transformations completed!")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
