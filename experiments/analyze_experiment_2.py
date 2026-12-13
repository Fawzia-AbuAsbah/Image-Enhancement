"""Audit saved CE2 results and derive descriptive paired-document summaries."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics as st

from . import experiment_2 as e

OUT = e.OUT
EPS = e.C["epsilon"]
NOISE = "degradation_type"
LEVEL = "severity"
DOC = "source_image_id"
METHOD = "processing_method"
K = "kernel_size"
TIME = e.TIMES[0]
T1, T0 = e.QUALITY[-2:]
FACTORS = [NOISE, LEVEL, METHOD, K]
DELTAS = ["delta_" + x for x in e.QUALITY]
MEASURES = e.QUALITY + [TIME] + DELTAS + ["tolerance_gap"]
OBJECTIVES = ["ssim", "psnr_db", T0, TIME, T1]
EXTRA = [f"edge_{x}_t{t}" for x in ("precision", "recall") for t in (1, 0)]
NUMERIC = e.QUALITY + EXTRA + e.TIMES + DELTAS


def groups(rows, keys):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[k] for k in keys)].append(row)
    return result


def validate_order(rows, specs):
    e.check(len(rows) == len(specs) and all(
        row["case_id"] == spec[0] and int(row["execution_order"]) == i
        for i, (row, spec) in enumerate(zip(rows, specs), 1)), "Missing, duplicate or reordered case")


def schema(row):
    required = set(NUMERIC + FACTORS + [
        DOC, "document_id", "experiment_id", "case_id", "record_type", "split",
        "source_path", "source_sha256", "input_variant_id", "input_path", "input_sha256",
        "degradation_parameters", "master_seed", "effective_seed", "gaussian_sigma",
        "padding_policy", "width", "height", "reference_edge_count", "processed_edge_count",
        "edge_threshold", "reference_status", "edge_status", "output_pixel_sha256",
        "execution_order", "case_status"])
    e.check(required <= row.keys() and None not in row and None not in row.values(), "Raw schema")


def check_times(r, samples):
    e.check([int(x["repetition_index"]) for x in samples] == list(range(1, 6)), "Repetitions")
    t = [float(x["runtime_ms"]) for x in samples]
    e.check(all(math.isfinite(x) and x > 0 for x in t), "Duration")
    for k, f in zip(e.TIMES, (st.median, st.fmean, min, max, st.pstdev)):
        e.check(math.isclose(r[k], f(t), rel_tol=1e-13), k)


def check_manifest(info):
    e.check(info["status"] == "complete" and not info["smoke"] and info["config"] == e.DIGEST
            and (info["records"], info["samples"], info["filter_calls"]) == (960, 4320, 5184),
            "Incomplete experiment")


def validate(out=OUT, subset=False):
    check_manifest(json.loads((out / "run_manifest.json").read_text()))
    rows = e.read(out / "raw_results.csv")
    times = e.read(out / "runtime_samples.csv")
    specs = list(e.plan())
    validate_order(rows, specs)
    e.check(len(times) == 4320 and len({r["document_id"] for r in rows}) == 16, "Counts")
    by_case = groups(times, ["case_id"])
    meta = e.metadata()
    seen = {}
    for r, spec in zip(rows, specs):
        schema(r)
        case, sid, noise, severity, method, k = spec
        key = sid, noise, severity
        expected = dict(source_image_id=sid, degradation_type=noise, severity=severity,
                        processing_method=method, kernel_size=str(k or ""), split="development",
                        record_type="restoration" if k else "baseline", case_status="success",
                        experiment_id="CE2", reference_status="available", edge_threshold="50.0",
                        gaussian_sigma="0.0" if method == "gaussian" else "",
                        padding_policy=("REPLICATE" if method == "median" else "REFLECT_101") if k else "")
        e.check(all(r[x] == y for x, y in expected.items()), case)
        if key in meta:
            e.check(all(r[x] == y for x, y in meta[key].items()), "Metadata " + case)
            if not k:
                for prefix in ("source", "input"):
                    if r[prefix+"_path"] not in seen:
                        e.load(r, prefix)
                        seen[r[prefix+"_path"]] = True
        else:
            e.check(subset, "Missing source")
        for field in ("source_sha256", "input_sha256", "output_pixel_sha256"):
            e.check(len(bytes.fromhex(r[field])) == 32, field)
        for field in NUMERIC:
            r[field] = float(r[field]) if r[field] else None
        e.check(math.isfinite(r["mse"]) and 0 <= r["mse"] <= 65025 and -1 <= r["ssim"] <= 1, case)
        p = 10*math.log10(65025/r["mse"]) if r["mse"] else math.inf
        e.check(math.isclose(p, r["psnr_db"], abs_tol=EPS), "PSNR")
        ref, proc = (int(r[x+"_edge_count"]) for x in ("reference", "processed"))
        e.check(0 <= min(ref, proc) <= max(ref, proc) <= int(r["width"])*int(r["height"]), case)
        status = ("ok" if proc else "processed_empty") if ref else (
            "reference_empty" if proc else "both_empty")
        e.check(status == r["edge_status"], "Edges")
        for t in (0, 1):
            a, b, f = [r[f"edge_{x}_t{t}"] for x in ("precision", "recall", "f1")]
            if status == "both_empty":
                e.check(a is b is f is None, "Undefined edge")
            else:
                e.check(all(0 <= x <= 1 for x in (a, b, f)) and
                        abs(f - (2*a*b/(a+b) if a+b else 0)) <= EPS, "Edge F1")
        r["tolerance_gap"] = e.delta(r[T1], r[T0])
        if not k:
            baseline = r
            e.check(all(r[x] is None for x in DELTAS+e.TIMES) and (case,) not in by_case, case)
        else:
            check_times(r, by_case[case,])
            for x in e.QUALITY:
                e.check(e.delta(r[x], baseline[x]) == r["delta_"+x], "Delta " + case)
            e.check(all(r[x] == baseline[x] for x in ("input_variant_id", "source_sha256",
                                                       "input_sha256", "document_id")), case)
    cells = groups([r for r in rows if r[K]], FACTORS)
    e.check(len(cells) == 54 and all(len({r[DOC] for r in g}) == 16 for g in cells.values()), "Cells")
    return rows


def finite(values):
    return [x for x in values if x is not None and math.isfinite(x)]


def summarize(rows, keys):
    """First collapse repeated observations within each document."""
    result = []
    for label, cell in sorted(groups(rows, keys).items()):
        docs = groups(cell, [DOC])
        line = dict(zip(keys, label), records=len(cell), documents=len(docs))
        for field in MEASURES:
            raw = [r[field] for r in cell]
            per_doc = []
            for observations in docs.values():
                values = finite(r[field] for r in observations)
                if values:
                    per_doc.append((st.median if field == TIME else st.fmean)(values))
            line[field+"_n"] = len(per_doc)
            line[field+"_missing"] = raw.count(None)
            line[field+"_infinite"] = sum(x is not None and math.isinf(x) for x in raw)
            for name, fun in zip(("mean", "median", "sd", "min", "max"),
                                 (st.fmean, st.median, st.pstdev, min, max)):
                line[field+"_"+name] = fun(per_doc) if per_doc else None
            if field in DELTAS:
                changes = [(-v if field == "delta_mse" else v) for v in finite(raw)]
                for name, n in (("improved", sum(x > EPS for x in changes)),
                                ("worsened", sum(x < -EPS for x in changes)),
                                ("unchanged", sum(abs(x) <= EPS for x in changes))):
                    line[field+"_"+name] = n
        result.append(line)
    return result


def ranking_key(row, primary):
    fields = list(dict.fromkeys([primary, "ssim", "psnr_db", T0, TIME]))
    def value(key):
        v = row[key+("_median" if key == TIME else "_mean")]
        return math.inf if v is None else v if key == TIME else -v
    return tuple(map(value, fields)) + (row[METHOD], int(row[K]))


def rankings(cells):
    result = []
    for _, group in sorted(groups(cells, [NOISE, LEVEL]).items()):
        for obj in OBJECTIVES:
            ordered = sorted(group, key=lambda r: ranking_key(r, obj))
            for i, r in enumerate(ordered, 1):
                r["rank_"+obj] = i
        for r in sorted(group, key=lambda x: x["rank_ssim"]):
            names = FACTORS + ["documents"] + [k+"_mean" for k in e.QUALITY] + [TIME+"_median"]
            result.append({x: r[x] for x in names+["rank_"+k for k in OBJECTIVES]})
    return result


def sensitivity(rows):
    return [r for r in rows if r[DOC] != "dev_clean_001"]


def failures(rows):
    chosen = []
    def pick(rule, pool, field, sign=1, other=None):
        valid = [x for x in pool if x[field] is not None]
        if valid:
            r = min(valid, key=lambda x: (sign*x[field], x["case_id"]))
            chosen.append(dict(rule=rule, comparison_case=other(r) if other else "",
                               **{x: r[x] for x in ["case_id", DOC]+FACTORS+MEASURES}))
    for d in DELTAS[1], DELTAS[2], DELTAS[4]:
        pick("minimum_"+d, rows, d)
    pick("disagreement", [r for r in rows if r["delta_ssim"] > EPS and
                          r["delta_psnr_db"] < -EPS], "delta_psnr_db")
    pick("tolerant_gap", [r for r in rows if r[T1] is not None and r[T1] >= .9], "tolerance_gap", -1)
    small = {r["case_id"][:-1]: r for r in rows if r[K] == "3"}
    trade = []
    for r in rows:
        if r[K] == "7":
            first = small[r["case_id"][:-1]]
            loss = e.delta(first[T0], r[T0])
            if r["psnr_db"] > first["psnr_db"]+EPS and loss is not None and loss > EPS:
                trade.append(dict(r, loss=loss))
    pick("larger_kernel", trade, "loss", -1, lambda r: r["case_id"][:-1]+"3")
    for noise in e.C["noise"]:
        pick("max_gain_"+noise, [r for r in rows if r[NOISE] == noise], "delta_ssim", -1)
    return chosen

def tables(rows):
    restored = [r for r in rows if r[K]]
    baselines = [r for r in rows if not r[K]]
    outputs = {"failure_cases": failures(restored)}
    for prefix, data in [("", restored), ("without_001_", sensitivity(restored))]:
        for name, keys in dict(configuration=FACTORS, noise_type=[NOISE],
                               noise_severity=[NOISE, LEVEL], method=[METHOD], kernel=[K],
                               noise_method_kernel=[NOISE, METHOD, K], document=[DOC],
                               noise_kernel=[NOISE, K], method_kernel=[METHOD, K]).items():
            outputs[prefix+name+"_summary"] = summarize(data, keys)
        outputs[prefix+"baseline_summary"] = summarize(
            sensitivity(baselines) if prefix else baselines, [NOISE, LEVEL])
        cells = outputs[prefix+"configuration_summary"]
        pooled = [dict(r, severity="all") for r in outputs[prefix+"noise_method_kernel_summary"]]
        ranks = rankings([x.copy() for x in cells]+pooled)
        outputs[prefix+"parameter_rankings"] = ranks
        outputs[prefix+"edge_sensitivity"] = [
            dict(**{x: r[x] for x in FACTORS+[T0+"_mean", T1+"_mean", "rank_"+T0, "rank_"+T1]},
                 gap=e.delta(r[T1+"_mean"], r[T0+"_mean"])) for r in ranks]
    lookup = {tuple(r[x] for x in FACTORS): r for r in outputs["without_001_parameter_rankings"]}
    compare = []
    for r in outputs["parameter_rankings"]:
        alt = lookup[tuple(r[x] for x in FACTORS)]
        line = {k: r[k] for k in FACTORS}
        for obj in OBJECTIVES:
            line[obj+"_rank16"] = r["rank_"+obj]
            line[obj+"_rank15"] = alt["rank_"+obj]
        compare.append(line)
    outputs["conditional_reference_sensitivity"] = compare
    return outputs


def verification_cases(rows):
    # Cover three sizes, three filters, three severities and both noises.
    return [next(r for r in rows if r[DOC] == sid and r[NOISE] == noise and
                 r[LEVEL] == level and r[METHOD] == method and r[K] == k)
            for sid, noise, level, method, k in zip(
                ["dev_clean_002", "dev_clean_008", "dev_clean_012"],
                [e.C["noise"][0], e.C["noise"][1], e.C["noise"][0]],
                e.C["severity"], e.C["filters"], ["3", "5", "7"])]


def restore(row):
    clean = e.load(row, "source")
    noisy = e.load(row, "input")
    method = row[METHOD]
    image = e.FILTERS[method](noisy, **e.arguments(method, int(row[K])))
    e.check(e.pixels(image) == row["output_pixel_sha256"], "Pixel mismatch")
    return clean, noisy, image


def replay(rows, folder=None):
    """Recalculate using standalone interfaces, including both matching radii."""
    from evaluation import calculate_mse, calculate_psnr, calculate_ssim, calculate_edge_metrics
    for row in verification_cases(rows):
        ref, noisy, image = restore(row)
        if folder:
            import numpy as np
            e.check(np.array_equal(image, e.cv2.imdecode(np.frombuffer(
                (folder / (row["case_id"]+".png")).read_bytes(), np.uint8), -1)), "Review PNG")
        for r, im in ((row, image), (next(b for b in rows if not b[K] and
                       b["input_variant_id"] == row["input_variant_id"]), noisy)):
            e.check(e.pixels(im) == r["output_pixel_sha256"], "Pixel hash")
            actual = dict(mse=calculate_mse(ref, im), psnr_db=calculate_psnr(ref, im),
                          ssim=calculate_ssim(ref, im))
            for t in (0, 1):
                ed = calculate_edge_metrics(ref, im, tolerance=t)
                for key in ("edge_f1", "edge_precision", "edge_recall"):
                    actual[f"{key}_t{t}"] = ed[key]
                for key in ("reference_edge_count", "processed_edge_count", "edge_status"):
                    e.check(str(ed[key]) == r[key], key)
            for key, x in actual.items():
                e.check(x == r[key] or math.isclose(x, r[key], abs_tol=EPS, rel_tol=0), key)
            print("Verified", r["case_id"], flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify existing tables and figures")
    parser.add_argument("--review", action="store_true", help="Use review-only metadata subsets")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    rows = validate(subset=args.review)
    results = tables(rows)
    if args.review:
        e.check(args.check and len(e.metadata()) == 3, "Expected isolated package")
    for name, data in results.items():
        path = OUT / (name+".csv")
        if args.check:
            expected = [{k: str(v) if v is not None else "" for k, v in r.items()} for r in data]
            e.check(expected == e.read(path), name)
        else:
            e.write(path, data)
    from .figures_2 import render, verify
    if not args.check:
        render(rows, results)
    verify(results)
    print("Validated 960 cases, 4320 samples and", len(results), "tables", flush=True)
    if args.replay:
        replay(rows, Path("review_only/processed") if args.review else None)


if __name__ == "__main__":
    main()
