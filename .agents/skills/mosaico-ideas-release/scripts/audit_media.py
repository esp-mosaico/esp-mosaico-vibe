#!/usr/bin/env python3
"""Gallery cover, resource screenshot, icon, duplicate, and optional R60 media audit helpers."""
from __future__ import annotations

import hashlib
import io
import math
import subprocess
import zipfile
from pathlib import Path
from typing import Callable

from refresh_references import workspace_root

VIBE_CLI = Path("submodule/esp-mosaico-utils/mosaico-tools/mosaico.py")
_RECOMMENDED_COVER_BYTES = 2 * 1024 * 1024
_STATIC_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
_NATIVE_PANEL_SIZE = 480
_R60_RADIUS = 60


def classify_image_size(width: int, height: int) -> str:
    if width == _NATIVE_PANEL_SIZE and height == _NATIVE_PANEL_SIZE:
        return "native_480x480"
    if height > 0 and width * 9 == height * 16:
        return "hero_16_9"
    return "other"


def cover_errors(project: Path, config: dict) -> list[str]:
    """Shared with the authoring check before the first build."""
    if config.get("device", {}).get("default_locale", "zh-CN") != "zh-CN":
        return []
    en, zh = project / "README.md", project / "README_CN.md"
    if not en.is_file() or not zh.is_file():
        return []
    website = config.get("website")
    covers = website.get("covers", []) if isinstance(website, dict) else []
    texts = [p.read_text(encoding="utf-8", errors="replace") for p in (en, zh)]
    if not isinstance(covers, list):
        return []
    shared = [c for c in covers if isinstance(c, str) and all(c in text for text in texts)]
    if shared:
        return [
            f"README.md (English) reuses Chinese website cover(s) {shared[:3]}. "
            "Use an existing English image or omit the optional image in README.md."
        ]
    return []


def check_source_icon(project, name, workspace, *, release_command_fn, uv_env_fn):
    _check_source_image(
        project,
        name,
        workspace,
        release_command_fn=release_command_fn,
        uv_env_fn=uv_env_fn,
        cover=False,
    )


def _check_source_image(
    project: Path,
    name: str,
    workspace: str | None,
    *,
    release_command_fn: Callable[[], list[str]],
    uv_env_fn: Callable[[], dict[str, str]],
    cover: bool,
) -> tuple[int, int, int, str]:
    """Use the pinned Utils decoder for static source images, covers, and resource screenshots."""
    root = workspace_root(workspace)
    if root is None or not (root / VIBE_CLI).is_file():
        raise ValueError("Supply --workspace with initialized Utils for image checks")
    if not isinstance(name, str) or not name or chr(0) in name:
        raise ValueError("Expected a project-relative image path")
    code = """
import hashlib, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from mosaico_cli import ideas_archive
from PIL import Image
if sys.argv[4] == "icon" and hasattr(ideas_archive, "validate_source_icon"):
    source = ideas_archive.validate_source_icon(Path(sys.argv[2]), sys.argv[3])
    data = source.read_bytes()
else:
    source = ideas_archive.source_path(Path(sys.argv[2]), sys.argv[3])
    data = ideas_archive.read_source(source, 10 * 1024 * 1024)
    ideas_archive.image_check(data, sys.argv[3])
with Image.open(source) as image:
    print(*image.size, len(data), hashlib.sha256(data).hexdigest())
"""
    proc = subprocess.run(
        [
            *release_command_fn(),
            "-c",
            code,
            str((root / VIBE_CLI).parent / "tools"),
            str(project),
            name,
            "cover" if cover else "icon",
        ],
        env=uv_env_fn(),
        text=True,
        capture_output=True,
        timeout=30,
    )
    if proc.returncode:
        raise ValueError(proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "Image check failed")
    parts = proc.stdout.strip().split()
    return int(parts[0]), int(parts[1]), int(parts[2]), parts[3]


