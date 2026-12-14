"""Controlled document degradations. Every transform returns fresh uint8 pixels.

Float results are saturated to [0, 255] and rounded to nearest, ties to even.
All intensities, including those of Gaussian noise, use 8-bit gray units.
"""
from numbers import Integral, Real
from typing import Literal

import cv2
import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]
Direction = Literal["horizontal", "vertical"]


def _check(image: Image) -> None:
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
        raise TypeError("image must be a uint8 NumPy array")
    if image.ndim != 2 or not image.size:
        raise ValueError("image must be a nonempty two-dimensional grayscale array")


def _number(value: float, name: str, *, unit: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    value = float(value)
    if not np.isfinite(value):
        raise ValueError(f"{name} must be finite")
    if unit and not 0 <= value <= 1:
        raise ValueError(f"{name} must be in [0, 1]")
    return value


def _integer(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer")
    return int(value)


def _rng(seed: int) -> np.random.Generator:
    seed = _integer(seed, "seed")
    if seed < 0:
        raise ValueError("seed must be nonnegative")
    return np.random.default_rng(seed)


def _pixels(values: NDArray[np.float64]) -> Image:
    # Only private intermediate arrays are used as scratch space.
    np.clip(values, 0, 255, out=values)
    return np.rint(values, out=values).astype(np.uint8)


def add_gaussian_noise(image: Image, mean: float = 0.0, sigma: float = 15.0,
                       *, seed: int = 42) -> Image:
    """Return f + mean + sigma*Z for a local seeded standard normal field Z.

    Sigma is nonnegative. Clipping piles up samples at 0 and 255, so the
    observed residual near either endpoint is no longer normally distributed.
    """
    _check(image)
    mean = _number(mean, "mean")
    sigma = _number(sigma, "sigma")
    if sigma < 0:
        raise ValueError("sigma must be nonnegative")
    noise = _rng(seed).standard_normal(image.shape)
    noise *= sigma
    noise += mean
    noise += image
    return _pixels(noise)


def add_salt_and_pepper_noise(image: Image, amount: float = 0.05,
                              salt_ratio: float = 0.5, *, seed: int = 42) -> Image:
    """Overwrite a seeded permutation prefix of floor(amount*N + 0.5) pixels.

    Amount and salt_ratio lie in [0, 1]. At prefix length k the salt count
    is floor(k*salt_ratio + 0.5). Each increment assigns white, otherwise
    black. An already matching pixel is selected but does not change.
    """
    _check(image)
    amount = _number(amount, "amount", unit=True)
    salt_ratio = _number(salt_ratio, "salt_ratio", unit=True)
    rng = _rng(seed)
    count = int(amount * image.size + 0.5)
    result = image.copy(order="C")
    if count:
        indices = rng.permutation(image.size)[:count]
        cumulative = np.floor(np.arange(count + 1) * salt_ratio + 0.5)
        result.ravel()[indices] = np.diff(cumulative).astype(np.uint8) * 255
    return result


def illumination_map(shape: tuple[int, int], strength: float = 0.4, *,
                     direction: Direction = "horizontal") -> NDArray[np.float64]:
    """Build L from 1-strength to 1 across columns or down rows.

    A singleton gradient axis takes the midpoint gain. Returns a read-only
    broadcast view, so visualization does not require a dense float copy.
    """
    if not isinstance(shape, tuple) or len(shape) != 2:
        raise ValueError("shape must be a (height, width) tuple")
    h, w = (_integer(x, "dimension") for x in shape)
    if min(h, w) < 1:
        raise ValueError("dimensions must be positive")
    strength = _number(strength, "strength", unit=True)
    if not isinstance(direction, str) or direction not in ("horizontal", "vertical"):
        raise ValueError("direction must be horizontal or vertical")
    length = w if direction == "horizontal" else h
    axis = np.linspace(1 - strength, 1, length) if length > 1 else np.array([1 - strength / 2])
    return np.broadcast_to(axis if direction == "horizontal" else axis[:, None], shape)


def apply_uneven_illumination(image: Image, strength: float = 0.4, *,
                              direction: Direction = "horizontal") -> Image:
    """Return f*L for a smooth directional gain. Zero strength is identity."""
    _check(image)
    return _pixels(image * illumination_map(image.shape, strength, direction=direction))


def apply_gaussian_blur(image: Image, kernel_size: int = 11, sigma: float = 1.5) -> Image:
    """Smooth with an odd square OpenCV Gaussian and REFLECT_101 boundaries.

    Sigma controls spread in pixels. The kernel limits support, so a small
    radius truncates wider Gaussians. A one-pixel kernel preserves the input.
    """
    _check(image)
    size = _integer(kernel_size, "kernel_size")
    sigma = _number(sigma, "sigma")
    if size <= 0 or size % 2 == 0 or sigma <= 0:
        raise ValueError("kernel_size must be positive and odd; sigma must be positive")
    return _pixels(cv2.GaussianBlur(image.astype(np.float64), (size, size),
                                   sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_REFLECT_101))


def apply_low_contrast(image: Image, factor: float = 0.5) -> Image:
    """Return 128 + factor*(f-128). Zero gives uniform 128 and one is identity."""
    _check(image)
    factor = _number(factor, "factor", unit=True)
    return _pixels(128 + factor * (image.astype(np.float64) - 128))


METHODS = {
    "gaussian_noise": add_gaussian_noise,
    "salt_and_pepper": add_salt_and_pepper_noise,
    "uneven_illumination": apply_uneven_illumination,
    "gaussian_blur": apply_gaussian_blur,
    "low_contrast": apply_low_contrast,
}
STOCHASTIC = {"gaussian_noise", "salt_and_pepper"}
LEVELS = ("mild", "moderate", "severe")
# Each blur radius covers at least three standard deviations.
PRESETS = {
    "gaussian_noise": {s: dict(mean=0.0, sigma=v) for s, v in zip(LEVELS, (5, 15, 30))},
    "salt_and_pepper": {s: dict(amount=v, salt_ratio=0.5) for s, v in zip(LEVELS, (0.01, 0.05, 0.10))},
    "uneven_illumination": {s: dict(strength=v, direction="horizontal")
                            for s, v in zip(LEVELS, (0.2, 0.4, 0.6))},
    "gaussian_blur": {s: dict(kernel_size=k, sigma=v)
                      for s, (k, v) in zip(LEVELS, ((7, 0.8), (11, 1.5), (19, 3.0)))},
    "low_contrast": {s: dict(factor=v) for s, v in zip(LEVELS, (0.75, 0.5, 0.25))},
}
