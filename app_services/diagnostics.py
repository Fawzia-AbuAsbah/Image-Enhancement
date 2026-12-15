"""Session-independent FFT admission and bounded frequency display artifacts."""
from contextlib import contextmanager
import ctypes
from io import BytesIO
import platform
from threading import Lock
from time import perf_counter
from zipfile import ZipFile

import cv2
import numpy as np
import streamlit

from src import frequency_filters as ff
from .frequency import analyze_highpass, HIGHPASS_METHODS, CUTOFF, CUTOFF_UNITS
from .image_io import digest, frozen, png
from .report import as_json

_FFT = Lock()
LOW = ("ideal_lowpass", "gaussian_lowpass")


class ResourceError(RuntimeError):
    pass


def available():
    if platform.system() == "Windows":
        state = (ctypes.c_uint64 * 8)()
        state[0] = ctypes.sizeof(state)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
            return int(state[2])
    return None


@contextmanager
def admission(image):
    """Serialize FFT jobs without queuing images or sharing session data."""
    if not _FFT.acquire(blocking=False):
        raise ResourceError("Another frequency job is running. Retry when it finishes.")
    try:
        free = available()
        estimate = 192 * image.size + 64 * 1024**2
        # Leave one third for other allocations. Unknown memory gets a fixed budget.
        budget = free * 2 // 3 if free is not None else 512 * 1024**2
        if estimate > budget:
            raise ResourceError(f"FFT needs an estimated {estimate / 2**20:.0f} MiB. "
                                f"Budget {budget / 2**20:.0f} MiB. Free memory or choose a smaller source.")
        yield dict(estimated_bytes=estimate, available_bytes=free, budget_bytes=budget)
    finally:
        _FFT.release()


def _preview(array, scale=False):
    h, w = array.shape
    ratio = min(1., 960 / max(h, w))
    if ratio < 1:
        array = cv2.resize(array, (max(1, round(w*ratio)), max(1, round(h*ratio))),
                           interpolation=cv2.INTER_AREA)
    if scale:
        array = cv2.normalize(array, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    elif array.dtype != np.uint8:
        array = ff.to_uint8(array * 255)
    return png(array), list(array.shape)


def inspect_frequency(image, method, cutoff):
    if method not in LOW + HIGHPASS_METHODS:
        raise ValueError("Choose a supported frequency filter.")
    cutoff = CUTOFF.validate(cutoff)
    high = method in HIGHPASS_METHODS
    with admission(image) as memory:
        start = perf_counter()
        if high:
            result = analyze_highpass(image, cutoff, method)
            spectrum, mask, response = result.original_spectrum, result.mask, result.signed_response
        else:
            # Same primitives as apply_frequency_filter, keeping the original FFT for display.
            spectrum = ff.forward_fft(frozen(image))
            mask = ff.create_filter_mask(image.shape, cutoff, method)
            response = ff.inverse_fft(spectrum * mask).copy()
        compute_ms = (perf_counter() - start) * 1000
        files = {}
        files["spectrum_preview.png"], shape = _preview(ff.magnitude_spectrum(spectrum), True)
        files["filter_mask.png"], _ = _preview(mask)
        files["filtered_spectrum_preview.png"], _ = _preview(ff.magnitude_spectrum(spectrum * mask), True)
        del spectrum, mask
        output = result.visualization if high else ff.to_uint8(response)
        files["visualization.png"], _ = _preview(output)
        config = dict(
            schema_version=1, algorithm=method, filter_type="highpass" if high else "lowpass",
            cutoff=cutoff, cutoff_units=CUTOFF_UNITS, input_sha256=digest(image),
            shape=list(image.shape), preview_shape=shape, compute_ms=compute_ms, memory=memory,
            response_range=[float(response.min()), float(response.max())],
            normalization=("Signed response: zero maps to 128, scale by peak absolute value "
                           "to +/-127. Below 1e-10 the display is neutral."
                           if high else "Round to nearest, clip to 0 through 255."),
            versions=dict(python=platform.python_version(), numpy=np.__version__,
                          opencv=cv2.__version__, streamlit=streamlit.__version__))
        if high:
            # Locate the strongest sample without allocating another full page.
            index = response.argmax() if response.max() >= -response.min() else response.argmin()
            y, x = divmod(int(index), response.shape[1])
            top, left = max(0, y-2), max(0, x-2)
            config["sample_origin"] = [top, left]
            config["signed_samples"] = response[top:top+5, left:left+5].tolist()
        return config, files


def diagnostic_zip(image, config, files):
    if digest(image) != config["input_sha256"]:
        raise ValueError("Source changed. Run the frequency analysis again.")
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        z.writestr("input.png", png(image))
        z.writestr("diagnostic_config.json", as_json(config))
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr("README.txt", (
            "DocuRestore frequency diagnostics v1. Shapes are [height, width]. "
            "Load input.png as grayscale and call app_services.diagnostics.inspect_frequency "
            "with algorithm and cutoff from diagnostic_config.json using the pinned environment. "
            "Input hash covers Python str(shape) and C-order bytes. "
            "Previews use area resampling up to 960 px per side. Spectra are centered "
            "log(1 + magnitude), individually min-max scaled. Mask gain 0..1 maps to 0..255. "
            "The visualization is a display preview. A normalized high-pass PNG cannot "
            "recover signed values and is not a restored image. No raw spectra or scores."))
    return buffer.getvalue()
