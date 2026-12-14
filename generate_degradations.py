"""Generate or verify controlled variants of clean development references only."""
import argparse
import csv
import hashlib
import json
import re
import shutil
from itertools import product
from pathlib import Path

import cv2
import numpy as np

from degradation import Image, LEVELS, METHODS, PRESETS, STOCHASTIC

ROOT = Path(__file__).resolve().parent
BASE = Path("outputs/degradations")
INDEX = BASE / "degradation_metadata.csv"
FROZEN = "1de7da5ea17e4db930e34fb8e1fa50ca636c7c49c3514a9bae24f39064bf682e"
MASTER = 42
Row = dict[str, str]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def effective_seed(image_id: str, method: str) -> int:
    """Use the first 64 bits of SHA-256, big-endian, shared by all levels."""
    return int(digest(f"{MASTER}:{image_id}:{method}".encode("utf-8"))[:16], 16)


def read_rows(path: Path) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def sources(root: Path) -> dict[str, Row]:
    """Filter metadata before opening any image. Require canonical, confined paths."""
    result = {}
    for row in read_rows(root / "dataset/metadata.csv"):
        if (row["split"], row["image_type"]) != ("development", "clean"):
            continue
        key = row["image_id"]
        expected = f"development/clean/{key}.png"
        if (not re.fullmatch(r"dev_clean_[0-9]{3}", key) or key in result
                or row["file_path"] != expected):
            raise ValueError(f"Unsafe or duplicate development source: {key}")
        path = root / "dataset" / expected
        if path.resolve() != path.absolute():
            raise ValueError(f"Redirected source: {key}")
        result[key] = row
    if not result or len({r["document_id"] for r in result.values()}) != len(result):
        raise ValueError("Expected distinct clean development documents")
    return result


def load_png(path: Path, expected: str, shape: tuple[int, int]) -> Image:
    """Check exact file bytes and native decoded pixel format."""
    data = path.read_bytes()
    if digest(data) != expected or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"PNG or hash mismatch: {path}")
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None or image.shape != shape or image.dtype != np.uint8:
        raise ValueError(f"Expected grayscale uint8 {shape}: {path}")
    return image


def case(source: Row, method: str, level: str) -> Row:
    key = source["image_id"]
    name = f"{key}__{method}__{level}"
    random = method in STOCHASTIC
    return dict(variant_id=name, source_image_id=key, document_id=source["document_id"],
                source_path="dataset/" + source["file_path"], source_sha256=source["sha256"],
                split="development", degradation_type=method, severity=level,
                parameters=json.dumps(PRESETS[method][level], sort_keys=True, separators=(",", ":")),
                master_seed=str(MASTER) if random else "",
                effective_seed=str(effective_seed(key, method)) if random else "",
                output_path=(BASE / "development" / method / level / (name + ".png")).as_posix(),
                width=source["width"], height=source["height"], dtype="uint8")


def transform(image: Image, row: Row) -> Image:
    params = json.loads(row["parameters"])
    if row["effective_seed"]:
        params["seed"] = int(row["effective_seed"])
    return METHODS[row["degradation_type"]](image, **params)


def encode(image: Image) -> bytes:
    ok, buffer = cv2.imencode(".png", image, [cv2.IMWRITE_PNG_COMPRESSION, 2])
    if not ok:
        raise OSError("PNG encoding failed")
    return buffer.tobytes()


def output(root: Path, relative: str | Path) -> Path:
    path = root / relative
    if path.resolve() != path.absolute():
        raise ValueError(f"Redirected output: {relative}")
    return path


def save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".part")
    if temp.is_symlink():
        raise ValueError(f"Unsafe temporary path: {temp}")
    temp.write_bytes(data)
    temp.replace(path)


def shape(row: Row) -> tuple[int, int]:
    return int(row["height"]), int(row["width"])


