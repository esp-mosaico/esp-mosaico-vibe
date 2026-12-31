#!/usr/bin/env python3
"""Listing copy, title hygiene, card summary, version prefix, and storefront checks."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from audit_secrets import find_leak

_TEMPLATE_FIELD = re.compile(r"\{\{\s*(?:[A-Z][A-Z_0-9]*|[\u4e00-\u9fff][^{}\n]{0,100})\s*\}\}")
_RESTRICTION = re.compile(
    r"仅(?:供|限)(?:本地|内部)(?:评估|测试|演示|使用|分发)?|禁止(?:分发|转载|商用)|不得(?:分发|转载)|"
    r"\b(?:do not (?:redistribute|distribute)|not for (?:re)?distribution|"
    r"(?:internal|local|evaluation|non-commercial) (?:use |evaluation )?only)\b",
    re.I,
)
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp", ".ico"}

_LISTING_SPEC_CHECKS = (
    (
        "Vibe Mode / base compatibility version",
        re.compile(r"vibe\s*mode|minimum_recovery_version|recovery\s*(?:version|版本)|兼容环境|compatibility", re.I),
        "Declare the Vibe Mode dev/tested version (and minimum_recovery_version if set) in '兼容环境与版本' / 'Compatibility and versions'.",
    ),
    (
        "peripherals and hardware",
        re.compile(r"外设|扩展槽|扩展板|硬件|模块|设备需求|无外设|peripheral|hardware|expansion\s*(?:slot|module)|no\s+extra\s+hardware", re.I),
        "List onboard/expansion/external peripherals (required, optional, or none) in '硬件与外设需求' / 'Peripherals and hardware'.",
    ),
    (
        "required configuration",
        re.compile(r"所需配置|网络要求|离线可用|离线即用|wi-?fi|api\s*key|外部服务|usb[- ]?otg|esp-iris|required\s+configuration|configuration|offline|settings", re.I),
        "Document network, API keys/services, calibration/settings, and USB-OTG behavior in '所需配置' / 'Required configuration'.",
    ),
)

_VERSION_PREFIX_RE = re.compile(r"^[vV]\d")
_TITLE_EXPLICIT_VER_RE = re.compile(
    r"(?<![A-Za-z])(?:[vV]\d+\.\d+(?:\.\d+)*(?:-[A-Za-z0-9._-]+)?|\d+\.\d+\.\d+(?:-[A-Za-z0-9._-]+)?)"
)
_TITLE_MAJOR_DOT_ZERO_RE = re.compile(r"([A-Za-z]+)?[\s｜|·:：(/（-]+(\d+\.0)(?![\d.])")
_PROTOCOL_VER_PREFIXES = {"usb", "ble", "bluetooth", "web", "vol", "http", "midi", "uac", "gl", "gles", "pm"}
_RICHTEXT_STYLE_RE = re.compile(r"<\s*span\b[^>]*\bstyle\s*=|font-family\s*:", re.I)
_DEV_BUILD_CMD_RE = re.compile(
    r"\bidf\.py\s+(?:-[A-Za-z]+\s+\S+\s+)*(?:build|reconfigure|set-target|fullclean|flash|app-flash)\b"
    r"|\bgit\s+submodule\s+update\b"
)
_PUBLISHER_NOTE_RE = re.compile(
    r"(?:网页编辑器图库第\s*2\s*位|图库第\s*2\s*位起上传|网页图库第\s*2\s*位|不打包进发布\s*ZIP|"
    r"web\s+editor\s+gallery\s+slot\s*2|upload(?:ed)?\s+(?:to|via)\s+the\s+web\s+(?:editor\s+)?gallery)",
    re.I,
)
_INTERNAL_C_SYMBOL_RE = re.compile(
    r"\b(?:iris_ota_support_enter_recovery|esp_iris_[a-z0-9_]+|bsp_display_[a-z0-9_]+)\s*\(\)",
    re.I,
)
_WHATS_NEW_RE = re.compile(
    r"本次更新|更新日志|更新说明|版本历史|变更记录|what'?s\s+new|changelog|release\s+notes",
    re.I,
)
_SHARED_INFO_STORE_RE = re.compile(
    r"共享信息|shared\s+info(?:rmation)?|\bsysmeta\s*/\s*shared\b",
    re.I,
)
_SHARED_SECRET_TERM_RE = re.compile(
    r"\b[a-z0-9]+_(?:api_?key|key|token|secret|password|passwd)\b|"
    r"\b(?:api[\s_-]*key|access[\s_-]*token|refresh[\s_-]*token|client[\s_-]*secret|mqtt[\s_-]*password)\b|"
    r"访问令牌|局域网令牌|接口密钥|API\s*密钥|(?:填入|填写|输入|设为)(?:你的|自己的|个人)?密钥",
    re.I,
)
_SHARED_SECRET_NEGATION_RE = re.compile(
    r"不要|不得|严禁|禁止|切勿|不存放|不放入|而不是|而非|"
    r"\b(?:never|do\s+not|don'?t|must\s+not|cannot|not\s+(?:in|into|put|store)|excludes?\s+credentials)\b|"
    r"keep\s+[^\n.。]{0,48}\s+out\s+of",
    re.I,
)
_MD_TABLE_SEP_RE = re.compile(r"\|\s*:?-{3,}")
_MD_LINK_OR_IMAGE_RE = re.compile(r"!?\[([^\]]*)\]\(")
_MD_ATX_HEADING_RE = re.compile(r"(?m)^#{1,6}\s")
_MD_FENCE_RE = re.compile(r"```")
_CARD_EXCERPT_CHARS = 350
_MAX_RECOMMENDED_TITLE_CHARS = 30


def strip_md_code(md_text: str) -> str:
    """Remove fenced and inline Markdown code spans before prose checks."""
    no_fence = re.sub(r"(?m)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", "", md_text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", no_fence)


def publication_reminders(stage: str, kind: str | None, *, has_cover: bool = False) -> list[str]:
    card_check = (
        "Check the first website cover on desktop and mobile in both languages. "
        "Keep the title, logo and subject clear of the top-left category label, "
        "top-right controls and 16:10 center crop. See references/cover-preview.html."
    )
    reminders = [card_check] if has_cover else []
    if stage == "draft":
        return reminders + [
            "Reopen the draft. Verify project, version, credits, card crop and gallery order. "
            "Play any video in the gallery itself.",
            "Resolve privacy and rights issues before submission. A saved draft is not a public release.",
        ]
    reminders.extend([
        "For battery-powered Ideas, verify the 20% warning, 5% shutdown after writes finish, "
        "and cancellation on charging or invalid readings. Record simulated and physical checks separately.",
        "Confirm original authors, code terms, attribution and rights for artwork, fonts and audio "
        "including assets embedded in firmware. A valid ZIP does not establish permission.",
        "Review screenshots, video and metadata for credentials, QR codes, location and personal data. "
        "Keep the 480x480 UI intact in gallery layouts.",
    ])
    if stage == "upload":
        reminders.append("A draft sends files to the server. Confirm account, destination and authorization first.")
    if kind in ("new", "major"):
        reminders.append(
            "If no current demo exists, consider single-language 16:9 video(s) "
            "(MP4 in the agreed media language, e.g. English, Chinese or Spanish, never mixed captions on one frame) in the web gallery after the static cover."
        )
    elif kind == "patch":
        reminders.append("Reuse accurate listing material and review changed assets, credits and release notes.")
    return reminders


def check_restriction(name: str, text: str, review: list[str]) -> None:
    if _RESTRICTION.search(text):
        review.append(f"{name}: possible distribution restriction. Check context and permission before sharing.")


def review_document(name: str, text: str, errors: list[str], review: list[str]) -> None:
    """Share checks between author files and the actual listing text in a ZIP."""
    public_text = text
    if name.lower().endswith(".md"):
        public_text = strip_md_code(re.sub(r"<!--.*?-->", "", text, flags=re.S))
    if hit := find_leak(name, text):
        errors.append(hit)
        return
    if _TEMPLATE_FIELD.search(public_text) or "github.com/owner/my-idea-repo" in public_text:
        errors.append(f"{name}: replace unfinished template fields or remove the unused section.")
    check_restriction(name, text, review)


def warn_listing_spec(name: str, text: str, warnings: list[str]) -> None:
    """Warn (non-blocking) when a website README omits standardized listing sections."""
    for _label, pattern, advice in _LISTING_SPEC_CHECKS:
        if not pattern.search(text):
            warnings.append(f"{name}: {advice}")


def _find_title_version(title: str) -> str | None:
    hit = _TITLE_EXPLICIT_VER_RE.search(title)
    if hit:
        return hit.group(0)
    for m in _TITLE_MAJOR_DOT_ZERO_RE.finditer(title):
        if (m.group(1) or "").lower() not in _PROTOCOL_VER_PREFIXES:
            return m.group(2)
    return None


def warn_title_hygiene(project_cfg: dict, warnings: list[str]) -> None:
    """Warn on App Store / mosaico.ai title anti-patterns (embedded versions, >30 chars, noise)."""
    if not isinstance(project_cfg, dict):
        return
    title = project_cfg.get("title")
    if not isinstance(title, str) or not title or _TEMPLATE_FIELD.search(title):
        return
    if title != title.strip():
        warnings.append(
            "project.title has leading or trailing whitespace. Trim outer spaces."
        )
    stripped = title.strip()
    ver_hit = _find_title_version(stripped)
    if ver_hit:
        warnings.append(
            "project.title embeds a version string. "
            "Keep version numbers in CMakeLists.txt / .irisfw and website/CHANGELOG.md so the title "
            "never drifts from future firmware updates."
        )
    if len(stripped) > _MAX_RECOMMENDED_TITLE_CHARS:
        warnings.append(
            f"project.title is {len(stripped)} characters. Keep the title <= "
            f"{_MAX_RECOMMENDED_TITLE_CHARS} characters (<= 20 CJK recommended) and move taglines to project.summary."
        )
    if re.search(r"!{2,}|！{2,}", stripped):
        warnings.append(
            "project.title contains repeated exclamation marks. Use a clean product name."
        )


def warn_storefront_content(
    name: str,
    text: str,
    website_cfg: dict,
    release_kind: str | None,
    warnings: list[str],
    *,
    skip_image_count_warning: bool = False,
) -> None:
    """Warn on storefront copy anti-patterns observed on mosaico.ai."""
    prose = strip_md_code(text or "")
    if _RICHTEXT_STYLE_RE.search(prose):
        warnings.append(
            f"{name}: Contains pasted rich-text inline HTML styles (<span style=...> / font-family:). "
            "Use clean Markdown headings, lists and tables for consistent rendering across themes."
        )
    if _DEV_BUILD_CMD_RE.search(text or ""):
        warnings.append(
            f"{name}: Contains developer build commands (idf.py / git submodule). "
            "Keep website/README.md focused on end users and place developer build steps in repository README*.md."
        )
    if _PUBLISHER_NOTE_RE.search(prose):
        warnings.append(
            f"{name}: Contains internal publisher workflow instructions (e.g., web editor gallery slot upload notes). "
            "Keep publishing steps in author checklists or HTML comments, not in end-user storefront copy."
        )
    if _INTERNAL_C_SYMBOL_RE.search(text or ""):
        warnings.append(
            f"{name}: Exposes low-level C API symbol(s) in user-facing storefront copy. "
            "Describe the user-visible button or key sequence (e.g. in-app return entry or holding AI at power-on) "
            "and keep C function names in developer README*.md."
        )
    non_empty_lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    for idx in range(len(non_empty_lines)):
        window = "\n".join(non_empty_lines[idx : idx + 4])
        if (
            _SHARED_INFO_STORE_RE.search(window)
            and _SHARED_SECRET_TERM_RE.search(window)
            and not _SHARED_SECRET_NEGATION_RE.search(window)
        ):
            warnings.append(
                f"{name}: Instructs users to place a private API key, token or password in Vibe Mode "
                "Shared Info (`sysmeta/shared`). Keep personal credentials in app-private storage via "
                "the app's dedicated setup flow (`docs/vibe-settings.md`)."
            )
            break
    if isinstance(website_cfg, dict):
        if not skip_image_count_warning:
            covers = website_cfg.get("covers") if isinstance(website_cfg.get("covers"), list) else []
            resources = website_cfg.get("resources") if isinstance(website_cfg.get("resources"), list) else []
            img_paths = set()
            for item in (*covers, *resources):
                p = item if isinstance(item, str) else (item.get("path") if isinstance(item, dict) else None)
                if isinstance(p, str) and Path(p).suffix.lower() in _IMAGE_EXTS:
                    img_paths.add(p)
            if len(covers) == 1 and len(img_paths) == 1:
                warnings.append(
                    f"{name}: Only 1 listing image declared ({next(iter(img_paths))}). "
                    "Alongside the 16:9 hero cover, include at least 2 native 480x480 app-in-use UI screenshots "
                    "rather than a single concept poster alone."
                )
        has_changelog = bool(website_cfg.get("changelog")) or bool(_WHATS_NEW_RE.search(text or ""))
        if release_kind in ("major", "patch") and not has_changelog:
            warnings.append(
                f"{name}: Update release ({release_kind}) has no '本次更新' / 'What's New' section or website.changelog; "
                "list user-visible changes for this version."
            )


def _inspect_project_git_state(project: Path | None) -> tuple[str, str | None]:
    """Return (reproducible_source_commit, short_head_or_none) for an app directory."""
    if project is None or not project.is_dir():
        return "unknown", None
    if not (project / "mosaico-ideas.json").is_file():
        return "unknown", None
    try:
        top = subprocess.run(
            ["git", "-C", str(project), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if top.returncode != 0:
            return "no_commit_or_no_git", None
        top_path = Path(top.stdout.strip()).resolve()
        # Only count a dedicated project repository (or project root itself) as an app commit baseline.
        # If the project lives untracked inside a parent workspace repo, treat it as uncommitted.
        head = subprocess.run(
            ["git", "-C", str(project), "rev-parse", "--short=12", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if head.returncode != 0:
            return "no_commit_or_no_git", None
        rel = project.resolve().relative_to(top_path) if project.resolve() != top_path else Path(".")
        if rel != Path("."):
            tracked = subprocess.run(
                ["git", "-C", str(top_path), "ls-files", "--", str(rel)],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if tracked.returncode != 0 or not tracked.stdout.strip():
                return "no_commit_or_no_git", None
        status_args = ["git", "-C", str(top_path), "status", "--porcelain"]
        if rel != Path("."):
            status_args += ["--", str(rel)]
        status = subprocess.run(status_args, capture_output=True, text=True, timeout=5)
        short_head = head.stdout.strip() or None
        if status.returncode == 0 and status.stdout.strip():
            return "dirty_working_tree", short_head
        return "committed", short_head
    except (OSError, subprocess.SubprocessError, ValueError):
        return "unknown", None


def build_deliverable_status(
    project: Path | None,
    *,
    release_zip_valid: bool | None,
    source_archives: list[dict],
) -> dict:
    """Report the four distinct release-readiness dimensions separately instead of a single ok flag."""
    if not source_archives:
        source_status = "not_attached"
    elif all(item.get("ok") for item in source_archives):
        source_status = "verified"
    else:
        source_status = "failed"
    commit_status, git_head = _inspect_project_git_state(project)
    return {
        "release_zip_valid": release_zip_valid,
        "source_archive_verified": source_status,
        "reproducible_source_commit": commit_status,
        "git_head": git_head,
        "device_tested_firmware": "not_verified_by_offline_tool",
    }


def warn_version_prefix(versions: str | dict, warnings: list[str]) -> None:
    """Warn when a firmware/project version starts with v/V plus a digit."""
    if isinstance(versions, str):
        items = [("version", versions)]
    elif isinstance(versions, dict):
        items = [(str(key), value) for key, value in versions.items()]
    else:
        return
    flagged = [
        f"{name}={value}"
        for name, value in items
        if isinstance(value, str) and _VERSION_PREFIX_RE.match(value)
    ]
    if flagged:
        warnings.append(
            "Firmware/project version starts with a leading v ("
            + ", ".join(flagged)
            + "). mosaico.ai prepends v when displaying firmware versions, which produces vv.... "
            "Use a bare version such as 2.6.0-s31-unified-rc1 or 1.0.0 in CMakeLists.txt "
            "(project(... VERSION ...) / PROJECT_VER), version.txt and the .irisfw release field."
        )


def _strip_optional_h1(text: str) -> str:
    stripped = text.lstrip("\ufeff").lstrip()
    match = re.match(r"^#\s+[^\n]*\n?", stripped)
    if match:
        stripped = stripped[match.end():].lstrip()
    # Skip leading standalone hero-image lines before measuring prose excerpt length.
    while True:
        img = re.match(r"^!\[[^\]]*\]\([^)\n]*\)[ \t]*\n?", stripped)
        if not img:
            break
        stripped = stripped[img.end():].lstrip()
    return stripped


def warn_card_summary(readme_name: str, project_cfg: dict, readme_text: str, warnings: list[str]) -> None:
    """Warn when listing-card text would show raw Markdown or blank text on mosaico.ai."""
    has_summary = isinstance(project_cfg, dict) and "summary" in project_cfg
    summary = project_cfg.get("summary") if has_summary else None
    if isinstance(summary, str):
        if not summary.strip():
            warnings.append(
                "project.summary is empty or whitespace. mosaico.ai uses project.summary verbatim "
                "(including an empty string), which leaves the listing card summary blank. "
                "Provide concise plain-text prose (<= 500 characters) or omit project.summary."
            )
            return
        issues = []
        if _MD_TABLE_SEP_RE.search(summary):
            issues.append("Markdown table separators")
        if _MD_LINK_OR_IMAGE_RE.search(summary):
            issues.append("Markdown links or images")
        if _MD_ATX_HEADING_RE.search(summary):
            issues.append("ATX headings")
        if _MD_FENCE_RE.search(summary):
            issues.append("code fences")
        if issues:
            warnings.append(
                f"project.summary contains {', '.join(issues)}. "
                "mosaico.ai listing cards render project.summary as plain text; "
                "keep it free of Markdown tables, links, images, headings and code fences."
            )
        return
    excerpt = _strip_optional_h1(readme_text or "")[:_CARD_EXCERPT_CHARS]
    if excerpt:
        fallback_issues = []
        if _MD_TABLE_SEP_RE.search(excerpt):
            fallback_issues.append("raw table pipes")
        if _MD_FENCE_RE.search(excerpt):
            fallback_issues.append("code fences")
        if fallback_issues:
            warnings.append(
                f"{readme_name}: {', '.join(fallback_issues)} appear in the opening {_CARD_EXCERPT_CHARS} characters. "
                "When project.summary is omitted, mosaico.ai auto-excerpts this text onto the listing card "
                "and will expose raw Markdown syntax. Add a longer plain-text lead paragraph before any table "
                "or code block, or set a plain-text project.summary (<= 500 characters)."
            )
