"""Small CE2 fixtures. Never launch the full experiment here."""
from itertools import product
import math

import numpy as np
import pytest

from experiments import experiment_2 as e
from experiments import analyze_experiment_2 as a


def test_design():
    e.validate_config(e.C)
    with pytest.raises(ValueError):
        e.validate_config(dict(e.C, kernels=[3, 5]))


def test_matrix():
    plan = list(e.plan())
    assert plan == list(e.plan())
    assert len(set(s[0] for s in plan)) == len(plan) == 960
    assert sum(not s[-1] for s in plan) == 96
    assert {s[1:] for s in plan if s[-1]} == set(product(
        [f"dev_clean_{i:03}" for i in range(1, 17)], ("gaussian_noise", "salt_and_pepper"),
        ("mild", "moderate", "severe"), ("mean", "median", "gaussian"), (3, 5, 7)))
    for i in range(0, 960, 10):
        assert not plan[i][-1] and len({s[1:4] for s in plan[i:i+10]}) == 1


def test_missing_duplicate_schema():
    with pytest.raises(ValueError, match="Raw schema"):
        a.schema({"case_id": "only"})
    spec = list(e.plan())[:3]
    rows = [dict(case_id=s[0], execution_order=i) for i, s in enumerate(spec, 1)]
    a.validate_order(rows, spec)
    for bad in (rows[:-1], rows[:2]+[rows[1]], rows+[rows[0]], [{}]*3):
        with pytest.raises((ValueError, KeyError)):
            a.validate_order(bad, spec)


def test_partial():
    m = dict(status="complete", config=e.DIGEST, records=960, samples=4320,
             filter_calls=5184, smoke=False)
    a.check_manifest(m)
    for change in (dict(status="partial"), dict(smoke=True), dict(records=959)):
        with pytest.raises(ValueError):
            a.check_manifest({**m, **change})


def test_pairing():
    sid = "dev_clean_001"
    s = dict(image_id=sid, document_id="abc", split="development", image_type="clean",
             file_path=f"development/clean/{sid}.png", dtype="uint8", width="9", height="9", sha256="a")
    variant = sid+"__gaussian_noise__mild"
    v = dict(source_image_id=sid, document_id="abc", split="development", degradation_type="gaussian_noise",
             severity="mild", variant_id=variant, source_path="dataset/"+s["file_path"], source_sha256="a",
             output_path=f"outputs/degradations/development/gaussian_noise/mild/{variant}.png",
             output_sha256="b", dtype="uint8", width="9", height="9", parameters="{}",
             effective_seed="123", master_seed="42")
    args = sid, "gaussian_noise", "mild"
    assert e.pair(s, v, *args)["input_sha256"] == "b"
    for change in (dict(split="testing"), dict(image_type="real_degraded"), dict(image_id="test")):
        with pytest.raises(ValueError):
            e.pair({**s, **change}, v, *args)
    for change in (dict(split="testing"), dict(source_sha256="x"), dict(document_id="bad"),
                   dict(output_path="test"), dict(source_image_id="bad"), dict(width="11")):
        with pytest.raises(ValueError):
            e.pair(s, {**v, **change}, *args)


def images():
    x = np.zeros((17, 17), np.uint8)
    x[:, 8:] = 255
    y = x.copy()
    y[3, 3] = 255
    return x, y


@pytest.mark.parametrize("method,k", list(product(e.C["filters"], e.C["kernels"])))
def test_candidate(monkeypatch, method, k):
    x, y = images()
    edges = e.ev.sobel_edges(x)
    m = dict(input_variant_id="v")
    b, empty = e.evaluate(("b", "", "", "", "baseline", None), 1, m, x, edges, y, None)
    assert empty == [] and all(b[z] is None for z in e.TIMES+a.DELTAS)
    assert b["mse"] == 65025/289
    calls = []
    approved = getattr(e.sf, method+"_filter")
    assert e.FILTERS[method] is approved

    def spy(im, **kw):
        assert im is y
        calls.append(kw)
        return approved(im, **kw)

    monkeypatch.setitem(e.FILTERS, method, spy)
    r, durations = e.evaluate(("r", "", "", "", method, k), 2, m, x, edges, y, b)
    kwargs = {"kernel_size": k}
    if method == "gaussian":
        kwargs["sigma"] = 0.0
    assert calls == [kwargs]*6
    actual = approved(y, **kwargs)
    assert actual.shape == x.shape and actual.dtype == x.dtype
    assert np.array_equal(y, images()[1])
    assert r["output_pixel_sha256"] == e.pixels(actual)
    assert e.scores(x, edges, actual).items() <= r.items()
    assert r["delta_mse"] == r["mse"]-b["mse"]
    assert r["delta_ssim"] == r["ssim"]-b["ssim"]
    assert len(durations) == 5
    assert set(a.NUMERIC) <= r.keys()
    with pytest.raises(ValueError):
        e.evaluate(("r", "", "", "", method, k), 2, m, x, edges, y, {"input_variant_id": "z"})


