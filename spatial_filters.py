"""Grayscale spatial filters and signed, double-precision NumPy convolution."""
from numbers import Integral, Real
from typing import Literal

import cv2
import numpy as np
from numpy.typing import ArrayLike, NDArray

Image = NDArray[np.uint8]
Response = NDArray[np.float64]
Padding = Literal["reflect101", "replicate", "zero"]
_PAD = {"reflect101": "reflect", "replicate": "edge", "zero": "constant"}


def _validate(image: Image) -> None:
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
        raise TypeError("image must be a uint8 NumPy array")
    if image.ndim != 2 or image.size == 0:
        raise ValueError("image must be a nonempty 2D grayscale array")


def _size(kernel_size: int) -> int:
    if isinstance(kernel_size, bool) or not isinstance(kernel_size, Integral):
        raise TypeError("kernel_size must be an integer")
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("kernel_size must be positive and odd")
    return int(kernel_size)


def _sigma(sigma: float) -> float:
    if isinstance(sigma, bool) or not isinstance(sigma, Real):
        raise TypeError("sigma must be a real number")
    value = float(sigma)
    if not np.isfinite(value) or value < 0:
        raise ValueError("sigma must be finite and nonnegative")
    return value


def response_to_uint8(response: Response) -> Image:
    """Clip a finite 2D response to [0,255], then round nearest, ties to even."""
    if not isinstance(response, np.ndarray) or response.dtype.kind not in "iuf":
        raise TypeError("response must be a real numeric array")
    if response.ndim != 2 or not response.size or not np.isfinite(response).all():
        raise ValueError("expected a nonempty finite 2D response")
    clipped = np.clip(response, 0, 255, dtype=np.float64)
    return np.rint(clipped, out=clipped).astype(np.uint8)


def mean_filter(image: Image, kernel_size: int = 3) -> Image:
    """Average a square neighborhood with equal weights and REFLECT_101 edges.

    Before output quantization this linear low-pass operation attenuates
    rapid variation, including thin strokes as well as noise.
    """
    _validate(image)
    k = _size(kernel_size)
    if k == 1:
        return image.copy()
    return cv2.blur(image, (k, k), borderType=cv2.BORDER_REFLECT_101)


def median_filter(image: Image, kernel_size: int = 3) -> Image:
    """Select the middle ranked sample in an odd square (nonlinear).

    OpenCV medianBlur replicates the nearest edge internally. It does not
    expose a padding option. Thin marks can disappear with large windows.
    """
    _validate(image)
    k = _size(kernel_size)
    return image.copy() if k == 1 else cv2.medianBlur(image, k)


def gaussian_weights(kernel_size: int = 3, sigma: float = 0.0) -> Response:
    """Return normalized 2D design weights, using OpenCV's defaults at zero.

    The uint8 implementation can use fixed-point arithmetic internally.
    """
    axis = cv2.getGaussianKernel(_size(kernel_size), _sigma(sigma), cv2.CV_64F)
    return axis @ axis.T


def gaussian_filter(image: Image, kernel_size: int = 3, sigma: float = 0.0) -> Image:
    """Apply normalized Gaussian smoothing with REFLECT_101 boundaries.

    Sigma is the spread in pixels along each axis. Zero delegates weight
    selection to OpenCV for the requested kernel width.
    """
    _validate(image)
    k, s = _size(kernel_size), _sigma(sigma)
    if k == 1:
        return image.copy()
    return cv2.GaussianBlur(image, (k, k), sigmaX=s, sigmaY=s,
                            borderType=cv2.BORDER_REFLECT_101)


def convolve2d_from_scratch(image: Image, kernel: ArrayLike, *,
                            padding: Padding = "reflect101") -> Response:
    """Return the centered convolution as float64, without scaling or clipping.

    Both kernel dimensions must be positive and odd. Reflect101 mirrors
    without repeating endpoints, replicate clamps indices and zero extends
    with black. Reflection on a singleton axis repeats its sole sample.
    """
    _validate(image)
    weights = np.asarray(kernel)
    if weights.ndim != 2 or any(n % 2 == 0 for n in weights.shape):
        raise ValueError("kernel must be 2D with positive odd dimensions")
    if weights.dtype.kind not in "iuf":
        raise TypeError("kernel coefficients must be real numbers")
    weights = weights.astype(np.float64, copy=False)
    if not np.isfinite(weights).all():
        raise ValueError("kernel coefficients must be finite")
    if not isinstance(padding, str) or padding not in _PAD:
        raise ValueError("padding must be reflect101, replicate or zero")

    kh, kw = weights.shape
    ry, rx = kh // 2, kw // 2
    extended = np.pad(image, ((ry, ry), (rx, rx)), mode=_PAD[padding])
    # Sliding a window forward computes correlation unless both axes reverse.
    flipped = weights[::-1, ::-1]
    height, width = image.shape
    result = np.zeros(image.shape, dtype=np.float64)
    # A band includes its halo. Reuse one product buffer across all taps.
    band_rows = min(64, height)
    scratch = np.empty((band_rows, width), dtype=np.float64)
    for start in range(0, height, band_rows):
        dst = result[start:start + band_rows]
        rows = dst.shape[0]
        band = extended[start:start + rows + kh - 1].astype(np.float64)
        for i in range(kh):
            for j in range(kw):
                patch = band[i:i + rows, j:j + width]
                np.multiply(patch, flipped[i, j], out=scratch[:rows])
                dst += scratch[:rows]
    return result


def mean_filter_from_scratch(image: Image, kernel_size: int = 3) -> Image:
    """Convolve with k² equal weights of 1/k² and quantize once at the end."""
    _validate(image)
    k = _size(kernel_size)
    if k == 1:
        return image.copy()
    kernel = np.ones((k, k), dtype=np.float64) / (k * k)
    return response_to_uint8(convolve2d_from_scratch(image, kernel))
