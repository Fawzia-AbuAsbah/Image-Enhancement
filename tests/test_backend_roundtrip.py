"""Cross-service regression checks. No dataset generation or UI imports."""
import csv
from dataclasses import replace
from functools import partial
import hashlib
from io import BytesIO, StringIO
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image
import pytest

import evaluation as ev
import spatial_filters as sf
from app_services import frequency, image_io, pipeline as p, report
from src import frequency_filters as ff, histogram, intensity


DIRECT = {
    "mean": sf.mean_filter, "median": sf.median_filter,
    "numpy_mean": sf.mean_filter_from_scratch, "gaussian": sf.gaussian_filter,
    "gamma": intensity.gamma_correction,
    "contrast_stretching": intensity.contrast_stretching,
    "histogram_equalization": histogram.histogram_equalization,
    "ideal_lowpass": partial(ff.frequency_filter, filter_type="ideal_lowpass"),
    "gaussian_lowpass": partial(ff.frequency_filter, filter_type="gaussian_lowpass"),
}
CASES = {
    "A": [("median", {"kernel_size": 5}), ("gamma", {"gamma": .7}),
          ("histogram_equalization", {})],
    "B": [("contrast_stretching", {}), ("gaussian", {"kernel_size": 7, "sigma": 1.2})],
    "C": [("gaussian_lowpass", {"cutoff": 40.}), ("gamma", {"gamma": 1.4})],
    "D": [("gamma", {"gamma": .8}), ("ideal_lowpass", {"cutoff": 80.}),
          ("contrast_stretching", {})],
    "E": [("numpy_mean", {"kernel_size": 5}), ("histogram_equalization", {}),
          ("gaussian_lowpass", {"cutoff": 4.})],
    "F": [("mean", {"kernel_size": 3}), ("gamma", {"gamma": 2.}),
          ("mean", {"kernel_size": 7}), ("ideal_lowpass", {"cutoff": 3.})],
}


def sample():
    data = np.random.default_rng(31).integers(0, 256, (32, 47), dtype=np.uint8)
    view = data[::-1, ::2]
    view.flags.writeable = False
    return view


def checked(image, stages, specs):
    before = image.copy()
    result = p.run(image, stages)
    assert not result.error and result.stages == tuple(stages)
    assert result.total_ms == sum(result.timings)
    np.testing.assert_array_equal(result.original, before, strict=True)
    current = before
    for stage, (method, kw), out, ms in zip(
            stages, specs, result.images, result.timings, strict=True):
        assert (stage.method, stage.params()) == (method, kw)
        assert np.isfinite(ms) and ms >= 0
        current = DIRECT[method](current, **kw)
        assert out.shape == image.shape and out.dtype == np.uint8
        assert not out.flags.writeable and not np.shares_memory(out, image)
        np.testing.assert_array_equal(out, current, strict=True)
    np.testing.assert_array_equal(result.final, current, strict=True)
    np.testing.assert_array_equal(image, before, strict=True)
    return result


def execute(image, specs):
    stages = [p.Stage(str(i), name, parameters=params)
              for i, (name, params) in enumerate(specs)]
    return checked(image, stages, specs)


def pixel_hash(a):
    return hashlib.sha256(str(a.shape).encode() + a.tobytes()).hexdigest()


def roundtrip(result, ref=None, include=False):
    scores = report.evaluate(result, ref)
    payload = report.bundle(result, scores, ref, include)["processing.zip"]
    with ZipFile(BytesIO(payload)) as z:
        assert z.testzip() is None and z.read("README.txt")

        def load(name):
            return json.loads(z.read(name), parse_constant=pytest.fail)

        def raster(name):
            return image_io.decode(z.read(name), name).image

        config = load("pipeline_config.json")
        assert load("metrics.json") == {k: ev.json_ready(v) for k, v in scores.items()}
        assert ("reference.png" in z.namelist()) == (include and ref is not None)
        if include and ref is not None:
            np.testing.assert_array_equal(raster("reference.png"), ref)
        x = raster("input.png")
        assert config["input_sha256"] == pixel_hash(x) == pixel_hash(result.original)
        assert config["shape"] == list(x.shape) and config["dtype"] == "uint8"
        stages = [p.Stage(s["id"], s["algorithm"], parameters=s["parameters"])
                  for s in config["stages"]]
        replay = p.run(x, stages)
        assert not replay.error
        log = csv.DictReader(StringIO(z.read("processing_log.csv").decode()))
        rows = zip(log, config["stages"], result.stages, result.images,
                   replay.images, result.timings, strict=True)
        for i, (row, meta, stage, expected, actual, ms) in enumerate(rows, 1):
            assert row == dict(stage=str(i), method=stage.method, single_run_ms=str(ms))
            assert meta == dict(id=stage.uid, algorithm=stage.method, parameters=stage.params(),
                                boundary=p.REGISTRY[stage.method].border,
                                output_sha256=pixel_hash(expected))
            np.testing.assert_array_equal(actual, expected, strict=True)
            np.testing.assert_array_equal(raster(f"intermediate/stage_{i:02}.png"), expected)
        np.testing.assert_array_equal(raster("final.png"), replay.final)
        np.testing.assert_array_equal(replay.final, result.final)
    return payload


@pytest.mark.parametrize("case", CASES)
def test_mixed_export_and_rebuild(case):
    roundtrip(execute(sample(), CASES[case]))