def generate(root: Path, ids=None, methods=None, levels=None) -> int:
    """Sequential generation. Merge selected replacements into the sorted index."""
    import io

    pool = sources(root)
    ids = list(dict.fromkeys(sorted(pool) if ids is None else ids))
    methods = list(dict.fromkeys(METHODS if methods is None else methods))
    levels = list(dict.fromkeys(LEVELS if levels is None else levels))
    if not ids or not set(ids) <= pool.keys():
        raise ValueError("Only clean development IDs from metadata are allowed")
    if not methods or not levels or not set(methods) <= METHODS.keys() or not set(levels) <= set(LEVELS):
        raise ValueError("Unknown or empty method/level selection")
    raw = sum(int(pool[i]["width"]) * int(pool[i]["height"]) for i in ids) * len(methods) * len(levels)
    free = shutil.disk_usage(root).free
    print(f"Uncompressed bytes: {raw}, free bytes: {free}", flush=True)
    if free < raw * 1.05 + 64 * 1024**2:
        raise OSError("Insufficient space for conservative PNG estimate")
    index = output(root, INDEX)
    records = {r["variant_id"]: r for r in read_rows(index)} if index.exists() else {}
    for key in ids:
        src = pool[key]
        image = load_png(root / "dataset" / src["file_path"], src["sha256"], shape(src))
        for method, level in product(methods, levels):
            row = case(src, method, level)
            data = encode(transform(image, row))
            save(output(root, row["output_path"]), data)
            row["output_sha256"] = digest(data)
            records[row["variant_id"]] = row
        print(f"Generated {key}", flush=True)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(row))
    writer.writeheader()
    writer.writerows(records[k] for k in sorted(records))
    save(index, stream.getvalue().encode("utf-8"))
    return len(ids) * len(methods) * len(levels)


def verify(root: Path) -> int:
    """Check the full Cartesian product and replay all 15 cases of the first ID."""
    pool = sources(root)
    rows = read_rows(output(root, INDEX))
    records = {r["variant_id"]: r for r in rows}
    if len(records) != len(rows) or len(rows) != len(pool) * len(METHODS) * len(LEVELS):
        raise ValueError("Incomplete or duplicate variant inventory")
    files = set()
    for key, src in sorted(pool.items()):
        image = load_png(root / "dataset" / src["file_path"], src["sha256"], shape(src))
        for method, level in product(METHODS, LEVELS):
            expected = case(src, method, level)
            row = records.get(expected["variant_id"])
            if not row or row != dict(expected, output_sha256=row["output_sha256"]):
                raise ValueError(f"Incorrect record for {expected['variant_id']}")
            path = output(root, row["output_path"])
            pixels = load_png(path, row["output_sha256"], shape(src))
            files.add(path)
            if key == min(pool):
                replay = transform(image, row)
                if not np.array_equal(replay, pixels) or encode(replay) != path.read_bytes():
                    raise ValueError(f"Replay mismatch: {path}")
    if files != {p for p in (root / BASE / "development").rglob("*") if p.is_file()}:
        raise ValueError("Unexpected files in the generated image tree")
    return len(files)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-id", nargs="+", help="Clean development IDs only")
    parser.add_argument("--method", nargs="+", choices=tuple(METHODS))
    parser.add_argument("--level", nargs="+", choices=LEVELS)
    parser.add_argument("--verify", action="store_true", help="Check a complete batch without writing")
    args = parser.parse_args()
    if digest((ROOT / "dataset/metadata.csv").read_bytes()) != FROZEN or len(sources(ROOT)) != 16:
        parser.error("Frozen source metadata mismatch")
    if args.verify:
        if args.image_id or args.method or args.level:
            parser.error("--verify checks the whole batch and accepts no filters")
        print(f"Verified {verify(ROOT)} files including 15 pixel and byte replays")
    else:
        print(f"Generated {generate(ROOT, args.image_id, args.method, args.level)} variants")


if __name__ == "__main__":
    main()
