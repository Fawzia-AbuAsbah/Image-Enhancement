
from pathlib import Path

import cv2
import numpy as np


# Output directory
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "sample_images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Reproducible random noise
rng = np.random.default_rng(42)


# Create a clean grayscale document
height = 900
width = 700

clean = np.full((height, width), 255, dtype=np.uint8)


# Document title
cv2.putText(
    clean,
    "Digital Image Processing",
    (40, 80),
    cv2.FONT_HERSHEY_SIMPLEX,
    1.2,
    0,
    2,
    cv2.LINE_AA
)


# Document subtitle
cv2.putText(
    clean,
    "Document Enhancement System",
    (40, 130),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.8,
    0,
    2,
    cv2.LINE_AA
)


# Document content
lines = [
    "Image processing improves image quality.",
    "Digital images consist of pixels.",
    "Each pixel has an intensity value.",
    "Histogram analysis describes intensity.",
    "Contrast affects document readability.",
    "Spatial filters can reduce image noise.",
    "Frequency filtering uses the Fourier transform.",
    "Image enhancement preserves useful details.",
    "Different methods produce different results.",
    "Experiments evaluate processing performance."
]

for i, line in enumerate(lines):
    cv2.putText(
        clean,
        line,
        (40, 220 + i * 55),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        0,
        1,
        cv2.LINE_AA
    )


# 1. Save the clean document
cv2.imwrite(str(OUTPUT_DIR / "clean_document.png"), clean)


# 2. Dark document
dark = np.clip(
    clean.astype(np.float64) * 0.4,
    0,
    255
).astype(np.uint8)

cv2.imwrite(str(OUTPUT_DIR / "dark_document.png"), dark)


# 3. Low-contrast document
low_contrast = np.clip(
    clean.astype(np.float64) * 0.35 + 85,
    0,
    255
).astype(np.uint8)

cv2.imwrite(
    str(OUTPUT_DIR / "low_contrast_document.png"),
    low_contrast
)


# 4. Uneven illumination
illumination = np.linspace(0.25, 1.0, width)

uneven = np.clip(
    clean.astype(np.float64) * illumination,
    0,
    255
).astype(np.uint8)

cv2.imwrite(
    str(OUTPUT_DIR / "uneven_illumination.png"),
    uneven
)


# 5. Gaussian noise
noise = rng.normal(0, 25, clean.shape)

noisy = np.clip(
    clean.astype(np.float64) + noise,
    0,
    255
).astype(np.uint8)

cv2.imwrite(
    str(OUTPUT_DIR / "noisy_document.png"),
    noisy
)


print("Sample images generated successfully!")

for path in sorted(OUTPUT_DIR.glob("*.png")):
    print(path.name)
