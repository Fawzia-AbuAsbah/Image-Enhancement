"""Run the Task 3 correctness review from the project or extracted review ZIP."""
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import spatial_filters as sf

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs/spatial_filter_review"
SAMPLES = {
    "dev_clean_002": ("Academic text", 255, 740),
    "dev_clean_008": ("Arabic report", 695, 630),
    "dev_clean_012": ("Numerical table", 190, 685),
}
NOISE = ("gaussian_noise", "salt_and_pepper")
SIZES = (3, 5, 7)
SIGMA = 0.0  # OpenCV automatic selection, fixed policy across the review.
ATOL = 1e-10
INK, TEAL, BG = "#132e44", "#02685f", "#eef3f5"


def read(path: str) -> list[dict[str, str]]:
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name: str, rows: list[dict]) -> None:
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load(relative: str, checksum: str, shape: tuple[int, int]) -> sf.Image:
    path = ROOT / relative
    if path.resolve() != path.absolute():
        raise ValueError(f"Redirected file: {relative}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"Hash mismatch before filtering: {relative}")
    a = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None or a.shape != shape or a.dtype != np.uint8:
        raise ValueError(f"Unexpected pixels: {relative}")
    return a


def inputs():
    sources = read("dataset/metadata.csv")
    variants = read("outputs/degradations/degradation_metadata.csv")
    for key in SAMPLES:
        source, = [r for r in sources if r["image_id"] == key]
        clean_path = f"dataset/development/clean/{key}.png"
        if (source["split"], source["image_type"], "dataset/" + source["file_path"]) != (
                "development", "clean", clean_path):
            raise ValueError(f"Invalid reference: {key}")
        shape = (int(source["height"]), int(source["width"]))
        clean = load(clean_path, source["sha256"], shape)
        for method in NOISE:
            name = f"{key}__{method}__moderate"
            row, = [r for r in variants if r["variant_id"] == name]
            path = f"outputs/degradations/development/{method}/moderate/{name}.png"
            expected = dict(source_image_id=key, document_id=source["document_id"],
                            source_path=clean_path, source_sha256=source["sha256"],
                            split="development", degradation_type=method, severity="moderate",
                            output_path=path, dtype="uint8", width=source["width"], height=source["height"])
            if any(row[k] != v for k, v in expected.items()):
                raise ValueError(f"Incorrect variant lineage: {name}")
            yield key, row, clean, load(path, row["output_sha256"], shape)


def float_comparison() -> None:
    """Check signed convolution separately from quantized mean filtering."""
    small = np.arange(1, 10, dtype=np.uint8).reshape(3, 3)
    manual = np.array([[0, 1, 2], [0, 0, 0], [0, 0, -1]])
    rng = np.random.default_rng(42)
    random_image = rng.integers(0, 256, (131, 97), dtype=np.uint8)
    rectangular = rng.uniform(-1, 1, (3, 5))
    rows = []
    for case, image, kernel in [("manual", small, manual),
                                ("seed42_rectangular", random_image, rectangular)]:
        for mode, border in [("zero", cv2.BORDER_CONSTANT), ("replicate", cv2.BORDER_REPLICATE),
                             ("reflect101", cv2.BORDER_REFLECT_101)]:
            response = sf.convolve2d_from_scratch(image, kernel, padding=mode)
            ref = cv2.filter2D(image, cv2.CV_64F, kernel[::-1, ::-1], borderType=border)
            delta = np.abs(response - ref)
            rows.append(dict(case=case, padding=mode, max_abs=float(delta.max()),
                             mean_abs=float(delta.mean()), atol=ATOL, rtol=0,
                             outside_tolerance=int(np.count_nonzero(delta > ATOL)),
                             minimum_response=float(response.min())))
            np.testing.assert_allclose(response, ref, atol=ATOL, rtol=0)
            if case == "manual" and mode == "zero":
                np.testing.assert_array_equal(response, [[4, 13, 16], [7, 21, 23], [0, -4, -5]])
                assert cv2.filter2D(image, cv2.CV_64F, kernel)[1, 1] == -1
    write("float_convolution.csv", rows)


def text(draw, x, y, message, size=22, color=INK):
    for family in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            face = ImageFont.truetype(family, size)
            break
        except OSError:
            continue
    else:
        face = ImageFont.load_default(size=size)
    draw.text((x, y), message, font=face, fill=color)


def page(title, note, width, height):
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, width, 103), fill=INK)
    text(draw, 26, 13, title, 34, "white")
    text(draw, 27, 62, note, 19, "#a6e5d7")
    return canvas, draw


def boundaries() -> None:
    canvas, draw = page("Boundary extension    /    one row",
                        "Input [10, 20, 40]     |     Kernel [1, 1, 1]     |     Teal cells are padding",
                        1130, 490)
    a = np.array([[10, 20, 40]], np.uint8)
    for j, (mode, rule) in enumerate([("reflect101", "reflect"), ("replicate", "edge"),
                                     ("zero", "constant")]):
        y = 178 + j*96
        text(draw, 30, y+17, mode, 25)
        values = np.pad(a[0], 1, mode=rule)
        for i, v in enumerate(values):
            x = 242 + i*93
            draw.rectangle((x, y, x+87, y+67), fill=TEAL if i in (0, 4) else "white")
            text(draw, x+27, y+16, str(v), 26, "white" if i in (0, 4) else INK)
        response = sf.convolve2d_from_scratch(a, [[1, 1, 1]], padding=mode)
        text(draw, 765, y+17, str(response.astype(int)[0].tolist()), 25)
    text(draw, 242, 125, "Extended samples", 21, TEAL)
    text(draw, 765, 125, "Window sums", 21, TEAL)
    canvas.save(OUT / "padding.png")


