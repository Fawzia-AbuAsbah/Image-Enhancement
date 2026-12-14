"""Bounded in-memory raster input. Paths are reserved for fixed development demos."""
from dataclasses import dataclass, field
from uuid import uuid4
import hashlib
import csv
from io import BytesIO
from pathlib import Path
import warnings

import numpy as np
from PIL import Image, ImageOps
from src.validation import validate_grayscale_image

LIMIT = 25 * 1024**2
PIXELS = 10_000_000
DEMOS = {"Academic paper": "dev_clean_002", "Arabic document": "dev_clean_008",
         "Numerical table": "dev_clean_012"}


@dataclass(frozen=True, eq=False)
class Document:
    name: str
    mode: str
    notes: str
    image: np.ndarray
    token: str = field(default_factory=lambda: uuid4().hex)


def frozen(image):
    try:
        validate_grayscale_image(image)
    except (TypeError, ValueError):
        raise ValueError("Expected a nonempty 8-bit grayscale image within size limits.") from None
    if image.size > PIXELS or max(image.shape) > 16384:
        raise ValueError("Expected a nonempty 8-bit grayscale image within size limits.")
    copy = image.copy(order="C")
    copy.flags.writeable = False
    return copy


def digest(image):
    h = hashlib.sha256(str(image.shape).encode())
    h.update(np.ascontiguousarray(image))
    return h.hexdigest()


def tiff_depth(bits):
    """BitsPerSample can describe one channel or several."""
    return int(bits) if isinstance(bits, (int, np.integer)) else max(bits)


def decode(data, name):
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Choose a nonempty file up to 25 MiB.")
    try:
        with warnings.catch_warnings(), BytesIO(data) as stream:
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(stream, formats=["PNG", "JPEG", "BMP", "TIFF"]) as im:
                if im.width*im.height > PIXELS or max(im.size) > 16384:
                    raise ValueError("Limit exceeded. Use up to 10 MP and 16,384 px per side.")
                mode = im.mode
                if im.format == "PNG":
                    if data[24] > 8:
                        raise ValueError("Convert high-depth PNG to 8-bit before import.")
                    with Image.open(BytesIO(data), formats=["PNG"]) as probe:
                        probe.verify()
                    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                        raise ValueError("Missing PNG end marker.")
                if im.format == "TIFF" and tiff_depth(im.tag_v2.get(258, 1)) > 8:
                    raise ValueError("Convert high-depth TIFF to 8-bit before import.")
                if mode not in ("L", "LA", "RGB", "RGBA", "P", "1", "CMYK"):
                    raise ValueError("Convert the image to standard 8-bit channels.")
                notes = ["First frame only", "EXIF orientation applied", "Pillow L"]
                page = ImageOps.exif_transpose(im)
                if "A" in mode or "transparency" in page.info:
                    rgba = page.convert("RGBA")
                    page = Image.alpha_composite(Image.new("RGBA", page.size, "white"), rgba)
                    notes.append("Transparency on white")
                return Document(Path(name).name, mode, " · ".join(notes), frozen(np.asarray(page.convert("L"))))
    except ValueError as exc:
        if str(exc).startswith(("Convert ", "Limit exceeded")):
            raise
        raise ValueError("Invalid image content.") from None
    except Exception:
        raise ValueError("Unreadable or unsupported image. Use PNG, JPEG, TIFF or BMP.") from None


def _record(path, key, value):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        row, = [r for r in csv.DictReader(stream) if r[key] == value]
    return row


def _verified_demo(sid, noisy):
    src = _record("dataset/metadata.csv", "image_id", sid)
    relative = f"development/clean/{sid}.png"
    if (src["split"], src["image_type"], src["file_path"], src["dtype"]) != (
            "development", "clean", relative, "uint8"):
        raise ValueError("Source metadata")
    path = Path("dataset") / relative
    expected = src["sha256"]
    if noisy:
        vid = sid+"__salt_and_pepper__moderate"
        variant = _record("outputs/degradations/degradation_metadata.csv", "variant_id", vid)
        path = Path("outputs/degradations/development/salt_and_pepper/moderate") / (vid+".png")
        fields = dict(source_image_id=sid, document_id=src["document_id"],
                      source_sha256=expected, source_path="dataset/"+relative,
                      output_path=path.as_posix(), split="development", dtype="uint8",
                      degradation_type="salt_and_pepper", severity="moderate",
                      width=src["width"], height=src["height"])
        if any(variant[k] != v for k, v in fields.items()):
            raise ValueError("Variant metadata")
        expected = variant["output_sha256"]
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Demo checksum")
    doc = decode(data, path.name)
    if doc.mode != "L" or doc.image.shape != (int(src["height"]), int(src["width"])):
        raise ValueError("Demo dimensions")
    return doc


def demo(label, noisy=False):
    sid = DEMOS[label]
    try:
        return _verified_demo(sid, noisy)
    except FileNotFoundError:
        raise ValueError("Demo missing. Restore the development subset or run python "
                         "generate_degradations.py in the full repository. Uploads still work.") from None
    except (OSError, KeyError, ValueError, TypeError, csv.Error):
        raise ValueError("Demo verification failed. Restore matching approved images and metadata "
                         "or use an upload.") from None


def png(image):
    data = BytesIO()
    Image.fromarray(image).save(data, format="PNG", compress_level=2)
    return data.getvalue()
