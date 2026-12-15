"""Synthetic backend/UI integration; real development smoke checks are separate."""
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from app_services import pipeline as p, report
from app_services.image_io import Document, decode
from src import histogram as hi, intensity as it
from ui import components, pages, workspaces


NEW_METHODS = ("gamma", "contrast_stretching", "histogram_equalization")
SPATIAL = ("median", "mean", "gaussian", "numpy_mean")


@pytest.fixture(params=["black", "gray", "white", "pixel", "ramp", "edge", "dark", "low_contrast", "noise", "strided"])
def source(request):
    image = np.arange(117, dtype=np.uint8).reshape(9, 13)
    kind = request.param
    if kind in ("black", "gray", "white"):
        image = np.full((9, 13), {"black": 0, "gray": 128, "white": 255}[kind], np.uint8)
    elif kind == "pixel":
        image = np.array([[127]], np.uint8)
    elif kind == "edge":
        image = np.where(image > 60, 255, 0).astype(np.uint8)
    elif kind == "dark":
        image = image // 5
    elif kind == "low_contrast":
        image = np.linspace(85, 135, 117).reshape(9, 13).astype(np.uint8)
    elif kind == "noise":
        image = np.random.default_rng(42).integers(0, 256, (9, 13), dtype=np.uint8)
    elif kind == "strided":
        image = np.arange(234, dtype=np.uint8).reshape(9, 26)[::-1, ::2]
    image.flags.writeable = False
    return image


def test_registry_identity_and_schemas():
    assert tuple(p.REGISTRY) == SPATIAL + NEW_METHODS + ("ideal_lowpass", "gaussian_lowpass")
    assert p.REGISTRY["gamma"].apply is it.gamma_correction
    assert p.REGISTRY["contrast_stretching"].apply is it.contrast_stretching
    assert p.REGISTRY["histogram_equalization"].apply is hi.histogram_equalization
    gamma, = p.REGISTRY["gamma"].parameter_specs
    assert gamma.name == "gamma" and gamma.default == 1.0
    assert gamma.minimum == 0 and gamma.exclusive_minimum and gamma.maximum is None
    for method in NEW_METHODS[1:]:
        assert p.REGISTRY[method].parameters == p.REGISTRY[method].parameter_specs == ()
        assert p.Stage("a", method, parameters={}).params() == {}


@pytest.mark.parametrize("method,parameters,fn", [
    ("gamma", {"gamma": .5}, lambda x: it.gamma_correction(x, .5)),
    ("gamma", {"gamma": 1.}, it.gamma_correction),
    ("gamma", {"gamma": 2.}, lambda x: it.gamma_correction(x, 2.)),
    ("contrast_stretching", {}, it.contrast_stretching),
    ("histogram_equalization", {}, hi.histogram_equalization),
])
def test_direct_and_pipeline_outputs_match_exactly(source, method, parameters, fn):
    before = source.copy()
    result = p.run(source, [p.Stage("a", method, parameters=parameters)])
    assert not result.error
    expected = fn(source)
    np.testing.assert_array_equal(result.final, expected, strict=True)
    assert result.final.shape == source.shape and result.final.dtype == np.uint8
    assert not result.final.flags.writeable and not result.original.flags.writeable
    assert not np.shares_memory(result.original, source)
    assert not np.shares_memory(result.final, source)
    np.testing.assert_array_equal(source, before)
    assert len(result.timings) == 1 and result.timings[0] >= 0


def test_gamma_direction_and_default():
    image = np.array([[0, 16, 64, 128, 192, 255]], np.uint8)
    bright = p.run(image, [p.Stage("a", "gamma", parameters={"gamma": .5})]).final
    dark = p.run(image, [p.Stage("a", "gamma", parameters={"gamma": 2})]).final
    assert np.all(bright >= image) and np.any(bright > image)
    assert np.all(dark <= image) and np.any(dark < image)
    default = p.Stage("a", "gamma", parameters={})
    assert default.params() == {"gamma": 1.}
    np.testing.assert_array_equal(p.run(image, [default]).final, image)


@pytest.mark.parametrize("gamma", [0, -1, np.nan, np.inf, -np.inf])
def test_invalid_gamma_values(gamma):
    with pytest.raises(ValueError):
        p.Stage("a", "gamma", parameters={"gamma": gamma})


@pytest.mark.parametrize("gamma", [True, False, np.bool_(True), "0.5", 1j, [1], np.array(1.), np.array([1.])])
def test_invalid_gamma_types(gamma):
    with pytest.raises(TypeError):
        p.Stage("a", "gamma", parameters={"gamma": gamma})


@pytest.mark.parametrize("gamma", [np.int64(1), np.float32(.5), np.float64(2.)])
def test_numpy_gamma_scalars(gamma):
    stage = p.Stage("a", "gamma", parameters={"gamma": gamma})
    image = np.arange(35, dtype=np.uint8).reshape(5, 7)
    assert type(stage.params()["gamma"]) is float
    np.testing.assert_array_equal(p.run(image, [stage]).final,
                                  it.gamma_correction(image, float(gamma)))


@pytest.mark.parametrize("method", NEW_METHODS)
@pytest.mark.parametrize("key", ["kernel_size", "sigma", "unexpected"])
def test_unrelated_parameters_are_rejected(method, key):
    with pytest.raises(ValueError, match="Unknown parameters"):
        p.Stage("a", method, parameters={key: 3})


@pytest.mark.parametrize("method", NEW_METHODS[1:])
def test_parameterless_dispatch_passes_no_dummy_kwargs(monkeypatch, method):
    calls = []
    actual = p.REGISTRY[method].apply
    def spy(image):
        calls.append(image.shape)
        return actual(image)
    monkeypatch.setitem(p.REGISTRY, method, replace(p.REGISTRY[method], apply=spy))
    result = p.run(np.ones((3, 5), np.uint8), [p.Stage("a", method, parameters={})])
    assert not result.error and calls == [(3, 5)]


