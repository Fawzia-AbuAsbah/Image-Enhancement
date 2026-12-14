"""Reference scoring and private in-memory downloads."""
import csv
import io
import json
import zipfile
import evaluation as ev
from .image_io import digest, png
from .pipeline import REGISTRY


def score(ref, image):
    if ref is None:
        return dict(reference_status="unavailable", mse=None, psnr=None, ssim=None,
                    exact=None, tolerant=None, edge_status="unavailable")
    if ref.shape != image.shape:
        raise ValueError("Reference dimensions differ. Choose an aligned reference without resizing.")
    edges = ev.sobel_edges(ref)
    other = ev.sobel_edges(image)
    exact, tolerant = (ev.compare_edge_maps(edges, other, tolerance=t) for t in (0, 1))
    return dict(reference_status="available", mse=ev.calculate_mse(ref, image),
                psnr=ev.calculate_psnr(ref, image),
                ssim=ev.calculate_ssim(ref, image) if min(image.shape) >= 7 else None,
                exact=exact["edge_f1"], tolerant=tolerant["edge_f1"], edge_status=exact["edge_status"])


def evaluate(result, ref):
    return {name: score(ref, image) for name, image in
            (("input", result.original), ("final", result.final))}


def as_json(data):
    return json.dumps(data, indent=2, allow_nan=False).encode()


def bundle(result, metrics, reference=None, include=False, provenance=None):
    if result.error:
        raise ValueError("Only completed runs can be exported.")
    config = dict(dtype="uint8", shape=result.original.shape, input_sha256=digest(result.original),
                  source=provenance, stages=[])
    log = io.StringIO(newline="")
    writer = csv.writer(log)
    writer.writerow(["stage", "method", "single_run_ms"])
    files = {"input.png": png(result.original)}
    for i, (s, im, ms) in enumerate(zip(result.stages, result.images, result.timings), 1):
        config["stages"].append(dict(id=s.uid, algorithm=s.method, parameters=s.params(),
                                     boundary=REGISTRY[s.method].border, output_sha256=digest(im)))
        writer.writerow([i, s.method, ms])
        files[f"intermediate/stage_{i:02}.png"] = png(im)
    if include and reference is not None:
        files["reference.png"] = png(reference)
    files.update({"final.png": files[f"intermediate/stage_{len(result.images):02}.png"],
                  "pipeline_config.json": as_json(config),
                  "metrics.json": as_json({k: ev.json_ready(v) for k, v in metrics.items()}),
                  "processing_log.csv": log.getvalue().encode(),
                  "README.txt": b"DocuRestore | Single-run filter times in ms. PNG files are full-size grayscale. "
                                b"Hashes use Python str(shape) followed by C-order uint8 bytes. "
                                b"PSNR in dB. inf denotes exact identity, null denotes unavailable. "
                                b"SSIM window 7. Sobel threshold 50, exact radius 0, tolerant radius 1."})
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    files["processing.zip"] = stream.getvalue()
    return files
