#!/usr/bin/env python3
"""Deterministic helper for the mosaico-ideas-release skill.

Wraps the official ESP-Mosaico Agent API CLI through uv,
inspects compiled .irisfw binary partition tables, subsets OFL CJK fonts, atomically
renames hardcoded `firmware/app.irisfw` inside the packaged ZIP to a standardized
`firmware/<slug>-v<version>.irisfw`, validates with unmodified `project validate`,
and guards cloud draft uploads.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

DEFAULT_SERVER = "https://mosaico.ai"
DEFAULT_UV_PYTHON = "3.12"  # Pillow<12 and freetype-py wheels require Python <= 3.12
VIBE_CLI = Path("submodule/esp-mosaico-utils/mosaico-tools/mosaico.py")
UV_DEPS = [
    "Pillow>=10.4,<12",
    "freetype-py>=2.4,<3",
    "jsonschema>=4.23,<5",
    "markdown-it-py>=3,<5",
    "fonttools>=4.50,<5",
    "cryptography",
]
SAFE_SLUG_RE = re.compile(r"[^a-z0-9-]+")
# upload-manifest.schema.json allows 1..64 chars per segment: ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$
# Including ".irisfw" (7 chars), stem prefix is at most 57 chars (1 + 56 + 7 = 64).
SAFE_FW_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,56}\.irisfw$")
SYSTEM_DATA_SUBTYPES = {
    0x00: "ota",
    0x01: "phy",
    0x02: "nvs",
    0x03: "coredump",
    0x04: "nvs_keys",
}


def die(msg: str, code: int = 1) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def resolve_server(server_arg: str | None) -> str:
    return (
        server_arg
        or os.environ.get("MOSAICO_IDEAS_SERVER")
        or os.environ.get("MAKER_SPARK_SERVER")
        or DEFAULT_SERVER
    )


def find_uv() -> str:
    for candidate in (
        shutil.which("uv"),
        str(Path.home() / ".local/bin/uv"),
        "/opt/homebrew/bin/uv",
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    die("uv not found in PATH or ~/.local/bin/uv; install uv to run mosaico.py reliably.")
    raise AssertionError("unreachable")


def cli_supports_agent_api(mosaico_py: Path) -> bool:
    if not mosaico_py.is_file():
        return False
    tools_root = mosaico_py.parent
    schema = tools_root / "mosaico-ideas.schema.json"
    upload_py = tools_root / "tools/mosaico_cli/platform_upload.py"
    if not schema.is_file() or not upload_py.is_file():
        return False
    try:
        schema_txt = schema.read_text(encoding="utf-8")
        upload_txt = upload_py.read_text(encoding="utf-8")
    except OSError:
        return False
    return '"category_id"' in schema_txt and "/agent/projects" in upload_txt


def detect_cli(
    project_dir: Path,
    explicit_cli: str | None = None,
    workspace_arg: str | None = None,
) -> dict:
    candidates: list[Path] = []
    override = explicit_cli or os.environ.get("MOSAICO_TOOLS_CLI")
    if override:
        candidates.append(Path(override).expanduser().resolve())

    workspace_setting = workspace_arg or os.environ.get("ESP_MOSAICO_VIBE")
    workspace = Path(workspace_setting).expanduser().resolve() if workspace_setting else None
    if workspace is not None:
        candidates.append(workspace / VIBE_CLI)
    if workspace_arg and not (workspace / ".mosaico.json").is_file():
        die(f"Workspace has no .mosaico.json: {workspace}. Use the ESP-Mosaico Vibe checkout.")

    proj = project_dir.expanduser().resolve()
    project_pins = [
        proj / "deps/esp-mosaico-vibe" / VIBE_CLI,
        proj / "deps/esp-mosaico-utils/mosaico-tools/mosaico.py",
    ]
    candidates.extend(project_pins)

    # Walk up to 4 ancestor directories looking for sibling src/esp-mosaico-* repos
    cur = proj
    for _ in range(4):
        candidates.extend([
            cur / VIBE_CLI,
            cur / "src/esp-mosaico-vibe" / VIBE_CLI,
            cur / "src/esp-mosaico-utils/mosaico-tools/mosaico.py",
            cur / "esp-mosaico-vibe" / VIBE_CLI,
            cur / "esp-mosaico-utils/mosaico-tools/mosaico.py",
        ])
        if cur.parent == cur:
            break
        cur = cur.parent

    seen: set[Path] = set()
    checked: list[dict] = []
    selected: Path | None = None
    for path in candidates:
        res = path.resolve()
        if res in seen or not res.is_file():
            continue
        seen.add(res)
        ok = cli_supports_agent_api(res)
        checked.append({"path": str(res), "supports_agent_api": ok})
        if ok and selected is None:
            selected = res

    if selected is None:
        die(
            "No Agent-API-compatible (v0.3.0+) mosaico.py found. "
            "Pass --workspace for the Vibe checkout or --cli for the utilities entry point. "
            f"Checked: {json.dumps(checked, ensure_ascii=False)}"
        )

    if workspace is None or not (workspace / ".mosaico.json").is_file():
        workspace = next(
            (root for root in (proj, *proj.parents, *selected.parents)
             if (root / ".mosaico.json").is_file()),
            None,
        )
    pinned_outdated = any(
        pin.is_file() and pin.resolve() != selected and not cli_supports_agent_api(pin.resolve())
        for pin in project_pins
    )
    return {
        "ok": True,
        "selected_cli": str(selected),
        "workspace": str(workspace) if workspace is not None else None,
        "project_pinned_outdated": pinned_outdated,
        "checked": checked,
    }


def uv_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    if sys.platform == "darwin" and Path("/opt/homebrew/lib").is_dir():
        prev = env.get("DYLD_FALLBACK_LIBRARY_PATH", "")
        parts = [p for p in prev.split(":") if p]
        if "/opt/homebrew/lib" not in parts:
            parts.insert(0, "/opt/homebrew/lib")
        env["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(parts)
    return env


def run_mosaico(cli_info: dict, project_dir: Path, args: list[str]) -> dict:
    uv = find_uv()
    py_ver = os.environ.get("MOSAICO_UV_PYTHON", DEFAULT_UV_PYTHON)
    workspace = cli_info["workspace"]
    if workspace is None and args[0] == "project":
        die("No .mosaico.json found. Pass --workspace pointing to the ESP-Mosaico Vibe checkout.")
    cmd = [uv, "run", "--no-project", "--python", py_ver]
    for dep in UV_DEPS:
        cmd.extend(["--with", dep])
    cmd.extend(["python", cli_info["selected_cli"], "--workspace", workspace or str(project_dir), *args])
    proc = subprocess.run(
        cmd,
        cwd=project_dir,
        env=uv_env(),
        capture_output=True,
        encoding="utf-8",
    )
    stdout = proc.stdout.strip()
    parsed = None
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                parsed = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    if proc.returncode != 0:
        err = parsed if parsed is not None else {
            "ok": False,
            "exit_code": proc.returncode,
            "stdout": stdout[-2000:],
            "stderr": proc.stderr.strip()[-2000:],
        }
        print(json.dumps(err, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(proc.returncode)
    if parsed is None:
        return {"ok": True, "stdout": stdout}
    return parsed


def parse_binary_partition_table(data: bytes) -> list[dict]:
    """Decode ESP-IDF binary partition table entries (exact resolved offsets)."""
    entries: list[dict] = []
    for offset in range(0, min(len(data), 3072), 32):
        row = data[offset:offset + 32]
        if len(row) < 32 or row == b"\xff" * 32:
            break
        if row[:2] == b"\xeb\xeb":
            break
        magic, kind, subtype, start, size, label, flags = struct.unpack("<HBBII16sI", row)
        if magic != 0x50AA:
            continue
        name = label.split(b"\0", 1)[0].decode("ascii", errors="replace")
        entries.append({
            "name": name,
            "kind": kind,
            "subtype": subtype,
            "offset": start,
            "size": size,
            "flags": flags,
        })
    return entries


def inspect_irisfw(project_dir: Path, bundle_arg: str | None) -> dict:
    proj = project_dir.expanduser().resolve()
    bundle_path: Path | None = None
    if bundle_arg:
        bundle_path = Path(bundle_arg).expanduser()
        if not bundle_path.is_absolute():
            bundle_path = (proj / bundle_path).resolve()
    else:
        cfg_path = proj / "mosaico-ideas.json"
        if cfg_path.is_file():
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            fw = cfg.get("firmware")
            if isinstance(fw, str) and fw:
                bundle_path = (proj / fw).resolve()
        if bundle_path is None:
            found = sorted((proj / "build").glob("*-system-update.irisfw"))
            if found:
                bundle_path = found[0].resolve()
    if bundle_path is None or not bundle_path.is_file():
        die(f"Firmware .irisfw not found in {proj}; pass --bundle PATH.")

    raw = bundle_path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        names = zf.namelist()
        if "manifest.json" not in names:
            die(f"Invalid .irisfw (missing manifest.json): {bundle_path}")
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        components = manifest.get("components", [])
        pt_comp = next((c for c in components if c.get("kind") == "partition_table"), None)
        pt_bytes = zf.read(pt_comp["file"]) if pt_comp and pt_comp.get("file") in names else b""

    signed = ("signature" in manifest) or ("manifest.sig" in names)
    comp_offsets = {int(c["target_offset"]) for c in components if "target_offset" in c}

    # Audit writable app data partitions directly from the compiled binary partition table
    app_data_partitions: list[dict] = []
    unbundled_app_data: list[dict] = []
    partitions = parse_binary_partition_table(pt_bytes)
    for part in partitions:
        if part["kind"] != 1:  # 1 == data
            continue
        if part["subtype"] in SYSTEM_DATA_SUBTYPES or part["offset"] < 0x210000:
            continue
        bundled = part["offset"] in comp_offsets
        local_bin = proj / "build" / f"{part['name']}.bin"
        rec = {
            "name": part["name"],
            "subtype": hex(part["subtype"]),
            "offset": hex(part["offset"]),
            "size": part["size"],
            "bundled": bundled,
            "has_local_build_bin": local_bin.is_file(),
        }
        app_data_partitions.append(rec)
        if not bundled:
            unbundled_app_data.append(rec)

    target_obj = manifest.get("target") if isinstance(manifest.get("target"), dict) else {}
    return {
        "ok": True,
        "bundle": str(bundle_path),
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "schema": manifest.get("schema"),
        "release": manifest.get("release"),
        "partition_table_sha256": hashlib.sha256(pt_bytes).hexdigest() if pt_bytes else None,
        "chip_id": manifest.get("chip_id", target_obj.get("chip_id")),
        "flash_size": manifest.get("flash_size", target_obj.get("flash_size")),
        "minimum_recovery_version": manifest.get("minimum_recovery_version"),
        "signed": signed,
        "partitions": partitions,
        "components": [
            {
                "kind": c.get("kind"),
                "file": c.get("file"),
                "target_offset": hex(int(c["target_offset"])) if "target_offset" in c else None,
                "size": c.get("size"),
            }
            for c in components
        ],
        "app_data_partitions": app_data_partitions,
        "unbundled_app_data_partitions": unbundled_app_data,
    }


def derive_slug(project_dir: Path, slug_arg: str | None) -> str:
    raw = (slug_arg or project_dir.resolve().name).lower().replace("_", "-")
    slug = SAFE_SLUG_RE.sub("-", raw).strip("-")
    if not slug:
        die("Could not derive a valid ASCII slug; pass --slug <name>.")
    return slug


def normalize_fw_filename(slug: str, release: str, explicit_name: str | None) -> str:
    if explicit_name:
        name = explicit_name
    else:
        # Iris release allows '+', but upload-manifest.schema.json path segments allow only [A-Za-z0-9._-]
        safe_rel = re.sub(r"[^A-Za-z0-9._-]+", "-", release).strip("-")
        ver = safe_rel if safe_rel.lower().startswith("v") else f"v{safe_rel}"
        max_slug_len = 64 - len(f"-{ver}.irisfw")
        if max_slug_len < 1:
            die(f"Release string '{release}' is too long for a 64-char firmware filename; pass --firmware-name.")
        trimmed_slug = slug[:max_slug_len].rstrip("-") or slug[:1]
        name = f"{trimmed_slug}-{ver}.irisfw"
    if not SAFE_FW_NAME_RE.fullmatch(name):
        die(
            f"Invalid firmware filename '{name}'. Must be <= 64 chars and match {SAFE_FW_NAME_RE.pattern} "
            "(ASCII letters/digits/._- ending in .irisfw)."
        )
    if name.lower() == "app.irisfw":
        die("Refusing bare 'app.irisfw'; include project name and version.")
    return name


def rewrite_zip_firmware_path(zip_path: Path, new_fw_path: str) -> None:
    files: dict[str, bytes] = {}
    with zipfile.ZipFile(zip_path, "r") as zf:
        existing_names = set(zf.namelist())
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        old_fw_path = manifest["firmware"]["path"]
        if new_fw_path != old_fw_path and new_fw_path in existing_names:
            die(f"Target firmware path '{new_fw_path}' collides with an existing entry in {zip_path}")
        for name in zf.namelist():
            data = zf.read(name)
            files[new_fw_path if name == old_fw_path else name] = data

    if new_fw_path not in files:
        die(f"Expected firmware entry '{old_fw_path}' not found in {zip_path}")

    manifest["firmware"]["path"] = new_fw_path
    files["manifest.json"] = (
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
    ).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(
        buf, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=False, compresslevel=9
    ) as out:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, files[name])

    # Atomic replace in the same directory to prevent half-written ZIPs
    with tempfile.NamedTemporaryFile(dir=zip_path.parent, prefix=".ideas-fw-", delete=False) as tmp:
        tmp.write(buf.getvalue())
        tmp_path = Path(tmp.name)
    try:
        tmp_path.replace(zip_path)
    finally:
        tmp_path.unlink(missing_ok=True)


def cmd_detect_cli(args: argparse.Namespace) -> None:
    res = detect_cli(Path(args.project), args.cli, args.workspace)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_categories(args: argparse.Namespace) -> None:
    server = resolve_server(args.server)
    url = f"{server.rstrip('/')}/api/v1/categories?group={args.group}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        die(f"Failed to fetch categories from {url}: {exc}")
    active = [item for item in data if item.get("is_active", True)]
    print(json.dumps({"ok": True, "server": server, "group": args.group, "categories": active}, ensure_ascii=False, indent=2))


def cmd_inspect_fw(args: argparse.Namespace) -> None:
    res = inspect_irisfw(Path(args.project), args.bundle)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    missing_built = [p for p in res["unbundled_app_data_partitions"] if p["has_local_build_bin"]]
    if res["signed"] or res["chip_id"] != 32 or missing_built:
        sys.exit(2)


def cmd_account_status(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    server = resolve_server(args.server)
    cli_info = detect_cli(proj, args.cli, args.workspace)
    res = run_mosaico(cli_info, proj, ["account", "status", "--server", server, "--json"])
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_subset_font(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    cfg_path = proj / "mosaico-ideas.json"
    if not cfg_path.is_file():
        die(f"mosaico-ideas.json not found at {cfg_path}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    pres = cfg.get("device", {}).get("presentations", {})

    chars: set[str] = set(chr(c) for c in range(0x20, 0x7F))
    chars.update("，。、！？：；（）《》“”‘’·—…-–")
    for locale in ("zh-CN", "en"):
        item = pres.get(locale, {})
        for field in ("name", "description"):
            val = item.get(field, "")
            if isinstance(val, str):
                chars.update(ch for ch in val if ch not in ("\r", "\n"))
    if args.extra_text:
        chars.update(args.extra_text)

    text = "".join(sorted(chars))
    out_path = Path(args.output).expanduser()
    if not out_path.is_absolute():
        out_path = (proj / out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    src_font = Path(args.source_font).expanduser().resolve()
    if not src_font.is_file():
        die(f"Source font not found: {src_font}")

    uv = find_uv()
    py_ver = os.environ.get("MOSAICO_UV_PYTHON", DEFAULT_UV_PYTHON)

    # Pre-check that the source font actually covers every character in the
    # presentation text (guards against accidentally subsetting an already
    # pre-subsetted app UI font).
    required_pres_chars: set[str] = set()
    for locale in ("zh-CN", "en"):
        item = pres.get(locale, {})
        for field in ("name", "description"):
            val = item.get(field, "")
            if isinstance(val, str):
                required_pres_chars.update(ch for ch in val if ch not in ("\r", "\n"))
    if args.extra_text:
        required_pres_chars.update(args.extra_text)

    cov_script = (
        "import json, sys; from fontTools.ttLib import TTFont; "
        "cmap = TTFont(sys.argv[1]).getBestCmap() or {}; "
        "miss = sorted({ch for ch in sys.argv[2] if ord(ch) not in cmap}); "
        "print(json.dumps(miss, ensure_ascii=False))"
    )
    cov_proc = subprocess.run(
        [uv, "run", "--no-project", "--python", py_ver, "--with", "fonttools>=4.50,<5",
         "python", "-c", cov_script, str(src_font), "".join(sorted(required_pres_chars))],
        env=uv_env(), capture_output=True, text=True,
    )
    if cov_proc.returncode == 0 and cov_proc.stdout.strip():
        missing = json.loads(cov_proc.stdout.strip().splitlines()[-1])
        if missing:
            die(
                f"Source font '{src_font.name}' is missing {len(missing)} glyph(s) required by "
                f"mosaico-ideas.json presentations: {''.join(missing)}. "
                "Do not subset an already-subsetted app UI font; pass a full SIL OFL source font "
                "(e.g. full NotoSansCJKsc-Medium.otf)."
            )

    cmd = [
        uv, "run", "--no-project", "--python", py_ver, "--with", "fonttools>=4.50,<5",
        "pyftsubset", str(src_font),
        f"--text={text}",
        f"--output-file={out_path}",
        "--layout-features=*",
    ]
    proc = subprocess.run(cmd, env=uv_env(), capture_output=True, text=True)
    if proc.returncode != 0:
        die(f"pyftsubset failed: {proc.stderr.strip() or proc.stdout.strip()}")

    size = out_path.stat().st_size
    if size == 0 or size > 1048576:
        die(f"Subset font size {size} bytes is out of valid range (1..1048576 bytes).")

    print(json.dumps({
        "ok": True,
        "source_font": str(src_font),
        "output": str(out_path),
        "size": size,
        "unique_chars": len(chars),
    }, ensure_ascii=False, indent=2))


def cmd_package(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    cli_info = detect_cli(proj, args.cli, args.workspace)
    fw_info = inspect_irisfw(proj, args.bundle)
    if args.expect_sha256 and fw_info["sha256"] != args.expect_sha256.lower():
        die(f"Firmware SHA-256 differs from the tested artifact. Observed {fw_info['sha256']}.")
    if fw_info["signed"]:
        die("Firmware .irisfw is signed; Mosaico Ideas requires an unsigned bundle.")
    if fw_info["chip_id"] != 32:
        die(f"Unsupported chip_id={fw_info['chip_id']}; Mosaico Ideas requires ESP32-S31 (chip_id=32).")
    missing_built = [p for p in fw_info["unbundled_app_data_partitions"] if p["has_local_build_bin"]]
    if missing_built and not args.allow_unbundled_data:
        die(
            "Built data partition image(s) exist in build/ but are missing from .irisfw: "
            + json.dumps(missing_built, ensure_ascii=False)
            + " (rebuild system-update-bundle, or pass --allow-unbundled-data if intentional)."
        )

    release = fw_info["release"]
    if not isinstance(release, str) or not release:
        die("Firmware manifest.json has no valid 'release' version.")

    slug = derive_slug(proj, args.slug)
    fw_filename = normalize_fw_filename(slug, release, args.firmware_name)
    fw_entry = f"firmware/{fw_filename}"

    if args.output:
        out_zip = Path(args.output).expanduser()
        if not out_zip.is_absolute():
            out_zip = (proj / out_zip).resolve()
    else:
        safe_rel = re.sub(r"[^A-Za-z0-9._-]+", "-", release).strip("-")
        out_zip = (proj / "build" / f"{slug}-{safe_rel}-ideas.zip").resolve()

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ideas-package-", dir=out_zip.parent) as temp:
        staged_zip = Path(temp) / out_zip.name
        run_mosaico(cli_info, proj, [
            "project", "package", "--project", str(proj), "--bundle", fw_info["bundle"],
            "--output", str(staged_zip), "--json",
        ])
        rewrite_zip_firmware_path(staged_zip, fw_entry)
        with zipfile.ZipFile(staged_zip) as archive:
            if hashlib.sha256(archive.read(fw_entry)).hexdigest() != fw_info["sha256"]:
                die("Packaged firmware differs from the inspected .irisfw.")
        val = run_mosaico(cli_info, proj, ["project", "validate", str(staged_zip), "--json"])
        if val.get("status") != "valid":
            die(f"Post-rename validation failed: {json.dumps(val, ensure_ascii=False)}")
        staged_zip.replace(out_zip)

    print(json.dumps({
        "ok": True,
        "command": "package",
        "package": str(out_zip),
        "size": out_zip.stat().st_size,
        "sha256": val["sha256"],
        "version": val["version"],
        "files": val["files"],
        "firmware_entry": fw_entry,
        "status": val["status"],
        "firmware_sha256": fw_info["sha256"],
        "cli_used": cli_info["selected_cli"],
        "project_pinned_outdated": cli_info["project_pinned_outdated"],
        "unbundled_app_data_partitions": fw_info["unbundled_app_data_partitions"],
        "reminders": [_DEMO_VIDEO_REMINDER],
    }, ensure_ascii=False, indent=2))


def _slugify_github_heading(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"[`*_~]", "", s)
    s = re.sub(r"[^\w\u4e00-\u9fff -]", "", s)
    return s.replace(" ", "-")


def _check_http_url(url: str, timeout: int = 12) -> tuple[bool, str]:
    headers = {"User-Agent": "mosaico-ideas-release-audit/1.0"}
    req = urllib.request.Request(url, method="HEAD", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, str(resp.status)
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 405):
            req2 = urllib.request.Request(url, method="GET", headers={**headers, "Range": "bytes=0-0"})
            try:
                with urllib.request.urlopen(req2, timeout=timeout) as resp2:
                    return True, str(resp2.status)
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc2:
                return False, str(exc2)
        return False, f"HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return False, str(exc)


def _is_loopback_url(url: str) -> bool:
    try:
        from urllib.parse import urlsplit
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host in {"127.0.0.1", "localhost", "::1", "0.0.0.0"}


_DEMO_VIDEO_REMINDER = (
    "Before submitting this IDEA on mosaico.ai (new listing or major UI/feature update), "
    "prompt the user to record a dynamic demo video via the PC simulator. If the IDEA has an "
    "English UI, switch the app UI to English before recording and make the submitted video "
    "(both on-screen UI and overlay captions) pure English whenever possible — even when the "
    "listing's default_locale is zh-CN (record in Chinese only if the app has no English UI or "
    "the user explicitly asks for Chinese). Target 1280x720@30fps H.264 yuv420p +faststart MP4, "
    "~20-50s, showing real motion/key highlights; keep in gitignored dist/build and upload to "
    "the web editor Images gallery slot 2 behind the static cover — CLI ZIP website.covers "
    "forbids video and mosaico.ai rejects .gif. See references/demo-video-guide.md."
)

# Common technical acronyms/proper nouns allowed inside Chinese titles/prose without triggering
# mixed-language title/parenthetical flags.
_TECH_TOKEN_RE = re.compile(
    r"^(?:ESP(?:32(?:-[A-Z0-9]+)?)?|Mosaico|ESP-Mosaico|ESP-IDF|ESP-GSP|ESP-Iris|"
    r"USB(?:-[AC])?|OTG|HID|XInput|MIDI|UVC|UAC[12]?|MSC|NCM|CDC|DFU|HCD|CTD|ISO|DMA|"
    r"MJPEG|YUY2|RGB\d+|JPEG|PNG|GIF|WebP|SVG|MP4|WebM|MOV|H\.264|yuv420p|faststart|fps|"
    r"PPA|OLED|LCD|QSPI|SPI|I2C|I2S|UART\d*|GPIO\d*|"
    r"FAT(?:16|32)?|exFAT|LittleFS|NAND|PSRAM|NVS|OTA|ABI|SHA-?256|CRC(?:32)?|UTF-8|ASCII|"
    r"Ogg|Opus|MP3|WAV|PCM\d*|YIN|FFT|APLL|MCLK|ES8311|CO5300|Wi-Fi|SNTP|mDNS|TCP|UDP|HTTP[S]?|"
    r"VID:?PID|Vibe|Mode|ROM|Download|Boot|AI|AI\s*键|Boot\s*键|Hub|GitHub|Apache(?:-?2\.0)?|"
    r"SIL|OFL|BSD|MIT|LGPL|CC0|CC-BY|C\+\+|CMake|Agent|Skill[s]?|SDK|API|CLI|RPC|JSON|YAML|"
    r"IDF|FreeRTOS|LVGL|Esc|Ctrl|macOS|Linux|Windows|UTC[+-]?\d*|mA|kHz|MHz|Mbps|KiB|MiB|MB|KB|GB|"
    r"A-Z|E[24]|A2|D3|G3|B3|LT|RT|XY|v?\d+(?:\.\d+)*|[A-Z0-9_./+-]{1,12})$"
)


def _has_mixed_non_tech_english(text: str) -> bool:
    """Return True if text mixes CJK with multi-word non-technical English phrases (e.g. bilingual titles)."""
    if not re.search(r"[\u4e00-\u9fff]", text):
        return False
    # Strip inline code spans and URLs first
    clean = re.sub(r"`[^`]*`|https?://\S+", " ", text)
    # Find English word runs of >= 2 words
    for run in re.findall(r"[A-Za-z][A-Za-z0-9'_-]*(?:\s+[A-Za-z][A-Za-z0-9'_-]*)+", clean):
        words = run.split()
        non_tech = [w for w in words if not _TECH_TOKEN_RE.match(w)]
        if len(non_tech) >= 2:
            return True
    return False


def cmd_audit_repo(args: argparse.Namespace) -> None:
    """Audit ESP-IDF repository conventions, pure split bilingual READMEs & covers,
    component manifests & C++ headers, Markdown links/anchors, version sync,
    open-source hygiene, IP/license forensics, and optional live URLs."""
    proj = Path(args.project).expanduser().resolve()
    if not proj.is_dir():
        die(f"Project directory not found: {proj}")

    errors: list[str] = []
    warnings: list[str] = []
    ignored_dirs = {".git", "build", "build-host", "build-test", "build-mac", "dist",
                    "managed_components", ".gateway", ".codex-runs", "__pycache__"}

    # 1. ESP-IDF bilingual README convention: pure English README.md + pure Chinese README_CN.md
    readme_en = proj / "README.md"
    readme_cn = proj / "README_CN.md"
    emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    if not readme_en.is_file():
        errors.append("Missing root README.md (English entry per ESP-IDF convention).")
    else:
        en_txt = readme_en.read_text(encoding="utf-8", errors="replace")
        en_lines = en_txt.splitlines()
        en_no_switch = "\n".join(l for l in en_lines if "README_CN.md" not in l)
        cjk_count = len(re.findall(r"[\u4e00-\u9fff]", en_no_switch))
        if not readme_cn.is_file():
            warnings.append(
                "Missing root README_CN.md. Per ESP-IDF convention, keep README.md in pure English "
                "and put Simplified Chinese docs in a separate README_CN.md with cross-links."
            )
        else:
            if "README_CN.md" not in en_txt:
                warnings.append("README.md does not link to README_CN.md.")
            cn_txt = readme_cn.read_text(encoding="utf-8", errors="replace")
            if "README.md" not in cn_txt:
                warnings.append("README_CN.md does not link back to README.md.")
            if "🌐" in cn_txt:
                errors.append("README_CN.md uses decorative '🌐' emoji on language link; use clean ESP-IDF '* [English Version](./README.md)'.")
            # Flag mixed English labels like '（英文）' in README_CN.md doc links
            en_tagged_links = re.findall(r"\[[^\]]*(?:（英文）|\(English\))[^\]]*\]\((?!\.?/?README\.md)", cn_txt)
            if en_tagged_links:
                warnings.append(
                    f"README_CN.md links to English-only docs with '(英文)' tag ({len(en_tagged_links)}); "
                    "add paired *_CN.md files per ESP-IDF convention."
                )
        if cjk_count > 0:
            errors.append(
                f"README.md contains {cjk_count} CJK character(s) outside the README_CN.md link; "
                "keep README.md strictly pure English and put Chinese content in README_CN.md."
            )
        if "🌐" in en_txt:
            errors.append("README.md uses decorative '🌐' emoji on language link; use clean ESP-IDF '* [中文版](./README_CN.md)'.")
        if not re.search(r"Supported Targets|Supported board", "\n".join(en_lines[:15]), re.I):
            warnings.append("README.md is missing top ESP-IDF '| Supported Targets | ESP32-S31 |' header table.")

    if not (proj / "LICENSE").is_file():
        errors.append("Missing root LICENSE file.")

    # 1b. Language purity for mosaico-ideas.json title, website/README.md, covers & headings
    cfg_path = proj / "mosaico-ideas.json"
    cfg_data: dict = {}
    if cfg_path.is_file():
        try:
            cfg_data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in mosaico-ideas.json: {exc}")

    default_locale = cfg_data.get("device", {}).get("default_locale", "zh-CN")
    proj_title = cfg_data.get("project", {}).get("title", "")
    if isinstance(proj_title, str) and proj_title and _has_mixed_non_tech_english(proj_title):
        errors.append(
            f"mosaico-ideas.json project.title mixes Chinese and English ('{proj_title}'); "
            "use a clean single-language title matching the primary locale."
        )

    # Check website/README.md (and website/readme.md) for forbidden English switchers / mixed bilingual content
    web_readme_rel = cfg_data.get("website", {}).get("readme")
    web_readme_candidates = [proj / web_readme_rel] if isinstance(web_readme_rel, str) and web_readme_rel else [
        proj / "website/README.md", proj / "website/readme.md"
    ]
    web_readme_path = next((p for p in web_readme_candidates if p.is_file()), None)
    if web_readme_path is not None and default_locale == "zh-CN":
        wtxt = web_readme_path.read_text(encoding="utf-8", errors="replace")
        wrel = str(web_readme_path.relative_to(proj))
        switcher_hit = re.search(
            r"English\s+(?:Documentation|Version|Overview|Guide)|##\s+English\b|\[English[^\]]*\]\(|Switch\s+to\s+English|🌐",
            wtxt,
            re.I,
        )
        if switcher_hit:
            errors.append(
                f"{wrel} (Chinese mosaico.ai listing) contains an English switcher or mixed English section "
                f"('{switcher_hit.group(0)}'); keep the Chinese website listing strictly pure Chinese."
            )

    # Check headings in Chinese docs for mixed bilingual titles & redundant parenthetical English
    web_cl_rel = cfg_data.get("website", {}).get("changelog")
    web_cl_path = (proj / web_cl_rel) if isinstance(web_cl_rel, str) and web_cl_rel else None
    zh_docs_to_check = [
        p for p in (
            readme_cn,
            web_readme_path,
            web_cl_path,
            proj / "website/CHANGELOG.md",
            proj / "website/changelog.md",
            proj / "CHANGELOG_CN.md",
        )
        if p is not None and p.is_file()
    ]
    seen_zh_docs: set[Path] = set()
    redundant_paren_re = re.compile(
        r"[\u4e00-\u9fff]{2,}\s*[（(]\s*([A-Z][a-z]{2,}(?:[\s/&+-]+[A-Za-z][a-z]{1,})*)\s*[）)]"
    )
    for zdoc in zh_docs_to_check:
        rz = zdoc.resolve()
        if rz in seen_zh_docs:
            continue
        seen_zh_docs.add(rz)
        zrel = str(zdoc.relative_to(proj))
        ztxt = zdoc.read_text(encoding="utf-8", errors="replace")
        in_fence = False
        for idx, line in enumerate(ztxt.splitlines(), 1):
            if re.match(r"^\s*```", line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if re.match(r"^#{1,3}\s+", line) and _has_mixed_non_tech_english(line):
                errors.append(f"Mixed Chinese+English heading in {zrel}:{idx}: {line.strip()[:90]}")
        # Redundant English parenthetical translations in Chinese prose (e.g. 复古打字机（Typewriter）, 设置（Settings）)
        clean_body = re.sub(r"```[\s\S]*?```|`[^`]*`", "", ztxt)
        paren_hits = [
            m.group(0)
            for m in redundant_paren_re.finditer(clean_body)
            if not all(_TECH_TOKEN_RE.match(tok) for tok in re.split(r"[\s/&+-]+", m.group(1)) if tok)
        ]
        if len(paren_hits) >= 3:
            errors.append(
                f"{zrel} contains {len(paren_hits)} redundant Chinese+English parentheticals "
                f"(e.g. {', '.join(paren_hits[:4])}); keep Chinese prose pure without English glosses."
            )
        elif paren_hits:
            warnings.append(f"{zrel} has Chinese+English parenthetical(s): {', '.join(paren_hits)}")

    # Check README.md does not embed Chinese website covers when separate EN/ZH READMEs exist
    web_covers = cfg_data.get("website", {}).get("covers", []) if isinstance(cfg_data.get("website"), dict) else []
    video_exts = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
    video_covers = [c for c in web_covers if isinstance(c, str) and Path(c).suffix.lower() in video_exts]
    if video_covers:
        errors.append(
            f"mosaico-ideas.json website.covers contains video file(s) {video_covers[:5]}; "
            "CLI release ZIP only accepts single-frame static images. Upload demo MP4 via the "
            "mosaico.ai web editor Images gallery instead."
        )
    if readme_en.is_file() and readme_cn.is_file() and default_locale == "zh-CN" and web_covers:
        en_txt = readme_en.read_text(encoding="utf-8", errors="replace")
        cn_txt = readme_cn.read_text(encoding="utf-8", errors="replace")
        shared_covers = [c for c in web_covers if isinstance(c, str) and c in en_txt and c in cn_txt]
        if shared_covers:
            errors.append(
                f"README.md (English) reuses Chinese website cover(s) {shared_covers[:3]}; "
                "generate separate pure-English covers (e.g. docs/images/en/) for README.md."
            )

    # Check for emojis in core engineering Markdown docs (ESP-IDF docs avoid decorative emojis)
    for core_md in (readme_en, readme_cn, web_readme_path, proj / "CHANGELOG.md", proj / "CHANGELOG_CN.md", proj / "CONTRIBUTING.md"):
        if core_md is not None and core_md.is_file():
            em = emoji_re.findall(core_md.read_text(encoding="utf-8", errors="replace"))
            if em:
                warnings.append(
                    f"{core_md.relative_to(proj)} contains {len(em)} decorative emoji(s) ({''.join(em[:5])}); "
                    "prefer clean ESP-IDF technical formatting."
                )

    # 1c. Check app UI source files for Chinese-only UI (distinct from device.presentations.en)
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    c_comment_or_str_re = re.compile(
        r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/'
    )
    def _strip_code_comments(src_text: str) -> str:
        return c_comment_or_str_re.sub(
            lambda m: m.group(0) if m.group(0)[0] in ('"', "'") else "",
            src_text,
        )

    dbl_str_re = re.compile(r'"(?:\\.|[^"\\])*"')
    js_str_re = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
    log_line_re = re.compile(
        r"^\s*(?:ESP_(?:EARLY_|DRAM_)?LOG[EWDIV]|printf|fprintf|puts|assert|static_assert|#)"
    )
    ui_skip_dirs = ignored_dirs | {"tests", "test", "third_party", "host", "node_modules"}
    ui_skip_names = {"package.json", "package-lock.json", "tsconfig.json", "dependencies.lock", "checks.json"}
    ui_cjk_files: list[str] = []
    ui_i18n_signals: set[str] = set()
    en_lang_lit_re = re.compile(r'"[^"]*\bEnglish\b[^"]*"|\'[^\']*\bEnglish\b[^\']*\'')
    zh_lang_lit_re = re.compile(r'"[^"]*(?:简体中文|中文)[^"]*"|\'[^\']*(?:简体中文|中文)[^\']*\'')
    zh_en_pair_lit_re = re.compile(r'"[^"]*(?:中文\s*/\s*EN|EN\s*/\s*中文)[^"]*"|\'[^\']*(?:中文\s*/\s*EN|EN\s*/\s*中文)[^\']*\'')

    for sub_name in ("ui", "main", "components", "native", "firmware", "app", "design"):
        sub_root = proj / sub_name
        if not sub_root.is_dir():
            continue
        for dp, dns, fns in os.walk(sub_root):
            dns[:] = sorted(
                d for d in dns
                if d not in ui_skip_dirs and not d.startswith(("build", "."))
            )
            for fn in sorted(fns):
                ext = os.path.splitext(fn)[1].lower()
                if ext not in {".c", ".h", ".cpp", ".hpp", ".json", ".js", ".mjs", ".ts"}:
                    continue
                if fn in ui_skip_names or fn.startswith(("test_", "sdkconfig")) or fn.endswith((".min.js",)):
                    continue
                stem = os.path.splitext(fn)[0]
                if stem.endswith(("_test", "_audit")):
                    continue
                fp = Path(dp) / fn
                if fp.is_symlink():
                    continue
                try:
                    if fp.stat().st_size > 2_000_000:
                        continue
                    raw_txt = fp.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                rel_ui = str(fp.relative_to(proj))
                code_txt = _strip_code_comments(raw_txt) if ext != ".json" else raw_txt

                if re.search(r"(?:^|[_-])(i18n|l10n|locale)(?:[_.-]|$)", fn, re.I):
                    ui_i18n_signals.add("i18n_file")
                if re.search(r"\bTR\s*\(", code_txt):
                    ui_i18n_signals.add("TR()")
                if re.search(r"\bvibe_prefs\b", code_txt) and re.search(r'"lang"|\bNVS_KEY_LANG\b|\blang\b', code_txt):
                    ui_i18n_signals.add("vibe_prefs_lang")
                if re.search(r"\b(?:[A-Z0-9_]*LANG(?:UAGE)?_EN|LOCALE_EN|kLangEn|en_US|en-US)\b", code_txt):
                    ui_i18n_signals.add("LANG_EN")
                if re.search(
                    r"\b(?:[a-z0-9_]*set_language|[a-z0-9_]*get_language|[a-z0-9_]*_language(?=\s*\()|"
                    r"is_en|is_english|use_en|ui_lang|cur_lang|current_lang|app_lang|"
                    r"lang_is_en|lang_en|language_id|set_lang|get_lang)\b",
                    code_txt,
                ):
                    ui_i18n_signals.add("lang_api")
                if re.search(r'"zh(?:-CN)?"\s*:', code_txt) and re.search(r'"en"\s*:', code_txt):
                    ui_i18n_signals.add("json_en_zh")
                if zh_en_pair_lit_re.search(code_txt) or (
                    en_lang_lit_re.search(code_txt) and zh_lang_lit_re.search(code_txt)
                ):
                    ui_i18n_signals.add("en_zh_picker_literal")

                if ext in {".c", ".h", ".cpp", ".hpp"}:
                    has_cjk_lit = False
                    for line in code_txt.splitlines():
                        if log_line_re.match(line):
                            continue
                        if any(cjk_re.search(m.group(0)) for m in dbl_str_re.finditer(line)):
                            has_cjk_lit = True
                            break
                    if has_cjk_lit:
                        ui_cjk_files.append(rel_ui)
                elif ext == ".json":
                    if cjk_re.search(code_txt):
                        ui_cjk_files.append(rel_ui)
                else:
                    if any(cjk_re.search(m.group(0)) for m in js_str_re.finditer(code_txt)):
                        ui_cjk_files.append(rel_ui)

    if ui_cjk_files and not ui_i18n_signals:
        ui_i18n_status = "chinese_only"
        warnings.append(
            f"App UI appears to be Chinese-only ({len(ui_cjk_files)} file(s), e.g. "
            f"{', '.join(ui_cjk_files[:4])}) with no bilingual/English UI switching signal detected. "
            "Prompt the user to consider adding English UI support (see mosaico-demo-port/references/i18n.md "
            "and read sysmeta/vibe_prefs 'lang'); proceed as Chinese-only only if the user confirms."
        )
    elif ui_cjk_files:
        ui_i18n_status = "bilingual_or_i18n"
    else:
        ui_i18n_status = "no_cjk_ui"

    # 2. ESP-IDF component completeness (CMakeLists.txt, idf_component.yml, README.md, C++ guards, SPDX)
    comp_root = proj / "components"
    component_summary: list[dict] = []
    missing_cpp_guards: list[str] = []
    missing_spdx_files: list[str] = []
    if comp_root.is_dir():
        comp_dirs = sorted(p for p in comp_root.iterdir() if p.is_dir() and not p.name.startswith("."))
        if len(comp_dirs) >= 2 and not (comp_root / "README.md").is_file():
            warnings.append("Multi-component repo is missing components/README.md index.")
        for cdir in comp_dirs:
            has_cmake = (cdir / "CMakeLists.txt").is_file()
            yml_path = cdir / "idf_component.yml"
            has_yml = yml_path.is_file()
            has_md = (cdir / "README.md").is_file()
            component_summary.append({
                "name": cdir.name, "cmake": has_cmake, "idf_component_yml": has_yml, "readme": has_md,
            })
            if not has_cmake:
                errors.append(f"Component '{cdir.name}' is missing CMakeLists.txt.")
            if not has_yml:
                warnings.append(f"Component '{cdir.name}' is missing idf_component.yml (needed for standalone IDF reuse).")
            else:
                ytxt = yml_path.read_text(encoding="utf-8", errors="replace")
                missing_fields = [f for f in ("version:", "description:", "license:") if f not in ytxt]
                if missing_fields:
                    warnings.append(
                        f"Component '{cdir.name}' idf_component.yml is missing standard fields: {', '.join(missing_fields)}"
                    )
            if not has_md:
                warnings.append(f"Component '{cdir.name}' is missing README.md.")

            # Public headers C++ compatibility guard (#ifdef __cplusplus extern "C")
            inc_dir = cdir / "include"
            if inc_dir.is_dir():
                for hdr in sorted(inc_dir.rglob("*.h")):
                    htxt = hdr.read_text(encoding="utf-8", errors="replace")
                    # Strip comments to detect real C function/type declarations vs pure umbrella #include headers
                    no_cmt = re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", "", htxt)
                    has_proto = bool(re.search(r"\)\s*;", no_cmt))
                    if has_proto and "__cplusplus" not in htxt:
                        missing_cpp_guards.append(str(hdr.relative_to(proj)))

    if missing_cpp_guards:
        errors.append(
            f"Public C header(s) missing '#ifdef __cplusplus extern \"C\"' guard ({len(missing_cpp_guards)}): "
            + ", ".join(missing_cpp_guards[:10])
        )

    # Check SPDX headers on owned C/H files under main/ and components/
    for src_root in (proj / "main", comp_root):
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.rglob("*.[ch]")):
            if any(part in ignored_dirs for part in src.relative_to(proj).parts):
                continue
            head = src.read_text(encoding="utf-8", errors="replace")[:600]
            if "SPDX-License-Identifier" not in head:
                missing_spdx_files.append(str(src.relative_to(proj)))
    if missing_spdx_files:
        warnings.append(
            f"Owned C/H file(s) missing SPDX-License-Identifier header ({len(missing_spdx_files)}): "
            + ", ".join(missing_spdx_files[:8])
        )

    # 2b. Check ui_apps partition native flash registration in root CMakeLists.txt
    cmake_root = proj / "CMakeLists.txt"
    parts_csv = proj / "partitions.csv"
    main_cmake = proj / "main/CMakeLists.txt"
    if parts_csv.is_file() and main_cmake.is_file() and cmake_root.is_file():
        if "ui_apps" in parts_csv.read_text(errors="replace") and "mosaico_gsp_add_ui_bundle" in main_cmake.read_text(errors="replace"):
            if "esptool_py_flash_to_partition" not in cmake_root.read_text(errors="replace"):
                warnings.append(
                    "Project builds ui_apps.bin via mosaico_gsp_add_ui_bundle but root CMakeLists.txt lacks "
                    "esptool_py_flash_to_partition(flash \"ui_apps\" ...) for native `idf.py flash`."
                )

    # 3. Version consistency across CMakeLists.txt and sdkconfig.defaults
    versions: dict[str, str] = {}
    if cmake_root.is_file():
        m = re.search(r"project\s*\([^)]*\bVERSION\s+([0-9A-Za-z._+-]+)", cmake_root.read_text(errors="replace"))
        if m:
            versions["CMakeLists.txt"] = m.group(1)
    sdk_def = proj / "sdkconfig.defaults"
    if sdk_def.is_file():
        m = re.search(r'^CONFIG_APP_PROJECT_VER="([^"]+)"', sdk_def.read_text(errors="replace"), re.M)
        if m:
            versions["sdkconfig.defaults"] = m.group(1)
    if len(set(versions.values())) > 1:
        errors.append(f"Version mismatch across project files: {versions}")

    # 4. Markdown relative links and #anchor validation across all repo .md files
    md_files = sorted(
        p for p in proj.rglob("*.md")
        if not any(part in ignored_dirs for part in p.relative_to(proj).parts)
    )
    def _strip_md_code(md_text: str) -> str:
        # Remove fenced code blocks (``` or ~~~) and inline code spans before scanning headings/links
        no_fence = re.sub(r"(?m)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", "", md_text, flags=re.S)
        return re.sub(r"`[^`\n]*`", "", no_fence)

    headings = {
        mf.resolve(): {
            _slugify_github_heading(hm.group(1))
            for line in _strip_md_code(mf.read_text(encoding="utf-8", errors="replace")).splitlines()
            if (hm := re.match(r"^#{1,6}\s+(.+)$", line))
        }
        for mf in md_files
    }
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    broken_links: list[str] = []
    broken_anchors: list[str] = []
    for mf in md_files:
        rel_mf = str(mf.relative_to(proj))
        for m in link_re.finditer(_strip_md_code(mf.read_text(encoding="utf-8", errors="replace"))):
            raw = m.group(1).strip()
            if raw.startswith(("http://", "https://", "mailto:")):
                continue
            file_part, _, anchor = raw.partition("#")
            target = mf.resolve() if not file_part else (mf.parent / file_part).resolve()
            if file_part and not target.exists():
                broken_links.append(f"{rel_mf} -> {raw}")
            elif anchor and target in headings and anchor.lower() not in headings[target]:
                broken_anchors.append(f"{rel_mf} -> {raw}")
    if broken_links:
        errors.append(f"Broken relative Markdown links ({len(broken_links)}): " + "; ".join(broken_links[:10]))
    if broken_anchors:
        errors.append(f"Broken Markdown anchors ({len(broken_anchors)}): " + "; ".join(broken_anchors[:10]))

    # 5. Open-source hygiene: no personal paths, private keys, internal *.cn hosts, or binary installers
    leak_re = re.compile(r"/Users/|/home/|C:\\Users\\|[a-z0-9.-]+\.espressif\.cn|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY")
    binary_release_exts = {".exe", ".dmg", ".pkg", ".irisfw", ".p12"} | video_exts
    tracked_or_visible: list[Path] = []
    if (proj / ".git").exists():
        ls = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=proj, capture_output=True, text=True)
        if ls.returncode == 0:
            tracked_or_visible = [proj / p for p in ls.stdout.splitlines() if p]
    if not tracked_or_visible:
        tracked_or_visible = [
            p for p in proj.rglob("*")
            if p.is_file() and not any(part in ignored_dirs for part in p.relative_to(proj).parts)
        ]

    leaks: list[str] = []
    forbidden_bins: list[str] = []
    skip_text_exts = {
        ".png", ".jpg", ".jpeg", ".webp", ".gif", ".otf", ".ttf", ".ttc",
        ".bin", ".ico", ".pdf", ".wav", ".mp3", ".ogg", ".a", ".o",
    } | video_exts
    for p in tracked_or_visible:
        if not p.is_file() or p.is_symlink():
            continue
        rel = str(p.relative_to(proj))
        if p.suffix.lower() in binary_release_exts:
            forbidden_bins.append(rel)
            continue
        if p.suffix.lower() in skip_text_exts or rel.endswith("test_export_components.py"):
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hit = leak_re.search(txt)
        if hit:
            leaks.append(f"{rel} ({hit.group(0)})")
    if leaks:
        errors.append(f"Potential personal/internal leaks ({len(leaks)}): " + "; ".join(leaks[:10]))
    if forbidden_bins:
        errors.append(
            "Binary installer/archive/video files must not be committed to Git (use GitHub Releases for "
            "installers, or keep demo videos under gitignored dist/build and upload via mosaico.ai web editor): "
            + ", ".join(forbidden_bins[:10])
        )

    # 6. IP, copyright & license forensics (fonts, audio, copyleft/LGPL, trademark risk)
    ip_errors: list[str] = []
    ip_warnings: list[str] = []
    font_exts = {".ttf", ".otf", ".ttc", ".woff", ".woff2"}
    audio_exts = {".wav", ".mp3", ".ogg", ".opus", ".flac", ".aac", ".m4a", ".mid", ".midi"}
    font_files = [p for p in tracked_or_visible if p.is_file() and not p.is_symlink() and p.suffix.lower() in font_exts]
    audio_files = [p for p in tracked_or_visible if p.is_file() and not p.is_symlink() and p.suffix.lower() in audio_exts]

    # 6a. Font binary name-table forensics (catch disguised commercial fonts & RFN misuse)
    proprietary_font_re = re.compile(
        r"changzhou sinotype|sinotype|apple inc|microsoft corp|monotype|founder|hanyi|dynacomware|"
        r"pingfang|heiti\s*(sc|tc)|stheiti|songti|yahei|simsun|simhei|方正|汉仪|华康|苹方",
        re.I,
    )
    allowed_font_re = re.compile(
        r"open font license|\bofl\b|apache|mit license|dejavu|bitstream|vera|adobe|google|inter|archivo|doto|lxgw|wenkai",
        re.I,
    )
    font_audit: list[dict] = []
    if font_files:
        uv = find_uv()
        py_ver = os.environ.get("MOSAICO_UV_PYTHON", DEFAULT_UV_PYTHON)
        inspect_fonts_py = (
            "import json, sys; from fontTools.ttLib import TTFont; out = []\n"
            "for fp in sys.argv[1:]:\n"
            "  try:\n"
            "    nt = TTFont(fp, fontNumber=0)['name']\n"
            "    g = lambda i: (nt.getName(i,3,1,0x409) or nt.getName(i,1,0,0) or nt.getName(i,3,1))\n"
            "    out.append({'file': fp, 'family': (g(1).toUnicode() if g(1) else ''), "
            "'copyright': (g(0).toUnicode() if g(0) else ''), "
            "'license': (g(13).toUnicode() if g(13) else ''), "
            "'license_url': (g(14).toUnicode() if g(14) else '')})\n"
            "  except Exception as e:\n"
            "    out.append({'file': fp, 'error': str(e)})\n"
            "print(json.dumps(out, ensure_ascii=False))\n"
        )
        fp_proc = subprocess.run(
            [uv, "run", "--no-project", "--python", py_ver, "--with", "fonttools>=4.50,<5",
             "python", "-c", inspect_fonts_py, *[str(p) for p in font_files]],
            env=uv_env(), capture_output=True, text=True,
        )
        if fp_proc.returncode == 0 and fp_proc.stdout.strip():
            for rec in json.loads(fp_proc.stdout.strip().splitlines()[-1]):
                rel_f = str(Path(rec["file"]).relative_to(proj))
                if "error" in rec:
                    ip_warnings.append(f"Could not parse font metadata for {rel_f}: {rec['error']}")
                    continue
                fam = rec.get("family", "")
                cpr = rec.get("copyright", "")
                lic = rec.get("license", "")
                lurl = rec.get("license_url", "")
                blob = f"{fam} {cpr} {lic} {lurl}"
                font_audit.append({"file": rel_f, "family": fam, "copyright": cpr[:120]})
                if proprietary_font_re.search(blob):
                    ip_errors.append(
                        f"PROPRIETARY/RESTRICTED FONT detected: {rel_f} (family={fam!r}, copyright={cpr[:100]!r}). "
                        "Replace with an explicitly licensed SIL OFL 1.1 font before publishing."
                    )
                elif not allowed_font_re.search(blob):
                    ip_warnings.append(
                        f"Unclear font license metadata in {rel_f} (family={fam!r}, copyright={cpr[:80]!r}); verify provenance."
                    )
                if "reserved font name 'source'" in cpr.lower() and fam.lower().startswith("source "):
                    ip_warnings.append(
                        f"Font {rel_f} retains Reserved Font Name '{fam}'; if subsetted/modified, rename family or use Noto Sans CJK SC."
                    )

        # Check OFL license text completeness (SIL OFL 1.1 Condition 2 requires full license text)
        ofl_files = [
            p for p in tracked_or_visible
            if p.is_file() and re.search(r"(ofl|license).*\.(txt|md)$", p.name, re.I)
            and any(k in str(p).lower() for k in ("font", "ofl"))
        ]
        if not ofl_files:
            ip_warnings.append("Bundled font files found, but no OFL/font license text file found in repository.")
        for lf in ofl_files:
            ltxt = lf.read_text(encoding="utf-8", errors="replace")
            if "SIL OPEN FONT LICENSE" not in ltxt.upper() or len(ltxt) < 2000:
                ip_warnings.append(
                    f"Font license file {lf.relative_to(proj)} appears truncated ({len(ltxt)} bytes); "
                    "SIL OFL 1.1 Condition 2 requires bundling the complete license text."
                )

    # 6b. Audio asset provenance check
    if audio_files:
        notice_files = [
            p for p in tracked_or_visible
            if p.is_file() and re.search(r"(third_party|audio_licen|notice|attribution|credits|readme)", p.name, re.I)
        ]
        notice_blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in notice_files)
        if not re.search(r"(cc0|cc-by|public domain|original|synthesiz|freesound|opengameart|kenney|音效.*许可|音频.*许可)", notice_blob, re.I):
            ip_warnings.append(
                f"Found {len(audio_files)} audio file(s) (e.g. {audio_files[0].relative_to(proj)}) with no explicit "
                "audio provenance/license statement (CC0 / CC-BY / original synthesis) in README or THIRD_PARTY_LICENSES."
            )

    # 6c. Copyleft (GPL/AGPL/CC-BY-NC) & LGPL static-link compliance check
    copyleft_re = re.compile(r"SPDX-License-Identifier:\s*(GPL|AGPL)|CC-BY-NC|CC-BY-ND", re.I)
    static_lgpl_re = re.compile(r"libusb-1\.0\.a", re.I)
    has_third_party_notice = any(
        (proj / name).is_file() for name in ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.txt", "NOTICE", "NOTICE.md")
    )
    uses_static_libusb = False
    for p in tracked_or_visible:
        if not p.is_file() or p.is_symlink() or p.suffix.lower() in skip_text_exts:
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if copyleft_re.search(txt) and p.name not in ("LICENSE", "ideas_release_tool.py"):
            ip_errors.append(f"Restrictive/copyleft license tag found in {p.relative_to(proj)} (review compatibility).")
        if static_lgpl_re.search(txt):
            uses_static_libusb = True
    if uses_static_libusb and not has_third_party_notice:
        ip_warnings.append(
            "Build/packaging scripts statically link LGPL-2.1 libusb-1.0.a, but no THIRD_PARTY_LICENSES.md / NOTICE "
            "file was found to provide the required LGPL-2.1 notice and relinking/source disclosure."
        )

    # 6d. Third-party trademark / commercial franchise name check
    trademark_re = re.compile(
        r"\b(lego|pokemon|pikachu|nintendo|mario|zelda|disney|pixar|finding[-_ ]?nemo|"
        r"plants[-_ ]?vs[-_ ]?zombies|pvz|qq[-_ ]?pet|travel[-_ ]?frog|minecraft|tetris|"
        r"tamagotchi|hello[-_ ]?kitty|sanrio|star[-_ ]?wars|marvel)\b",
        re.I,
    )
    tm_targets = [proj.name]
    if cfg_data:
        tm_targets.append(cfg_data.get("project", {}).get("title", ""))
    for sample in tm_targets:
        tm_hit = trademark_re.search(sample or "")
        if tm_hit:
            ip_errors.append(
                f"Potential third-party trademark/IP infringement in project name/title '{sample}' "
                f"(matched '{tm_hit.group(0)}'). Rename and ensure original art/audio before publishing."
            )

    errors.extend(ip_errors)
    warnings.extend(ip_warnings)

    # 7. mosaico-ideas.json asset sanity (icon 64x64 RGBA non-interlaced, external links)
    urls_to_check: set[str] = set()
    url_re = re.compile(r"https?://[^\s\)\]>\"'`]+")
    def _png_is_animated(data: bytes) -> bool:
        pos = 8
        n = len(data)
        while pos + 12 <= n:
            length = struct.unpack(">I", data[pos:pos + 4])[0]
            ctype = data[pos + 4:pos + 8]
            if ctype == b"acTL":
                return True
            if ctype == b"IEND":
                break
            pos += 12 + length
        return False

    for doc_path in {readme_en, readme_cn, web_readme_path, proj / "website/README.md", proj / "website/readme.md"}:
        if doc_path is not None and doc_path.is_file():
            for m in url_re.finditer(_strip_md_code(doc_path.read_text(encoding="utf-8", errors="replace"))):
                u = m.group(0).rstrip(".,;:")
                if not _is_loopback_url(u):
                    urls_to_check.add(u)

    if cfg_path.is_file() and cfg_data:
        cfg = cfg_data
        for link in cfg.get("project", {}).get("external_links", []):
            if isinstance(link, dict) and isinstance(link.get("url"), str) and not _is_loopback_url(link["url"]):
                urls_to_check.add(link["url"])
        for loc, item in cfg.get("device", {}).get("presentations", {}).items():
            if not isinstance(item, dict):
                continue
            if loc.lower() == "en" or loc.lower().startswith("en-"):
                en_name = str(item.get("name") or "")
                en_desc = str(item.get("description") or "")
                if cjk_re.search(en_name) or cjk_re.search(en_desc):
                    errors.append(
                        f"device.presentations.{loc} contains CJK characters (name={en_name!r}); "
                        "relabeling Chinese as English violates the release protocol. Provide genuine English copy."
                    )
            icon_rel = item.get("icon")
            if icon_rel:
                icon_p = (proj / icon_rel).resolve()
                if not icon_p.is_file():
                    errors.append(f"Missing device icon for {loc}: {icon_rel}")
                else:
                    raw_icon = icon_p.read_bytes()
                    if len(raw_icon) == 0 or len(raw_icon) > 65536:
                        errors.append(
                            f"Device icon {icon_rel} size {len(raw_icon)} bytes must be 1..65536 bytes (<= 64 KiB)."
                        )
                    if len(raw_icon) >= 29 and raw_icon[:8] == b"\x89PNG\r\n\x1a\n" and raw_icon[12:16] == b"IHDR":
                        w, h, depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", raw_icon[16:29])
                        if (w, h) != (64, 64) or depth != 8 or color_type != 6 or interlace != 0:
                            errors.append(
                                f"Device icon {icon_rel} must be 64x64 8-bit RGBA non-interlaced PNG "
                                f"(got {w}x{h}, bit_depth={depth}, color_type={color_type}, interlace={interlace})."
                            )
                        elif _png_is_animated(raw_icon):
                            errors.append(f"Device icon {icon_rel} must be a static PNG (APNG acTL chunk rejected).")

    # 8. Optional live external URL reachability check (loopback/local preview URLs excluded)
    url_results: dict[str, str] = {}
    if args.check_urls:
        for u in sorted(urls_to_check):
            ok_u, detail = _check_http_url(u)
            url_results[u] = detail if ok_u else f"FAIL: {detail}"
            if not ok_u:
                errors.append(f"Unreachable external URL: {u} ({detail})")

    result = {
        "ok": len(errors) == 0,
        "project": str(proj),
        "versions": versions,
        "markdown_files_checked": len(md_files),
        "components_checked": len(component_summary),
        "components": component_summary,
        "fonts_checked": len(font_files),
        "audio_files_found": len(audio_files),
        "ui_i18n": {
            "status": ui_i18n_status,
            "cjk_ui_files_count": len(ui_cjk_files),
            "cjk_ui_files_sample": ui_cjk_files[:10],
            "i18n_signals": sorted(ui_i18n_signals),
        },
        "urls_checked": len(url_results),
        "errors": errors,
        "warnings": warnings,
        "reminders": [_DEMO_VIDEO_REMINDER] if cfg_path.is_file() else [],
    }
    if args.check_urls:
        result["url_results"] = url_results
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(2)


def cmd_upload(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    server = resolve_server(args.server)
    pkg = Path(args.package).expanduser()
    if not pkg.is_absolute():
        pkg = (proj / pkg).resolve()
    if not pkg.is_file():
        die(f"Release ZIP not found: {pkg}")

    with zipfile.ZipFile(pkg, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    fw_entry = manifest.get("firmware", {}).get("path", "")
    if fw_entry.lower() == "firmware/app.irisfw" and not args.allow_default_fw_name:
        die(
            "Refusing to upload ZIP containing bare 'firmware/app.irisfw'. "
            "Repackage via `ideas_release_tool.py package` so firmware includes project name and version "
            "(or pass --allow-default-fw-name to override)."
        )

    cli_info = detect_cli(proj, args.cli, args.workspace)
    val = run_mosaico(cli_info, proj, ["project", "validate", str(pkg), "--json"])
    if val.get("status") != "valid":
        die(f"Offline validation failed before upload: {json.dumps(val, ensure_ascii=False)}")

    up_args = ["project", "upload", str(pkg), "--server", server, "--json"]
    if args.create:
        up_args.append("--create")
    else:
        up_args.extend(["--update", args.update])
    if args.yes:
        up_args.append("--yes")

    res = run_mosaico(cli_info, proj, up_args)
    res["firmware_entry"] = fw_entry
    res["reminders"] = [_DEMO_VIDEO_REMINDER]
    print(json.dumps(res, ensure_ascii=False, indent=2))


def _locate_vibe_root(project_dir: Path, workspace_arg: str | None) -> Path | None:
    ws_env = workspace_arg or os.environ.get("ESP_MOSAICO_VIBE")
    if ws_env:
        p = Path(ws_env).expanduser().resolve()
        return p if p.is_dir() else None
    proj = project_dir.expanduser().resolve()
    candidates = [proj / "deps/esp-mosaico-vibe"]
    cur = proj
    for _ in range(5):
        candidates.extend([
            cur,
            cur / "src/esp-mosaico-vibe",
            cur / "esp-mosaico-vibe",
        ])
        if cur.parent == cur:
            break
        cur = cur.parent
    seen: set[Path] = set()
    for c in candidates:
        res = c.resolve()
        if res in seen or not res.is_dir():
            continue
        seen.add(res)
        if (res / ".git").exists() and (res / ".mosaico.json").is_file():
            return res
    return None


def cmd_check_vibe(args: argparse.Namespace) -> None:
    """Read-only check that esp-mosaico-vibe and its submodules (e.g. esp-mosaico-bsp) are up to date."""
    proj = Path(args.project).expanduser().resolve()
    vibe = _locate_vibe_root(proj, args.workspace)
    if vibe is None or not (vibe / ".git").exists():
        die(
            "Could not locate an esp-mosaico-vibe Git checkout. "
            "Pass --workspace PATH (or set ESP_MOSAICO_VIBE)."
        )

    def git(*gargs: str, cwd: Path = vibe, timeout: int = 30) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        return subprocess.run(
            ["git", "-C", str(cwd), *gargs],
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    issues: list[str] = []
    warnings: list[str] = []

    head_proc = git("rev-parse", "HEAD")
    if head_proc.returncode != 0:
        die(f"Failed to read HEAD in {vibe}: {head_proc.stderr.strip()}")
    head = head_proc.stdout.strip()
    branch_proc = git("rev-parse", "--abbrev-ref", "HEAD")
    local_branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 else "HEAD"

    st_proc = git("status", "--porcelain")
    dirty_tracked: list[str] = []
    untracked_other: list[str] = []
    untracked_projects: list[str] = []
    for line in st_proc.stdout.splitlines():
        if len(line) < 4:
            continue
        code, path_str = line[:2], line[3:]
        if code == "??":
            if path_str.startswith("projects/"):
                untracked_projects.append(path_str)
            else:
                untracked_other.append(path_str)
        else:
            dirty_tracked.append(f"{code} {path_str}")
    if dirty_tracked:
        issues.append(f"esp-mosaico-vibe has {len(dirty_tracked)} modified/staged tracked path(s): {', '.join(dirty_tracked[:6])}")
    if untracked_projects:
        warnings.append(f"Untracked project path(s) in vibe ({len(untracked_projects)}); do not run git clean.")
    if untracked_other:
        warnings.append(f"Untracked file(s) in vibe ({len(untracked_other)}): {', '.join(untracked_other[:5])}")

    remote = args.remote
    fetch_ok: bool | None = None
    fetch_error: str | None = None
    if args.no_fetch:
        warnings.append("Skipped 'git fetch' (--no-fetch); upstream freshness against remote was not verified.")
    else:
        try:
            fp = git("fetch", remote, "--tags", "--prune", timeout=60)
            fetch_ok = fp.returncode == 0
            if not fetch_ok:
                fetch_error = (fp.stderr or fp.stdout).strip()[:400]
                issues.append(f"git fetch {remote} failed: {fetch_error}")
        except subprocess.TimeoutExpired:
            fetch_ok = False
            fetch_error = "timed out after 60s"
            issues.append(f"git fetch {remote} timed out after 60s.")

    target_ref: str | None = None
    if args.branch:
        target_ref = args.branch if "/" in args.branch else f"{remote}/{args.branch}"
    else:
        sym = git("symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD")
        if sym.returncode == 0 and sym.stdout.strip():
            target_ref = sym.stdout.strip()
        else:
            target_ref = f"{remote}/main"

    remote_head: str | None = None
    ahead: int | None = None
    behind: int | None = None
    rh = git("rev-parse", "--verify", f"{target_ref}^{{commit}}")
    if rh.returncode == 0:
        remote_head = rh.stdout.strip()
        rl = git("rev-list", "--left-right", "--count", f"{head}...{remote_head}")
        if rl.returncode == 0:
            parts = rl.stdout.strip().split()
            if len(parts) == 2:
                ahead, behind = int(parts[0]), int(parts[1])
                if behind > 0:
                    issues.append(
                        f"esp-mosaico-vibe is {behind} commit(s) behind {target_ref} "
                        f"(local {head[:8]} vs remote {remote_head[:8]}). Update submodules (including esp-mosaico-bsp) and rebuild before releasing."
                    )
                if ahead > 0:
                    warnings.append(f"esp-mosaico-vibe is {ahead} commit(s) ahead of {target_ref}.")
    else:
        issues.append(f"Could not resolve target remote ref '{target_ref}' in {vibe}.")

    sub_proc = git("submodule", "status", "--recursive")
    submodules: list[dict] = []
    for line in sub_proc.stdout.splitlines():
        if not line:
            continue
        m = re.match(r"^([ +-U])([0-9a-f]{40})\s+(\S+)(?:\s+\((.*)\))?$", line)
        if not m:
            continue
        flag, sha, spath, desc = m.groups()
        state = {" ": "clean", "-": "uninitialized", "+": "drifted", "U": "conflict"}.get(flag, "unknown")
        submodules.append({"path": spath, "sha": sha, "state": state, "describe": desc or ""})
        if state in ("drifted", "conflict"):
            issues.append(f"Submodule '{spath}' is {state} at {sha[:8]} (run 'git submodule update --recursive').")
        elif state == "uninitialized":
            warnings.append(f"Submodule '{spath}' is uninitialized (initialize if your project uses it).")

    expected_idf_sha: str | None = None
    agents_md = vibe / "AGENTS.md"
    if agents_md.is_file():
        m_idf = re.search(r"ESP-IDF[\s\S]{0,120}?([0-9a-f]{40})", agents_md.read_text(encoding="utf-8", errors="replace"))
        if m_idf:
            expected_idf_sha = m_idf.group(1)

    idf_dir_str = args.idf_path or os.environ.get("IDF_PATH")
    actual_idf_sha: str | None = None
    idf_matches: bool | None = None
    if idf_dir_str:
        idf_dir = Path(idf_dir_str).expanduser().resolve()
        if (idf_dir / ".git").exists():
            ip = git("rev-parse", "HEAD", cwd=idf_dir)
            if ip.returncode == 0:
                actual_idf_sha = ip.stdout.strip()
                if expected_idf_sha:
                    idf_matches = (actual_idf_sha == expected_idf_sha)
                    if not idf_matches:
                        issues.append(
                            f"ESP-IDF HEAD ({actual_idf_sha[:12]}) does not match {vibe.name}/AGENTS.md pin ({expected_idf_sha[:12]})."
                        )

    short_branch = target_ref.split("/", 1)[1] if target_ref and "/" in target_ref else "main"
    update_commands = [
        f"git -C '{vibe}' pull --ff-only {remote} {short_branch}",
        f"git -C '{vibe}' submodule sync --recursive && git -C '{vibe}' submodule update --recursive",
        f"rm -f '{proj}/build/sdkconfig'  # regenerate defaults without fullclean",
        f"# Rebuild firmware + system-update-bundle, then re-run inspect-fw / audit-repo / verification before package",
    ]
    result = {
        "ok": len(issues) == 0,
        "command": "check-vibe",
        "vibe": str(vibe),
        "branch": local_branch,
        "head": head,
        "remote_ref": target_ref,
        "remote_head": remote_head,
        "fetch_ok": fetch_ok,
        "fetch_error": fetch_error,
        "ahead": ahead,
        "behind": behind,
        "dirty_tracked": dirty_tracked,
        "untracked_projects": untracked_projects,
        "submodules": submodules,
        "expected_idf_sha": expected_idf_sha,
        "actual_idf_sha": actual_idf_sha,
        "idf_matches": idf_matches,
        "issues": issues,
        "warnings": warnings,
        "update_commands": update_commands if issues else [],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if issues:
        sys.exit(2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Mosaico Ideas end-to-end release helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_det = sub.add_parser("detect-cli", help="Locate an Agent-API-compatible (v0.3.0+) mosaico.py")
    p_det.add_argument("--project", default=".", help="Application project directory")
    p_det.add_argument("--cli", help="Explicit mosaico.py path override")
    p_det.set_defaults(func=cmd_detect_cli)

    p_vibe = sub.add_parser(
        "check-vibe",
        help="Verify esp-mosaico-vibe and its submodules (e.g. esp-mosaico-bsp) are up to date before release",
    )
    p_vibe.add_argument("--project", default=".", help="Application project directory")
    p_vibe.add_argument("--remote", default="origin", help="Git remote name in esp-mosaico-vibe (default: origin)")
    p_vibe.add_argument("--branch", default=None, help="Target upstream branch override (default: remote HEAD / main)")
    p_vibe.add_argument("--no-fetch", action="store_true", help="Skip 'git fetch' (offline submodule/dirty/IDF check only)")
    p_vibe.add_argument("--idf-path", default=None, help="Optional ESP-IDF checkout path to compare against vibe AGENTS.md pin")
    p_vibe.set_defaults(func=cmd_check_vibe)

    p_cat = sub.add_parser("categories", help="Fetch live enabled categories from server")
    p_cat.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_cat.add_argument("--group", default="software", choices=["software", "hardware"])
    p_cat.set_defaults(func=cmd_categories)

    p_fw = sub.add_parser("inspect-fw", help="Inspect .irisfw bundle and compiled partition table")
    p_fw.add_argument("--project", default=".")
    p_fw.add_argument("--bundle", help="Optional .irisfw path override")
    p_fw.set_defaults(func=cmd_inspect_fw)

    p_auth = sub.add_parser("account-status", help="Check CLI auth status against server")
    p_auth.add_argument("--project", default=".")
    p_auth.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_auth.add_argument("--cli", help="Explicit mosaico.py path override")
    p_auth.set_defaults(func=cmd_account_status)

    p_font = sub.add_parser("subset-font", help="Subset an OFL font to exact characters used in mosaico-ideas.json")
    p_font.add_argument("--project", default=".")
    p_font.add_argument("--source-font", required=True)
    p_font.add_argument("--output", required=True)
    p_font.add_argument("--extra-text", default="", help="Extra characters to include")
    p_font.set_defaults(func=cmd_subset_font)

    p_pkg = sub.add_parser("package", help="Package ZIP, rename firmware to <slug>-v<version>.irisfw, and validate")
    p_pkg.add_argument("--project", default=".")
    p_pkg.add_argument("--bundle", help="Optional .irisfw path override")
    p_pkg.add_argument("--output", help="Output ZIP path (default: build/<slug>-<version>-ideas.zip)")
    p_pkg.add_argument("--slug", help="Project slug for firmware/ZIP naming (default: project dir name)")
    p_pkg.add_argument("--firmware-name", help="Explicit <name>.irisfw filename inside ZIP")
    p_pkg.add_argument("--expect-sha256", help="Require the SHA-256 of an already tested .irisfw")
    p_pkg.add_argument("--allow-unbundled-data", action="store_true", help="Allow built data partition .bin omitted from .irisfw")
    p_pkg.add_argument("--cli", help="Explicit mosaico.py path override")
    p_pkg.set_defaults(func=cmd_package)

    p_aud = sub.add_parser(
        "audit-repo",
        help="Audit ESP-IDF repo conventions, split README/README_CN, component manifests, links/anchors, and leaks",
    )
    p_aud.add_argument("--project", default=".", help="Application project directory")
    p_aud.add_argument("--check-urls", action="store_true", help="Also verify external HTTP/HTTPS URLs are reachable")
    p_aud.set_defaults(func=cmd_audit_repo)

    p_up = sub.add_parser("upload", help="Validate and upload release ZIP as a cloud draft")
    p_up.add_argument("--project", default=".")
    p_up.add_argument("--package", required=True)
    target = p_up.add_mutually_exclusive_group(required=True)
    target.add_argument("--create", action="store_true")
    target.add_argument("--update", metavar="PUBLIC_ID")
    p_up.add_argument("--yes", action="store_true", required=True)
    p_up.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_up.add_argument("--cli", help="Explicit mosaico.py path override")
    p_up.add_argument("--allow-default-fw-name", action="store_true")
    p_up.set_defaults(func=cmd_upload)

    for command in (p_det, p_vibe, p_auth, p_pkg, p_up):
        command.add_argument("--workspace", help="ESP-Mosaico Vibe workspace containing .mosaico.json")

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
