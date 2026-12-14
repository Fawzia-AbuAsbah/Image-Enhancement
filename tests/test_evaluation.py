"""Deterministic Task 4 checks independent of the document collection."""
import json
import math
import weakref

import numpy as np
import pytest
from skimage import metrics

import evaluation as ev


@pytest.mark.parametrize("metric", [ev.calculate_mse, ev.calculate_psnr, ev.calculate_ssim,
                                    ev.calculate_edge_metrics, ev.evaluate_image])
def test_contract(metric):
    a = np.arange(192, dtype=np.uint8).reshape(12, 16)[:, ::-2]
    b = a[::-1].copy()[:, ::-1]
    x, y = a.copy(), b.copy()
    a.flags.writeable = b.flags.writeable = False
    assert metric(a, b) == metric(x, y)
    np.testing.assert_array_equal(a, x)
    np.testing.assert_array_equal(b, y)
    for bad in ([], a.astype(float), b.astype(np.int16)):
        with pytest.raises(TypeError, match="uint8"):
            metric(a, bad)
        with pytest.raises(TypeError, match="uint8"):
            metric(bad, b)
    for bad in (b[:0], b[:, :0], b[0], b[..., None]):
        with pytest.raises(ValueError, match="nonempty 2D"):
            metric(a, bad)
    with pytest.raises(ValueError, match="identical shapes"):
        metric(a, b[:-1])
    if metric is not ev.evaluate_image:
        with pytest.raises(TypeError):
            metric(None, b)


def test_manual_and_extremes():
    a = np.array([[100, 120], [140, 160]], np.uint8)
    b = np.array([[110, 115], [130, 165]], np.uint8)
    assert ev.calculate_mse(a, b) == 62.5
    assert ev.calculate_psnr(a, b) == pytest.approx(30.172003435238352, abs=1e-12)
    z = np.zeros((1, 1), np.uint8)
    assert ev.calculate_mse(z, z) == 0
    assert ev.calculate_psnr(z, z) == math.inf
    assert ev.calculate_mse(z, z+255) == ev.calculate_mse(z+255, z) == 65025
    assert ev.calculate_psnr(z, z+255) == 0
    assert ev.calculate_psnr(z, z+1) == pytest.approx(20 * math.log10(255), abs=1e-12)
    assert ev.calculate_psnr(z, z+1) > ev.calculate_psnr(z, z+2)


def test_library_agreement():
    a, b = np.random.default_rng(42).integers(0, 256, (2, 23, 33), dtype=np.uint8)
    assert ev.calculate_mse(a, b) == metrics.mean_squared_error(a, b)
    assert ev.calculate_psnr(a, b) == pytest.approx(
        metrics.peak_signal_noise_ratio(a, b, data_range=255), abs=1e-12)
    ref = metrics.structural_similarity(a, b, win_size=7, data_range=255, channel_axis=None,
                                        gaussian_weights=False, use_sample_covariance=True,
                                        K1=0.01, K2=0.03)
    assert ev.calculate_ssim(a, b) == pytest.approx(ref, abs=1e-12)


def test_ssim_structure_and_luminance():
    a = np.full((9, 11), 60, np.uint8)
    c1 = (255 * 0.01)**2
    assert ev.calculate_ssim(a, a) == pytest.approx(1, abs=1e-12)
    assert ev.calculate_ssim(a, a*2) == pytest.approx(
        (2*60*120+c1)/(60**2+120**2+c1), abs=1e-12)
    a[::2] = 180
    assert ev.calculate_ssim(a, 255-a) < 0


def test_small_images():
    a = np.ones((3, 7), np.uint8)
    with pytest.raises(ValueError, match="win_size"):
        ev.calculate_ssim(a, a)
    with pytest.raises(ValueError, match="win_size"):
        ev.evaluate_image(a, a)
    assert ev.calculate_ssim(a, a, win_size=3) == 1
    for size in (True, 3.0, 1, 0, 4, 9):
        with pytest.raises((TypeError, ValueError), match="win_size"):
            ev.calculate_ssim(a, a, win_size=size)


def test_gradient_units_and_threshold():
    a = np.zeros((9, 9), np.uint8)
    a[:, 4:] = 10
    # Horizontal gradient 4*10 on the two columns touching the step.
    expected = np.zeros_like(a, dtype=bool)
    expected[:, 3:5] = True
    np.testing.assert_array_equal(ev.sobel_edges(a, threshold=40), expected)
    assert not ev.sobel_edges(a, threshold=41).any()
    scores = ev.calculate_edge_metrics(a, a, threshold=40, tolerance=0)
    assert scores["edge_status"] == "ok" and scores["edge_f1"] == 1
    assert scores["edge_threshold"] == 40 and scores["edge_tolerance"] == 0
    assert scores["reference_edge_count"] == scores["processed_edge_count"] == 18