def test_defaults_and_legacy_export():
    assert set(p.REGISTRY) == set(DIRECT)
    for name in DIRECT:
        if name.endswith("_lowpass"):
            with pytest.raises(ValueError, match="Missing required"):
                p.Stage("s", name, parameters={})
            continue
        params = {}
        if name in ("mean", "median", "numpy_mean", "gaussian"):
            params["kernel_size"] = 3
        if name == "gaussian":
            params["sigma"] = 0.
        if name == "gamma":
            params["gamma"] = 1.
        checked(sample(), [p.Stage("s", name, parameters={})], [(name, params)])
    roundtrip(checked(sample(), [p.Stage("legacy", "gaussian", 5, 1)],
                      [("gaussian", {"kernel_size": 5, "sigma": 1})]))


def test_order_and_parameter_snapshot():
    x = np.zeros((11, 11), np.uint8)
    x[5, 5] = 255
    pair = CASES["F"][:2]
    assert not np.array_equal(execute(x, pair).final, execute(x, pair[::-1]).final)
    original = {"gamma": .5}
    stage = p.Stage("g", "gamma", parameters=original)
    original["gamma"] = 2.
    assert stage.params() == {"gamma": .5}
    with pytest.raises(TypeError):
        stage.parameters["gamma"] = 3.
    for stages in ([], [stage, stage], [replace(stage, uid=str(i)) for i in range(5)]):
        with pytest.raises(ValueError):
            p.run(x, stages)


def test_failure_after_completed_run(monkeypatch):
    x = sample()
    good = execute(x, CASES["A"])
    saved = good.final.copy()
    monkeypatch.setitem(p.REGISTRY, "gamma", replace(
        p.REGISTRY["gamma"], apply=lambda image, gamma: image.astype(float)))
    failed = p.run(x, good.stages)
    assert "Stage 2 failed" in failed.error and failed.final is None
    assert len(failed.images) == len(failed.timings) == 1
    np.testing.assert_array_equal(failed.images[0], good.images[0])
    np.testing.assert_array_equal(saved, good.final)
    with pytest.raises(ValueError):
        report.bundle(failed, report.evaluate(good, None))


@pytest.mark.parametrize("mode,fmt", [("L", "PNG"), ("RGB", "BMP"), ("RGBA", "PNG"),
                                     ("RGB", "TIFF")])
def test_upload_through_pipeline(mode, fmt):
    src = Image.fromarray(sample()).convert(mode)
    expected = sample().copy()
    if mode == "RGBA":
        src.putpixel((0, 0), (0, 0, 0, 0))
        expected[0, 0] = 255
    stream = BytesIO()
    src.save(stream, format=fmt)
    document = image_io.decode(stream.getvalue(), "upload." + fmt.lower())
    np.testing.assert_array_equal(document.image, expected)
    execute(document.image, CASES["B"])


def test_aligned_scores_and_exports():
    ref = np.zeros((32, 32), np.uint8)
    ref[:, 12:] = 255
    x = np.roll(ref, 1, axis=1)
    result = execute(x, CASES["B"])
    metrics = report.evaluate(result, ref)
    for key, a in (("input", x), ("final", result.final)):
        m = metrics[key]
        assert m["mse"] == ev.calculate_mse(ref, a)
        assert m["psnr"] == ev.calculate_psnr(ref, a)
        assert m["ssim"] == ev.calculate_ssim(ref, a)
        for t, field in enumerate(("exact", "tolerant")):
            assert m[field] == ev.calculate_edge_metrics(ref, a, tolerance=t)["edge_f1"]
    assert metrics["input"]["exact"] != metrics["input"]["tolerant"]
    for include in (False, True):
        roundtrip(result, ref, include)
    with pytest.raises(ValueError, match="dimensions"):
        report.evaluate(result, ref[:-1])
    tiny = sample()[:5]
    identity = execute(tiny, [("gamma", {"gamma": 1.})])
    np.testing.assert_array_equal(identity.final, tiny)
    scores = report.evaluate(identity, tiny)["final"]
    assert scores["ssim"] is None and scores["psnr"] == np.inf
    assert report.evaluate(identity, None)["final"]["psnr"] is None
    roundtrip(identity, tiny, True)


@pytest.mark.parametrize("name", frequency.HIGHPASS_METHODS)
def test_diagnostic_artifacts(name):
    x = sample()
    before = x.copy()
    d = frequency.analyze_highpass(x, 3, name)
    raw, mask, filtered = ff.apply_frequency_filter(x, 3., name)
    centered = np.fft.fftshift(np.fft.fft2(x.astype(float)))
    for actual, expected in ((d.original_spectrum, centered), (d.mask, mask),
                             (d.original_log_magnitude, np.log1p(abs(centered))),
                             (d.filtered_spectrum, filtered), (d.signed_response, raw),
                             (d.filtered_log_magnitude, np.log1p(abs(filtered))),
                             (d.visualization, ff.highpass_visualization(raw))):
        assert not actual.flags.writeable and np.isfinite(actual).all()
        np.testing.assert_array_equal(actual, expected, strict=True)
    assert raw.min() < 0 < raw.max()
    assert np.isfinite(d.runtime_ms) and d.runtime_ms >= 0 and d.retained_bytes == 32*x.size
    with pytest.raises(ValueError):
        p.Stage("d", name, parameters={"cutoff": 3})
    np.testing.assert_array_equal(x, before)
