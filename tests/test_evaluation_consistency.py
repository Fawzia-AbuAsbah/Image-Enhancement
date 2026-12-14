"""Deterministic synthetic metrics only; no dataset access or historical writes."""
import math

import numpy as np
import pytest
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

import evaluation as ev
from app_services import report
from experiments import experiment_1 as e1, experiment_2 as e2, experiment_3 as e3
from ui.workspaces import comparison


def edge():
    image = np.zeros((17, 23), np.uint8)
    image[:, 11:] = 255
    return image


@pytest.mark.parametrize("offset", [0, 1, 10, 255])
def test_analytical_mse_and_psnr_without_uint8_wrap(offset):
    a = np.zeros((9, 13), np.uint8)
    b = np.full_like(a, offset)
    mse = float(offset**2)
    psnr = math.inf if not offset else 10*math.log10(65025/mse)
    assert ev.calculate_mse(a, b) == ev.calculate_mse(b, a) == mse
    assert ev.calculate_psnr(a, b) == psnr
    for metrics in (ev.evaluate_image(a, b), e1.evaluate_image(a, b),
                    e3.evaluate_filter(a, b, 20), report.score(a, b)):
        assert metrics["mse"] == mse and metrics["psnr"] == psnr


@pytest.mark.parametrize("value", [0, 128, 255])
def test_identical_constant_images_and_undefined_specialized_scores(value):
    image = np.full((17, 23), value, np.uint8)
    assert ev.calculate_ssim(image, image) == 1
    metrics = e3.evaluate_filter(image, image, 0)
    assert list(metrics) == ["mse", "psnr", "ssim", "edge_correlation",
                             "background_noise_std", "noise_reduction_percent"]
    assert metrics["mse"] == metrics["background_noise_std"] == 0
    assert metrics["psnr"] == math.inf and metrics["edge_correlation"] == 1
    assert math.isnan(metrics["noise_reduction_percent"])
    scores = report.score(image, image)
    assert scores["edge_status"] == "both_empty"
    assert scores["exact"] is scores["tolerant"] is None


@pytest.mark.parametrize("shape", [(7, 7), (9, 13), (17, 23)])
def test_default_ssim_matches_explicit_historical_parameters(shape):
    a, b = np.random.default_rng(42).integers(0, 256, (2, *shape), dtype=np.uint8)
    expected = structural_similarity(a, b, data_range=255, win_size=7,
                                    channel_axis=None, gaussian_weights=False,
                                    use_sample_covariance=True, K1=.01, K2=.03)
    assert ev.calculate_ssim(a, b) == expected
    assert e1.evaluate_image(a, b)["ssim"] == expected


@pytest.mark.parametrize("shape", [(1, 1), (1, 9), (3, 7), (6, 8)])
def test_small_image_policies_are_explicit_and_preserved(shape):
    image = np.zeros(shape, np.uint8)
    assert ev.calculate_mse(image, image) == 0
    assert ev.calculate_psnr(image, image) == math.inf
    with pytest.raises(ValueError, match="win_size must be odd and fit"):
        ev.calculate_ssim(image, image)
    with pytest.raises(ValueError, match="win_size must be odd and fit"):
        ev.evaluate_image(image, image)
    with np.errstate(divide="ignore"):
        with pytest.raises(ValueError, match="win_size exceeds image extent"):
            e1.evaluate_image(image, image)
    assert report.score(image, image)["ssim"] is None


def test_smaller_explicit_ssim_window_is_not_an_automatic_policy():
    image = np.ones((3, 7), np.uint8)
    assert ev.calculate_ssim(image, image, win_size=3) == 1
    assert report.score(image, image)["ssim"] is None


@pytest.mark.parametrize("dtype", [np.float32, np.float64, np.int16, np.uint16, np.bool_])
@pytest.mark.parametrize("metric", [ev.calculate_mse, ev.calculate_psnr, ev.calculate_ssim, ev.evaluate_image])
def test_canonical_metrics_keep_strict_image_dtypes(dtype, metric):
    image = np.zeros((9, 13), dtype=dtype)
    with pytest.raises(TypeError, match="uint8 NumPy array"):
        metric(image, image)


