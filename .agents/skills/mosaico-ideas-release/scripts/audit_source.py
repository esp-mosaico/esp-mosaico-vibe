#!/usr/bin/env python3
"""Source-sharing, isolated source archive extraction, and consumer-side integrity audit helpers."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import posixpath
import re
import shlex
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

from audit_secrets import find_leak

from audit_listing import strip_md_code
from refresh_references import workspace_root

_VIBE_TOOLS_REL = Path("submodule/esp-mosaico-utils/mosaico-tools/tools")
_DEFAULT_CLI_TREE: dict[tuple[str, ...], set[str]] = {
    (): {"account", "doctor", "game", "iris", "project", "recover"},
    ("account",): {"login", "logout", "status"},
    ("game",): {"build", "create", "new", "prepare", "run", "sim"},
    ("iris",): {
        "app-flash", "app-update", "claim", "crash", "device-status", "flash",
        "forget-pairing", "list", "logs", "memory", "operation-reconcile",
        "operation-status", "pair", "reconcile", "release", "restart", "rpc",
        "run", "run-app", "screenshot", "status", "system-update", "takeover", "test",
    },
    ("iris", "takeover"): {"abort", "reconcile", "resume", "start", "status"},
    ("iris", "test"): {"enter-recovery", "recovery-wifi"},
    ("project",): {"init", "listing-init", "listing-preview", "package", "readme-check", "release-check", "sim", "upload", "validate"},
}
_MOSAICO_CMD_RE = re.compile(
    r"(?:^|[\s$`(;&|])(?:python3?|py\s+-3)\s+(?:-[A-Za-z]+\s+)*(?:[^\s\"']*[/\\])?mosaico\.py\s+([^\n`]+)"
)
_GLOBAL_VALUE_FLAGS = {"--workspace"}
_GLOBAL_BOOL_FLAGS = {"--json", "--verbose", "-h", "--help", "--version"}
_RELATIVE_VIBE_CMAKE_RE = re.compile(r"\.\./\.\./submodule/esp-mosaico-(?:utils|bsp)")
_UNPACK_PLACEMENT_RE = re.compile(
    r"解压|放置|放到|放入|重命名|目录结构|unpack|extract|unzip|place\s+(?:the\s+)?(?:unpacked|extracted|folder|directory)|rename\s+to",
    re.I,
)
_ENV_DEP_GUIDE_RE = re.compile(
    r"esp-mosaico-vibe|ESP-IDF|7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe|idf\.py|export\.sh|export\.ps1",
    re.I,
)

_SOURCE_STATUS_RE = re.compile(
    r"源码暂未公开|仅分发固件|暂不开源|未开源|不公开源码|闭源|"
    r"source(?:\s+code)?\s+(?:is\s+)?(?:not\s+(?:yet\s+)?published|closed)|firmware[- ]only|"
    r"github\.com|gitee\.com|gitlab\.com|gitcode\.com|oshwhub\.com|makerworld\.com",
    re.I,
)

_ARCHIVE_SUFFIXES = (".zip", ".tar.gz", ".tgz", ".tar.xz", ".tar.bz2")
_SOURCE_NAME_RE = re.compile(r"(?:^|[._/-])(source|src)(?:[._/-]|$)", re.I)
_FORBIDDEN_ARCHIVE_DIRS = {
    ".git",
    "build",
    "build-sim",
    "build-host",
    "build-test",
    "build-mac",
    "managed_components",
    ".gateway",
    ".codex-runs",
    "__pycache__",
}
_FORBIDDEN_ARCHIVE_EXTS = {".irisfw", ".exe", ".dmg", ".pkg", ".p12", ".o", ".a", ".so", ".dylib"}
_SKIP_TEXT_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".otf", ".ttf", ".ttc",
    ".bin", ".ico", ".pdf", ".wav", ".mp3", ".ogg", ".mp4", ".mov", ".webm",
    ".zip", ".gz", ".xz", ".bz2", ".a", ".o", ".so", ".dylib",
}
_SOURCE_CODE_EXTS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".py", ".rs", ".go", ".js", ".ts"}
_BUILD_ENTRY_NAMES = {"CMakeLists.txt", "Makefile", "pyproject.toml", "Cargo.toml", "package.json"}
_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
_MAX_EXTRACT_FILES = 5000
_MAX_EXTRACT_BYTES = 200 * 1024 * 1024


def is_archive_path(path_str: str) -> bool:
    low = path_str.lower()
    return any(low.endswith(ext) for ext in _ARCHIVE_SUFFIXES)


def looks_like_source_archive(path_str: str) -> bool:
    return is_archive_path(path_str) and bool(_SOURCE_NAME_RE.search(path_str))


def _attachment_path(item: object) -> str | None:
    if isinstance(item, str):
        return item
    if isinstance(item, dict) and isinstance(item.get("path"), str):
        return item["path"]
    return None


def warn_source_sharing(
    name: str,
    project_cfg: dict,
    website_cfg: dict,
    text: str,
    warnings: list[str],
    *,
    source_archives: list[dict] | None = None,
) -> None:
    """Gently remind authors (non-blocking) to clarify source availability without forcing GitHub."""
    links = project_cfg.get("external_links") if isinstance(project_cfg, dict) else None
    attachments = website_cfg.get("attachments") if isinstance(website_cfg, dict) else None
    has_repo_link = isinstance(links, list) and any(
        isinstance(item, dict)
        and item.get("platform") in ("github", "oshwhub", "makerworld", "other")
        and isinstance(item.get("url"), str)
        and item["url"].startswith(("http://", "https://"))
        for item in links
    )
    if source_archives is not None:
        has_source_zip = any(bool(rec.get("ok")) for rec in source_archives)
    else:
        has_source_zip = isinstance(attachments, list) and any(
            (p := _attachment_path(item)) is not None and looks_like_source_archive(p)
            for item in attachments
        )
    if not has_repo_link and not has_source_zip and not _SOURCE_STATUS_RE.search(text):
        warnings.append(
            f"{name}: Clarify source availability (no GitHub login required): add a public repo link in "
            "project.external_links (github/oshwhub/makerworld/other), attach a verified clean source ZIP (<= 20 MiB) "
            "under website.attachments, or state firmware-only / source not yet published."
        )


def _safe_extract_zip(raw: bytes, dest: Path, issues: list[str]) -> list[str]:
    names: list[str] = []
    total_bytes = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        infos = zf.infolist()
        if len(infos) > _MAX_EXTRACT_FILES:
            issues.append(f"Archive contains {len(infos)} entries (limit {_MAX_EXTRACT_FILES}).")
            return []
        for info in infos:
            member = info.filename
            if hit := find_leak(member, ""):
                issues.append(hit)
                return []
            if not member or member.startswith("/") or "\\" in member or ".." in Path(member).parts:
                issues.append(f"Unsafe archive member path: {member!r}.")
                return []
            # Reject symlinks inside ZIP (Unix mode 0o120000).
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                issues.append(f"Archive contains symlink entry: {member!r}.")
                return []
            if info.is_dir():
                continue
            total_bytes += info.file_size
            if total_bytes > _MAX_EXTRACT_BYTES:
                issues.append(f"Archive unpacked size exceeds {_MAX_EXTRACT_BYTES // (1024 * 1024)} MiB limit.")
                return []
            out = (dest / member).resolve()
            if not out.is_relative_to(dest.resolve()):
                issues.append(f"Archive member escapes extraction directory: {member!r}.")
                return []
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as target:
                target.write(zf.read(info))
            names.append(member)
    return names


def _safe_extract_tar(raw: bytes, dest: Path, issues: list[str]) -> list[str]:
    names: list[str] = []
    total_bytes = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:*") as tf:
        members = tf.getmembers()
        if len(members) > _MAX_EXTRACT_FILES:
            issues.append(f"Archive contains {len(members)} entries (limit {_MAX_EXTRACT_FILES}).")
            return []
        for m in members:
            # Validate the original path. Path joining already handles ./ components.
            member = m.name
            if hit := find_leak(member, ""):
                issues.append(hit)
                return []
            if not member:
                continue
            if m.name.startswith("/") or "\\" in m.name or ".." in Path(member).parts:
                issues.append(f"Unsafe archive member path: {m.name!r}.")
                return []
            if m.issym() or m.islnk():
                issues.append(f"Archive contains link entry: {m.name!r}.")
                return []
            if m.isdir():
                continue
            if not m.isfile():
                continue
            total_bytes += m.size
            if total_bytes > _MAX_EXTRACT_BYTES:
                issues.append(f"Archive unpacked size exceeds {_MAX_EXTRACT_BYTES // (1024 * 1024)} MiB limit.")
                return []
            out = (dest / member).resolve()
            if not out.is_relative_to(dest.resolve()):
                issues.append(f"Archive member escapes extraction directory: {m.name!r}.")
                return []
            extracted = tf.extractfile(m)
            if extracted is None:
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as target:
                target.write(extracted.read())
            names.append(member)
    return names


def _resolve_unpacked_root(dest: Path) -> tuple[Path, str | None]:
    children = [p for p in dest.iterdir() if p.name != "__MACOSX"]
    # Never strip an excluded directory as the archive's wrapper.
    if len(children) == 1 and children[0].is_dir() and children[0].name not in _FORBIDDEN_ARCHIVE_DIRS:
        return children[0], children[0].name
    return dest, None


def _check_unpacked_markdown_links(root: Path, files: list[Path]) -> list[str]:
    broken: list[str] = []
    root_res = root.resolve()
    for mf in sorted(p for p in files if p.suffix.lower() == ".md"):
        rel_mf = mf.relative_to(root).as_posix()
        body = strip_md_code(mf.read_text(encoding="utf-8", errors="replace"))
        for match in _MD_LINK_RE.finditer(body):
            raw = match.group(1).strip()
            if not raw or raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            file_part = raw.partition("#")[0].strip()
            if not file_part:
                continue
            target = (mf.parent / file_part).resolve()
            if not target.is_relative_to(root_res) or not target.exists():
                broken.append(f"{rel_mf} -> {raw}")
    return broken


def _check_unpacked_mosaico_config(root: Path, archive_basename: str, issues: list[str]) -> None:
    cfg_path = root / "mosaico-ideas.json"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        issues.append(f"mosaico-ideas.json cannot be parsed: {exc}")
        return
    if not isinstance(cfg, dict):
        issues.append("mosaico-ideas.json must be a JSON object.")
        return

    def _expect_file(field: str, rel: object) -> None:
        if not isinstance(rel, str) or not rel:
            return
        norm = posixpath.normpath(rel)
        if norm.startswith("../") or norm.startswith("/"):
            issues.append(f"mosaico-ideas.json {field} escapes project root: {rel!r}")
            return
        target = root / norm
        if not target.is_file():
            issues.append(f"mosaico-ideas.json {field} references missing file: {rel}")

    website = cfg.get("website") if isinstance(cfg.get("website"), dict) else {}
    _expect_file("website.readme", website.get("readme"))
    _expect_file("website.changelog", website.get("changelog"))
    for group in ("covers", "resources", "attachments"):
        items = website.get(group)
        if not isinstance(items, list):
            continue
        for idx, item in enumerate(items):
            rel = _attachment_path(item)
            if not rel:
                continue
            if group == "attachments" and (
                Path(rel).name == archive_basename or looks_like_source_archive(rel)
            ):
                issues.append(
                    f"mosaico-ideas.json website.attachments[{idx}] ({rel}) recursively references a source archive; "
                    "remove self-referencing source attachments from the packaged mosaico-ideas.json."
                )
                continue
            _expect_file(f"website.{group}[{idx}]", rel)

    device = cfg.get("device") if isinstance(cfg.get("device"), dict) else {}
    presentations = device.get("presentations") if isinstance(device.get("presentations"), dict) else {}
    for locale, item in presentations.items():
        if not isinstance(item, dict):
            continue
        for field in ("font", "icon", "display"):
            if item.get(field):
                _expect_file(f"device.presentations.{locale}.{field}", item.get(field))


def _extract_parser_tree(parser: argparse.ArgumentParser, prefix: tuple[str, ...] = ()) -> dict[tuple[str, ...], set[str]]:
    tree: dict[tuple[str, ...], set[str]] = {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            tree[prefix] = set(action.choices.keys())
            for name, sub in action.choices.items():
                tree.update(_extract_parser_tree(sub, prefix + (name,)))
    return tree


def load_mosaico_cli_tree(workspace: str | None = None) -> dict[tuple[str, ...], set[str]]:
    """Introspect the official mosaico.py subcommand tree from Utils, falling back offline."""
    try:
        root = workspace_root(workspace)
    except ValueError:
        root = None
    if root is not None:
        tools_dir = root / _VIBE_TOOLS_REL
        if (tools_dir / "mosaico_cli" / "cli.py").is_file():
            tools_str = str(tools_dir)
            added = tools_str not in sys.path
            if added:
                sys.path.insert(0, tools_str)
            try:
                from mosaico_cli.cli import build_parser

                return _extract_parser_tree(build_parser())
            except Exception:
                pass
            finally:
                if added and tools_str in sys.path:
                    sys.path.remove(tools_str)
    return {k: set(v) for k, v in _DEFAULT_CLI_TREE.items()}


def _iter_mosaico_command_tokens(md_text: str) -> list[tuple[int, list[str]]]:
    found: list[tuple[int, list[str]]] = []
    for lineno, raw_line in enumerate(md_text.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        for m in _MOSAICO_CMD_RE.finditer(raw_line):
            tail = m.group(1)
            # Stop before shell chaining or inline comments.
            tail = re.split(r"\s*(?:&&|\|\||;|\||#)", tail, maxsplit=1)[0].strip()
            if not tail:
                continue
            try:
                tokens = shlex.split(tail)
            except ValueError:
                tokens = tail.split()
            if tokens:
                found.append((lineno, tokens))
    return found


def _validate_mosaico_tokens(
    tokens: list[str],
    cli_tree: dict[tuple[str, ...], set[str]],
) -> str | None:
    prefix: tuple[str, ...] = ()
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok in _GLOBAL_BOOL_FLAGS:
            if tok in ("-h", "--help", "--version"):
                return None
            idx += 1
            continue
        if tok in _GLOBAL_VALUE_FLAGS:
            idx += 2
            continue
        if tok.startswith("--workspace="):
            idx += 1
            continue
        if tok.startswith("-"):
            # Stop validating subcommand path once subcommand flags start.
            return None
        if re.match(r"^[<{$]", tok):
            # Placeholder token like <subcommand>
            return None
        choices = cli_tree.get(prefix)
        if choices is None:
            return None
        if tok not in choices:
            full = " ".join((*prefix, tok))
            allowed = ", ".join(sorted(choices))
            hint = ""
            if prefix == ("project",) and tok == "build":
                hint = (
                    " (mosaico.py has no 'project build'; build firmware with ESP-IDF 'idf.py build' "
                    "for esp32s31 or install via 'python mosaico.py iris system-update')"
                )
            return f"invalid mosaico.py subcommand '{full}' (valid under '{' '.join(prefix) or 'mosaico.py'}': {allowed}){hint}"
        prefix = prefix + (tok,)
        idx += 1
        if prefix not in cli_tree:
            return None
    return None


def audit_readme_cli_commands(
    root: Path,
    md_files: list[Path],
    workspace: str | None,
    errors: list[str],
    *,
    prefix_label: str = "",
) -> None:
    """Validate that documented `python mosaico.py ...` commands exist in the pinned CLI."""
    cli_tree = load_mosaico_cli_tree(workspace)
    for mf in md_files:
        if not mf.is_file() or mf.is_symlink():
            continue
        rel = mf.relative_to(root).as_posix()
        text = mf.read_text(encoding="utf-8", errors="replace")
        for lineno, tokens in _iter_mosaico_command_tokens(text):
            err = _validate_mosaico_tokens(tokens, cli_tree)
            if err:
                tag = f"{prefix_label}{rel}:{lineno}" if prefix_label else f"{rel}:{lineno}"
                errors.append(f"{tag}: {err}")


def audit_source_consumer_guidance(
    project: Path,
    readme_paths: list[Path],
    source_archives: list[dict],
    warnings: list[str],
) -> None:
    """Check that READMEs document workspace placement and build dependencies for relative-path apps."""
    cmake_path = project / "CMakeLists.txt"
    if not cmake_path.is_file():
        return
    cmake_text = cmake_path.read_text(encoding="utf-8", errors="replace")
    uses_relative_vibe = bool(_RELATIVE_VIBE_CMAKE_RE.search(cmake_text))
    existing_readmes = [p for p in readme_paths if p is not None and p.is_file()]
    if not existing_readmes:
        return
    combined = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in existing_readmes)

    if uses_relative_vibe and not _ENV_DEP_GUIDE_RE.search(combined):
        warnings.append(
            "README.md / README_CN.md: Project CMakeLists.txt depends on relative esp-mosaico-vibe submodules, "
            "but README does not state the required Vibe workspace / ESP-IDF build environment."
        )

    if uses_relative_vibe and source_archives:
        for rec in source_archives:
            top_dir = rec.get("top_dir")
            if top_dir and top_dir != project.name:
                mentions_placement = bool(_UNPACK_PLACEMENT_RE.search(combined)) and (
                    f"projects/{project.name}" in combined or top_dir in combined
                )
                if not mentions_placement:
                    warnings.append(
                        f"Source archive {rec['path']} unpacks to '{top_dir}/', while CMakeLists.txt expects "
                        f"relative Vibe submodules (typically under 'projects/{project.name}/'). "
                        "Document the unpacked placement directory and required Vibe/ESP-IDF versions in README.md and README_CN.md."
                    )


def audit_source_archive(
    archive_source: Path | bytes,
    archive_label: str,
    errors: list[str],
    warnings: list[str],
    review: list[str],
    *,
    workspace: str | None = None,
) -> dict:
    """Extract a source archive into an isolated directory and verify consumer usability."""
    if hit := find_leak(archive_label, ""):
        errors.append(hit)
        return {"path": "[redacted filename]", "ok": False, "issues": [hit],
                "mode": "invalid", "file_count": 0, "size": 0, "top_dir": None, "sha256": None}
    issues: list[str] = []
    archive_warnings: list[str] = []
    if isinstance(archive_source, Path):
        if not archive_source.is_file():
            msg = f"Source attachment not found: {archive_label}"
            errors.append(msg)
            return {
                "path": archive_label,
                "ok": False,
                "mode": "missing",
                "top_dir": None,
                "file_count": 0,
                "sha256": None,
                "issues": [msg],
            }
        raw = archive_source.read_bytes()
    else:
        raw = bytes(archive_source)

    digest = hashlib.sha256(raw).hexdigest()
    archive_basename = Path(archive_label).name
    low_name = archive_label.lower()

    if not is_archive_path(archive_label):
        msg = (
            f"Source attachment {archive_label} is not a valid archive (.zip / .tar.gz / .tgz / .tar.xz); "
            "do not rely on a 'source'/'src' filename alone."
        )
        issues.append(msg)
        errors.append(msg)
        return {
            "path": archive_label,
            "ok": False,
            "mode": "invalid",
            "top_dir": None,
            "file_count": 0,
            "sha256": digest,
            "issues": issues,
        }

    with tempfile.TemporaryDirectory(prefix="mosaico-src-audit-") as tmp:
        dest = Path(tmp)
        try:
            if low_name.endswith(".zip"):
                extracted = _safe_extract_zip(raw, dest, issues)
            else:
                extracted = _safe_extract_tar(raw, dest, issues)
        except FileExistsError:
            # A second write to the same destination would hide the first from the scan.
            issues.append("Duplicate or conflicting archive destination.")
            extracted = []
        except (zipfile.BadZipFile, tarfile.TarError, OSError) as exc:
            issues.append(f"Corrupted or unreadable archive: {exc}")
            extracted = []

        if not extracted and not issues:
            issues.append("Archive is empty.")

        top_dir: str | None = None
        mode = "invalid"
        if extracted and not issues:
            root, top_dir = _resolve_unpacked_root(dest)
            files = sorted(p for p in root.rglob("*") if p.is_file())
            rel_files = [p.relative_to(root).as_posix() for p in files]

            # 1. Check forbidden build caches, nested repos, and recursive self-archives.
            forbidden_dirs: list[str] = []
            forbidden_bins: list[str] = []
            recursive_archives: list[str] = []
            leaks: list[str] = []
            for p, rel in zip(files, rel_files):
                parts = Path(rel).parts
                if any(part in _FORBIDDEN_ARCHIVE_DIRS for part in parts):
                    forbidden_dirs.append(rel)
                if p.suffix.lower() in _FORBIDDEN_ARCHIVE_EXTS:
                    forbidden_bins.append(rel)
                if p.name == archive_basename or (
                    looks_like_source_archive(rel) and p.suffix.lower() in {".zip", ".gz", ".tgz", ".xz", ".bz2"}
                ):
                    recursive_archives.append(rel)
                if p.suffix.lower() not in _SKIP_TEXT_EXTS:
                    try:
                        text = p.read_text(encoding="utf-8")
                    except (UnicodeDecodeError, OSError):
                        continue
                    hit = find_leak(rel, text, local_paths=True)
                    if hit:
                        leaks.append(hit)
                    if digest in text or re.search(
                        rf"{re.escape(archive_basename)}[\s\S]{{0,120}}\b[0-9a-fA-F]{{64}}\b|"
                        rf"\b[0-9a-fA-F]{{64}}\b[\s\S]{{0,120}}{re.escape(archive_basename)}",
                        text,
                    ):
                        archive_warnings.append(
                            f"{rel} embeds a SHA-256 for {archive_basename} inside the archive itself; "
                            "avoid circular SHA-256 dependencies (keep the archive checksum only in the outer listing README)."
                        )

            if forbidden_dirs:
                issues.append(
                    f"Contains excluded build/cache/VCS directories ({len(forbidden_dirs)} files, e.g. "
                    + ", ".join(forbidden_dirs[:4])
                    + ")."
                )
            if forbidden_bins:
                issues.append(
                    f"Contains compiled/binary artifacts ({len(forbidden_bins)} files, e.g. "
                    + ", ".join(forbidden_bins[:4])
                    + ")."
                )
            if recursive_archives:
                issues.append(
                    "Recursively contains a source archive inside itself: " + ", ".join(recursive_archives[:3])
                )
            if leaks:
                issues.append(
                    f"Contains local paths or credentials ({len(leaks)}, e.g. " + "; ".join(leaks[:4]) + ")."
                )

            # 2. Verify actual build entry and source files exist.
            has_build_entry = any((root / name).is_file() for name in _BUILD_ENTRY_NAMES)
            has_source_code = any(p.suffix.lower() in _SOURCE_CODE_EXTS for p in files)
            if not has_build_entry or not has_source_code:
                issues.append(
                    "Missing real build entry (e.g. CMakeLists.txt) or source code files (.c/.cpp/.h/.py)."
                )

            # 3. Verify consumer-side relative Markdown links and images resolve inside unpacked tree.
            broken_links = _check_unpacked_markdown_links(root, files)
            if broken_links:
                issues.append(
                    f"Broken relative Markdown links after extraction ({len(broken_links)}): "
                    + "; ".join(broken_links[:8])
                )

            # 3b. Validate documented mosaico.py commands inside unpacked READMEs.
            unpacked_readmes = [p for p in files if p.suffix.lower() == ".md"]
            audit_readme_cli_commands(root, unpacked_readmes, workspace, issues)

            # 3c. Check unpacked workspace placement guidance for relative Vibe CMake projects.
            cmake_file = root / "CMakeLists.txt"
            root_readmes = [root / n for n in ("README.md", "README_CN.md") if (root / n).is_file()]
            if cmake_file.is_file() and root_readmes:
                cmake_text = cmake_file.read_text(encoding="utf-8", errors="replace")
                if _RELATIVE_VIBE_CMAKE_RE.search(cmake_text):
                    combined_md = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in root_readmes)
                    proj_refs = re.findall(r"\bprojects/([A-Za-z0-9._-]+)", combined_md)
                    target_name = proj_refs[0] if proj_refs else None
                    if top_dir and target_name and top_dir != target_name and not _UNPACK_PLACEMENT_RE.search(combined_md):
                        archive_warnings.append(
                            f"Unpacks to '{top_dir}/' while README references 'projects/{target_name}' "
                            "without explaining where to place the unpacked directory inside esp-mosaico-vibe."
                        )

            # 4. Classify and validate complete-project vs source-only archive mode.
            if (root / "mosaico-ideas.json").is_file():
                mode = "complete_project"
                _check_unpacked_mosaico_config(root, archive_basename, issues)
            else:
                mode = "source_only"
                if not any((root / name).is_file() for name in ("README.md", "README_CN.md")):
                    issues.append("Source-only archive is missing README.md / README_CN.md build instructions.")

            if not any((root / name).is_file() for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
                review.append(
                    f"Source archive {archive_label} has no root LICENSE file; confirm redistribution terms."
                )

    for issue in issues:
        errors.append(f"Source archive {archive_label}: {issue}")
    for warn in archive_warnings:
        warnings.append(f"Source archive {archive_label}: {warn}")

    return {
        "path": archive_label,
        "ok": len(issues) == 0,
        "mode": mode,
        "top_dir": top_dir,
        "file_count": len(extracted),
        "size": len(raw),
        "sha256": digest,
        "issues": issues,
    }


def _candidate_source_attachments(website_cfg: dict) -> list[str]:
    if not isinstance(website_cfg, dict):
        return []
    attachments = website_cfg.get("attachments")
    if not isinstance(attachments, list):
        return []
    candidates: list[str] = []
    for item in attachments:
        rel = _attachment_path(item)
        if not rel:
            continue
        if looks_like_source_archive(rel) or (_SOURCE_NAME_RE.search(rel) and not rel.lower().endswith((".md", ".txt"))):
            candidates.append(rel)
    return candidates


def audit_project_source_archives(
    project: Path,
    website_cfg: dict,
    errors: list[str],
    warnings: list[str],
    review: list[str],
    *,
    workspace: str | None = None,
) -> list[dict]:
    """Audit all declared source attachments in a local project checkout."""
    results: list[dict] = []
    for rel in _candidate_source_attachments(website_cfg):
        results.append(
            audit_source_archive(project / rel, rel, errors, warnings, review, workspace=workspace)
        )
    return results


def audit_text_attachments(archive: zipfile.ZipFile, website: dict,
                           errors: list[str], review: list[str], *,
                           device_assets: frozenset[str] = frozenset()) -> None:
    paths = {p for item in website.get("attachments") or [] if (p := _attachment_path(item))}
    checked_docs = {"manifest.json"}
    for field in ("readme", "changelog"):
        if doc := _attachment_path(website.get(field)):
            checked_docs.add(doc)
    for member in archive.infolist():
        if member.is_dir():
            continue
        name = member.filename
        if hit := find_leak(name, ""):
            errors.append(hit)
            continue
        is_attachment = name in paths or name.startswith(("attachments/", "website/attachments/"))
        if looks_like_source_archive(name):
            if name not in paths:
                errors.append(f"{name}: undeclared source attachment. Declare it for source audit or remove it.")
            continue
        if not is_attachment:
            ext = posixpath.splitext(name.lower())[1]
            if name in checked_docs or ext == ".irisfw" or ext in _SKIP_TEXT_EXTS:
                continue
        if member.file_size > 8 * 1024 * 1024:
            review.append(f"{name}: inspect large attachment manually for credentials.")
            continue
        raw = archive.read(member)
        # A suffix alone must never exempt a user file or an unlisted member.
        if not is_attachment and name in device_assets and name.startswith("device/") and raw.startswith(b"MIFF"):
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            review.append(f"{name}: inspect non-text attachment manually for credentials.")
            continue
        if hit := find_leak(name, text):
            errors.append(hit)


def audit_packaged_source_archives(
    archive: zipfile.ZipFile,
    website_cfg: dict,
    errors: list[str],
    warnings: list[str],
    review: list[str],
    *,
    workspace: str | None = None,
) -> list[dict]:
    """Audit all declared source attachments inside a built Ideas release ZIP."""
    results: list[dict] = []
    for rel in _candidate_source_attachments(website_cfg):
        try:
            raw = archive.read(rel)
        except KeyError:
            msg = f"Source attachment {rel} declared in manifest.json is missing from the ZIP."
            errors.append(msg)
            results.append(
                {
                    "path": rel,
                    "ok": False,
                    "mode": "missing",
                    "top_dir": None,
                    "file_count": 0,
                    "size": 0,
                    "sha256": None,
                    "issues": [msg],
                }
            )
            continue
        results.append(audit_source_archive(raw, rel, errors, warnings, review, workspace=workspace))
    return results
