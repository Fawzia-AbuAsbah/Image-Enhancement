"""Focused regressions for Task 6. All corrupt fixtures live in tmp_path."""
import csv
from io import BytesIO
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
from streamlit.testing.v1 import AppTest

from app_services import image_io as io
from app_services.pipeline import Stage, run
from app_services.report import bundle, evaluate
from ui.workspaces import comparison


@pytest.mark.parametrize("a,b,delta,outcome", [
    (math.inf, math.inf, None, "Unchanged"),
    (42., math.inf, math.inf, "Improved"),
    (math.inf, 42., -math.inf, "Worsened"),
    (None, None, None, "Unavailable"),
    (42., None, None, "Unavailable"),
    (None, math.inf, None, "Unavailable"),
])
def test_psnr_comparison(a, b, delta, outcome):
    assert comparison("psnr", a, b) == (delta, outcome)


def test_strict_json_identity_and_missing():
    x = np.full((12, 12), 128, np.uint8)
    r = run(x, [Stage("a", "median")])
    for ref, expected in [(x, "inf"), (None, None)]:
        raw = bundle(r, evaluate(r, ref))["metrics.json"]
        record = json.loads(raw, parse_constant=pytest.fail)
        assert record["input"]["psnr"] == record["final"]["psnr"] == expected
        assert record["final"]["exact"] is None


def encoded(im, fmt="PNG", **kw):
    data = BytesIO()
    im.save(data, format=fmt, **kw)
    return data.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "TIFF"])
def test_high_depth(fmt):
    pixels = np.array([[0, 256], [255, 65535]], dtype=np.uint16)
    with pytest.raises(ValueError, match="high-depth"):
        io.decode(encoded(Image.fromarray(pixels), fmt), "doc")


@pytest.mark.parametrize("bits,depth", [(8, 8), (16, 16), ((8,), 8), ([8, 16], 16)])
def test_tiff_tags(bits, depth):
    assert io.tiff_depth(bits) == depth


def test_tiff_rgb_first_page():
    first = Image.new("RGB", (11, 7), "red")
    data = encoded(first, "TIFF", save_all=True, append_images=[Image.new("RGB", (20, 8))])
    x = io.decode(data, "multi.tif").image
    assert x.shape == (7, 11) and x.dtype == np.uint8 and (x == 76).all()


def test_palette_alpha():
    im = Image.new("P", (2, 1))
    im.putpalette([0, 0, 0, 255, 0, 0])
    im.putdata([0, 1])
    data = encoded(im, transparency=0)
    assert io.decode(data, "palette.png").image.tolist() == [[255, 76]]


@pytest.mark.parametrize("cut", [1, 12, 40])
def test_truncation(cut):
    data = encoded(Image.new("L", (75, 80), 10))
    with pytest.raises(ValueError):
        io.decode(data[:-cut], "short.png")


def test_png_crc():
    data = bytearray(encoded(Image.new("L", (75, 80), 10)))
    data[-13] ^= 1
    with pytest.raises(ValueError):
        io.decode(bytes(data), "crc.png")


@pytest.mark.parametrize("name", io.DEMOS)
def test_real_project_pairs(name):
    clean, noisy = io.demo(name), io.demo(name, True)
    assert clean.image.shape == noisy.image.shape
    assert 7_000_000 < clean.image.size <= io.PIXELS
    assert clean.image.dtype == noisy.image.dtype == np.uint8


@pytest.mark.parametrize("problem", ["missing", "split", "source_sha256", "image", "duplicate"])
def test_invalid_demo(tmp_path, monkeypatch, problem):
    src = Path("dataset/metadata.csv")
    var = Path("outputs/degradations/degradation_metadata.csv")
    if problem != "missing":
        for path, key in [(src, "image_id"), (var, "variant_id")]:
            with path.open(encoding="utf8") as f:
                record = next(r for r in csv.DictReader(f) if r[key].startswith("dev_clean_002")
                              and (path == src or r[key].endswith("salt_and_pepper__moderate")))
            if path == var:
                if problem in ("split", "source_sha256"):
                    record[problem] = "invalid"
                dest = tmp_path / record["output_path"]
                dest.parent.mkdir(parents=True)
                dest.write_bytes(b"corrupt" if problem == "image" else Path(record["output_path"]).read_bytes())
            copy = tmp_path / path
            copy.parent.mkdir(parents=True, exist_ok=True)
            with copy.open("w", encoding="utf8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(record))
                writer.writeheader()
                writer.writerow(record)
                if path == var and problem == "duplicate":
                    writer.writerow(record)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="Demo"):
        io.demo("Academic paper", True)


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception


def test_export_invalidation_and_clear(monkeypatch):
    from ui import components
    monkeypatch.setattr(components, "demo", lambda *args: io.Document(
        "demo.png", "L", "", np.full((25, 25), 128, np.uint8)))
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    press(at, "Restoration Studio")
    press(at, "Run pipeline")
    press(at, "Prepare downloads")
    assert "processing.zip" in at.session_state["exports"][1]
    at.selectbox(key="w_kernel1").set_value(5).run()
    assert not at.exception and "exports" not in at.session_state and "studio_run" not in at.session_state
    press(at, "Add stage")
    press(at, "Run pipeline")
    press(at, "Prepare downloads")
    files = at.session_state["exports"][1]
    assert "input.png" not in files
    assert json.loads(files["pipeline_config.json"])["stages"][0]["parameters"]["kernel_size"] == 5
    at.button(key="Move down1").click().run()
    assert not at.exception and at.session_state["stages"] == ["2", "1"]
    assert "exports" not in at.session_state
    at.button(key="Remove1").click().run()
    assert not at.exception and at.session_state["stages"] == ["2"]
    press(at, "Reset pipeline")
    press(at, "Clear workspace")
    assert at.title[0].value == "DocuRestore"
    assert not at.session_state["docs"] and not at.session_state["stages"]


def test_multiple_transfers(monkeypatch):
    from ui import components
    monkeypatch.setattr(components, "demo", lambda *args: io.Document(
        "demo.png", "L", "", np.full((25, 25), 120, np.uint8)))
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    press(at, "Degradation Lab")
    press(at, "Apply degradation")
    at.checkbox[0].check().run()
    press(at, "Open in Restoration Studio")
    first = at.session_state["transfer"]
    assert first[1] is not None
    press(at, "Run pipeline")
    press(at, "Prepare downloads")
    press(at, "Degradation Lab")
    at.selectbox(key="w_defect").set_value("low_contrast").run()
    press(at, "Apply degradation")
    at.checkbox[0].uncheck().run()
    press(at, "Open in Restoration Studio")
    second = at.session_state["transfer"]
    assert second[1] is None and second[0] is not first[0]
    assert second[2]["method"] == "low_contrast"
    assert "studio_run" not in at.session_state and "exports" not in at.session_state
