"""Run from the project root with python -m experiments.experiment_2 [--smoke]."""
import argparse
import csv
from datetime import datetime
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import random
import tempfile
import time

import cv2
import numpy as np
import skimage

import evaluation as ev
import spatial_filters as sf

OUT = Path("outputs/experiment_2")
SOURCE = Path("dataset/metadata.csv")
VARIANT = Path("outputs/degradations/degradation_metadata.csv")
CONFIG = Path(__file__).with_name("experiment_2_config.json")
DIGEST = "af2463163e7e25869628832fd3abb6b371f49c436a57105b5cfc3e259940a63c"
C = json.loads(CONFIG.read_text(encoding="utf8"))
QUALITY = ["mse", "psnr_db", "ssim", "edge_f1_t1", "edge_f1_t0"]
TIMES = ["runtime_" + x + "_ms" for x in ("median", "mean", "min", "max", "std")]
FILTERS = dict(mean=sf.mean_filter, median=sf.median_filter, gaussian=sf.gaussian_filter)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate_config(config):
    check(sha(CONFIG.read_bytes().replace(b"\r\n", b"\n")) == DIGEST and
          config == json.loads(CONFIG.read_text(encoding="utf8")), "Changed design")


def read(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def plan():
    validate_config(C)
    rng = random.Random(C["order_seed"])
    sources = C["sources"].copy()
    rng.shuffle(sources)
    for source in sources:
        variants = list(itertools.product(C["noise"], C["severity"]))
        rng.shuffle(variants)
        for noise, severity in variants:
            methods = list(itertools.product(C["filters"], C["kernels"]))
            rng.shuffle(methods)
            for method, k in [("baseline", None)] + methods:
                key = f"{source}__{noise}__{severity}__{method}{k or ''}"
                yield key, source, noise, severity, method, k


def pair(s, v, source, noise, severity):
    name = f"{source}__{noise}__{severity}"
    check(source in C["sources"] and noise in C["noise"] and severity in C["severity"]
          and s["image_id"] == source and s["split"] == "development"
          and s["image_type"] == "clean" and s["dtype"] == "uint8"
          and s["file_path"] == f"development/clean/{source}.png", source)
    expected = dict(source_image_id=source, document_id=s["document_id"],
                    source_path="dataset/" + s["file_path"], source_sha256=s["sha256"],
                    split="development", degradation_type=noise, severity=severity,
                    width=s["width"], height=s["height"], dtype="uint8", variant_id=name,
                    output_path=f"outputs/degradations/development/{noise}/{severity}/{name}.png")
    check(all(v[k] == val for k, val in expected.items()), name)
    return dict(source_image_id=source, document_id=s["document_id"],
                source_path=v["source_path"], source_sha256=s["sha256"],
                input_variant_id=name, input_path=v["output_path"], input_sha256=v["output_sha256"],
                split="development", degradation_type=noise, severity=severity,
                degradation_parameters=v["parameters"], master_seed=v["master_seed"],
                effective_seed=v["effective_seed"], width=v["width"], height=v["height"])


def metadata():
    sources = read(SOURCE)
    variants = read(VARIANT)
    result = {}
    for v in variants:
        if v["degradation_type"] in C["noise"]:
            source = v["source_image_id"]
            s, = [x for x in sources if x["image_id"] == source]
            key = source, v["degradation_type"], v["severity"]
            check(key not in result, "Duplicate variant")
            result[key] = pair(s, v, *key)
    return result


def load(row, prefix):
    data = Path(row[prefix + "_path"]).read_bytes()
    check(sha(data) == row[prefix + "_sha256"], "File digest")
    im = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    check(im.dtype == np.uint8 and im.shape == (int(row["height"]), int(row["width"])), "Shape")
    im.flags.writeable = False
    return im


def pixels(im):
    return sha(f"uint8:{im.shape[0]}x{im.shape[1]}:C:".encode() + im.tobytes("C"))


def scores(clean, edges, image):
    result = ev.evaluate_image(clean, image)
    result["psnr_db"] = result.pop("psnr")
    mask = ev.sobel_edges(image, threshold=50.0)
    for t in (1, 0):
        e = ev.compare_edge_maps(edges, mask, tolerance=t)
        for key in ("edge_precision", "edge_recall", "edge_f1"):
            result[f"{key}_t{t}"] = e[key]
    for key in ("edge_status", "reference_edge_count", "processed_edge_count"):
        result[key] = e[key]
    return result


def delta(x, y):
    if x is None or y is None or x == y == float("inf"):
        return None
    return x - y


def arguments(method, k):
    return dict(kernel_size=k, **({"sigma": 0.0} if method == "gaussian" else {}))


def evaluate(spec, order, meta, clean, edges, noisy, baseline):
    case, _, _, _, method, k = spec
    row = dict(experiment_id=C["experiment_id"], case_id=case,
               record_type="restoration" if k else "baseline", **meta,
               processing_method=method, kernel_size=k,
               gaussian_sigma=0.0 if method == "gaussian" else None,
               padding_policy=("REPLICATE" if method == "median" else "REFLECT_101") if k else None,
               edge_threshold=50.0, execution_order=order, case_status="success")
    durations = []
    image = noisy
    stats = [None] * 5
    if k:
        check(baseline["input_variant_id"] == meta["input_variant_id"], "Wrong baseline")
        timing = ev.measure_runtime(FILTERS[method], noisy, **arguments(method, k), **C["timing"])
        image, durations, *stats = timing
    row.update(scores(clean, edges, image))
    for key in QUALITY:
        row["delta_" + key] = delta(row[key], baseline[key]) if k else None
    row.update(zip(TIMES, stats))
    row["output_pixel_sha256"] = pixels(image)
    return row, [dict(case_id=case, repetition_index=i, runtime_ms=d)
                 for i, d in enumerate(durations, 1)]


def now():
    return datetime.now().astimezone().isoformat()


def run(out, smoke=False):
    specs = list(plan())
    if smoke:
        specs = [s for s in specs if s[1:4] == ("dev_clean_012", "gaussian_noise", "moderate")]
    meta = metadata()
    check(len(meta) == 96 and len({m["document_id"] for m in meta.values()}) == 16, "Matrix")
    out.mkdir(parents=True, exist_ok=True)
    env = dict(system=platform.platform(), processor=platform.processor(), python=platform.python_version(),
               numpy=np.__version__, opencv=cv2.__version__, skimage=skimage.__version__,
               logical_cpus=os.cpu_count(), opencv_threads=cv2.getNumThreads(),
               timing="Filter only, perf_counter_ns / 1e6 ms, one warmup, five samples, population SD")
    state = out / "run_manifest.json"
    manifest = dict(config=DIGEST, environment=env, smoke=smoke, started=now(),
                    status="partial", segments=[], errors=[])
    if state.exists():
        old = json.loads(state.read_text())
        check(all(old[x] == manifest[x] for x in ("config", "environment", "smoke"))
              and old["status"] == "partial", "Incompatible or already complete")
        manifest = old
    save(out / "environment.json", env)
    checkpoint = out / "checkpoint.json"
    rows, samples = json.loads(checkpoint.read_text()) if checkpoint.exists() else ([], [])
    check([r["case_id"] for r in rows] == [s[0] for s in specs[:len(rows)]]
          and len(rows) % 10 == 0 and len(samples) == len(rows)//10*45, "Invalid checkpoint")
    start = time.perf_counter()
    manifest["segments"].append(dict(start=now(), offset=len(rows)))
    save(state, manifest)
    source = None
    try:
        for i, spec in enumerate(specs[len(rows):], len(rows)+1):
            case, sid, noise, severity, method, k = spec
            m = meta[sid, noise, severity]
            if sid != source:
                clean = load(m, "source")
                edges = ev.sobel_edges(clean)
                source = sid
            if not k:
                noisy = load(m, "input")
                baseline = None
            row, times = evaluate(spec, i, m, clean, edges, noisy, baseline)
            if not k:
                baseline = row
            rows.append(row)
            samples.extend(times)
            if i % 10 == 0:
                # Strict JSON checkpoints also support synthetic exact restorations.
                save(checkpoint, [[ev.json_ready(r) for r in rows], samples])
                manifest["segments"][-1].update(seconds=time.perf_counter()-start, end=now())
                save(state, manifest)
                print(now(), i, "/", len(specs), case, round(time.perf_counter()-start, 2), flush=True)
        write(out / "raw_results.csv", rows)
        write(out / "runtime_samples.csv", samples)
        manifest.update(status="smoke" if smoke else "complete", ended=now(), records=len(rows),
                        samples=len(samples), filter_calls=len(samples)//5*6,
                        seconds=sum(x.get("seconds", 0) for x in manifest["segments"]))
        save(state, manifest)
        checkpoint.unlink()
    except Exception as exc:
        manifest["errors"].append([now(), case, repr(exc)])
        save(state, manifest)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    if parser.parse_args().smoke:
        with tempfile.TemporaryDirectory() as folder:
            run(Path(folder), True)
            print((Path(folder) / "raw_results.csv").stat().st_size, "raw bytes")
    else:
        run(OUT)
