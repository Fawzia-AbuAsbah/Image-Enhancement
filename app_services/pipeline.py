"""Registry and bounded, single-run pipelines. No Streamlit dependency."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import partial
from math import isfinite
from time import perf_counter_ns
from types import MappingProxyType
from typing import Callable
import numpy as np
import spatial_filters as sf
from src.intensity import gamma_correction, contrast_stretching
from src.histogram import histogram_equalization
from src.frequency_filters import frequency_filter
from .image_io import frozen
from .parameters import ParameterSpec, bind_parameters
from .frequency import CUTOFF

MAX_STAGES = 4
SIZES = (3, 5, 7)
KERNEL = ParameterSpec("kernel_size", int, default=3, choices=SIZES,
                       description="Spatial neighborhood width in pixels.")
SIGMA = ParameterSpec("sigma", float, default=0.0, minimum=0,
                      description="Gaussian spread; zero selects automatic weights.")


@dataclass(frozen=True)
class Algorithm:
    name: str
    description: str
    border: str
    apply: Callable
    parameters: tuple = ("kernel_size",)
    available: bool = True
    parameter_specs: tuple[ParameterSpec, ...] | None = field(default=None, kw_only=True)

    def __post_init__(self):
        names = tuple(self.parameters)
        if self.parameter_specs is None:
            # Compatibility for the original spatial-only constructor.
            known = {"kernel_size": KERNEL, "sigma": SIGMA}
            if any(name not in known for name in names):
                raise ValueError("Supply specifications for non-spatial parameters.")
            specs = tuple(known[name] for name in names)
        else:
            specs = tuple(self.parameter_specs)
            if any(not isinstance(spec, ParameterSpec) for spec in specs):
                raise TypeError("Use ParameterSpec entries.")
            declared = tuple(spec.name for spec in specs)
            if names != ("kernel_size",) and names != declared:
                raise ValueError("Parameter names do not match their specifications.")
            names = declared
        if len(set(names)) != len(names):
            raise ValueError("Parameter names must be unique.")
        object.__setattr__(self, "parameters", names)
        object.__setattr__(self, "parameter_specs", specs)

    def validate_parameters(self, parameters: Mapping | None = None) -> dict:
        return bind_parameters(self.parameter_specs, parameters)


REGISTRY = {
    "median": Algorithm("Median", "Reject isolated impulses by local rank.", "Replicate", sf.median_filter,
                        parameter_specs=(KERNEL,)),
    "mean": Algorithm("Mean", "Average all neighboring intensities equally.", "Reflect101", sf.mean_filter,
                      parameter_specs=(KERNEL,)),
    "gaussian": Algorithm("Gaussian", "Give central pixels more weight.", "Reflect101",
                          sf.gaussian_filter, ("kernel_size", "sigma"), parameter_specs=(KERNEL, SIGMA)),
    "numpy_mean": Algorithm("Mean · NumPy", "From scratch, checked against OpenCV.",
                            "Reflect101", sf.mean_filter_from_scratch, parameter_specs=(KERNEL,)),
    "gamma": Algorithm("Gamma correction", "Power-law intensity adjustment; gamma below one brightens.",
                       "Not applicable", gamma_correction,
                       parameter_specs=(ParameterSpec("gamma", float, default=1.0, minimum=0,
                                                      exclusive_minimum=True,
                                                      description="Positive power-law exponent."),)),
    "contrast_stretching": Algorithm("Contrast stretching", "Stretch the image's intensity range to 0–255.",
                                     "Not applicable", contrast_stretching, parameter_specs=()),
    "histogram_equalization": Algorithm("Histogram equalization · NumPy", "Equalize using the original NumPy histogram/CDF mapping.",
                                       "Not applicable", histogram_equalization, parameter_specs=()),
    "ideal_lowpass": Algorithm("Ideal low-pass", "Retain centered frequencies within the cutoff radius.",
                               "Periodic FFT", partial(frequency_filter, filter_type="ideal_lowpass"),
                               parameter_specs=(CUTOFF,)),
    "gaussian_lowpass": Algorithm("Gaussian low-pass", "Smooth attenuation by centered FFT-bin distance.",
                                  "Periodic FFT", partial(frequency_filter, filter_type="gaussian_lowpass"),
                                  parameter_specs=(CUTOFF,)),
}


@dataclass(frozen=True)
class Stage:
    uid: str
    method: str
    kernel_size: int = 3
    sigma: float = 0.0
    parameters: Mapping | None = field(default=None, kw_only=True, repr=False, hash=False)

    def __post_init__(self):
        if self.parameters is not None:
            if self.method not in REGISTRY or not REGISTRY[self.method].available:
                raise ValueError("Algorithm unavailable.")
            values = REGISTRY[self.method].validate_parameters(self.parameters)
            # Explicit mappings must not silently override contradictory legacy args.
            if (type(self.kernel_size) is not int or type(self.sigma) not in (float, int)
                    or (self.kernel_size != 3 and self.kernel_size != values.get("kernel_size", 3))
                    or (self.sigma != 0 and self.sigma != values.get("sigma", 0.0))):
                raise ValueError("Conflicting legacy and explicit parameters.")
            object.__setattr__(self, "kernel_size", values.get("kernel_size", 3))
            object.__setattr__(self, "sigma", values.get("sigma", 0.0))
            object.__setattr__(self, "parameters", MappingProxyType(values))

    def params(self):
        if self.method not in REGISTRY or not REGISTRY[self.method].available:
            raise ValueError("Algorithm unavailable.")
        if self.parameters is not None:
            return REGISTRY[self.method].validate_parameters(self.parameters)
        if type(self.kernel_size) is not int or self.kernel_size not in SIZES:
            raise ValueError("Choose a kernel of 3, 5 or 7.")
        if type(self.sigma) not in (float, int) or not isfinite(self.sigma) or self.sigma < 0:
            raise ValueError("Use zero for automatic sigma or a finite positive sigma.")
        if self.method != "gaussian" and self.sigma:
            raise ValueError("Only Gaussian accepts sigma.")
        parameters = {k: getattr(self, k) for k in REGISTRY[self.method].parameters}
        REGISTRY[self.method].validate_parameters(parameters)
        return parameters  # Preserve legacy scalar types and export JSON values.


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
