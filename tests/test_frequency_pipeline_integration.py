"""Synthetic FFT integration; no project images or historical output paths."""
from dataclasses import FrozenInstanceError, replace
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pytest

import evaluation as ev
from app_services import frequency as diagnostic, image_io, pipeline as p, report
from src import frequency_filters as ff
from ui.workspaces import STUDIO_METHODS

LOW = ("ideal_lowpass", "gaussian_lowpass")
HIGH = ("ideal_highpass", "gaussian_highpass")
OLD = ("median", "mean", "gaussian", "numpy_mean", "gamma", "contrast_stretching", "histogram_equalization")


@pytest.fixture(params=["pixel", "constant", "ramp", "edge", "even_noise", "strided"])
def image(request):
    x = np.arange(117, dtype=np.uint8).reshape(9, 13)
    if request.param == "pixel":
        x = np.array([[127]], np.uint8)
    elif request.param == "constant":
        x = np.full((9, 13), 128, np.uint8)
    elif request.param == "edge":
        x = np.where(x < 60, 0, 255).astype(np.uint8)
    elif request.param == "even_noise":
        x = np.random.default_rng(42).integers(0, 256, (10, 14), dtype=np.uint8)
    elif request.param == "strided":
        x = np.arange(234, dtype=np.uint8).reshape(9, 26)[::-1, ::2]
    x.flags.writeable = False
    return x


def test_exact_restoration_registry_and_separate_ui():
    assert tuple(p.REGISTRY) == OLD + LOW
    assert all(model.available for model in p.REGISTRY.values())
    assert set(HIGH).isdisjoint(p.REGISTRY)
    assert STUDIO_METHODS == OLD + LOW
    for name in LOW:
        model = p.REGISTRY[name]
        assert model.apply.func is ff.frequency_filter
        assert model.apply.keywords == {"filter_type": name}
        assert model.parameters == ("cutoff",)
        cutoff, = model.parameter_specs
        assert cutoff is diagnostic.CUTOFF
        assert cutoff.kind is float and cutoff.required and cutoff.default is None
        assert cutoff.minimum == 0 and cutoff.exclusive_minimum and cutoff.maximum is None
    for name in HIGH:
        with pytest.raises(ValueError, match="Algorithm unavailable"):
            p.Stage("a", name, parameters={"cutoff": 3})


@pytest.mark.parametrize("method", LOW)
@pytest.mark.parametrize("cutoff", [1., 3., np.float32(.5)])
def test_lowpass_matches_original_pixels_and_preserves_inputs(image, method, cutoff):
    before = image.copy()
    stage = p.Stage("a", method, parameters={"cutoff": cutoff})
    result = p.run(image, [stage])
    assert not result.error and result.final.shape == image.shape
    assert result.final.dtype == np.uint8 and not result.final.flags.writeable
    assert not result.original.flags.writeable and not np.shares_memory(result.original, image)
    np.testing.assert_array_equal(result.final, ff.frequency_filter(image, float(cutoff), method), strict=True)
    np.testing.assert_array_equal(image, before)


@pytest.mark.parametrize("method", LOW)
def test_cutoff_is_required_and_unknown_kwargs_are_rejected(method):
    with pytest.raises(ValueError, match="Missing required parameter: cutoff"):
        p.Stage("a", method, parameters={})
    for name in ("sigma", "kernel_size", "gamma", "percent"):
        with pytest.raises(ValueError, match="Unknown parameters"):
            p.Stage("a", method, parameters={"cutoff": 3, name: 1})


@pytest.mark.parametrize("value", [0, -1, np.nan, np.inf, -np.inf])
@pytest.mark.parametrize("method", LOW)
def test_invalid_cutoff_values(method, value):
    with pytest.raises(ValueError):
        p.Stage("a", method, parameters={"cutoff": value})


@pytest.mark.parametrize("value", [True, np.bool_(False), "3", 1j, [3], np.array(3.), np.array([3.])])
@pytest.mark.parametrize("method", LOW)
def test_invalid_cutoff_types(method, value):
    with pytest.raises(TypeError):
        p.Stage("a", method, parameters={"cutoff": value})


@pytest.mark.parametrize("value", [np.int64(3), np.float32(.5), np.float64(4), 100000.])
def test_numpy_scalars_and_large_absolute_cutoffs_are_supported(value):
    stage = p.Stage("a", "ideal_lowpass", parameters={"cutoff": value})
    assert stage.params() == {"cutoff": float(value)}


