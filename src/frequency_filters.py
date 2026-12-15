
from pathlib import Path
import csv
from time import perf_counter

import cv2
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.intensity import validate_image
from src.validation import validate_finite_real


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT_DIR / "sample_images"
OUTPUT_DIR = ROOT_DIR / "outputs" / "fawzia" / "frequency"


# 1. Forward Fourier transform
def forward_fft(image):

    validate_image(image)

    transformed = np.fft.fft2(
        image.astype(np.float64)
    )

    centered = np.fft.fftshift(transformed)

    return centered


# 2. Inverse Fourier transform
def inverse_fft(centered_spectrum):

    shifted_back = np.fft.ifftshift(
        centered_spectrum
    )

    reconstructed = np.fft.ifft2(
        shifted_back
    )

    return np.real(reconstructed)


# 3. Calculate log magnitude spectrum
def magnitude_spectrum(centered_spectrum):

    magnitude = np.abs(centered_spectrum)

    return np.log1p(magnitude)


# 4. Calculate distance from frequency origin
def distance_matrix(shape):

    rows, cols = shape

    y = np.arange(rows) - rows // 2
    x = np.arange(cols) - cols // 2

    X, Y = np.meshgrid(x, y)

    distance = np.sqrt(X**2 + Y**2)

    return distance


def _gaussian_mask(distance, cutoff):
    """Preserve the original arithmetic wherever the denominator is safe."""
    c = float(cutoff)
    limits = np.finfo(np.float64)
    # FFT-bin distances are either zero or >= 1. Below this boundary
    # exp(-1/(2*c*c)) already rounds to zero at every non-DC bin.
    if c < np.sqrt(limits.tiny):
        return (distance == 0).astype(np.float64)
    # Even the largest addressable array's squared bin distance divided
    # by this denominator is far below half an ulp at unity.
    if c >= np.sqrt(limits.max / 2):
        return np.ones_like(distance)

    # Avoid fixed-width integer wrap and narrow NumPy scalar overflow.
    # Keep historical scalar rounding for safe float16/32 denominators.
    if isinstance(cutoff, np.floating) and cutoff.itemsize < 8:
        native = np.finfo(cutoff.dtype)
        if np.sqrt(float(native.tiny)) <= c < np.sqrt(float(native.max) / 2):
            c = cutoff
    denominator = 2 * c**2
    # A positive quotient beyond float64 range implies zero Gaussian gain.
    with np.errstate(over="ignore", under="ignore"):
        return np.exp(-(distance**2) / denominator)


# 5. Construct frequency filter mask
def create_filter_mask(
    shape,
    cutoff,
    filter_type
):

    try:
        validate_finite_real(cutoff, name="cutoff")
    except ValueError:
        raise ValueError("Cutoff must be positive and finite.") from None
    if cutoff <= 0:
        raise ValueError(
            "Cutoff must be positive and finite."
        )

    D = distance_matrix(shape)

    if filter_type == "ideal_lowpass":

        mask = (D <= cutoff).astype(
            np.float64
        )

    elif filter_type == "ideal_highpass":

        mask = (D > cutoff).astype(
            np.float64
        )

    elif filter_type == "gaussian_lowpass":

        mask = _gaussian_mask(D, cutoff)

    elif filter_type == "gaussian_highpass":

        mask = 1.0 - _gaussian_mask(D, cutoff)

    else:

        raise ValueError(
            f"Unknown filter type: {filter_type}"
        )

    return mask


# 6. Apply frequency filter
def apply_frequency_filter(
    image,
    cutoff,
    filter_type
):

    validate_image(image)

    # Fourier transform
    centered = forward_fft(image)

    # Create frequency mask
    mask = create_filter_mask(
        image.shape,
        cutoff,
        filter_type
    )

    # Frequency-domain multiplication
    filtered_spectrum = centered * mask

    # Reconstruct spatial image
    reconstructed = inverse_fft(
        filtered_spectrum
    )

    return reconstructed, mask, filtered_spectrum


# 7. Convert low-pass result to uint8
def to_uint8(image):

    return np.clip(
        np.rint(image),
        0,
        255
    ).astype(np.uint8)


# 8. Visualize signed high-pass response
def highpass_visualization(image):

    max_abs = np.max(np.abs(image))

    if max_abs < 1e-10:

        return np.full(
            image.shape,
            128,
            dtype=np.uint8
        )

    normalized = (
        image / max_abs
    ) * 127.0 + 128.0

    return to_uint8(normalized)


