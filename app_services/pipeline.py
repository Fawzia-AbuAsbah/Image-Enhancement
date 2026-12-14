"""Registry and bounded, single-run pipelines. No Streamlit dependency."""
from dataclasses import dataclass
from math import isfinite
from time import perf_counter_ns
from typing import Callable
import numpy as np
import spatial_filters as sf
from .image_io import frozen

MAX_STAGES = 4
SIZES = (3, 5, 7)


@dataclass(frozen=True)
class Algorithm:
    name: str
    description: str
    border: str
    apply: Callable
    parameters: tuple = ("kernel_size",)
    available: bool = True


REGISTRY = {
    "median": Algorithm("Median", "Reject isolated impulses by local rank.", "Replicate", sf.median_filter),
    "mean": Algorithm("Mean", "Average all neighboring intensities equally.", "Reflect101", sf.mean_filter),
    "gaussian": Algorithm("Gaussian", "Give central pixels more weight.", "Reflect101",
                          sf.gaussian_filter, ("kernel_size", "sigma")),
    "numpy_mean": Algorithm("Mean · NumPy", "From scratch, checked against OpenCV.",
                            "Reflect101", sf.mean_filter_from_scratch),
}


@dataclass(frozen=True)
class Stage:
    uid: str
    method: str
    kernel_size: int = 3
    sigma: float = 0.0

    def params(self):
        if self.method not in REGISTRY or not REGISTRY[self.method].available:
            raise ValueError("Algorithm unavailable.")
        if type(self.kernel_size) is not int or self.kernel_size not in SIZES:
            raise ValueError("Choose a kernel of 3, 5 or 7.")
        if type(self.sigma) not in (float, int) or not isfinite(self.sigma) or self.sigma < 0:
            raise ValueError("Use zero for automatic sigma or a finite positive sigma.")
        if self.method != "gaussian" and self.sigma:
            raise ValueError("Only Gaussian accepts sigma.")
        return {k: getattr(self, k) for k in REGISTRY[self.method].parameters}


@dataclass(frozen=True, eq=False)
class Result:
    original: np.ndarray
    stages: tuple
    images: tuple
    timings: tuple
    error: str = ""

    @property
    def final(self):
        return None if self.error else self.images[-1]

    @property
    def total_ms(self):
        return sum(self.timings)


def run(image, stages):
    original = current = frozen(image)
    stages = tuple(stages)
    if not 1 <= len(stages) <= MAX_STAGES:
        raise ValueError("Add one to four stages before running.")
    if any(not s.uid for s in stages) or len({s.uid for s in stages}) != len(stages):
        raise ValueError("Use unique stage IDs.")
    args = [s.params() for s in stages]
    images, times = [], []
    for i, (stage, params) in enumerate(zip(stages, args)):
        try:
            fn = REGISTRY[stage.method].apply
            start = perf_counter_ns()
            result = fn(current, **params)
            elapsed = (perf_counter_ns()-start)/1e6
            current = frozen(result)
            del result
            if current.shape != original.shape:
                raise ValueError("Shape changed")
        except Exception:
            return Result(original, stages, tuple(images), tuple(times),
                          f"Stage {i+1} failed. Check its settings. No final output.")
        images.append(current)
        times.append(elapsed)
    return Result(original, stages, tuple(images), tuple(times))