def crop(a, x, y):
    return Image.fromarray(a[y:y+240, x:x+488])


def differences(source, cv_mean, scratch, delta, x, y):
    maximum = int(delta.max())
    canvas, draw = page("Mean filter    /    7 x 7    /    dev_clean_002",
                        f"{source}    |    Full-image max error = {maximum}    |    Absolute difference: 0 black, 255 white, no scaling",
                        1550, 430)
    for i, (name, pixels) in enumerate([("OpenCV", cv_mean), ("NumPy", scratch),
                                       ("Absolute difference", delta)]):
        left = 24 + i*510
        text(draw, left, 123, name, 23, TEAL)
        canvas.paste(crop(pixels, x, y), (left, 168))
    canvas.save(OUT / "mean_difference.png")


def review(key: str, row: dict, clean: sf.Image, noisy: sf.Image) -> list[dict]:
    title, x, y = SAMPLES[key]
    method = row["degradation_type"]
    params = "   ".join(f"{k}={v}" for k, v in json.loads(row["parameters"]).items())
    canvas, draw = page(f"{title}    /    {key}    /    {method.replace('_', ' ')}",
                        f"Moderate    {params}     |     Native 488 x 240 details at ({x}, {y})     |     Gaussian sigma = 0 (OpenCV auto)",
                        1830, 1270)
    thumb = Image.fromarray(clean)
    thumb.thumbnail((258, 340))
    canvas.paste(thumb, (20, 163))
    sx, sy = thumb.width/clean.shape[1], thumb.height/clean.shape[0]
    draw.rectangle((20+x*sx, 163+y*sy, 20+(x+488)*sx, 163+(y+240)*sy), outline="#e05326", width=3)
    text(draw, 20, 121, "Page location", 21, TEAL)
    for i, (label, a) in enumerate([("Clean reference", clean), ("Noisy input", noisy)]):
        left = 298 + i*512
        text(draw, left, 121, label, 22, TEAL)
        canvas.paste(crop(a, x, y), (left, 163))
    text(draw, 1330, 162, "Boundary rules", 22, TEAL)
    text(draw, 1330, 211, "Mean, Gaussian     REFLECT_101", 20)
    text(draw, 1330, 250, "Median                    REPLICATE", 20)
    text(draw, 1330, 330, "Same input for every cell", 20, TEAL)
    for j, label in enumerate(("Mean", "Median", "Gaussian")):
        text(draw, 298 + j*512, 436, label, 23, TEAL)
    results = []
    for i, k in enumerate(SIZES):
        top = 482 + i*262
        text(draw, 58, top+96, f"{k} x {k}", 36)
        start = perf_counter()
        ref = sf.mean_filter(noisy, k)
        mid = perf_counter()
        scratch = sf.mean_filter_from_scratch(noisy, k)
        end = perf_counter()
        delta = cv2.absdiff(ref, scratch)
        results.append(dict(source_image_id=key, noise=method, severity="moderate",
                            width=noisy.shape[1], height=noisy.shape[0], kernel_size=k,
                            max_abs=int(delta.max()), mean_abs=float(delta.mean()),
                            mismatches=int(np.count_nonzero(delta)), exact=not delta.any(),
                            opencv_seconds=f"{mid-start:.9f}", numpy_seconds=f"{end-mid:.9f}"))
        if key == "dev_clean_002" and k == 7 and method == "gaussian_noise":
            differences(method, ref, scratch, delta, x, y)
        del scratch, delta
        for j, name in enumerate(("mean", "median", "gaussian")):
            if name == "mean":
                filtered = ref
            elif name == "median":
                filtered = sf.median_filter(noisy, k)
            else:
                filtered = sf.gaussian_filter(noisy, k, SIGMA)
            canvas.paste(crop(filtered, x, y), (298 + j*512, top))
            if key == "dev_clean_002" and k == 5:
                filename = f"{row['variant_id']}__{name}_5.png"
                Image.fromarray(filtered).save(OUT / "full_resolution" / filename, compress_level=2)
            del filtered
        del ref
    canvas.save(OUT / (row["variant_id"] + ".png"))
    return results


def main() -> None:
    (OUT / "full_resolution").mkdir(parents=True, exist_ok=True)
    float_comparison()
    boundaries()
    rows = []
    for key, row, clean, noisy in inputs():
        rows.extend(review(key, row, clean, noisy))
        print(row["variant_id"], "checked", flush=True)
    write("mean_comparison.csv", rows)
    if len(rows) != 18 or not all(r["exact"] for r in rows):
        raise RuntimeError("Inspect mean_comparison.csv for incomplete cases or differences")
    print("18 exact full-resolution mean comparisons")


if __name__ == "__main__":
    main()