@pytest.mark.parametrize("metric", [ev.calculate_mse, ev.calculate_psnr, ev.calculate_ssim, ev.evaluate_image])
def test_empty_and_mismatched_pairs(metric):
    empty = np.empty((0, 3), np.uint8)
    with pytest.raises(ValueError, match="nonempty 2D"):
        metric(empty, empty)
    a = edge()
    with pytest.raises(ValueError, match="identical shapes"):
        metric(a, a[:-1])


def test_legacy_shape_error_precedes_other_validation():
    a = np.zeros((9, 13), np.float32)
    with pytest.raises(ValueError) as exc:
        e1.evaluate_image(a, a[:-1])
    assert str(exc.value) == "Reference and processed shapes must match."


@pytest.mark.parametrize("dtype", [np.float32, np.float64, np.int16, np.uint16])
def test_broader_legacy_dtype_path_is_retained(dtype):
    a, b = np.random.default_rng(84).integers(0, 256, (2, 9, 13), dtype=np.uint8).astype(dtype)
    metrics = e1.evaluate_image(a, b)
    assert list(metrics) == ["mse", "psnr", "ssim"]
    assert metrics["mse"] == float(np.mean((a.astype(float)-b.astype(float))**2))
    assert metrics["psnr"] == float(peak_signal_noise_ratio(a, b, data_range=255))
    assert metrics["ssim"] == float(structural_similarity(a, b, data_range=255))


def test_legacy_one_dimensional_path_remains_available():
    image = np.arange(9, dtype=np.uint8)
    with np.errstate(divide="ignore"):
        result = e1.evaluate_image(image, image)
    assert result == {"mse": 0., "psnr": math.inf, "ssim": 1.}


def test_supported_document_wrapper_delegates_to_canonical(monkeypatch):
    image = edge()
    calls = []
    def canonical(a, b):
        calls.append((a is image, b is image))
        return dict(reference_status="available", mse=1., psnr=2., ssim=3.)
    monkeypatch.setattr(ev, "evaluate_image", canonical)
    assert e1.evaluate_image(image, image) == dict(mse=1., psnr=2., ssim=3.)
    assert calls == [(True, True)]
    assert e3.evaluate_filter(image, image, 20)["mse"] == 1.
    assert calls == [(True, True), (True, True)]


@pytest.mark.parametrize("kind", ["readonly", "strided"])
def test_equivalent_entry_points_preserve_inputs_and_schema(kind):
    a, b = np.random.default_rng(42).integers(0, 256, (2, 17, 26), dtype=np.uint8)
    if kind == "strided":
        a, b = a[::-1, ::2], b[::-1, ::2]
    a.flags.writeable = b.flags.writeable = False
    before = a.copy(), b.copy()
    core = ev.evaluate_image(a, b)
    metrics = e1.evaluate_image(a, b)
    assert list(core) == ["reference_status", "mse", "psnr", "ssim"]
    assert metrics == {k: core[k] for k in ("mse", "psnr", "ssim")}
    extra = e3.evaluate_filter(a, b, 20)
    app = report.score(a, b)
    ce2 = e2.scores(a, ev.sobel_edges(a), b)
    assert list(app) == ["reference_status", "mse", "psnr", "ssim", "exact", "tolerant", "edge_status"]
    for key in ("mse", "psnr", "ssim"):
        assert extra[key] == app[key] == metrics[key]
    assert ce2["psnr_db"] == core["psnr"] and "psnr" not in ce2
    assert "edge_f1_t0" in ce2 and "edge_f1_t1" in ce2
    np.testing.assert_array_equal(a, before[0])
    np.testing.assert_array_equal(b, before[1])


def test_gradient_correlation_is_not_edge_f1():
    a = edge()
    b = np.roll(a, 1, axis=1)
    correlation = e3.edge_preservation(a, b)
    exact = ev.calculate_edge_metrics(a, b, tolerance=0)["edge_f1"]
    tolerant = ev.calculate_edge_metrics(a, b, tolerance=1)["edge_f1"]
    assert -1 <= correlation <= 1
    assert 0 <= exact < tolerant <= 1
    assert not math.isclose(correlation, exact)


def test_gradient_degeneracy_and_empty_edge_status_are_different():
    black = np.zeros((17, 23), np.uint8)
    assert e3.edge_preservation(black, black+128) == 1
    assert e3.edge_preservation(edge(), black) == 0
    assert ev.calculate_edge_metrics(black, black+128)["edge_f1"] is None
    assert ev.calculate_edge_metrics(edge(), black)["edge_f1"] == 0