# 9. Main filtering interface
def frequency_filter(
    image,
    cutoff,
    filter_type
):

    reconstructed, _, _ = (
        apply_frequency_filter(
            image,
            cutoff,
            filter_type
        )
    )

    if filter_type.endswith("highpass"):

        return highpass_visualization(
            reconstructed
        )

    return to_uint8(reconstructed)


# 10. Save image
def save_image(image, path):

    if not cv2.imwrite(str(path), image):

        raise IOError(
            f"Could not save image: {path}"
        )


# 11. Save original frequency spectrum
def save_original_spectrum(
    image,
    output_path
):

    spectrum = magnitude_spectrum(
        forward_fft(image)
    )

    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 5)
    )

    axes[0].imshow(
        image,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0].set_title("Original Image")
    axes[0].axis("off")

    axes[1].imshow(
        spectrum,
        cmap="gray"
    )

    axes[1].set_title(
        "Centered Log Magnitude Spectrum"
    )

    axes[1].axis("off")

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 12. Save filtering comparison
def save_comparison(
    original,
    processed,
    mask,
    filtered_spectrum,
    filter_type,
    cutoff,
    output_path
):

    original_spectrum = magnitude_spectrum(
        forward_fft(original)
    )

    result_spectrum = magnitude_spectrum(
        filtered_spectrum
    )

    spectrum_max = original_spectrum.max()

    fig, axes = plt.subplots(
        2, 3,
        figsize=(15, 10)
    )

    axes[0, 0].imshow(
        original,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[0, 0].set_title("Original Image")

    axes[0, 1].imshow(
        mask,
        cmap="gray",
        vmin=0,
        vmax=1
    )

    axes[0, 1].set_title("Frequency Mask")

    axes[0, 2].imshow(
        processed,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    if filter_type.endswith("highpass"):

        axes[0, 2].set_title(
            "Signed High-Pass Visualization"
        )

    else:

        axes[0, 2].set_title(
            "Filtered Image"
        )

    axes[1, 0].imshow(
        original_spectrum,
        cmap="gray",
        vmin=0,
        vmax=spectrum_max
    )

    axes[1, 0].set_title(
        "Original Spectrum"
    )

    axes[1, 1].imshow(
        result_spectrum,
        cmap="gray",
        vmin=0,
        vmax=spectrum_max
    )

    axes[1, 1].set_title(
        "Filtered Spectrum"
    )

    # Compare image details using a crop
    rows, cols = original.shape

    crop = processed[
        rows // 20:rows // 3,
        cols // 20:cols // 2
    ]

    axes[1, 2].imshow(
        crop,
        cmap="gray",
        vmin=0,
        vmax=255
    )

    axes[1, 2].set_title(
        "Processed Detail Crop"
    )

    for ax in axes.ravel():

        ax.axis("off")

    fig.suptitle(
        f"{filter_type} | Cutoff = {cutoff}"
    )

    fig.tight_layout()

    fig.savefig(
        output_path,
        dpi=150
    )

    plt.close(fig)


# 13. Ringing effect demonstration
def ringing_demo(output_dir):

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Synthetic image with sharp edges
    image = np.full(
        (256, 256),
        64,
        dtype=np.uint8
    )

    image[64:192, 64:192] = 192

    cutoff = 12

    ideal, _, _ = apply_frequency_filter(
        image,
        cutoff,
        "ideal_lowpass"
    )

    gaussian, _, _ = apply_frequency_filter(
        image,
        cutoff,
        "gaussian_lowpass"
    )

    save_image(
        image,
        output_dir / "original.png"
    )

    save_image(
        to_uint8(ideal),
        output_dir / "ideal_lowpass.png"
    )

    save_image(
        to_uint8(gaussian),
        output_dir / "gaussian_lowpass.png"
    )

    fig, axes = plt.subplots(
        2, 3,
        figsize=(13, 8)
    )

    images = [
        image,
        ideal,
        gaussian
    ]

    titles = [
        "Original",
        "Ideal Low-Pass",
        "Gaussian Low-Pass"
    ]

    for i in range(3):

        axes[0, i].imshow(
            images[i],
            cmap="gray",
            vmin=0,
            vmax=255
        )

        axes[0, i].set_title(titles[i])
        axes[0, i].axis("off")

    center_row = image.shape[0] // 2

    profile_min = min(
        float(image.min()),
        float(ideal.min()),
        float(gaussian.min())
    )

    profile_max = max(
        float(image.max()),
        float(ideal.max()),
        float(gaussian.max())
    )

    for i in range(3):

        axes[1, i].plot(
            images[i][center_row],
            color="steelblue"
        )

        axes[1, i].axhline(
            64,
            color="gray",
            linestyle="--"
        )

        axes[1, i].axhline(
            192,
            color="gray",
            linestyle="--"
        )

        axes[1, i].set_ylim(
            profile_min - 5,
            profile_max + 5
        )

        axes[1, i].set_title(
            "Center Row Intensity Profile"
        )

        axes[1, i].set_xlabel(
            "Pixel Position"
        )

        axes[1, i].set_ylabel(
            "Intensity"
        )

        axes[1, i].grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        output_dir / "ringing_comparison.png",
        dpi=150
    )

    plt.close(fig)

    print("\nRinging Effect Demonstration")

    print(
        f"  Ideal LPF raw range: "
        f"{ideal.min():.4f} to {ideal.max():.4f}"
    )

    print(
        f"  Gaussian LPF raw range: "
        f"{gaussian.min():.4f} to "
        f"{gaussian.max():.4f}"
    )


# 14. Run filtering demonstrations
def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filter_types = [
        "ideal_lowpass",
        "ideal_highpass",
        "gaussian_lowpass",
        "gaussian_highpass"
    ]

    cutoff_values = [
        15,
        40,
        80
    ]

    image_names = [
        "clean_document.png",
        "noisy_document.png",
        "uneven_illumination.png"
    ]

    summary = []

    for image_name in image_names:

        image = cv2.imread(
            str(SAMPLE_DIR / image_name),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:

            raise FileNotFoundError(
                f"Cannot read image: {image_name}"
            )

        image_dir = (
            OUTPUT_DIR / Path(image_name).stem
        )

        image_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        save_original_spectrum(
            image,
            image_dir / "original_spectrum.png"
        )

        # Verify FFT and inverse FFT
        reconstructed = inverse_fft(
            forward_fft(image)
        )

        reconstruction_error = float(
            np.max(
                np.abs(
                    image.astype(np.float64)
                    - reconstructed
                )
            )
        )

        print(f"\nProcessing: {image_name}")

        print(
            f"  FFT reconstruction error: "
            f"{reconstruction_error:.12f}"
        )

        for filter_type in filter_types:

            for cutoff in cutoff_values:

                start_time = perf_counter()

                raw, mask, filtered_spectrum = (
                    apply_frequency_filter(
                        image,
                        cutoff,
                        filter_type
                    )
                )

                runtime_ms = (
                    perf_counter() - start_time
                ) * 1000

                is_highpass = filter_type.endswith(
                    "highpass"
                )

                if is_highpass:

                    processed = (
                        highpass_visualization(raw)
                    )

                else:

                    processed = to_uint8(raw)

                filename = (
                    f"{filter_type}_d{cutoff}"
                )

                save_image(
                    processed,
                    image_dir / f"{filename}.png"
                )

                save_comparison(
                    image,
                    processed,
                    mask,
                    filtered_spectrum,
                    filter_type,
                    cutoff,
                    image_dir /
                    f"{filename}_comparison.png"
                )

                summary.append({
                    "image": image_name,
                    "filter_type": filter_type,
                    "cutoff": cutoff,
                    "runtime_ms": runtime_ms,
                    "raw_minimum": float(raw.min()),
                    "raw_maximum": float(raw.max()),
                    "raw_mean": float(raw.mean()),
                    "output_minimum": int(
                        processed.min()
                    ),
                    "output_maximum": int(
                        processed.max()
                    ),
                    "output_mean": float(
                        processed.mean()
                    ),
                    "output_type": (
                        "signed_visualization"
                        if is_highpass
                        else "filtered_image"
                    )
                })

                print(
                    f"  {filter_type} | "
                    f"D0={cutoff} | "
                    f"Time={runtime_ms:.2f} ms | "
                    f"Raw range="
                    f"{raw.min():.2f} to "
                    f"{raw.max():.2f}"
                )

    with open(
        OUTPUT_DIR / "frequency_summary.csv",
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

    ringing_demo(
        OUTPUT_DIR / "ringing_demo"
    )

    print("\nFrequency filtering completed!")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