@pytest.mark.parametrize("method", HIGH)
def test_diagnostic_artifacts_exactly_match_original(image, method):
    before = image.copy()
    result = diagnostic.analyze_highpass(image, 3, method)
    raw, mask, filtered = ff.apply_frequency_filter(image, 3., method)
    assert result.filter_type == method and result.cutoff == 3.
    assert result.cutoff_units == "FFT-bin distance" and result.runtime_ms >= 0
    for actual, expected in [(result.original_spectrum, ff.forward_fft(image)),
                             (result.original_log_magnitude, ff.magnitude_spectrum(ff.forward_fft(image))),
                             (result.mask, mask), (result.filtered_spectrum, filtered),
                             (result.filtered_log_magnitude, ff.magnitude_spectrum(filtered)),
                             (result.signed_response, raw), (result.visualization, ff.highpass_visualization(raw))]:
        np.testing.assert_array_equal(actual, expected, strict=True)
        assert actual.shape == image.shape and not actual.flags.writeable
    assert result.signed_response.dtype == result.mask.dtype == np.float64
    assert np.iscomplexobj(result.original_spectrum)
    assert result.signed_response.flags.owndata and result.signed_response.base is None
    assert result.retained_bytes == 32*image.size
    np.testing.assert_array_equal(image, before)
    with pytest.raises(FrozenInstanceError):
        result.cutoff = 5


def test_one_forward_fft_and_lazy_artifacts_do_not_accumulate(monkeypatch):
    calls = []
    original = ff.forward_fft
    def forward(x):
        calls.append(x.shape)
        return original(x)
    monkeypatch.setattr(ff, "forward_fft", forward)
    result = diagnostic.analyze_highpass(np.arange(117, dtype=np.uint8).reshape(9, 13), 3, "ideal_highpass")
    first = result.filtered_spectrum
    second = result.filtered_spectrum
    assert first is not second and not np.shares_memory(first, second)
    for _ in range(2):
        result.original_log_magnitude, result.filtered_log_magnitude, result.visualization
    assert calls == [(9, 13)]
    assert set(vars(result)) == {"filter_type", "cutoff", "original_spectrum", "mask", "signed_response", "runtime_ms", "cutoff_units"}


@pytest.mark.parametrize("method", HIGH)
def test_signed_response_and_visualization_are_not_restoration_metrics(monkeypatch, method):
    def forbidden(*args, **kwargs):
        pytest.fail("Diagnostics must not calculate restoration metrics")
    monkeypatch.setattr(ev, "calculate_psnr", forbidden)
    monkeypatch.setattr(ev, "calculate_ssim", forbidden)
    x = np.zeros((16, 20), np.uint8); x[:, 10:] = 255
    result = diagnostic.analyze_highpass(x, 2, method)
    assert result.signed_response.min() < 0 < result.signed_response.max()
    assert abs(result.signed_response.mean()) < 1e-10
    assert result.visualization.dtype == np.uint8
    assert not isinstance(result, p.Result) and not hasattr(result, "final")
    np.testing.assert_array_equal(result.visualization, ff.highpass_visualization(result.signed_response))