def warn_cover_ratios(results, warnings):
    for item in results:
        name, width, height = item["path"], item["width"], item["height"]
        size_bytes = item.get("bytes")
        if width * 9 != height * 16:
            warnings.append(
                f"{name}: {width}x{height}. Prefer 16:9 for new gallery artwork. "
                "Preserve square UI proportions and preview the crop."
            )
        if max(width, height) < 480:
            warnings.append(f"{name}: {width}x{height} is small for listing cards; prefer 1280x720 or 1920x1080.")
        if isinstance(size_bytes, int) and size_bytes > _RECOMMENDED_COVER_BYTES:
            warnings.append(
                f"{name}: {size_bytes / (1024 * 1024):.2f} MiB exceeds recommended 2 MiB for listing cards "
                "(hard limit 10 MiB). Compress PNG or export JPEG for faster loading."
            )
    if len({r["width"] / r["height"] for r in results}) > 1:
        warnings.append("Gallery covers use different aspect ratios. Preview transitions and thumbnails.")


def check_r60_corner_clipping(image_source: Path | bytes) -> dict | None:
    """Inspect pixels outside the physical 480x480 R60 rounded corners for high-contrast content."""
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        src = io.BytesIO(image_source) if isinstance(image_source, (bytes, bytearray)) else image_source
        with Image.open(src) as img:
            if img.size != (_NATIVE_PANEL_SIZE, _NATIVE_PANEL_SIZE):
                return None
            rgb = img.convert("RGB")
            px = rgb.load()
    except OSError:
        return None

    # Sample an inner safe ring just inside the top-left/bottom-right bezel to estimate screen background.
    bg_samples = [
        px[x, y]
        for x, y in (
            (2, 240), (477, 240), (240, 2), (240, 477),
            (60, 4), (420, 4), (60, 475), (420, 475),
        )
    ]
    bg_r = sorted(c[0] for c in bg_samples)[len(bg_samples) // 2]
    bg_g = sorted(c[1] for c in bg_samples)[len(bg_samples) // 2]
    bg_b = sorted(c[2] for c in bg_samples)[len(bg_samples) // 2]

    r = _R60_RADIUS
    r_sq = r * r
    corners = (
        ("top_left", 0, 0, r, r),
        ("top_right", _NATIVE_PANEL_SIZE - r, 0, _NATIVE_PANEL_SIZE - r - 1, r),
        ("bottom_left", 0, _NATIVE_PANEL_SIZE - r, r, _NATIVE_PANEL_SIZE - r - 1),
        ("bottom_right", _NATIVE_PANEL_SIZE - r, _NATIVE_PANEL_SIZE - r,
         _NATIVE_PANEL_SIZE - r - 1, _NATIVE_PANEL_SIZE - r - 1),
    )
    flagged_corners: list[str] = []
    for label, x0, y0, cx, cy in corners:
        outside = 0
        high_contrast = 0
        for y in range(y0, y0 + r):
            dy = y - cy
            for x in range(x0, x0 + r):
                dx = x - cx
                if dx * dx + dy * dy <= r_sq:
                    continue
                outside += 1
                pr, pg, pb = px[x, y]
                dist = abs(pr - bg_r) + abs(pg - bg_g) + abs(pb - bg_b)
                if dist > 140:
                    high_contrast += 1
        if outside > 0 and (high_contrast / outside) >= 0.04:
            flagged_corners.append(label)

    return {
        "r60_risk": bool(flagged_corners),
        "flagged_corners": flagged_corners,
    }


def render_r60_overlay(source: Path, output: Path) -> dict:
    """Generate an optional 480x480 R60 physical corner mask + safe-area guide preview image."""
    from PIL import Image, ImageDraw

    with Image.open(source) as img:
        if img.size != (_NATIVE_PANEL_SIZE, _NATIVE_PANEL_SIZE):
            raise ValueError(
                f"Expected a 480x480 native screenshot for R60 preview, got {img.size[0]}x{img.size[1]}."
            )
        base = img.convert("RGBA")

    overlay = Image.new("RGBA", (_NATIVE_PANEL_SIZE, _NATIVE_PANEL_SIZE), (0, 0, 0, 0))
    # Tint pixels outside the physical R60 rounded panel red-dark so clipped regions stand out.
    mask = Image.new("L", (_NATIVE_PANEL_SIZE, _NATIVE_PANEL_SIZE), 255)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, _NATIVE_PANEL_SIZE - 1, _NATIVE_PANEL_SIZE - 1],
        radius=_R60_RADIUS,
        fill=0,
    )
    outside_tint = Image.new("RGBA", (_NATIVE_PANEL_SIZE, _NATIVE_PANEL_SIZE), (220, 48, 48, 170))
    overlay.paste(outside_tint, (0, 0), mask)

    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle(
        [0, 0, _NATIVE_PANEL_SIZE - 1, _NATIVE_PANEL_SIZE - 1],
        radius=_R60_RADIUS,
        outline=(255, 196, 64, 240),
        width=2,
    )
    # Inner R60 diagonal inset (~18 px) safe-area guide.
    inset = int(round(_R60_RADIUS * (1.0 - math.sqrt(0.5))))
    draw.rounded_rectangle(
        [inset, inset, _NATIVE_PANEL_SIZE - 1 - inset, _NATIVE_PANEL_SIZE - 1 - inset],
        radius=_R60_RADIUS - inset,
        outline=(110, 224, 200, 190),
        width=1,
    )
    composed = Image.alpha_composite(base, overlay).convert("RGB")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as preview:
        composed.save(preview, format="PNG")
    report = check_r60_corner_clipping(source) or {"r60_risk": False, "flagged_corners": []}
    return {"source": str(source), "output": str(output), **report}


def summarize_and_warn_media(
    covers: list[dict],
    resources: list[dict],
    warnings: list[str],
) -> dict:
    """Classify covers & resources, deduplicate by hash, check >=2 native 480x480 shots, and report R60."""
    all_images = [
        {**item, "group": "cover"} for item in covers
    ] + [
        {**item, "group": "resource"} for item in resources
    ]
    by_hash: dict[str, list[str]] = {}
    for item in all_images:
        digest = item.get("sha256")
        if digest:
            by_hash.setdefault(digest, []).append(item["path"])

    duplicates = [paths for paths in by_hash.values() if len(paths) > 1]
    for group in duplicates:
        warnings.append(
            f"Duplicate listing image content detected ({', '.join(group)} share the same SHA-256). "
            "Use distinct app-in-use screens rather than renaming the same image."
        )

    hero_16_9 = [item for item in covers if item.get("kind") == "hero_16_9"]
    native_shots = [item for item in all_images if item.get("kind") == "native_480x480"]
    unique_native_hashes = {item["sha256"] for item in native_shots if item.get("sha256")}
    unique_native_count = len(unique_native_hashes) if unique_native_hashes else len(native_shots)

    if all_images and unique_native_count < 2:
        warnings.append(
            f"Only {unique_native_count} unique native 480x480 app-in-use screenshot(s) declared across "
            "website.covers and website.resources (at least 2 recommended alongside the widescreen hero cover)."
        )

    r60_flagged: list[dict] = []
    for item in native_shots:
        r60 = item.get("r60")
        if isinstance(r60, dict) and r60.get("r60_risk"):
            corners = ", ".join(r60.get("flagged_corners", []))
            r60_flagged.append({"path": item["path"], "flagged_corners": r60.get("flagged_corners", [])})
            warnings.append(
                f"{item['path']}: high-contrast content detected outside the 480x480 R60 rounded corner(s) "
                f"({corners}). Verify with 'ideas_release_tool.py r60-preview' that no controls or labels are clipped."
            )

    return {
        "cover_count": len(covers),
        "resource_image_count": len(resources),
        "hero_16_9_cover_count": len(hero_16_9),
        "promo_16_9_card_count": max(0, len(hero_16_9) - 1),
        "native_480x480_count": len(native_shots),
        "unique_native_480x480_count": unique_native_count,
        "duplicate_image_groups": duplicates,
        "r60_flagged": r60_flagged,
    }


def _build_image_record(path: str, width: int, height: int, size_bytes: int, digest: str, raw_or_path: Path | bytes | None) -> dict:
    kind = classify_image_size(width, height)
    rec: dict = {
        "path": path,
        "width": width,
        "height": height,
        "bytes": size_bytes,
        "sha256": digest,
        "kind": kind,
    }
    if kind == "native_480x480" and raw_or_path is not None:
        r60 = check_r60_corner_clipping(raw_or_path)
        if r60 is not None:
            rec["r60"] = r60
    return rec


def audit_covers(project, config, workspace, errors, warnings, release_command_fn, uv_env_fn):
    covers = config.get("website", {}).get("covers", [])
    if not isinstance(covers, list) or len(covers) > 9:
        errors.append("website.covers must be an array of up to nine images.")
        return []
    results = []
    for index, name in enumerate(covers):
        if not isinstance(name, str) or not name or chr(0) in name:
            errors.append(f"website.covers[{index}]: expected an image path.")
            continue
        try:
            width, height, size_bytes, digest = _check_source_image(
                project,
                name,
                workspace,
                release_command_fn=release_command_fn,
                uv_env_fn=uv_env_fn,
                cover=True,
            )
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"website.covers[{index}] {name}: {exc}")
            continue
        results.append(_build_image_record(name, width, height, size_bytes, digest, project / name))
    warn_cover_ratios(results, warnings)
    return results


