"""Tint pixels outside the Mosaico panel outline on a separate preview PNG."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

PANEL_SIZE = 480
RADIUS = 60


def overlay(source: Path, output: Path) -> dict:
    if output.suffix.lower() != ".png":
        raise ValueError("Choose a new PNG file for the overlay")
    with Image.open(source) as image:
        width, height = image.size
        if width != height or width < 8:
            raise ValueError("Supply a square panel capture without surrounding browser chrome")
        if getattr(image, "is_animated", False):
            raise ValueError("Select one still frame")
        original = image.convert("RGBA")

    radius = round(width * RADIUS / PANEL_SIZE)
    tint = Image.new("RGBA", original.size, (255, 45, 55, 160))
    ImageDraw.Draw(tint).rounded_rectangle(
        (0, 0, width - 1, height - 1), radius=radius, fill=(0, 0, 0, 0))
    result = Image.alpha_composite(original, tint)
    # Exclusive creation also protects the original through aliases and hard links.
    with output.open("xb") as stream:
        result.save(stream, format="PNG")
    return {"output": str(output), "width": width, "height": height, "radius_px": radius}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        info = overlay(args.input, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(info) if args.json else info["output"])


if __name__ == "__main__":
    main()