@pytest.mark.parametrize("family", ["ideal", "gaussian"])
def test_complementary_masks_and_raw_reconstruction(image, family):
    high = diagnostic.analyze_highpass(image, 3, family+"_highpass")
    low, mask, _ = ff.apply_frequency_filter(image, 3, family+"_lowpass")
    np.testing.assert_allclose(high.mask+mask, 1, rtol=0, atol=1e-15)
    np.testing.assert_allclose(low+high.signed_response, image, rtol=0, atol=1e-10)
    dc = (image.shape[0]//2, image.shape[1]//2)
    assert high.mask[dc] == 0
    np.testing.assert_allclose(high.original_spectrum[dc], image.sum(), rtol=0, atol=1e-10)


@pytest.mark.parametrize("value", [0, 128, 255])
@pytest.mark.parametrize("method", HIGH)
def test_constant_highpass_is_zero_and_display_is_neutral(value, method):
    result = diagnostic.analyze_highpass(np.full((8, 12), value, np.uint8), 3, method)
    np.testing.assert_allclose(result.signed_response, 0, rtol=0, atol=1e-10)
    np.testing.assert_array_equal(result.visualization, 128)


@pytest.mark.parametrize("method", ["ideal_lowpass", "unknown", None, ["ideal_highpass"]])
def test_diagnostics_reject_non_highpass_methods(method):
    with pytest.raises(ValueError, match="Choose ideal_highpass or gaussian_highpass"):
        diagnostic.analyze_highpass(np.zeros((3, 5), np.uint8), 2, method)


@pytest.mark.parametrize("value", [0, -1, np.nan, np.inf, True, "3", np.array(3.)])
def test_diagnostics_validate_cutoff(value):
    with pytest.raises((TypeError, ValueError)):
        diagnostic.analyze_highpass(np.zeros((3, 5), np.uint8), value, "ideal_highpass")


def test_existing_app_limits_fail_before_fft_without_changing_core_api(monkeypatch):
    x = np.zeros((3, 5), np.uint8)
    original = ff.forward_fft
    monkeypatch.setattr(image_io, "PIXELS", 10)
    def forbidden(*args):
        pytest.fail("Oversized application input must fail before allocating an FFT")
    monkeypatch.setattr(ff, "forward_fft", forbidden)
    with pytest.raises(ValueError, match="within size limits"):
        diagnostic.analyze_highpass(x, 3, "ideal_highpass")
    with pytest.raises(ValueError, match="within size limits"):
        p.run(x, [p.Stage("a", "ideal_lowpass", parameters={"cutoff": 3})])
    assert original(x).shape == x.shape  # Mathematical API has no new app-size limit.


def test_mixed_pipeline_intermediates_and_cutoff_exports(monkeypatch):
    image = np.random.default_rng(42).integers(0, 256, (9, 13), dtype=np.uint8)
    stages = [p.Stage("a", "gamma", parameters={"gamma": .5}), p.Stage("b", "mean"),
              p.Stage("c", "ideal_lowpass", parameters={"cutoff": 3}),
              p.Stage("d", "gaussian_lowpass", parameters={"cutoff": 4})]
    ticks = iter(range(0, 8_000_000, 1_000_000))
    monkeypatch.setattr(p, "perf_counter_ns", lambda: next(ticks))
    result = p.run(image, stages)
    current = image
    for stage, actual in zip(stages, result.images):
        current = p.REGISTRY[stage.method].apply(current, **stage.params())
        np.testing.assert_array_equal(actual, current, strict=True)
        assert not actual.flags.writeable
    assert result.timings == (1.,)*4 and result.total_ms == 4
    files = report.bundle(result, report.evaluate(result, image))
    config = json.loads(files["pipeline_config.json"])
    assert [s["parameters"] for s in config["stages"]] == [{"gamma": .5}, {"kernel_size": 3}, {"cutoff": 3.}, {"cutoff": 4.}]
    assert all(s["boundary"] == "Periodic FFT" for s in config["stages"][-2:])
    with ZipFile(BytesIO(files["processing.zip"])) as archive:
        assert archive.read("pipeline_config.json") == files["pipeline_config.json"]
        assert archive.read("intermediate/stage_04.png") == files["final.png"]


def test_ringing_numerics_remain_original():
    x = np.full((256, 256), 64, np.uint8); x[64:192, 64:192] = 192
    ideal, _, _ = ff.apply_frequency_filter(x, 12, "ideal_lowpass")
    gaussian, _, _ = ff.apply_frequency_filter(x, 12, "gaussian_lowpass")
    assert ideal.min() < 64 and ideal.max() > 192
    assert gaussian.min() >= 64-1e-6 and gaussian.max() <= 192+1e-6
    for name, raw in [("ideal_lowpass", ideal), ("gaussian_lowpass", gaussian)]:
        result = p.run(x, [p.Stage("a", name, parameters={"cutoff": 12})])
        np.testing.assert_array_equal(result.final, ff.to_uint8(raw))


def test_diagnostic_result_is_rejected_as_a_pipeline_output(monkeypatch):
    bad = replace(p.REGISTRY["ideal_lowpass"], apply=lambda x, cutoff: diagnostic.analyze_highpass(x, cutoff, "ideal_highpass"))
    monkeypatch.setitem(p.REGISTRY, "ideal_lowpass", bad)
    result = p.run(np.ones((3, 5), np.uint8), [p.Stage("a", "ideal_lowpass", parameters={"cutoff": 2})])
    assert result.error and result.final is None and result.images == ()
