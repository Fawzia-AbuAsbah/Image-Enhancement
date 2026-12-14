"""Validation only: no conversion, copying, mutation, or application size limits."""
from numbers import Real

import numpy as np
from numpy.typing import NDArray


def validate_grayscale_image(image: NDArray[np.uint8], *, name: str = "image") -> None:
    """Require a nonempty 2D uint8 ndarray; accept strided and read-only arrays.

    uint8 already guarantees the intensity range [0, 255]. Type and dtype
    errors precede dimension errors. The validated object is left untouched.
    """
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
        raise TypeError(f"{name} must be a uint8 NumPy array")
    if image.ndim != 2 or not image.size:
        raise ValueError(f"{name} must be a nonempty 2D grayscale array")


def validate_finite_real(value: Real, *, name: str = "value") -> None:
    """Require a finite real scalar, without converting its numeric precision.

    Python/NumPy real scalars are accepted. Booleans, strings, complex values,
    and arrays (including zero-dimensional arrays) are not real parameters.
    Bounds and method-specific rules remain the caller's responsibility.
    """
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    if not np.isfinite(value):
        raise ValueError(f"{name} must be finite")
