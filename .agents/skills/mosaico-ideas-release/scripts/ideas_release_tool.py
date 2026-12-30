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
import ssl
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from audit_secrets import find_leak
from audit_source import audit_text_attachments

from audit_repo import (
    audit_packaged_source_archives,
    build_deliverable_status,
    inspect_zip_media,
    publication_reminders,
    read_irisfw_release,
    render_r60_overlay,
    review_document,
    warn_card_summary,
    warn_cover_ratios,
    warn_listing_spec,
    warn_source_sharing,
    warn_storefront_content,
    warn_title_hygiene,
    warn_version_prefix,
    check_source_icon as _check_source_icon,
    cover_errors,
    run_audit_repo,
)
from refresh_references import workspace_root, snapshot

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
        or DEFAULT_SERVER
    )


def find_uv() -> str:
    for candidate in (
        shutil.which("uv"),
        str(Path.home() / ".local/bin/uv.exe") if os.name == "nt" else None,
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


def _recorded_source_root() -> Path | None:
    marker = Path(__file__).resolve().parents[1] / ".mosaico-source-root"
    if not marker.is_file():
        return None
    try:
        saved = Path(marker.read_text(encoding="utf-8").strip()).expanduser().resolve()
    except OSError:
        return None
    return saved if (saved / ".mosaico.json").is_file() else None


def detect_cli(
    project_dir: Path,
    explicit_cli: str | None = None,
    workspace_arg: str | None = None,
) -> dict:
    candidates: list[Path] = []
    override = explicit_cli or (None if workspace_arg else os.environ.get("MOSAICO_TOOLS_CLI"))
    workspace_setting = workspace_arg or os.environ.get("ESP_MOSAICO_VIBE")
    workspace = Path(workspace_setting).expanduser().resolve() if workspace_setting else None
    if override:
        override_path = Path(override).expanduser().resolve()
        # Accept the workspace root launcher (<vibe>/mosaico.py) by resolving to its pinned Utils entry.
        if (
            override_path.name == "mosaico.py"
            and (override_path.parent / ".mosaico.json").is_file()
            and (override_path.parent / VIBE_CLI).is_file()
        ):
            if workspace is None:
                workspace = override_path.parent
            override_path = (override_path.parent / VIBE_CLI).resolve()
        candidates.append(override_path)

    if workspace is not None:
        candidates.append(workspace / VIBE_CLI)
    if workspace_arg and not (workspace / ".mosaico.json").is_file():
        die(f"Workspace has no .mosaico.json: {workspace}. Use the ESP-Mosaico Vibe checkout.")

    proj = project_dir.expanduser().resolve()
    # Explicit choices and configured defaults must never drift to another checkout.
    if override or workspace_setting:
        required = candidates[0]
        if not cli_supports_agent_api(required):
            die(f"Selected CLI missing or incompatible: {required}. Initialize Utils or select --cli.")

    project_pins = [
        proj / "deps/esp-mosaico-vibe" / VIBE_CLI,
        proj / "deps/esp-mosaico-utils/mosaico-tools/mosaico.py",
        proj / VIBE_CLI,
    ]
    candidates.extend(project_pins)

    # Walk up to 4 ancestor directories looking for sibling/parent esp-mosaico-* repos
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

    # Match refresh_references.workspace_root: check checkout ancestors of this script, then .mosaico-source-root
    for parent in Path(__file__).resolve().parents:
        if (parent / ".mosaico.json").is_file():
            candidates.append(parent / VIBE_CLI)
    recorded = _recorded_source_root()
    if recorded is not None:
        candidates.append(recorded / VIBE_CLI)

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
            "No Agent-API-compatible mosaico.py found. "
            "Pass --workspace for the Vibe checkout or --cli for the utilities entry point. "
            f"Checked: {json.dumps(checked, ensure_ascii=False)}"
        )

    if workspace is None or not (workspace / ".mosaico.json").is_file():
        workspace = next(
            (root for root in (proj, *proj.parents, *selected.parents, *Path(__file__).resolve().parents)
             if (root / ".mosaico.json").is_file()),
            recorded,
        )
    pinned_outdated = any(
        pin.is_file() and pin.resolve() != selected and not cli_supports_agent_api(pin.resolve())
        for pin in project_pins
    )
    return {
        "ok": True,
        "selected_cli": str(selected),
        "supports_listing_audit": (selected.parent / "tools/mosaico_cli/ideas_listing.py").is_file(),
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


def release_python():
    """Explicit local environment, or the regular uv environment."""
    value = os.environ.get("MOSAICO_RELEASE_PYTHON")
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute() or not path.is_file():
        die("MOSAICO_RELEASE_PYTHON must name an existing absolute Python executable")
    return str(path)


def release_env_command() -> list[str]:
    """Use this same interpreter and dependency set for preflight and packaging."""
    if release_python():
        return [release_python()]
    uv = find_uv()
    py_ver = os.environ.get("MOSAICO_UV_PYTHON", DEFAULT_UV_PYTHON)
    cmd = [uv, "run", "--no-project", "--python", py_ver]
    for dep in UV_DEPS:
        cmd.extend(["--with", dep])
    return cmd


def release_command() -> list[str]:
    cmd = release_env_command()
    if release_python():
        # Preserve user site-packages for an explicitly supplied local interpreter.
        return [*cmd, "-B"]
    cmd.append("python")
    return [*cmd, "-I", "-B"]


def run_mosaico(cli_info: dict, project_dir: Path, args: list[str], extra_env: dict[str, str] | None = None) -> dict:
    workspace = cli_info["workspace"]
    if workspace is None and args[0] == "project":
        die("No .mosaico.json found. Pass --workspace pointing to the ESP-Mosaico Vibe checkout.")
    cmd = release_env_command()
    if not release_python():
        cmd.append("python")
    cmd.extend([cli_info["selected_cli"], "--workspace", workspace or str(project_dir), *args])
    env = uv_env()
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        cmd,
        cwd=project_dir,
        env=env,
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
        if (
            parsed is None
            and ("raqm_get_par_resolved_direction" in proc.stderr or "libraqm" in proc.stderr.lower())
        ):
            err["hint"] = (
                "Text shaping failed due to an outdated system libraqm (< 0.9; e.g. Ubuntu 22.04 ships libraqm0 0.7.0 "
                "which lacks raqm_get_par_resolved_direction). Install libraqm >= 0.9 (on macOS: 'brew install libraqm'; "
                "on Linux: build/install libraqm >= 0.9 and export LD_LIBRARY_PATH to its lib directory)."
            )
        elif (
            parsed is None
            and release_python() is None
            and any(k in proc.stderr.lower() for k in ("network", "registry", "offline", "download"))
        ):
            err["hint"] = (
                "Offline or missing cached uv dependencies? Set MOSAICO_RELEASE_PYTHON "
                "to a prepared Python executable with Utils Ideas and ESP-Iris dependencies."
            )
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


def _validate_firmware_with_utils(cli_path: Path, bundle_path: Path) -> None:
    """Delegate authoritative firmware validation to official mosaico_cli.ideas_firmware."""
    tools_dir = cli_path.parent / "tools"
    if not (tools_dir / "mosaico_cli/ideas_firmware.py").is_file():
        return
    script = (
        "import sys; from pathlib import Path; "
        "sys.path.insert(0, sys.argv[1]); "
        "from mosaico_cli.ideas_firmware import validate_firmware; "
        "validate_firmware(Path(sys.argv[2]).read_bytes())"
    )
    proc = subprocess.run(
        [*release_command(), "-c", script, str(tools_dir), str(bundle_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "validation failed").strip().splitlines()
        die(f"Official firmware validation failed for {bundle_path}: {detail[-1] if detail else 'invalid bundle'}")


def _try_locate_cli(
    project_dir: Path,
    explicit_cli: str | None = None,
    workspace_arg: str | None = None,
) -> Path | None:
    if explicit_cli or workspace_arg or os.getenv("MOSAICO_TOOLS_CLI") or os.getenv("ESP_MOSAICO_VIBE"):
        return Path(detect_cli(project_dir, explicit_cli, workspace_arg)["selected_cli"])
    try:
        # Probe silently without exiting when inspect-fw runs completely standalone.
        candidates: list[Path] = []
        cur = project_dir.expanduser().resolve()
        for _ in range(4):
            candidates.append(cur / VIBE_CLI)
            if cur.parent == cur:
                break
            cur = cur.parent
        for parent in Path(__file__).resolve().parents:
            if (parent / ".mosaico.json").is_file():
                candidates.append(parent / VIBE_CLI)
        recorded = _recorded_source_root()
        if recorded is not None:
            candidates.append(recorded / VIBE_CLI)
        for path in candidates:
            if path.is_file() and (path.parent / "tools/mosaico_cli/ideas_firmware.py").is_file():
                return path.resolve()
    except OSError:
        return None
    return None


def inspect_irisfw(
    project_dir: Path,
    bundle_arg: str | None,
    explicit_cli: str | None = None,
    workspace_arg: str | None = None,
) -> dict:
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
    if bundle_path is None:
        die(f"Firmware .irisfw not found in {proj}; pass --bundle PATH.")
    if not bundle_path.is_file():
        die(f"Firmware .irisfw not found at {bundle_path}; pass a valid --bundle PATH.")

    official_cli = _try_locate_cli(proj, explicit_cli, workspace_arg)
    if official_cli is None:
        die(
            "Official firmware validator unavailable (cannot locate pinned Utils CLI). "
            "Pass --workspace <esp-mosaico-vibe> or --cli <mosaico.py>, or set ESP_MOSAICO_VIBE."
        )
    _validate_firmware_with_utils(official_cli, bundle_path)

    raw = bundle_path.read_bytes()
    try:
        zf_ctx = zipfile.ZipFile(io.BytesIO(raw), "r")
    except zipfile.BadZipFile as exc:
        die(f"Invalid .irisfw archive {bundle_path}: {exc}")
    with zf_ctx as zf:
        names = set(zf.namelist())
        if "manifest.json" not in names:
            die(f"Invalid .irisfw (missing manifest.json): {bundle_path}")
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        components = manifest.get("components", [])
        if not isinstance(components, list) or not components:
            die(f"Invalid .irisfw (missing components): {bundle_path}")
        for comp in components:
            cfile = comp.get("file")
            if not isinstance(cfile, str) or cfile not in names:
                die(f"Invalid .irisfw (missing component file '{cfile}'): {bundle_path}")
            cbytes = zf.read(cfile)
            if "size" in comp and len(cbytes) != int(comp["size"]):
                die(f"Invalid .irisfw (component '{cfile}' size mismatch): {bundle_path}")
        pt_comps = [c for c in components if c.get("kind") == "partition_table"]
        if len(pt_comps) != 1:
            die(f"Invalid .irisfw (expected 1 partition_table component, found {len(pt_comps)}): {bundle_path}")
        pt_comp = pt_comps[0]
        pt_bytes = zf.read(pt_comp["file"])

    signed = ("signature" in manifest) or ("manifest.sig" in names)
    comp_offsets = {int(c["target_offset"]) for c in components if "target_offset" in c}

    # Audit writable app data partitions directly from the compiled binary partition table
    app_data_partitions: list[dict] = []
    unbundled_app_data: list[dict] = []
    partitions = parse_binary_partition_table(pt_bytes)
    if not partitions:
        die(f"Invalid .irisfw (partition table '{pt_comp['file']}' contains no valid entries): {bundle_path}")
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
        "official_validator": official_cli is not None,
        "bundle": str(bundle_path),
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "schema": manifest.get("schema"),
        "release": manifest.get("release"),
        "partition_table_sha256": hashlib.sha256(pt_bytes).hexdigest(),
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


_GENERIC_DIR_NAMES = {"app", "project", "src", "repo", "source"}


def derive_slug(project_dir: Path, slug_arg: str | None) -> str:
    raw = slug_arg
    if not raw:
        dir_name = project_dir.resolve().name
        if dir_name.lower() in _GENERIC_DIR_NAMES:
            cmake = project_dir.resolve() / "CMakeLists.txt"
            if cmake.is_file():
                m = re.search(
                    r"\bproject\s*\(\s*([A-Za-z0-9_-]+)",
                    cmake.read_text(encoding="utf-8", errors="replace"),
                )
                if m:
                    raw = m.group(1)
        if not raw:
            raw = dir_name
    slug = SAFE_SLUG_RE.sub("-", raw.lower().replace("_", "-")).strip("-")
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


def check_source_icon(project: Path, name: str, workspace: str | None) -> None:
    _check_source_icon(
        project, name, workspace,
        release_command_fn=release_command, uv_env_fn=uv_env,
    )


def cmd_detect_cli(args: argparse.Namespace) -> None:
    res = detect_cli(Path(args.project), args.cli, args.workspace)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_categories(args: argparse.Namespace) -> None:
    server = resolve_server(args.server)
    url = f"{server.rstrip('/')}/api/v1/categories?group={args.group}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    ca_file = getattr(args, "ca_file", None)
    ssl_ctx = ssl.create_default_context(cafile=ca_file) if ca_file else None
    try:
        with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        die(f"Failed to fetch categories from {url}: {exc}")
    active = [item for item in data if item.get("is_active", True)]
    print(json.dumps({"ok": True, "server": server, "group": args.group, "categories": active}, ensure_ascii=False, indent=2))


def cmd_inspect_fw(args: argparse.Namespace) -> None:
    res = inspect_irisfw(Path(args.project), args.bundle, args.cli, args.workspace)
    errors = []
    if res["signed"]:
        errors.append("Use an unsigned Ideas firmware bundle")
    if res["chip_id"] != 32:
        errors.append(f"Expected ESP32-S31 chip_id 32, got {res['chip_id']}")
    for part in res["unbundled_app_data_partitions"]:
        if part["has_local_build_bin"]:
            errors.append(f"Missing built partition {part['name']}.bin in firmware bundle")
    if errors:
        res.update(ok=False, errors=errors)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(2)


def cmd_account_status(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    server = resolve_server(args.server)
    cli_info = detect_cli(proj, args.cli, args.workspace)
    cmd = ["account", "status", "--server", server, "--json"]
    # mosaico.py account status does not accept --ca-file; pass it via SSL_CERT_FILE.
    extra_env = {"SSL_CERT_FILE": str(Path(args.ca_file).expanduser().resolve())} if getattr(args, "ca_file", None) else None
    res = run_mosaico(cli_info, proj, cmd, extra_env=extra_env)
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
    cov_cmd = [*release_command(), "-c", cov_script, str(src_font), "".join(sorted(required_pres_chars))]
    cov_proc = subprocess.run(cov_cmd, env=uv_env(), capture_output=True, text=True)
    if cov_proc.returncode:
        die(f"Font coverage check failed: {cov_proc.stderr.strip()}")
    if cov_proc.stdout.strip():
        missing = json.loads(cov_proc.stdout.strip().splitlines()[-1])
        if missing:
            die(
                f"Source font '{src_font.name}' is missing {len(missing)} glyph(s) required by "
                f"mosaico-ideas.json presentations: {''.join(missing)}. "
                "Do not subset an already-subsetted app UI font; pass a full SIL OFL source font "
                "(e.g. full NotoSansCJKsc-Medium.otf)."
            )

    subset_args = [
        str(src_font),
        f"--text={text}",
        f"--output-file={out_path}",
        "--layout-features=*",
    ]
    cmd = [*release_command(), "-m", "fontTools.subset", *subset_args]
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


def offline_project(cli_info, proj, path, bundle=None):
    """Call the selected official archive implementation without allocating CLI run directories."""
    script = """
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent / 'tools'))
from mosaico_cli.ideas_archive import package_project, validate_release
if sys.argv[4]:
    result = package_project(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
else:
    obj = validate_release(Path(sys.argv[3]))
    listing = None
    if (Path(sys.argv[1]).parent / 'tools/mosaico_cli/ideas_listing.py').is_file():
        from mosaico_cli.ideas_listing import listing_audit
        listing = listing_audit(obj)
    result = dict(status='valid', version=obj.firmware['release'],
                  sha256=obj.archive_sha256, files=len(obj.files), listing=listing)
print(json.dumps(result))
"""
    result = subprocess.run([*release_command(), "-c", script, cli_info["selected_cli"],
                             str(proj), str(path), str(bundle or "")],
                            env=uv_env(), capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        die("Official offline project operation failed: " + result.stderr[-1500:])
    return json.loads(result.stdout.strip().splitlines()[-1])


def _packaged_firmware_release(archive: zipfile.ZipFile, manifest: dict) -> str | None:
    """Read the firmware release from the ZIP manifest or the nested .irisfw bundle."""
    firmware = manifest.get("firmware") if isinstance(manifest, dict) else None
    if not isinstance(firmware, dict):
        return None
    release = firmware.get("release")
    if isinstance(release, str) and release:
        return release
    path = firmware.get("path")
    if not isinstance(path, str) or not path:
        return None
    try:
        return read_irisfw_release(archive.read(path))
    except KeyError:
        return None


def publication_check(
    package: Path,
    project: Path,
    stage: str,
    kind: str | None,
    *,
    workspace: str | None = None,
) -> dict:
    """Inspect the validated archive itself, including when no source checkout is available."""
    errors, review, warnings, covers, resources = [], [], [], [], []
    media_summary: dict = {}
    source_archives: list[dict] = []
    with zipfile.ZipFile(package) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        project_cfg = manifest.get("project", {}) if isinstance(manifest.get("project"), dict) else {}
        # Include non-project metadata and plain attachments even on ZIP-only uploads.
        if hit := find_leak("manifest.json", json.dumps(manifest, ensure_ascii=False)):
            die(hit)
        review_document("manifest.json", json.dumps(project_cfg, ensure_ascii=False),
                        errors, review)
        warn_title_hygiene(project_cfg, warnings)
        firmware_release = _packaged_firmware_release(archive, manifest)
        if firmware_release:
            warn_version_prefix({"firmware.release": firmware_release}, warnings)
        website = manifest.get("website", {})
        # Utils has already validated presentation membership and MIFF structure.
        device_assets = frozenset(
            asset["path"]
            for view in manifest.get("device", {}).get("presentations", [])
            for asset in view.get("assets", [])
        )
        audit_text_attachments(archive, website, errors, review, device_assets=device_assets)
        source_archives = audit_packaged_source_archives(
            archive, website, errors, warnings, review, workspace=workspace
        )
        readme_name = "website/README.md"
        readme_text = ""
        for field in ("readme", "changelog"):
            if website.get(field):
                name = website[field]["path"]
                text = archive.read(name).decode("utf-8-sig")
                review_document(name, text, errors, review)
                if field == "readme":
                    readme_name, readme_text = name, text
                    warn_listing_spec(name, text, warnings)
                    warn_source_sharing(
                        name,
                        project_cfg,
                        website,
                        text,
                        warnings,
                        source_archives=source_archives,
                    )
                    warn_storefront_content(
                        name,
                        text,
                        website,
                        kind,
                        warnings,
                        skip_image_count_warning=True,
                    )
        warn_card_summary(readme_name, project_cfg, readme_text, warnings)
        covers, resources, media_summary = inspect_zip_media(archive, website, warnings)
    # Check source-only notices too, but never require a source tree for a ZIP handoff.
    if (project / "mosaico-ideas.json").is_file():
        for name in ("README.md", "README_CN.md", "LICENSE", "NOTICE", "NOTICE.md",
                     "THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.txt"):
            path = project / name
            if path.is_file() and not path.is_symlink():
                review_document(name, path.read_text(encoding="utf-8", errors="replace"), errors, review)
    if errors:
        die(" ".join(errors))
    return {
        "covers": covers,
        "resources": resources,
        "media_summary": media_summary,
        "source_archives": source_archives,
        "deliverable_status": build_deliverable_status(
            project,
            release_zip_valid=True,
            source_archives=source_archives,
        ),
        "warnings": warnings,
        "review": review,
        "reminders": publication_reminders(stage, kind, has_cover=bool(covers)),
    }


def cmd_package(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    cli_info = detect_cli(proj, args.cli, args.workspace)
    config = proj / "mosaico-ideas.json"
    if config.is_file():
        errors = []
        review_document(config.name, config.read_text(encoding="utf-8-sig"), errors, [])
        if errors:
            die(" ".join(errors))
    fw_info = inspect_irisfw(proj, args.bundle, cli_info["selected_cli"], cli_info["workspace"])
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
    with tempfile.NamedTemporaryFile(dir=out_zip.parent, suffix=".zip", delete=False) as f:
        staged_zip = Path(f.name)
    try:
        if args.in_place:
            offline_project(cli_info, proj, staged_zip, fw_info["bundle"])
        else:
            run_mosaico(cli_info, proj, [
                "project", "package", "--project", str(proj), "--bundle", fw_info["bundle"],
                "--output", str(staged_zip), "--json",
            ])
        rewrite_zip_firmware_path(staged_zip, fw_entry)
        with zipfile.ZipFile(staged_zip) as archive:
            if hashlib.sha256(archive.read(fw_entry)).hexdigest() != fw_info["sha256"]:
                die("Packaged firmware differs from the inspected .irisfw.")
        val = (offline_project(cli_info, proj, staged_zip) if args.in_place else
               run_mosaico(cli_info, proj, ["project", "validate", str(staged_zip), "--json"]))
        if val.get("status") != "valid":
            die(f"Post-rename validation failed: {json.dumps(val, ensure_ascii=False)}")
        findings = publication_check(
            staged_zip, proj, "package", args.release_kind, workspace=cli_info.get("workspace")
        )
        if val.get("listing") is None:
            findings["warnings"].append(
                "Listing audit unavailable in the selected Utils. Recheck this ZIP with current Utils before upload.")
        staged_zip.replace(out_zip)
    finally:
        staged_zip.unlink(missing_ok=True)

    print(json.dumps({
        "ok": True,
        "command": "package",
        "listing": val.get("listing"),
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
        **findings,
    }, ensure_ascii=False, indent=2))


def cmd_audit_repo(args: argparse.Namespace) -> None:
    try:
        run_audit_repo(
            args,
            die_fn=die,
            release_command_fn=release_command,
            uv_env_fn=uv_env,
        )
    except ValueError as exc:
        die(str(exc))


def cmd_r60_preview(args: argparse.Namespace) -> None:
    src = Path(args.image).expanduser().resolve()
    out = Path(args.output).expanduser().absolute()
    if not src.is_file():
        die(f"Screenshot not found: {src}")
    try:
        report = render_r60_overlay(src, out)
    except (ImportError, ValueError, OSError) as exc:
        die(f"R60 preview failed: {exc}")
    print(json.dumps({"ok": True, "command": "r60-preview", **report}, ensure_ascii=False, indent=2))


def cmd_upload(args: argparse.Namespace) -> None:
    proj = Path(args.project).expanduser().resolve()
    server = resolve_server(args.server)
    pkg = Path(args.package).expanduser()
    if not pkg.is_absolute():
        pkg = (proj / pkg).resolve()
    if not pkg.is_file():
        die(f"Release ZIP not found: {pkg}")

    cli_info = detect_cli(proj, args.cli, args.workspace)
    val = run_mosaico(cli_info, proj, ["project", "validate", str(pkg), "--json"])
    if val.get("status") != "valid":
        die(f"Offline validation failed before upload: {json.dumps(val, ensure_ascii=False)}")

    digest = hashlib.sha256(pkg.read_bytes()).hexdigest()
    if val.get("sha256") != digest:
        die("ZIP differs from the archive validated by Utils. Validate again.")
    kind = args.release_kind or ("new" if args.create else "patch")
    findings = publication_check(pkg, proj, "upload", kind, workspace=cli_info.get("workspace"))
    with zipfile.ZipFile(pkg) as archive:
        manifest = json.loads(archive.read("manifest.json"))
    fw_entry = manifest["firmware"]["path"]
    content_type = manifest["project"].get("content_type", "software")
    category = manifest["project"].get("category_id")
    blockers = []
    if type(category) is not int or category < 1:
        blockers.append(
            f"Set project.category_id to an enabled {content_type} site category and repackage before upload."
        )
    listing = val.get("listing")
    if content_type == "software":
        if not isinstance(listing, dict) or not isinstance(listing.get("blockers"), list):
            blockers.append("Selected Utils lacks listing audit. Use a compatible CLI before upload.")
        else:
            blockers.extend(listing["blockers"])
    if args.update:
        findings["warnings"].append(
            "Updating an unsubmitted draft replaces all draft metadata (no CAS or remote draft GET API). "
            "Inspect the current draft on the website before confirming."
        )
    scope = dict(sha256=digest, server=server, action="create" if args.create else "update",
                 target=args.update or "create", release_kind=kind)
    preview_id = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
    preview = dict(command="upload-preview", **scope, content_type=content_type, category_id=category,
                   blockers=blockers, listing=listing, preview_id=None if blockers else preview_id, **findings)
    if args.preview:
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return
    # Keep stdout machine-readable and flush the checklist before any cloud write.
    print(json.dumps(preview, ensure_ascii=False), file=sys.stderr, flush=True)
    if blockers:
        die(" ".join(blockers))
    if args.reviewed_sha256 is not None and args.reviewed_sha256.lower() != digest:
        die("The ZIP changed since review. Preview it again before upload.")
    if findings["review"] and not args.reviewed_sha256:
        die("Review distribution notices before uploading. After confirming permission, "
            "pass --reviewed-sha256 with the previewed ZIP hash.")
    if not args.update and not args.create:
        die("Specify a nonempty update target.")
    if args.preview_id != preview_id:
        die("Missing or stale --preview-id. Preview the exact ZIP, server, target and release kind again.")
    up_args = ["project", "upload", str(pkg), "--server", server, "--json"]
    if getattr(args, "ca_file", None):
        up_args.extend(["--ca-file", args.ca_file])
    if args.create:
        up_args.append("--create")
    else:
        up_args.extend(["--update", args.update])
    if args.yes:
        up_args.append("--yes")

    # Give Utils a private snapshot so a concurrent rebuild cannot replace the reviewed ZIP.
    with tempfile.TemporaryDirectory() as directory:
        staged = Path(directory) / pkg.name
        staged.write_bytes(pkg.read_bytes())
        if hashlib.sha256(staged.read_bytes()).hexdigest() != digest:
            die("ZIP changed during transfer preparation. Preview again.")
        up_args[2] = str(staged)
        res = run_mosaico(cli_info, proj, up_args)
        res["package"] = str(pkg)
    res["firmware_entry"] = fw_entry
    res["reminders"] = publication_reminders("draft", kind, has_cover=bool(findings["covers"]))
    print(json.dumps(res, ensure_ascii=False, indent=2))


def built_dependencies(project: Path, build: Path, idf: Path) -> dict[str, Path]:
    """Resolve the checkouts actually selected by ESP-IDF, independent of app layout."""
    if not (project / "CMakeLists.txt").is_file():
        raise ValueError(f"Missing application CMakeLists.txt in {project}")
    description = build / "project_description.json"
    if not description.is_file():
        raise ValueError(f"Missing {description}. Build the target or supply --build-dir.")
    data = json.loads(description.read_bytes())
    if data.get("target") != "esp32s31":
        raise ValueError("Expected an esp32s31 build")
    for key, expected in (("project_path", project), ("build_dir", build), ("idf_path", idf)):
        path = Path(data[key])
        if not path.is_absolute() or path.resolve() != expected:
            raise ValueError(f"Build {key} mismatch: {path} vs {expected}")
    components = {
        "esp_mosaico_app_recovery": ("utils", Path("mosaico-tools/components/esp_mosaico_app_recovery")),
        "esp-mosaico-bsp": ("bsp", Path("components/esp-mosaico-bsp")),
    }
    roots = {}
    for name in data["build_component_paths"]:
        path = Path(name)
        if path.name not in components:
            continue
        key, suffix = components[path.name]
        if not path.is_absolute() or not path.is_dir():
            raise ValueError(f"Missing {key} build component: {path}")
        path = path.resolve()
        root = path.parents[len(suffix.parts) - 1]
        if root / suffix != path or key in roots and roots[key] != root:
            raise ValueError(f"Ambiguous or unexpected {key} component: {path}")
        roots[key] = root
    if "utils" not in roots:
        raise ValueError("No esp_mosaico_app_recovery component in the build")
    return roots


def cmd_check_vibe(args: argparse.Namespace) -> None:
    """Compare only local inputs against the task's immutable startup record."""
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    issues = []
    commit = None
    dependency_mode = None
    build_roots = {}

    def git(root, *command):
        if not (root / ".git").exists():
            raise ValueError(f"Missing local checkout: {root}")
        proc = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *command],
                              env=env, capture_output=True, text=True, timeout=60)
        if proc.returncode:
            stderr = proc.stderr.strip()
            if command == ("rev-parse", "HEAD") and ("ambiguous argument 'HEAD'" in stderr or "unknown revision" in stderr):
                raise ValueError(
                    f"{root}: Git repository has no commits yet; create an initial commit before check-vibe."
                )
            raise ValueError(f"{root}: {stderr}")
        return proc.stdout.strip()

    def compare(name, actual, expected):
        if actual != expected:
            issues.append(f"{name}: expected {expected}, found {actual}")

    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    try:
        lock = read(Path(args.lock_file))
        if lock["schema"] != 1 or not lock["synced_at"]:
            raise ValueError("Invalid startup lock")
        vibe = workspace_root(args.workspace)
        project = Path(args.project).resolve()
        commit = git(project, "rev-parse", "HEAD")
        for key, value in snapshot(vibe).items():
            compare(key, value, lock[key])
        idf = Path(args.idf_path).expanduser().resolve()
        if not (idf / "tools/idf.py").is_file() or not (idf / "CMakeLists.txt").is_file():
            issues.append(f"ESP-IDF checkout incomplete (missing tools/idf.py or CMakeLists.txt): {idf}")
        else:
            compare("ESP-IDF", git(idf, "rev-parse", "HEAD"), lock["idf"])
            missing_tracked = git(idf, "diff", "--name-only", "--diff-filter=D")
            if missing_tracked:
                issues.append(f"ESP-IDF working tree has deleted tracked files ({len(missing_tracked.splitlines())})")
        compare(str(project), git(project, "status", "--porcelain", "--ignore-submodules=none"), "")
        workspace_config = read(vibe / ".mosaico.json")
        ws_section = workspace_config.get("workspace") if isinstance(workspace_config, dict) else None
        projects_rel = ws_section.get("projects_dir", "projects") if isinstance(ws_section, dict) else "projects"
        if not isinstance(projects_rel, str) or not projects_rel.strip():
            raise ValueError("Invalid workspace.projects_dir in .mosaico.json")
        project_dir = (vibe / projects_rel).resolve()
        if not project_dir.is_relative_to(vibe):
            raise ValueError("Workspace project directory escapes the checkout")
        in_workspace = project != project_dir and project.is_relative_to(project_dir)
        has_embedded_utils = bool(
            git(project, "ls-tree", "HEAD", "submodule/esp-mosaico-utils")
            or (project / "submodule/esp-mosaico-utils").exists()
        )
        if in_workspace:
            dependency_mode = "workspace"
        elif has_embedded_utils:
            dependency_mode = "standalone-submodules"
        else:
            dependency_mode = "standalone-external-vibe"

        build = Path(args.build_dir).expanduser().resolve() if args.build_dir else project / "build"
        build_roots = built_dependencies(project, build.resolve(), idf)
        for key in ("utils", "bsp"):
            rel = "submodule/esp-mosaico-" + key
            embedded = project / rel
            selected = build_roots.get(key)
            override = getattr(args, f"{key}_root") or os.environ.get(f"MOSAICO_{key.upper()}_ROOT")
            if git(project, "ls-tree", "HEAD", rel) or embedded.exists():
                compare(key + " pin", git(project, "rev-parse", "HEAD:" + rel), lock[key])
                compare(key + " checkout", git(embedded, "rev-parse", "HEAD"), lock[key])
                if selected:
                    compare(key + " build root", selected, embedded.resolve())
            if override:
                compare(key + " override", selected, Path(override).expanduser().resolve())
            if selected:
                compare(key + " build revision", git(selected, "rev-parse", "HEAD"), lock[key])
                compare(key + " local changes", git(selected, "status", "--porcelain",
                                                   "--untracked-files=no"), "")
        ray = lock["raylib"]
        deps = project / "dependencies.lock"
        manifest = project / "main/idf_component.yml"
        if any(p.exists() and "raylib-lite-engine" in p.read_text(encoding="utf-8") for p in (manifest, deps)):
            import yaml
            resolved = yaml.safe_load(deps.read_text(encoding="utf-8"))["dependencies"]
            compare("Raylib component", str(resolved[ray["component"]]["version"]), ray["version"])
            engine = args.engine_root or os.environ.get("RAYLIB_LITE_ENGINE_ROOT")
            if not engine:
                raise ValueError("Supply --engine-root for the Raylib toolchain used by this build")
            marker = read(Path(engine) / ".mosaico-toolchain.json")
            for key in ("component", "version", "revision", "archive_sha256"):
                compare("Raylib " + key, marker[key], ray[key])
    except Exception as exc:
        issues.append(f"Local verification failed: {exc}")
    print(json.dumps({"command": "check-vibe", "mode": "local", "dependency_mode": dependency_mode,
                      "build_roots": {k: str(v) for k, v in build_roots.items()},
                      "commit": commit, "lock": args.lock_file,
                      "ok": not issues, "issues": issues}, ensure_ascii=False, indent=2))
    if issues:
        sys.exit(2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Mosaico Ideas end-to-end release helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_det = sub.add_parser("detect-cli", help="Locate an Agent-API-compatible mosaico.py")
    p_det.add_argument("--project", default=".", help="Application project directory")
    p_det.add_argument("--cli", help="Explicit mosaico.py path override")
    p_det.set_defaults(func=cmd_detect_cli)

    p_vibe = sub.add_parser("check-vibe", help="Offline comparison against a task lock")
    p_vibe.add_argument("--project", default=".")
    p_vibe.add_argument("--lock-file", required=True)
    p_vibe.add_argument("--idf-path", required=True)
    p_vibe.add_argument("--build-dir", help="ESP-IDF build directory (default: PROJECT/build)")
    p_vibe.add_argument("--utils-root", help="Optional external esp-mosaico-utils checkout to verify against lock")
    p_vibe.add_argument("--bsp-root", help="Optional external esp-mosaico-bsp checkout to verify against lock")
    p_vibe.add_argument("--engine-root", help="Raylib cache directory with .mosaico-toolchain.json")
    p_vibe.add_argument("--no-fetch", action="store_true", help=argparse.SUPPRESS)
    p_vibe.set_defaults(func=cmd_check_vibe)

    p_cat = sub.add_parser("categories", help="Fetch live enabled categories from server")
    p_cat.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_cat.add_argument("--group", default="software", choices=["software", "hardware"])
    p_cat.add_argument("--ca-file", help="Configured server CA trust PEM for a test/private origin")
    p_cat.set_defaults(func=cmd_categories)

    p_fw = sub.add_parser("inspect-fw", help="Inspect .irisfw bundle and compiled partition table")
    p_fw.add_argument("--project", default=".")
    p_fw.add_argument("--bundle", help="Optional .irisfw path override")
    p_fw.add_argument("--cli", help="Explicit mosaico.py path override for official firmware validation")
    p_fw.set_defaults(func=cmd_inspect_fw)

    p_auth = sub.add_parser("account-status", help="Check CLI auth status against server")
    p_auth.add_argument("--project", default=".")
    p_auth.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_auth.add_argument("--ca-file", help="Configured server CA trust PEM for a test/private origin")
    p_auth.add_argument("--cli", help="Explicit mosaico.py path override")
    p_auth.set_defaults(func=cmd_account_status)

    p_font = sub.add_parser("subset-font", help="Subset an OFL font to exact characters used in mosaico-ideas.json")
    p_font.add_argument("--project", default=".")
    p_font.add_argument("--source-font", required=True)
    p_font.add_argument("--output", required=True)
    p_font.add_argument("--extra-text", default="", help="Extra characters to include")
    p_font.set_defaults(func=cmd_subset_font)

    p_r60 = sub.add_parser("r60-preview", help="Render an optional 480x480 R60 rounded-corner safe-area preview overlay")
    p_r60.add_argument("--image", required=True, help="Native 480x480 screenshot PNG/JPEG")
    p_r60.add_argument("--output", required=True, help="New preview PNG path (existing files are never overwritten)")
    p_r60.set_defaults(func=cmd_r60_preview)

    p_pkg = sub.add_parser("package", help="Package ZIP, rename firmware to <slug>-v<version>.irisfw, and validate")
    p_pkg.add_argument("--project", default=".")
    p_pkg.add_argument("--bundle", help="Optional .irisfw path override")
    p_pkg.add_argument("--output", help="Output ZIP path (default: build/<slug>-<version>-ideas.zip)")
    p_pkg.add_argument("--slug", help="Project slug for firmware/ZIP naming (default: project dir name)")
    p_pkg.add_argument("--firmware-name", help="Explicit <name>.irisfw filename inside ZIP")
    p_pkg.add_argument("--in-place", action="store_true", help="Use official Python archive functions without extra run folders")
    p_pkg.add_argument("--expect-sha256", help="Require the SHA-256 of an already tested .irisfw")
    p_pkg.add_argument("--allow-unbundled-data", action="store_true", help="Allow built data partition .bin omitted from .irisfw")
    p_pkg.add_argument("--cli", help="Explicit mosaico.py path override")
    p_pkg.set_defaults(func=cmd_package)

    p_aud = sub.add_parser(
        "audit-repo",
        help="Audit ESP-IDF repo conventions, split README/README_CN, component manifests, links/anchors, and leaks",
    )
    p_aud.add_argument("--bundle", help="Audit this firmware instead of auto-discovery")
    p_aud.add_argument("--workspace", help="Vibe checkout with pinned Utils for source image validation")
    p_aud.add_argument("--project", default=".", help="Application project directory")
    p_aud.add_argument("--check-urls", action="store_true", help="Also verify external HTTP/HTTPS URLs are reachable")
    p_aud.set_defaults(func=cmd_audit_repo)

    p_up = sub.add_parser("upload", help="Validate and upload release ZIP as a cloud draft")
    p_up.add_argument("--project", default=".")
    p_up.add_argument("--package", required=True)
    target = p_up.add_mutually_exclusive_group(required=True)
    target.add_argument("--create", action="store_true")
    target.add_argument("--update", metavar="PUBLIC_ID")
    action = p_up.add_mutually_exclusive_group(required=True)
    action.add_argument("--yes", action="store_true", help="Send the authorized draft after checking the ZIP")
    action.add_argument("--preview", action="store_true", help="Check local ZIP, rights and media without uploading")
    p_up.add_argument("--preview-id", help="Exact preview identifier required with --yes")
    p_up.add_argument("--reviewed-sha256", help="Reviewed ZIP hash after resolving distribution notices")
    for command in (p_aud, p_pkg, p_up):
        command.add_argument("--release-kind", choices=("new", "major", "patch"),
                             help="Tailor reminders to a first listing, major change or minor update")
    p_up.add_argument("--server", default=None, help="HTTPS origin (default: env or https://mosaico.ai)")
    p_up.add_argument("--ca-file", help="Configured server CA trust PEM for a test/private origin")
    p_up.add_argument("--cli", help="Explicit mosaico.py path override")
    p_up.add_argument("--allow-default-fw-name", action="store_true", help=argparse.SUPPRESS)
    p_up.set_defaults(func=cmd_upload)

    for command in (p_det, p_vibe, p_fw, p_auth, p_pkg, p_up):
        command.add_argument("--workspace", help="ESP-Mosaico Vibe workspace containing .mosaico.json")

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
