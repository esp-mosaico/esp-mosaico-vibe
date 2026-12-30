#!/usr/bin/env python3
"""Export a Mosaico pictogram spec to editable SVG and native-size RGBA PNGs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageDraw

PALETTE = {"tile": "#202326", "paper": "#F0F2F1", "orange": "#FF6439",
           "ice": "#A6CFDB", "sand": "#E3C17B", "muted": "#B2B7BA"}
MASTER = 108
SS = 4


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Coordinates must be finite numbers")
    return value


def color(value, accent):
    if value == "none":
        return None
    if value == "accent":
        return PALETTE[accent]
    if value not in ("tile", "paper", "muted"):
        raise ValueError("Shape colors: paper, accent, muted, tile or none")
    return PALETTE[value]


def validate(spec):
    if not isinstance(spec, dict):
        raise ValueError("Expected one icon object")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", spec.get("id", "")):
        raise ValueError("id must be a lowercase hyphenated filename")
    if spec.get("accent", "orange") not in ("orange", "ice", "sand"):
        raise ValueError("accent must be orange, ice or sand")
    shapes = spec.get("shapes")
    if not isinstance(shapes, list) or not 1 <= len(shapes) <= 40:
        raise ValueError("Expected 1..40 simple shapes")
    for s in shapes:
        if not isinstance(s, dict):
            raise ValueError("Each shape must be an object")
        kind = s.get("type")
        color(s.get("fill", "none"), spec.get("accent", "orange"))
        stroke = color(s.get("stroke", "paper"), spec.get("accent", "orange"))
        width = number(s.get("width", 4.95))
        if not .8 <= width <= 8:
            raise ValueError("width must be .8..8 master pixels")
        if kind in ("line", "polyline", "polygon"):
            pts = s.get("points", [])
            minimum = 3 if kind == "polygon" else 2
            if not minimum <= len(pts) <= 80 or any(len(p) != 2 for p in pts):
                raise ValueError("Invalid points")
            if kind == "line" and len(pts) != 2:
                raise ValueError("A line requires two points")
            xs, ys = zip(*[(number(p[0]), number(p[1])) for p in pts])
            bounds = (min(xs), min(ys), max(xs), max(ys))
        elif kind in ("circle", "ellipse"):
            cx, cy = number(s["cx"]), number(s["cy"])
            rx = number(s["r"] if kind == "circle" else s["rx"])
            ry = number(s["r"] if kind == "circle" else s["ry"])
            if min(rx, ry) <= 0:
                raise ValueError("Radii must be positive")
            bounds = (cx - rx, cy - ry, cx + rx, cy + ry)
        elif kind == "rect":
            x, y, w, h = (number(s[k]) for k in ("x", "y", "w", "h"))
            r = number(s.get("r", 0))
            if min(w, h) <= 0 or not 0 <= r <= min(w, h) / 2:
                raise ValueError("Invalid rectangle dimensions or radius")
            bounds = (x, y, x + w, y + h)
        else:
            raise ValueError("Supported shapes: line, polyline, polygon, circle, ellipse, rect")
        pad = width / 2 if stroke else 0
        if min(bounds[:2]) - pad < 4 or max(bounds[2:]) + pad > 104:
            raise ValueError("Glyph ink must remain inside master coordinates 4..104")
    return spec


def rounded_line(draw, points, fill, width, closed=False):
    if not fill:
        return
    pts = points + points[:1] if closed else points
    draw.line(pts, fill=fill, width=width, joint="curve")
    r = width / 2
    for x, y in points:
        draw.ellipse((x-r, y-r, x+r, y+r), fill=fill)


def png(spec, size):
    big = size * SS
    k = big / MASTER
    tile = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    pen = ImageDraw.Draw(tile)
    radius = (10 if size == 56 else 18 if size == 96 else size / 6) * SS
    pen.rounded_rectangle((0, 0, big-1, big-1), radius=radius, fill=PALETTE["tile"])
    for s in spec["shapes"]:
        kind = s["type"]
        fill = color(s.get("fill", "none"), spec.get("accent", "orange"))
        stroke = color(s.get("stroke", "paper"), spec.get("accent", "orange"))
        width = max(1, round(s.get("width", 4.95) * k))
        if kind in ("line", "polyline", "polygon"):
            pts = [(x*k, y*k) for x, y in s["points"]]
            if kind in ("polyline", "polygon") and fill:
                pen.polygon(pts, fill=fill)
            rounded_line(pen, pts, stroke, width, kind == "polygon")
        else:
            if kind == "rect":
                x, y = s["x"], s["y"]
                bounds = (x*k, y*k, (x+s["w"])*k, (y+s["h"])*k)
                r = s.get("r", 0)*k
                if fill:
                    pen.rounded_rectangle(bounds, radius=r, fill=fill)
                if stroke:
                    half = width/2
                    outer = (bounds[0]-half, bounds[1]-half, bounds[2]+half, bounds[3]+half)
                    pen.rounded_rectangle(outer, radius=r+half, outline=stroke, width=width)
            else:
                rx, ry = (s["r"], s["r"]) if kind == "circle" else (s["rx"], s["ry"])
                bounds = ((s["cx"]-rx)*k, (s["cy"]-ry)*k, (s["cx"]+rx)*k, (s["cy"]+ry)*k)
                if fill:
                    pen.ellipse(bounds, fill=fill)
                if stroke:
                    half = width/2
                    pen.ellipse((bounds[0]-half, bounds[1]-half, bounds[2]+half, bounds[3]+half),
                                outline=stroke, width=width)
    return tile.resize((size, size), Image.Resampling.LANCZOS)


def svg(spec):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="108" height="108" viewBox="0 0 108 108">',
             '<rect width="108" height="108" rx="18" fill="#202326"/>']
    for s in spec["shapes"]:
        kind = s["type"]
        attrs = {"fill": color(s.get("fill", "none"), spec.get("accent", "orange")) or "none",
                 "stroke": color(s.get("stroke", "paper"), spec.get("accent", "orange")) or "none",
                 "stroke-width": s.get("width", 4.95), "stroke-linecap": "round", "stroke-linejoin": "round"}
        if kind in ("line", "polyline", "polygon"):
            kind = "polygon" if kind == "polygon" else "polyline"
            attrs["points"] = " ".join(f"{x},{y}" for x, y in s["points"])
        elif kind == "rect":
            attrs.update({"x": s["x"], "y": s["y"], "width": s["w"], "height": s["h"], "rx": s.get("r", 0)})
        else:
            attrs.update({k: s[k] for k in (("cx", "cy", "r") if kind == "circle" else ("cx", "cy", "rx", "ry"))})
        parts.append("<"+kind+" "+" ".join(f'{k}="{v}"' for k, v in attrs.items())+"/>")
    return "\n".join(parts+["</svg>"])+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sizes", default="56,96,108")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        if args.spec.suffix.lower() == ".svg":
            raise ValueError(
                f"Expected an .icon.json spec file, not raw SVG ({args.spec}). "
                "Edit or pass the companion *.icon.json specification instead."
            )
        spec = validate(json.loads(args.spec.read_text()))
        sizes = list(dict.fromkeys(int(x) for x in args.sizes.split(",")))
        if not sizes or any(not 24 <= x <= 1024 for x in sizes):
            raise ValueError("Sizes must be 24..1024 pixels")
        name = spec["id"]
        names = [name+".svg", name+".icon.json", name+"-manifest.json"]+[f"{name}-{n}.png" for n in sizes]
        if not args.overwrite and any((args.out/n).exists() for n in names):
            raise ValueError("Output exists; use another directory or explicit --overwrite")
        args.out.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".icon-export-", dir=args.out) as td:
            tmp = Path(td)
            (tmp/(name+".svg")).write_text(svg(spec))
            (tmp/(name+".icon.json")).write_text(json.dumps(spec, ensure_ascii=False, indent=2)+"\n")
            for n in sizes:
                png(spec, n).save(tmp/f"{name}-{n}.png", optimize=True, interlace=0)
            files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(tmp.iterdir())}
            (tmp/(name+"-manifest.json")).write_text(json.dumps({"style": "mosaico-idea-v1", "id": name,
                "sizes": sizes, "palette": PALETTE, "files_sha256": files}, indent=2)+"\n")
            for n in names:
                (tmp/n).replace(args.out/n)
        print(json.dumps({"result": "PASS", "id": name, "files": names}))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