def test_directional_counts():
    a = np.zeros((5, 8), bool)
    b = a.copy()
    a[1, [1, 6]] = True
    b[1, [1, 2, 3]] = True
    exact = ev.compare_edge_maps(a, b, tolerance=0)
    assert exact["edge_precision"] == 1/3 and exact["edge_recall"] == 1/2
    assert exact["edge_f1"] == pytest.approx(2/5)
    nearby = ev.compare_edge_maps(a, b)
    assert nearby["matched_processed_count"] == 2
    assert nearby["matched_reference_count"] == 1
    assert nearby["edge_f1"] == pytest.approx(4/7)
    b[:] = False
    b[2, 2] = True
    assert ev.compare_edge_maps(a, b, tolerance=0)["edge_f1"] == 0
    assert ev.compare_edge_maps(a, b)["edge_precision"] == 1  # diagonal
    assert ev.compare_edge_maps(a, b)["edge_recall"] == 0.5


def test_empty_edges():
    a = np.zeros((4, 5), bool)
    b = a.copy()
    b[0, 0] = True
    for x, y, flag, score in [(a, a, "both_empty", None),
                                (a, b, "reference_empty", 0.0),
                                (b, a, "processed_empty", 0.0)]:
        r = ev.compare_edge_maps(x, y)
        assert r["edge_status"] == flag
        assert r["edge_precision"] == r["edge_recall"] == r["edge_f1"] == score


def test_invalid_edge_parameters():
    a = np.ones((3, 3), np.uint8)
    for bad in (True, -1, 0, np.inf, np.nan, "50"):
        with pytest.raises((TypeError, ValueError), match="threshold"):
            ev.calculate_edge_metrics(a, a, threshold=bad)
    for bad in (False, 0.5, -1, 2, None):
        with pytest.raises((TypeError, ValueError), match="tolerance"):
            ev.calculate_edge_metrics(a, a, tolerance=bad)
    with pytest.raises(TypeError):
        ev.compare_edge_maps(a, a)
    with pytest.raises(ValueError):
        ev.compare_edge_maps(a > 0, a[1:] > 0)


def test_timing(monkeypatch):
    times = iter([0, 1, 10, 14, 20, 22])
    monkeypatch.setattr(ev, "perf_counter_ns", lambda: next(times)*1_000_000)
    outputs = []

    def allocate(x, *, increment):
        output = np.array([x + increment + len(outputs)])
        outputs.append(weakref.ref(output))
        return output

    r = ev.measure_runtime(allocate, 10, increment=2, warmup=2, repetitions=3)
    assert len(outputs) == 5 and r.result[0] == 16
    assert all(obj() is None for obj in outputs[:-1])
    assert outputs[-1]() is r.result
    assert r.durations_ms == (1, 4, 2)
    assert (r.min_ms, r.max_ms, r.median_ms, r.mean_ms) == (1, 4, 2, 7/3)
    assert r.std_ms == pytest.approx(math.sqrt(14/9))


def test_timing_errors():
    for key, invalid in [("warmup", [-1, 1.0, True]), ("repetitions", [0, -1, 3.5, False])]:
        for value in invalid:
            with pytest.raises((TypeError, ValueError), match=key):
                ev.measure_runtime(int, **{key: value})
    with pytest.raises(TypeError, match="callable"):
        ev.measure_runtime(None)
    with pytest.raises(ZeroDivisionError):
        ev.measure_runtime(lambda: 1/0, warmup=0)
    assert ev.measure_runtime(lambda: None, warmup=0, repetitions=1).std_ms == 0


def test_combined_and_serialization(monkeypatch):
    a = np.arange(81, dtype=np.uint8).reshape(9, 9)
    b = a + 3
    expected = (ev.calculate_mse(a, b), ev.calculate_psnr(a, b), ev.calculate_ssim(a, b))
    calls = []
    mse = ev.calculate_mse

    def count(x, y):
        calls.append(1)
        return mse(x, y)

    monkeypatch.setattr(ev, "calculate_mse", count)
    r = ev.evaluate_image(a, b)
    assert (r["mse"], r["psnr"], r["ssim"]) == expected and len(calls) == 1
    missing = ev.evaluate_image(None, b)
    assert missing["reference_status"] == "unavailable"
    assert all(missing[k] is None for k in ["psnr", "mse", "ssim"])
    exact = ev.evaluate_image(a, a)
    payload = json.dumps([ev.json_ready(x) for x in (missing, exact)], allow_nan=False)
    assert [x["psnr"] for x in json.loads(payload)] == [None, "inf"]
    assert exact["psnr"] == math.inf
    with pytest.raises(TypeError):
        ev.evaluate_image(None, None)