def test_reuse(monkeypatch, tmp_path):
    x, y = images()
    sources = e.C["sources"]
    meta = {(s, n, l): dict(document_id=s, input_variant_id=s+n+l)
            for s, n, l in product(sources, e.C["noise"], e.C["severity"])}
    monkeypatch.setattr(e, "metadata", lambda: meta)
    monkeypatch.setattr(e, "load", lambda m, p: x if p == "source" else y)
    calls = []
    original = e.scores

    def count(ref, mask, im):
        calls.append(im is y)
        return original(ref, mask, im)

    monkeypatch.setattr(e, "scores", count)
    e.run(tmp_path, True)
    assert calls == [True]+[False]*9
    assert len(e.read(tmp_path/"runtime_samples.csv")) == 45
    with pytest.raises(ValueError):
        a.validate(tmp_path)


def test_timing():
    r = dict(zip(e.TIMES, [3, 3, 1, 5, math.sqrt(2)]))
    t = [dict(repetition_index=i, runtime_ms=i) for i in range(1, 6)]
    a.check_times(r, t)
    with pytest.raises(ValueError):
        a.check_times(r, t[:-1])
    with pytest.raises(ValueError):
        a.check_times(dict(r, runtime_mean_ms=4), t)


def test_missing_inf(tmp_path):
    im = np.zeros((8, 8), np.uint8)
    r = e.scores(im, e.ev.sobel_edges(im), im)
    assert r["psnr_db"] == math.inf and r[a.T1] is None
    assert e.delta(None, 1) is e.delta(math.inf, math.inf) is None
    e.write(tmp_path/"x.csv", [r])
    row = e.read(tmp_path/"x.csv")[0]
    assert row["psnr_db"] == "inf" and row[a.T1] == ""


def fixture(sid, score):
    return dict({k: score for k in a.MEASURES}, source_image_id=sid,
                degradation_type="gaussian_noise", severity="mild", processing_method="mean",
                kernel_size="3", case_id=sid+"3")


def test_weight_and_sensitivity():
    rows = [fixture("dev_clean_001", 1), fixture("b", 0), fixture("b", 0)]
    r, = a.summarize(rows, [])
    assert r["ssim_mean"] == .5 and r["documents"] == 2
    assert r["delta_mse_worsened"] == 1 and r["delta_ssim_improved"] == 1
    assert a.sensitivity(rows) == rows[1:]
    rows[0]["psnr_db"] = math.inf
    rows[1]["psnr_db"] = None
    r, = a.summarize(rows, [])
    assert r["psnr_db_infinite"] == r["psnr_db_missing"] == r["psnr_db_n"] == 1


def test_rank_ties():
    r, = a.summarize([fixture("a", .5)], a.FACTORS)
    key = lambda row: a.ranking_key(row, "ssim")
    assert key(dict(r, psnr_db_mean=1)) < key(dict(r, edge_f1_t0_mean=1))
    assert key(dict(r, edge_f1_t0_mean=1)) < key(dict(r, runtime_median_ms_median=.1))
    assert key(dict(r, runtime_median_ms_median=.1)) < key(r)
    assert key(r) < key(dict(r, kernel_size="5"))


def test_failures():
    r = dict(fixture("a", .95), tolerance_gap=0)
    s = dict(r, case_id="a7", kernel_size="7", psnr_db=5, edge_f1_t0=.1,
             delta_psnr_db=-2, delta_edge_f1_t0=-.7, tolerance_gap=.85)
    found = {x["rule"]: x for x in a.failures([r, s])}
    assert found["disagreement"]["case_id"] == "a7"
    assert found["larger_kernel"]["comparison_case"] == "a3"
    assert found["tolerant_gap"]["case_id"] == "a7"
