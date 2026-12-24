"""Generate a smooth Raylib grid, or compare its expected alpha with an actual MSA1."""
from pathlib import Path
import argparse
import json
import math
import struct
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont


def glyphs(font, spec):
    with TTFont(font) as face:
        cmap = face.getBestCmap() or {}
    for size, text in sorted(spec.items(), key=lambda kv: int(kv[0])):
        if not isinstance(text, str) or not text or str(int(size)) != size or not 0 < int(size) <= 512:
            raise ValueError("Expected pixel sizes 1..512 and nonempty text")
        f = ImageFont.truetype(str(font), int(size))
        for ch in sorted(set(text) - {"\n", "\r"}):
            if not cmap.get(ord(ch)) or cmap[ord(ch)] == ".notdef":
                raise ValueError(f"Missing U+{ord(ch):04X} at {size}px")
            left, top, right, bottom = f.getbbox(ch, anchor="ls")
            yield (int(size), ch, f, (left, top, right, bottom), round(f.getlength(ch)))


def generate(font, spec):
    items = list(glyphs(font, spec))
    if not items:
        raise ValueError("Empty glyph request")
    cell = 2 + max(max(r-l, b-t) for _, _, _, (l, t, r, b), _ in items)
    columns = math.ceil(math.sqrt(len(items)))
    rows = math.ceil(len(items) / columns)
    image = Image.new("RGBA", (columns * cell, rows * cell))
    table, frames, masks = [], [], []
    for i, (size, ch, face, (left, top, _, _), advance) in enumerate(items):
        block = Image.new("RGBA", (cell, cell))
        ImageDraw.Draw(block).text((1-left, 1-top), ch, font=face, anchor="ls", fill="white")
        bbox = block.getchannel("A").getbbox()
        if not bbox and not ch.isspace():
            raise ValueError(f"Invisible U+{ord(ch):04X}")
        if bbox and (min(bbox[:2]) < 1 or max(bbox[2:]) >= cell):
            raise ValueError("Unsafe glyph boundary")
        image.paste(block, (i % columns * cell, i // columns * cell))
        name = f"ui_{size}_{ord(ch):06x}"
        frames.append({"name": name})
        symbol = "RAYLIB_LITE_ASSET_ID_" + name.upper()
        # One source border and two extra packed pixels on each side.
        table.append(f"{{{ord(ch)}, {size}, {advance}, {left-3}, {top-3}, {symbol}}},")
        mask = Image.new("L", (cell+4, cell+4))
        mask.paste(block.getchannel("A"), (2, 2))
        masks.append(mask)
    config = dict(image="glyphs.png", columns=columns, rows=rows, output_cell=cell+4,
                  alpha_mode="smooth", frames=frames)
    return image, config, "\n".join(table) + "\n", masks


def check(data, config, masks):
    header, frame = struct.Struct("<4sHHHHII"), struct.Struct("<IHHHHhh")
    kind, w, h, count, flags, rgb, alpha = header.unpack_from(data)
    start = header.size + frame.size * count + rgb
    if (kind != b"MSA1" or count != len(masks) or alpha != w*h or rgb != 2*w*h
            or start + alpha != len(data)):
        raise ValueError("Expected uncompressed MSA1 with a complete alpha plane")
    plane = Image.frombytes("L", (w, h), data[start:])
    for i, expected in enumerate(masks):
        fid, x, y, width, height, _, _ = frame.unpack_from(data, header.size + i*frame.size)
        name = config["frames"][i]["name"]
        expected_id = 2166136261
        for ch in name.encode():
            expected_id = ((expected_id ^ ch) * 16777619) & 0xffffffff
        if (fid != expected_id or (width, height) != expected.size or x+width > w or y+height > h
                or plane.crop((x, y, x+width, y+height)).tobytes() != expected.tobytes()):
            raise ValueError("Frame identity or alpha mismatch: " + name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--font", required=True, type=Path)
    p.add_argument("--text", required=True, type=Path)
    p.add_argument("--out", type=Path, required=True, help="New staging directory")
    p.add_argument("--check", type=Path, help="Verify existing outputs and a packed .atlas")
    a = p.parse_args()
    image, config, table, masks = generate(a.font, json.loads(a.text.read_bytes()))
    if a.check:
        if (json.loads((a.out/"glyphs.json").read_bytes()) != config or
                (a.out/"glyphs.inc").read_text("utf-8") != table):
            raise ValueError("Stale glyph config or metrics")
        with Image.open(a.out/"glyphs.png") as old:
            if old.size != image.size or old.convert("RGBA").tobytes() != image.tobytes():
                raise ValueError("Stale glyph source")
        check(a.check.read_bytes(), config, masks)
    else:
        a.out.mkdir(parents=True, exist_ok=False)
        image.save(a.out/"glyphs.png")
        (a.out/"glyphs.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
        (a.out/"glyphs.inc").write_text(table, encoding="utf-8")
    print(json.dumps({"frames": len(masks), "checked_packed_alpha": bool(a.check)}))


if __name__ == "__main__":
    main()

