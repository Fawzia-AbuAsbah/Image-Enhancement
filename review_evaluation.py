"""Task 4 validation only. Run from the repository or the extracted review ZIP."""
import csv
import hashlib
import json
import math
import os
import platform
from pathlib import Path

import cv2
import numpy as np
import skimage
from PIL import Image, ImageDraw, ImageFont
from skimage import metrics

import evaluation as ev
from spatial_filters import median_filter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs/evaluation_review"
# Fixed before measurement. Coordinates identify display details only.
CASES = {
    "dev_clean_002": ("gaussian_noise", 255, 740),
    "dev_clean_008": ("salt_and_pepper", 695, 630),
    "dev_clean_012": ("gaussian_noise", 190, 685),
}
SIZE = 3
THRESHOLD = 50.0
RADIUS = 1


def read(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name: str, rows: list[dict]) -> None:
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def distance(a: float, b: float) -> float:
    """Handle matching infinities before arithmetic."""
    return 0.0 if a == b else abs(a - b)


def math_checks() -> None:
    a = np.array([[100, 120], [140, 160]], np.uint8)
    b = np.array([[110, 115], [130, 165]], np.uint8)
    x, y = np.random.default_rng(42).integers(0, 256, (2, 41, 53), dtype=np.uint8)
    zero = np.zeros((9, 9), np.uint8)
    cases = [
        ("manual", a, b, [62.5, 30.172003435238352]),
        ("one_gray_level", zero[:1, :1], zero[:1, :1]+1, [1, 48.1308036086791]),
        ("extremes", zero, zero+255, [65025, 0, 0.01**2/(1+0.01**2)]),
        ("identical", x, x, [0, math.inf, 1]),
        ("seed42", x, y, [None]*3),
        ("inverted", x, 255-x, [None]*3),
    ]
    rows = []
    for name, ref, test, expected in cases:
        actual = [ev.calculate_mse(ref, test), ev.calculate_psnr(ref, test)]
        # scikit-image divides by zero for exact identity, as expected.
        with np.errstate(divide="ignore"):
            baseline = [metrics.mean_squared_error(ref, test),
                        metrics.peak_signal_noise_ratio(ref, test, data_range=255)]
        if min(ref.shape) >= 7:
            actual.append(ev.calculate_ssim(ref, test))
            baseline.append(metrics.structural_similarity(
                ref, test, win_size=7, channel_axis=None, data_range=255,
                gaussian_weights=False, use_sample_covariance=True, K1=0.01, K2=0.03))
        for j, value in enumerate(actual):
            atol = 0 if j == 0 else 1e-12
            diff = distance(value, float(baseline[j]))
            known = expected[j]
            ok = diff <= atol and (known is None or distance(value, known) <= atol)
            rows.append(dict(case_id=name, width=ref.shape[1], height=ref.shape[0],
                             metric=("mse", "psnr_db", "ssim")[j], expected=known,
                             actual=value, library=baseline[j], absolute_difference=diff,
                             tolerance=atol, passed=ok))
    write("mathematical_validation.csv", rows)
    if not all(r["passed"] for r in rows):
        raise ValueError("Numerical validation failed")
    print(len(rows), "numerical checks passed", flush=True)


def load(path: str, sha: str, shape: tuple[int, int]) -> ev.Image:
    p = ROOT / path
    if p.resolve() != p.absolute():
        raise ValueError(f"Redirected file: {path}")
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"Hash mismatch: {path}")
    a = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None or a.dtype != np.uint8 or a.shape != shape:
        raise ValueError(f"Invalid grayscale raster: {path}")
    return a


def inputs():
    """Require one matching clean parent and one approved moderate variant."""
    refs = read("dataset/metadata.csv")
    variants = read("outputs/degradations/degradation_metadata.csv")
    for key, (method, _, _) in CASES.items():
        source, = [r for r in refs if r["image_id"] == key]
        name = f"{key}__{method}__moderate"
        row, = [r for r in variants if r["variant_id"] == name]
        if (source["split"], source["image_type"], source["file_path"]) != (
                "development", "clean", f"development/clean/{key}.png"):
            raise ValueError(f"Invalid clean source: {key}")
        expected = dict(source_image_id=key, split="development", degradation_type=method,
                        document_id=source["document_id"], severity="moderate", dtype="uint8",
                        source_path="dataset/" + source["file_path"], source_sha256=source["sha256"],
                        width=source["width"], height=source["height"],
                        output_path=f"outputs/degradations/development/{method}/moderate/{name}.png")
        if any(row[k] != v for k, v in expected.items()):
            raise ValueError(f"Incorrect lineage: {name}")
        shape = int(row["height"]), int(row["width"])
        yield row, load(row["source_path"], row["source_sha256"], shape), load(
            row["output_path"], row["output_sha256"], shape)


