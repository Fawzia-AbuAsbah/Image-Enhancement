"""Full-reference metrics for aligned grayscale documents and callable latency.

Matching shapes cannot establish correspondence. Callers must supply the
same page, geometry and sampling grid. No implicit alignment or rescaling.
"""
import math
import statistics
from numbers import Integral, Real
from time import perf_counter_ns
from typing import Any, Callable, NamedTuple, TypeVar

import cv2
import numpy as np
from numpy.typing import NDArray
from skimage.metrics import structural_similarity

Image = NDArray[np.uint8]
Mask = NDArray[np.bool_]
Record = dict[str, float | int | str | None]
T = TypeVar("T")


def _image(a: Image, name: str) -> None:
    if not isinstance(a, np.ndarray) or a.dtype != np.uint8:
        raise TypeError(f"{name} must be a uint8 NumPy array")
    if a.ndim != 2 or not a.size:
        raise ValueError(f"{name} must be a nonempty 2D grayscale image")


def _pair(original: Image, processed: Image) -> None:
    _image(original, "original")
    _image(processed, "processed")
    if original.shape != processed.shape:
        raise ValueError("aligned images must have identical shapes")


def _integer(value: int, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return int(value)


def calculate_mse(original: Image, processed: Image) -> float:
    """Mean squared intensity error. Cast both operands before subtraction."""
    _pair(original, processed)
    error = original.astype(np.float64)
    error -= processed.astype(np.float64)
    return float(np.square(error, out=error).mean())


def _psnr(mse: float) -> float:
    return math.inf if mse == 0 else 10 * math.log10(255**2 / mse)


def calculate_psnr(original: Image, processed: Image) -> float:
    """PSNR in dB at fixed peak 255. Exact identity returns positive infinity."""
    return _psnr(calculate_mse(original, processed))


def calculate_ssim(original: Image, processed: Image, *, win_size: int = 7) -> float:
    """Uniform-window SSIM with sample covariance and a valid-center mean.

    The window never shrinks automatically. A smaller explicit odd size (>=3)
    is for diagnostics only. Negative structural similarity is preserved.
    """
    _pair(original, processed)
    size = _integer(win_size, "win_size", 3)
    if size % 2 == 0 or size > min(original.shape):
        raise ValueError("win_size must be odd and fit both image dimensions")
    return float(structural_similarity(
        original, processed, data_range=255, channel_axis=None,
        gaussian_weights=False, win_size=size, use_sample_covariance=True,
        K1=0.01, K2=0.03,
    ))


def sobel_edges(image: Image, *, threshold: float = 50.0) -> Mask:
    """Threshold raw 3x3 Sobel magnitude at or above a positive fixed cutoff."""
    _image(image, "image")
    if isinstance(threshold, bool) or not isinstance(threshold, Real):
        raise TypeError("threshold must be a real number")
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be finite and positive")
    values = image.astype(np.float64)
    dx = cv2.Sobel(values, cv2.CV_64F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    dy = cv2.Sobel(values, cv2.CV_64F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    return np.hypot(dx, dy, out=dx) >= threshold


def compare_edge_maps(reference: Mask, processed: Mask, *, tolerance: int = 1) -> Record:
    """Compare two binary maps exactly or within a 3x3 square, many-to-many.

    Both empty: unavailable. One empty: all overlap scores zero by convention.
    Separate directional counts prevent assuming one-to-one correspondence.
    """
    radius = _integer(tolerance, "tolerance", 0)
    if radius > 1:
        raise ValueError("tolerance must be 0 or 1")
    for mask in (reference, processed):
        if not isinstance(mask, np.ndarray) or mask.dtype != np.bool_:
            raise TypeError("edge maps must be boolean NumPy arrays")
        if mask.ndim != 2 or not mask.size:
            raise ValueError("edge maps must be nonempty and 2D")
    if reference.shape != processed.shape:
        raise ValueError("edge maps must have identical shapes")

    def hits(points: Mask, target: Mask) -> int:
        if radius:
            target = cv2.dilate(target.astype(np.uint8), np.ones((3, 3), np.uint8),
                                borderType=cv2.BORDER_CONSTANT, borderValue=0)
        return int(np.count_nonzero(points & target))

    nr, npix = int(reference.sum()), int(processed.sum())
    mp, mr = hits(processed, reference), hits(reference, processed)
    if nr and npix:
        status = "ok"
        precision, recall = mp / npix, mr / nr
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    elif nr or npix:
        status = "processed_empty" if nr else "reference_empty"
        precision = recall = f1 = 0.0
    else:
        status = "both_empty"
        precision = recall = f1 = None
    return dict(edge_precision=precision, edge_recall=recall, edge_f1=f1,
                reference_edge_count=nr, processed_edge_count=npix,
                matched_processed_count=mp, matched_reference_count=mr,
                edge_status=status, edge_tolerance=radius)


def calculate_edge_metrics(original: Image, processed: Image, *,
                           threshold: float = 50.0, tolerance: int = 1) -> Record:
    """Supplementary pixel overlap, not OCR accuracy or semantic readability."""
    _pair(original, processed)
    scores = compare_edge_maps(sobel_edges(original, threshold=threshold),
                               sobel_edges(processed, threshold=threshold),
                               tolerance=tolerance)
    scores["edge_threshold"] = float(threshold)
    return scores


def evaluate_image(original: Image | None, processed: Image) -> Record:
    """Return flat full-precision scores. None explicitly means no reference."""
    if original is None:
        _image(processed, "processed")
        return dict(reference_status="unavailable", mse=None, psnr=None, ssim=None)
    mse = calculate_mse(original, processed)
    return dict(reference_status="available", mse=mse, psnr=_psnr(mse),
                ssim=calculate_ssim(original, processed))


def json_ready(scores: Record) -> Record:
    """Copy a flat record for strict JSON. Exact PSNR becomes the string 'inf'."""
    return {key: "inf" if value == math.inf else value for key, value in scores.items()}


class RuntimeResult[T](NamedTuple):
    """Last callable output plus all measured latencies and population statistics."""
    result: T
    durations_ms: tuple[float, ...]
    median_ms: float
    mean_ms: float
    min_ms: float
    max_ms: float
    std_ms: float


def measure_runtime(function: Callable[..., T], *args: Any, warmup: int = 1,
                    repetitions: int = 5, **kwargs: Any) -> RuntimeResult[T]:
    """Time only synchronous callable execution in ms, without overhead subtraction.

    Arguments are reused. Include I/O or scoring only if deliberately timed.
    Earlier outputs are released outside the timing interval. Errors propagate.
    """
    if not callable(function):
        raise TypeError("function must be callable")
    warmup = _integer(warmup, "warmup", 0)
    repetitions = _integer(repetitions, "repetitions", 1)
    for _ in range(warmup):
        function(*args, **kwargs)
    times = []
    for i in range(repetitions):
        start = perf_counter_ns()
        result = function(*args, **kwargs)
        end = perf_counter_ns()
        times.append((end - start) / 1_000_000)
        if i + 1 < repetitions:
            del result
    return RuntimeResult(result, tuple(times), statistics.median(times),
                         statistics.fmean(times), min(times), max(times),
                         statistics.pstdev(times))