def audit_resource_images(project, config, workspace, errors, release_command_fn, uv_env_fn) -> list[dict]:
    """Audit image entries declared under website.resources (dimensions, hash, R60 check)."""
    resources = config.get("website", {}).get("resources", [])
    if not isinstance(resources, list):
        return []
    results: list[dict] = []
    for index, name in enumerate(resources):
        if not isinstance(name, str) or not name or chr(0) in name:
            errors.append(f"website.resources[{index}]: expected a relative path.")
            continue
        if Path(name).suffix.lower() not in _STATIC_IMAGE_EXTS:
            continue
        try:
            width, height, size_bytes, digest = _check_source_image(
                project,
                name,
                workspace,
                release_command_fn=release_command_fn,
                uv_env_fn=uv_env_fn,
                cover=True,
            )
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"website.resources[{index}] {name}: {exc}")
            continue
        results.append(_build_image_record(name, width, height, size_bytes, digest, project / name))
    return results


def inspect_zip_media(
    archive: zipfile.ZipFile,
    website_cfg: dict,
    warnings: list[str],
) -> tuple[list[dict], list[dict], dict]:
    """Inspect both website.covers and website.resources images inside a release ZIP."""
    covers: list[dict] = []
    resources: list[dict] = []
    try:
        from PIL import Image
    except ImportError:
        if website_cfg.get("covers") or website_cfg.get("resources"):
            warnings.append("Install Pillow in the helper environment to preview ZIP cover and screenshot dimensions.")
        return covers, resources, summarize_and_warn_media(covers, resources, warnings)

    for group, target in (("covers", covers), ("resources", resources)):
        for item in website_cfg.get(group, []):
            name = item["path"] if isinstance(item, dict) else item
            if not isinstance(name, str):
                continue
            if group == "resources" and Path(name).suffix.lower() not in _STATIC_IMAGE_EXTS:
                continue
            raw = archive.read(name)
            digest = hashlib.sha256(raw).hexdigest()
            with Image.open(io.BytesIO(raw)) as image:
                target.append(_build_image_record(name, image.width, image.height, len(raw), digest, raw))

    warn_cover_ratios(covers, warnings)
    summary = summarize_and_warn_media(covers, resources, warnings)
    return covers, resources, summary
