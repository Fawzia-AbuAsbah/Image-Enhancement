"""Small public fixtures plus read-only CE2 checks."""
from io import BytesIO
import json
import zipfile
import numpy as np
from PIL import Image
import pytest

from app_services import image_io as io
from app_services.history import history, select, table, ROOT
from app_services.pipeline import Stage, run
from app_services.report import score, bundle, evaluate


def encode(im, fmt="PNG", **options):
    stream = BytesIO()
    im.save(stream, format=fmt, **options)
    return stream.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "BMP", "TIFF", "JPEG"])
def test_raster(fmt):
    data = encode(Image.new("L", (50, 40), 87), fmt)
    doc = io.decode(data, "test.img")
    assert doc.image.shape == (40, 50) and doc.image.dtype == np.uint8
    assert not doc.image.flags.writeable and np.all(doc.image == 87)


def test_rgb_and_alpha():
    for mode, color, expected in [("RGB", (255, 0, 0), 76), ("RGBA", (1, 2, 3, 0), 255)]:
        im = Image.new(mode, (7, 8), color)
        assert np.all(io.decode(encode(im), "sample").image == expected)


def test_orientation():
    exif = Image.Exif()
    exif[274] = 6
    assert io.decode(encode(Image.new("RGB", (8, 9)), "JPEG", exif=exif), "a").image.shape == (8, 9)


def test_first_page():
    b = encode(Image.new("L", (4, 4), 100), "TIFF", save_all=True,
               append_images=[Image.new("L", (4, 4), 200)])
    assert io.decode(b, "a").image.mean() == 100


@pytest.mark.parametrize("data", [b"", b"not an image", encode(Image.new("L", (4, 4)), "GIF"),
                                  encode(Image.new("I;16", (4, 4))),
                                  encode(Image.new("I;16", (4, 4)), "TIFF")])
def test_rejections(data):
    with pytest.raises(ValueError):
        io.decode(data, "looks_valid.png")


def test_limits(monkeypatch):
    b = encode(Image.new("L", (9, 9)))
    monkeypatch.setattr(io, "PIXELS", 80)
    with pytest.raises(ValueError, match="Limit"):
        io.decode(b, "x")
    monkeypatch.setattr(io, "LIMIT", 5)
    with pytest.raises(ValueError, match="MiB"):
        io.decode(b, "x")


def test_reference():
    x = np.zeros((4, 4), dtype="uint8")
    assert score(None, x)["psnr"] is None
    s = score(x, x)
    assert s["ssim"] is None and s["psnr"] == np.inf
    assert s["edge_status"] == "both_empty" and s["exact"] is None
    with pytest.raises(ValueError, match="dimensions"):
        score(x, x[:2])
    y = np.arange(144, dtype="uint8").reshape(12, 12)
    assert score(y, 255-y)["ssim"] < 0


def test_export():
    x = np.zeros((11, 15), dtype=np.uint8)
    r = run(x, [Stage("../bad", "mean"), Stage("b", "gaussian", 5)])
    files = bundle(r, evaluate(r, x), x)
    with zipfile.ZipFile(BytesIO(files["processing.zip"])) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {"input.png", "intermediate/stage_01.png",
            "intermediate/stage_02.png", "final.png", "pipeline_config.json",
            "metrics.json", "processing_log.csv", "README.txt"}
        assert json.loads(z.read("metrics.json"))["final"]["psnr"] == "inf"
        assert json.loads(z.read("metrics.json"))["final"]["exact"] is None
        assert json.loads(z.read("pipeline_config.json"))["stages"][1]["parameters"]["kernel_size"] == 5
        assert np.array_equal(io.decode(z.read("final.png"), "a").image, x)
    assert "reference.png" in bundle(r, evaluate(r, x), x, True)


def test_history():
    before = {p:p.stat().st_mtime_ns for p in ROOT.rglob("*") if p.is_file()}
    stats, cfg, ranks, changes, examples = history()
    assert list(stats.values()) == [16, 96, 864, 960, 54, 4320]
    assert len(ranks) == len(changes) == 72 and len(examples) == 7
    hit = select(cfg, "salt_and_pepper", "severe", "median", 3)
    assert len(hit) == 1 and hit.ssim_mean.iloc[0] == pytest.approx(.976842, abs=1e-6)
    assert all(p.stat().st_mtime_ns == t for p, t in before.items())


def test_missing_or_invalid(tmp_path):
    with pytest.raises(FileNotFoundError):
        history(tmp_path)
    (tmp_path/"wrong.csv").write_text("x\n1\n")
    with pytest.raises(ValueError):
        table(tmp_path, "wrong", ["severity"])


def test_demo_scope():
    assert set(io.DEMOS.values()) == {"dev_clean_002", "dev_clean_008", "dev_clean_012"}
    with pytest.raises(KeyError):
        io.demo("testing")
