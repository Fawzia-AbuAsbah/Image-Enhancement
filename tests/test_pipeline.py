from dataclasses import replace
import numpy as np
import pytest
import spatial_filters as sf
from app_services.pipeline import REGISTRY, Stage, run
from app_services.report import bundle


def image():
    return np.random.default_rng(84).integers(0, 256, (19, 23), dtype=np.uint8)


@pytest.mark.parametrize("method,fn", [("median", sf.median_filter), ("mean", sf.mean_filter),
                         ("numpy_mean", sf.mean_filter_from_scratch), ("gaussian", sf.gaussian_filter)])
def test_dispatch(method, fn):
    x = image()
    stage = Stage("s", method, 5, 1.3 if method == "gaussian" else 0.)
    r = run(x, [stage])
    assert r.stages == (stage,) and np.array_equal(fn(x, **stage.params()), r.final)
    assert r.final.dtype == x.dtype and r.final.shape == x.shape
    assert r.total_ms >= 0 and r.timings == (r.total_ms,)


@pytest.mark.parametrize("stages", [[], [Stage("x", "median")]*2, [Stage("s", "pending")],
                         [Stage("x", "mean", 4)], [Stage("x", "gaussian", 3, -1)],
                         [Stage("x", "gaussian", 3, float("nan"))], [Stage("x", "median", 3, 2)],
                         [Stage(str(i), "mean") for i in range(5)]])
def test_invalid(stages):
    with pytest.raises(ValueError):
        run(image(), stages)


def test_order():
    x = image()
    stages = [Stage("1", "mean"), Stage("2", "median"), Stage("3", "median")]
    r = run(x, stages)
    assert len(r.images) == len(r.timings) == 3
    assert np.array_equal(r.images[0], sf.mean_filter(x))
    assert np.array_equal(r.final, sf.median_filter(sf.median_filter(sf.mean_filter(x))))
    assert not np.array_equal(r.final, run(x, stages[::-1]).final)
    assert np.array_equal(x, image()) and not r.images[0].flags.writeable
    assert not np.shares_memory(r.original, x)


@pytest.mark.parametrize("bad", [lambda x, **kw: x[:-1], lambda x, **kw: x.astype(float),
                                  lambda x, **kw: 1/0])
def test_failure(monkeypatch, bad):
    monkeypatch.setitem(REGISTRY, "mean", replace(REGISTRY["mean"], apply=bad))
    r = run(image(), [Stage("1", "median"), Stage("2", "mean")])
    assert r.error and len(r.images) == 1 and r.final is None
    with pytest.raises(ValueError):
        bundle(r, {})


def test_pending(monkeypatch):
    # Exact restoration contract; high-pass diagnostics are not restoration methods.
    assert set(REGISTRY) == {"mean", "median", "gaussian", "numpy_mean",
                             "gamma", "contrast_stretching", "histogram_equalization",
                             "ideal_lowpass", "gaussian_lowpass"}
    assert {"ideal_highpass", "gaussian_highpass"}.isdisjoint(REGISTRY)
    assert all(algorithm.available is True for algorithm in REGISTRY.values())
    monkeypatch.setitem(REGISTRY, "mean", replace(REGISTRY["mean"], available=False))
    with pytest.raises(ValueError):
        run(image(), [Stage("z", "mean")])