@pytest.mark.parametrize("value", [0, 128, 255])
@pytest.mark.parametrize("method", NEW_METHODS[1:])
def test_parameterless_constant_images_are_preserved(value, method):
    image = np.full((5, 9), value, np.uint8)
    np.testing.assert_array_equal(p.run(image, [p.Stage("a", method, parameters={})]).final, image)


def test_histogram_production_uses_numpy_helpers_not_opencv(monkeypatch):
    image = np.array([[50, 50, 100, 100], [50, 100, 100, 150],
                      [100, 150, 150, 200], [150, 200, 200, 200]], np.uint8)
    expected = hi.histogram_equalization(image)
    calls = []
    original = hi.calculate_cdf
    def cdf(pdf):
        calls.append(pdf.copy())
        return original(pdf)
    def forbidden(*args):
        pytest.fail("Production histogram equalization must not call OpenCV equalizeHist")
    monkeypatch.setattr(cv2, "equalizeHist", forbidden)
    monkeypatch.setattr(hi, "calculate_cdf", cdf)
    actual = p.run(image, [p.Stage("a", "histogram_equalization", parameters={})])
    assert not actual.error and len(calls) == 1
    np.testing.assert_array_equal(actual.final, expected)


def test_numpy_histogram_comparison_with_opencv(source):
    result = p.run(source, [p.Stage("a", "histogram_equalization", parameters={})])
    reference = cv2.equalizeHist(source)
    difference = np.abs(result.final.astype(np.int16)-reference.astype(np.int16))
    assert difference.max() <= 1  # Retain the original rounding-comparison allowance.


def test_mixed_intermediate_order_and_clock_records(monkeypatch):
    source = np.random.default_rng(42).integers(0, 256, (9, 13), dtype=np.uint8)
    before = source.copy()
    stages = [p.Stage("a", "gamma", parameters={"gamma": .5}), p.Stage("b", "mean"),
              p.Stage("c", "contrast_stretching", parameters={}),
              p.Stage("d", "histogram_equalization", parameters={})]
    ticks = iter([0, 1_000_000, 2_000_000, 4_000_000, 5_000_000, 8_000_000, 9_000_000, 13_000_000])
    monkeypatch.setattr(p, "perf_counter_ns", lambda: next(ticks))
    result = p.run(source, stages)
    current = source
    for stage, actual in zip(stages, result.images):
        current = p.REGISTRY[stage.method].apply(current, **stage.params())
        np.testing.assert_array_equal(actual, current, strict=True)
        assert not actual.flags.writeable
    assert result.stages == tuple(stages)
    assert result.timings == (1., 2., 3., 4.) and result.total_ms == 10.
    np.testing.assert_array_equal(source, before)


def test_repeated_intensity_stages_and_reversed_order():
    source = np.arange(117, dtype=np.uint8).reshape(9, 13)
    stages = [p.Stage("a", "gamma", parameters={"gamma": .5}),
              p.Stage("b", "gamma", parameters={"gamma": .5}),
              p.Stage("c", "contrast_stretching", parameters={})]
    for order in (stages, stages[::-1]):
        result = p.run(source, order)
        current = source
        for stage, actual in zip(order, result.images):
            current = p.REGISTRY[stage.method].apply(current, **stage.params())
            np.testing.assert_array_equal(actual, current)
        assert tuple(s.uid for s in result.stages) == tuple(s.uid for s in order)


def test_backend_export_uses_only_algorithm_specific_parameters():
    source = np.arange(117, dtype=np.uint8).reshape(9, 13)
    stages = [p.Stage("a", "gamma", parameters={"gamma": .5}),
              p.Stage("b", "contrast_stretching", parameters={}),
              p.Stage("c", "histogram_equalization", parameters={})]
    result = p.run(source, stages)
    files = report.bundle(result, report.evaluate(result, source))
    config = json.loads(files["pipeline_config.json"])
    assert [s["algorithm"] for s in config["stages"]] == list(NEW_METHODS)
    assert [s["parameters"] for s in config["stages"]] == [{"gamma": .5}, {}, {}]
    assert all(s["boundary"] == "Not applicable" for s in config["stages"])
    np.testing.assert_array_equal(decode(files["final.png"], "final.png").image, result.final)
    with ZipFile(BytesIO(files["processing.zip"])) as archive:
        assert archive.read("pipeline_config.json") == files["pipeline_config.json"]
        assert archive.read("intermediate/stage_03.png") == files["final.png"]
        assert archive.testzip() is None


def test_studio_retains_spatial_options_and_execution(monkeypatch):
    assert workspaces.STUDIO_METHODS == SPATIAL + NEW_METHODS + ("ideal_lowpass", "gaussian_lowpass")
    fixture = Document("synthetic.png", "L", "fixture", np.full((1100, 1200), 128, np.uint8))
    monkeypatch.setattr(components, "demo", lambda *args: fixture)
    monkeypatch.setattr(pages, "demo", lambda *args: fixture)
    app = Path(__file__).resolve().parents[1]/"app.py"
    at = AppTest.from_file(str(app), default_timeout=30).run()
    assert not at.exception
    next(button for button in at.button if button.label == "Restoration Studio").click().run()
    assert not at.exception
    editor = at.selectbox(key="w_method1")
    assert list(editor.options) == [p.REGISTRY[name].name for name in workspaces.STUDIO_METHODS]
    next(button for button in at.button if button.label == "Run pipeline").click().run()
    assert not at.exception and at.success
