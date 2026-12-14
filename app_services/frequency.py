"""Frequency diagnostics are numerical analysis, not restoration pipeline results."""
from dataclasses import dataclass
from time import perf_counter_ns

import numpy as np
from src import frequency_filters as ff
from .image_io import frozen
from .parameters import ParameterSpec

CUTOFF = ParameterSpec("cutoff", float, minimum=0, exclusive_minimum=True,
                       description="Positive Euclidean distance from centered DC in FFT bins.")
HIGHPASS_METHODS = ("ideal_highpass", "gaussian_highpass")
CUTOFF_UNITS = "FFT-bin distance"


def _readonly(array):
    array.flags.writeable = False
    return array


@dataclass(frozen=True, eq=False)
class HighpassDiagnostic:
    filter_type: str
    cutoff: float
    original_spectrum: np.ndarray
    mask: np.ndarray
    signed_response: np.ndarray
    runtime_ms: float
    cutoff_units: str = CUTOFF_UNITS

    @property
    def original_log_magnitude(self):
        return _readonly(ff.magnitude_spectrum(self.original_spectrum))

    @property
    def filtered_spectrum(self):
        # Recompute a multiplication, not an FFT; avoid retaining a second complex array.
        return _readonly(self.original_spectrum * self.mask)

    @property
    def filtered_log_magnitude(self):
        return _readonly(ff.magnitude_spectrum(self.filtered_spectrum))

    @property
    def visualization(self):
        """Display only: zero response is 128, scaled by this response's max absolute value."""
        return _readonly(ff.highpass_visualization(self.signed_response))

    @property
    def retained_bytes(self):
        return sum(array.nbytes for array in
                   (self.original_spectrum, self.mask, self.signed_response))


def analyze_highpass(image, cutoff, filter_type) -> HighpassDiagnostic:
    """Compute one centered FFT and a signed response within existing app image limits.

    Retain 32 bytes/pixel: complex128 original spectrum plus float64 mask and
    owned real response. Derived spectra/display arrays are fresh, lazy, and
    uncached. Timing excludes input copying and lazy artifacts; no metrics or
    restoration-image export are performed.
    """
    if not isinstance(filter_type, str) or filter_type not in HIGHPASS_METHODS:
        raise ValueError("Choose ideal_highpass or gaussian_highpass for diagnostics.")
    cutoff = CUTOFF.validate(cutoff)
    image = frozen(image)  # Existing app limits, not a change to the mathematical API.
    start = perf_counter_ns()
    original = ff.forward_fft(image)
    mask = ff.create_filter_mask(image.shape, cutoff, filter_type)
    filtered = original * mask
    # inverse_fft returns a real view backed by a complex array. Own only its
    # real values so the imaginary allocation is not retained by the result.
    response = np.array(ff.inverse_fft(filtered), dtype=np.float64, copy=True, order="C")
    elapsed = (perf_counter_ns() - start) / 1e6
    return HighpassDiagnostic(filter_type, cutoff, _readonly(original), _readonly(mask),
                              _readonly(response), elapsed)
