"""Offline checks for the frozen Task 1 corpus. No restoration or scoring."""
import csv
import hashlib
import io
import random
import re
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "dataset"
FIELDS = """image_id document_id file_path split image_type document_type language
source_name source_url download_url license license_url attribution access_date
original_filename original_format original_width original_height width height
dtype degradation_notes preprocessing_notes sha256 source_sha256
stratum position source_kind pdf_page render_dpi renderer rights_statement""".split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="module")
def rows():
    with (ROOT / "metadata.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_distribution(rows):
    assert len(rows) == 30
    assert Counter((r["split"], r["image_type"]) for r in rows) == {
        ("development", "clean"): 16, ("development", "real_degraded"): 4,
        ("testing", "clean"): 8, ("testing", "real_degraded"): 2,
    }


def test_identity_and_provenance(rows):
    for field in ("image_id", "document_id", "file_path", "source_url",
                  "download_url", "source_sha256", "sha256"):
        assert len({r[field] for r in rows}) == 30, field
    for r in rows:
        assert all(r[k].strip() for k in FIELDS)
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", r["document_id"])
        assert re.fullmatch(r"[0-9a-f]{64}", r["source_sha256"])
        assert all(r[k].startswith("https://") for k in
                   ("source_url", "license_url", "download_url"))
        date.fromisoformat(r["access_date"])
    dev = {r["document_id"] for r in rows if r["split"] == "development"}
    assert dev.isdisjoint(r["document_id"] for r in rows if r["split"] == "testing")


def test_fixed_split(rows):
    # Replay the original slot draw. The one-time refinement changed works,
    # never the held-out position within any stratum.
    rng = random.Random(42)
    assert {int(r["stratum"]) for r in rows} == set(range(1, 12))
    for group in range(1, 12):
        batch = [r for r in rows if int(r["stratum"]) == group]
        size = 3 if group <= 8 else 2
        assert sorted(int(r["position"]) for r in batch) == list(range(size))
        held_out = rng.randrange(size) if group <= 10 else -1
        for row in batch:
            assert row["image_type"] == ("clean" if group <= 8 else "real_degraded")
            expected = "testing" if int(row["position"]) == held_out else "development"
            assert row["split"] == expected


def test_refinement_history(rows):
    path = ROOT.parent / "outputs/dataset_review/refinement_log.csv"
    with path.open(encoding="utf-8", newline="") as f:
        history = list(csv.DictReader(f))
    assert len(history) == len({h["previous_document_id"] for h in history}) == 30
    current = {r["image_id"]: r for r in rows}
    assert {h["final_image_id"] for h in history} == set(current)
    for h in history:
        row = current[h["final_image_id"]]
        assert h["previous_image_id"] == row["image_id"]
        assert h["previous_split"] == h["final_split"] == row["split"]
        assert h["final_document_id"] == row["document_id"]
        assert h["final_source"] == row["source_url"]
        changed = h["decision"] == "replace"
        assert h["decision"] in {"replace", "retain"} and h["reason"].strip()
        assert changed == (row["source_kind"] == "pdf_render")
        assert changed == (row["document_id"] != h["previous_document_id"])
        assert changed == (row["source_sha256"] != h["previous_source_sha256"])


def test_source_dimensions(rows):
    renders = Counter()
    for r in rows:
        if r["source_kind"] == "native_raster":
            assert r["original_format"] in {"JPEG", "PNG", "TIFF"}
            assert (r["width"], r["height"]) == (r["original_width"], r["original_height"])
            assert r["pdf_page"] == r["render_dpi"] == r["renderer"] == "NA"
        else:
            assert r["source_kind"] == "pdf_render" and r["original_format"] == "PDF"
            assert r["original_width"] == r["original_height"] == "NA"
            assert int(r["pdf_page"]) > 0 and int(r["render_dpi"]) == 240
            assert r["renderer"] == "Windows.Data.Pdf.PdfPage.RenderToStreamAsync"
            assert r["image_type"] == "clean"
            renders[r["split"]] += 1
    assert renders == {"development": 10, "testing": 3}


def test_inventory(rows):
    expected = {"metadata.csv", "README.md", "dataset_manifest.sha256"}
    for r in rows:
        prefix = "dev" if r["split"] == "development" else "test"
        label = "clean" if r["image_type"] == "clean" else "real"
        assert re.fullmatch(fr"{prefix}_{label}_[0-9]{{3}}", r["image_id"])
        path = r["file_path"]
        assert path == f"{r['split']}/{r['image_type']}/{r['image_id']}.png"
        assert not Path(path).is_absolute()
        assert (ROOT / path).resolve(strict=True).is_relative_to(ROOT.resolve())
        expected.add(path)
    assert {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()} == expected


def test_images_and_duplicates(rows):
    pixels, signatures = set(), {}
    for r in rows:
        data = (ROOT / r["file_path"]).read_bytes()
        assert digest(data) == r["sha256"]
        with Image.open(io.BytesIO(data)) as im:
            assert im.format == "PNG" and im.mode == "L" and im.n_frames == 1
            im.verify()
        a = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
        assert a is not None and a.ndim == 2 and a.dtype == np.uint8
        assert r["dtype"] == "uint8" and 0 <= int(a.min()) < int(a.max()) <= 255
        h, w = a.shape
        assert str(w) == r["width"]
        assert str(h) == r["height"]
        key = (a.shape, digest(a.tobytes()))
        assert key not in pixels
        pixels.add(key)
        small = cv2.resize(a, (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        coeff = cv2.dct(small)[:16, :16].flatten()[1:]
        signatures[r["image_id"]] = coeff > np.median(coeff)
    for left, right in combinations(signatures, 2):
        distance = np.count_nonzero(signatures[left] != signatures[right])
        assert distance > 36, (left, right, distance)


def test_manifest(rows):
    paths = ["metadata.csv"] + [r["file_path"] for r in rows]
    expected = [f"{digest((ROOT / p).read_bytes())}  {p}" for p in sorted(paths)]
    assert (ROOT / "dataset_manifest.sha256").read_text(encoding="ascii").splitlines() == expected