def metrics_row(row: dict, ref: ev.Image, a: ev.Image, method: str) -> dict:
    core = ev.evaluate_image(ref, a)
    edges = ev.calculate_edge_metrics(ref, a, threshold=THRESHOLD, tolerance=RADIUS)
    params = {"kernel_size": SIZE, "border": "replicate"} if method == "median_filter" else {}
    return dict(case_id=row["variant_id"] + "__" + method,
                source_image_id=row["source_image_id"], source_path=row["source_path"],
                source_sha256=row["source_sha256"], input_variant_id=row["variant_id"],
                input_sha256=row["output_sha256"], degradation_type=row["degradation_type"],
                severity=row["severity"], processing_method=method,
                processing_parameters=json.dumps(params, sort_keys=True),
                width=row["width"], height=row["height"], mse=core["mse"],
                psnr_db=core["psnr"], ssim=core["ssim"], reference_status=core["reference_status"],
                **edges)


def text(canvas, x, y, label, size=21, color="#13334a"):
    for family in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(family, size)
            break
        except OSError:
            continue
    else:
        font = ImageFont.load_default(size=size)
    ImageDraw.Draw(canvas).text((x, y), label, font=font, fill=color)


def sheet(edges: bool) -> Image.Image:
    canvas = Image.new("RGB", (1560, 1350), "#eff3f6")
    ImageDraw.Draw(canvas).rectangle((0, 0, 1560, 100), fill="#13334a")
    title = "Edge overlap    /    Sobel 3 x 3, magnitude >= 50, tolerance 1" if edges else "Full-page metrics    /    fixed median 3 x 3"
    subtitle = "White = edge, black = background. Maps shown before tolerance matching." if edges else "Metrics use the complete page. Display values are rounded."
    text(canvas, 24, 10, title, 32, "white")
    text(canvas, 24, 58, "Task 4 integration    |    1:1 crops    |    " + subtitle, 21, "#a6e5d7")
    for j, label in enumerate(("Clean reference", "Noisy input", "Median 3 x 3")):
        text(canvas, 24 + j*512, 121, label, 24, "#007269")
    return canvas


def show(canvas, index, row, images, scores, edges):
    key = row["source_image_id"]
    method, x, y = CASES[key]
    top = 172 + index*391
    text(canvas, 24, top, f"{key}    /    {method}    /    moderate    /    crop ({x}, {y})", 21)
    for j, a in enumerate(images):
        left = 24 + j*512
        # Compute gradients on the whole page before cropping for display.
        preview = ev.sobel_edges(a, threshold=THRESHOLD) if edges else a
        region = preview[y:y+240, x:x+488]
        if edges:
            region = region.astype(np.uint8)*255
        canvas.paste(Image.fromarray(region), (left, top+38))
        if j == 0:
            labels = ("Aligned ground truth", f"{a.shape[1]} x {a.shape[0]} pixels")
        else:
            s = scores[j-1]
            if edges:
                labels = (f"Precision {s['edge_precision']:.4f}     Recall {s['edge_recall']:.4f}",
                          f"F1 {s['edge_f1']:.4f}     Edges {s['processed_edge_count']:,}")
            else:
                labels = (f"MSE {s['mse']:.3f}     PSNR {s['psnr_db']:.3f} dB",
                          f"SSIM {s['ssim']:.5f}     Edge F1 {s['edge_f1']:.4f}")
        for line, label in enumerate(labels):
            text(canvas, left, top+290+line*30, label, 20, "#00685d" if j else "#415b6d")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    math_checks()
    quality, timings = [], []
    pages, edges = sheet(False), sheet(True)
    for index, (row, clean, noisy) in enumerate(inputs()):
        timing = ev.measure_runtime(median_filter, noisy, kernel_size=SIZE)
        filtered = timing.result
        scores = [metrics_row(row, clean, noisy, "unfiltered"),
                  metrics_row(row, clean, filtered, "median_filter")]
        quality.extend(scores)
        timings.append(dict(case_id=scores[1]["case_id"], warmup=1, repetitions=5,
                            durations_ms=json.dumps(timing.durations_ms),
                            median_ms=timing.median_ms, mean_ms=timing.mean_ms,
                            min_ms=timing.min_ms, max_ms=timing.max_ms, population_std_ms=timing.std_ms,
                            python=platform.python_version(), numpy=np.__version__, opencv=cv2.__version__,
                            skimage=skimage.__version__, system=platform.platform(),
                            processor=platform.processor(), logical_cpus=os.cpu_count(),
                            opencv_threads=cv2.getNumThreads(), clock="perf_counter_ns"))
        for canvas, binary in [(pages, False), (edges, True)]:
            show(canvas, index, row, (clean, noisy, filtered), scores, binary)
        print(row["variant_id"], "validated", flush=True)
    write("representative_metrics.csv", quality)
    write("runtime_validation.csv", timings)
    pages.save(OUT / "representative_evaluation.png")
    edges.save(OUT / "edge_comparison.png")


if __name__ == "__main__":
    main()
