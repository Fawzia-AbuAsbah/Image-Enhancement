"""Build display-only development sheets and per-level storage summaries."""
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from degradation import LEVELS, METHODS, PRESETS, illumination_map
from generate_degradations import INDEX, ROOT, read_rows, verify

REVIEW = ROOT / "outputs/degradation_review"
# Native detail windows for the academic, Arabic and tabular pages.
EXAMPLES = {
    "dev_clean_002": ("Scientific prose", 255, 740),
    "dev_clean_008": ("Arabic report", 695, 630),
    "dev_clean_012": ("Numerical table", 190, 685),
}
INK = "#153246"
ACCENT = "#007568"


def font(size: int) -> ImageFont.FreeTypeFont:
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def label(method: str, level: str) -> str:
    return "   ".join(f"{k}={v}" for k, v in PRESETS[method][level].items())


def sheet(key: str, title: str, x: int, y: int, paths: dict[str, Path]) -> None:
    canvas = Image.new("RGB", (2060, 1740), "#eef3f6")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 2060, 105), fill=INK)
    draw.text((32, 22), f"{key}   /   {title}", font=font(33), fill="white")
    draw.text((32, 67), "Development    /    Native detail crops except for illumination (whole page)",
              font=font(20), fill="#abe3df")
    for col, level in enumerate(("original", *LEVELS)):
        left = 24 + col * 508
        draw.text((left, 121), level.upper(), font=font(24), fill=ACCENT)
        for j, method in enumerate(METHODS):
            top = 168 + j * 310
            name = "original" if col == 0 else f"{key}__{method}__{level}"
            draw.rectangle((left, top, left + 488, top + 296), fill="white")
            with Image.open(paths[name]) as im:
                if method == "uneven_illumination":
                    im.thumbnail((488, 240), Image.Resampling.LANCZOS)
                    canvas.paste(im, (left + (488 - im.width)//2, top + 4))
                else:
                    canvas.paste(im.crop((x, y, x + 488, y + 240)), (left, top + 4))
            caption = method.replace("_", " ").title() if col == 0 else label(method, level)
            draw.text((left + 12, top + 258), caption, font=font(20), fill=INK if col else ACCENT)
    filename = "representative_contact_sheet" if key == "dev_clean_002" else key + "_contact_sheet"
    canvas.save(REVIEW / (filename + ".png"))


def maps() -> None:
    canvas = Image.new("RGB", (1320, 620), "#eef3f6")
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 18), "Illumination gain   /   black = 0, white = 1", font=font(28), fill=INK)
    for col, level in enumerate(LEVELS):
        strength = PRESETS["uneven_illumination"][level]["strength"]
        left = 24 + 432 * col
        draw.text((left, 76), f"{level.upper()}    {1-strength:.1f} to 1.0", font=font(22), fill=ACCENT)
        for j, direction in enumerate(("horizontal", "vertical")):
            gain = illumination_map((188, 404), strength, direction=direction)
            canvas.paste(Image.fromarray((gain * 255).round().astype("uint8")), (left, 118 + j*244))
            draw.text((left, 312 + j*244), f"{direction}   strength={strength}", font=font(18), fill=INK)
    canvas.save(REVIEW / "illumination_map.png")


def main() -> None:
    verify(ROOT)
    rows = read_rows(ROOT / INDEX)
    REVIEW.mkdir(exist_ok=True)
    for key, (title, x, y) in EXAMPLES.items():
        group = [r for r in rows if r["source_image_id"] == key]
        paths = {r["variant_id"]: ROOT / r["output_path"] for r in group}
        paths["original"] = ROOT / group[0]["source_path"]
        sheet(key, title, x, y, paths)
    maps()
    with (REVIEW / "degradation_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["method", "severity", "parameters", "variants", "png_bytes"])
        for method in METHODS:
            for level in LEVELS:
                group = [r for r in rows if r["degradation_type"] == method and r["severity"] == level]
                size = sum((ROOT / r["output_path"]).stat().st_size for r in group)
                writer.writerow([method, level, group[0]["parameters"], len(group), size])


if __name__ == "__main__":
    main()