def test_fixed_roi_measures_content_as_well_as_noise():
    image = np.full((100, 100), 255, np.uint8)
    image[85, 75] = 0  # A dark mark inside the fixed ROI is not necessarily noise.
    roi = e3.get_background_roi(image)
    np.testing.assert_array_equal(roi, image[80:95, 70:95])
    assert np.shares_memory(roi, image)
    assert e3.background_noise_std(image) == float(np.std(roi.astype(np.float64))) > 0
    with pytest.raises(ValueError, match="Background ROI is empty"):
        e3.background_noise_std(np.ones((1, 1), np.uint8))


@pytest.mark.parametrize("baseline,processed,expected", [(20, 5, 75.), (10, 15, -50.), (10, 0, 100.)])
def test_noise_reduction_percentage(baseline, processed, expected):
    assert e3.noise_reduction_percentage(baseline, processed) == expected


@pytest.mark.parametrize("baseline", [0, 1e-13])
def test_noise_reduction_zero_baseline_stays_nan(baseline):
    assert math.isnan(e3.noise_reduction_percentage(baseline, 1))


def test_missing_reference_never_produces_fidelity_scores():
    image = edge()
    assert ev.evaluate_image(None, image) == dict(reference_status="unavailable", mse=None, psnr=None, ssim=None)
    app = report.score(None, image)
    assert all(app[k] is None for k in ("mse", "psnr", "ssim", "exact", "tolerant"))
    assert app["reference_status"] == app["edge_status"] == "unavailable"
    with pytest.raises(TypeError):
        ev.evaluate_image(None, None)
    with pytest.raises(AttributeError):
        e1.evaluate_image(None, image)


@pytest.mark.parametrize("a,b,delta,verdict", [(math.inf,math.inf,None,"Unchanged"),
    (42.,math.inf,math.inf,"Improved"), (math.inf,42.,-math.inf,"Worsened"),
    (None,42.,None,"Unavailable"), (42.,None,None,"Unavailable")])
def test_improvement_policies_preserve_infinity_and_unavailable_values(a, b, delta, verdict):
    assert comparison("psnr", a, b) == (delta, verdict)
    assert e2.delta(b, a) == delta


def test_mse_improvement_direction_and_strict_json_identity():
    assert comparison("mse", 100., 50.) == (-50., "Improved")
    values = {"psnr": math.inf, "ssim": None}
    assert ev.json_ready(values) == {"psnr": "inf", "ssim": None}
    assert values["psnr"] == math.inf


def test_legacy_experiment_infinite_delta_stays_nan_in_temporary_output(tmp_path, monkeypatch):
    monkeypatch.setattr(e1, "get_methods", lambda: [dict(name="identity", category="fixture", parameter="none", function=lambda x:x.copy())])
    monkeypatch.setattr(e1, "save_visual_comparison", lambda *args: None)
    monkeypatch.setattr(e1, "save_metric_charts", lambda *args: None)
    image = edge()
    table = e1.run_experiment(image, image, "synthetic.png", tmp_path)
    assert table.iloc[0].delta_psnr == 0
    assert math.isnan(table.iloc[1].delta_psnr)
    assert list(table.columns) == ["image", "method", "category", "parameter", "mse", "psnr", "ssim", "runtime_ms", "delta_psnr", "delta_ssim"]
    assert (tmp_path/"metrics.csv").is_file()


def test_runtime_policies_keep_units_warmups_and_outputs(monkeypatch):
    calls = []
    clock = iter([0, 1_000_000, 2_000_000, 5_000_000, 6_000_000, 8_000_000])
    monkeypatch.setattr(ev, "perf_counter_ns", lambda: next(clock))
    result = ev.measure_runtime(lambda: calls.append(1) or len(calls), warmup=1, repetitions=3)
    assert len(calls) == 4 and result.result == 4
    assert result.durations_ms == (1, 3, 2) and result.median_ms == 2
    clock = iter([0, .001, .002, .005, .006, .008])
    monkeypatch.setattr(e1, "perf_counter", lambda: next(clock))
    calls.clear()
    output, duration = e1.benchmark_method(lambda x: calls.append(1) or x, 7, repeats=3)
    assert output == 7 and len(calls) == 4 and duration == 2
