#!/usr/bin/env python3
"""Repository convention, language-purity, hygiene, and IP/license audit helpers."""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from audit_secrets import find_leak
from typing import Callable

from audit_listing import (
    _IMAGE_EXTS,
    _RESTRICTION,
    _TEMPLATE_FIELD,
    build_deliverable_status,
    check_restriction,
    publication_reminders,
    review_document,
    strip_md_code as _strip_md_code,
    warn_card_summary,
    warn_listing_spec,
    warn_storefront_content,
    warn_title_hygiene,
    warn_version_prefix,
)
from audit_media import (
    VIBE_CLI,
    _RECOMMENDED_COVER_BYTES,
    _check_source_image,
    audit_covers as _audit_covers,
    audit_resource_images as _audit_resource_images,
    check_r60_corner_clipping,
    check_source_icon,
    cover_errors,
    inspect_zip_media,
    render_r60_overlay,
    summarize_and_warn_media,
    warn_cover_ratios,
)
from audit_source import (
    audit_packaged_source_archives,
    audit_project_source_archives,
    audit_readme_cli_commands,
    audit_source_archive,
    audit_source_consumer_guidance,
    load_mosaico_cli_tree,
    warn_source_sharing,
)
from refresh_references import workspace_root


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

_IGNORED_DIRS = {
    ".git", "build", "build-sim", "build-host", "build-test", "build-mac", "dist",
    "managed_components", "submodule", "submodules", "deps",
    ".gateway", ".codex-runs", "__pycache__",
}
_VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
_SKIP_TEXT_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".otf", ".ttf", ".ttc",
    ".bin", ".ico", ".pdf", ".wav", ".mp3", ".ogg", ".a", ".o",
} | _VIDEO_EXTS
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_C_COMMENT_OR_STR_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/'
)


def _slugify_github_heading(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"[`*_~]", "", s)
    s = re.sub(r"[^\w\u4e00-\u9fff -]", "", s)
    return s.replace(" ", "-")


def _strip_code_comments(src_text: str) -> str:
    return _C_COMMENT_OR_STR_RE.sub(
        lambda m: m.group(0) if m.group(0)[0] in ('"', "'") else "",
        src_text,
    )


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


def _has_mixed_non_tech_english(text: str) -> bool:
    """Return True if text mixes CJK with multi-word non-technical English phrases (e.g. bilingual titles)."""
    if not _CJK_RE.search(text):
        return False
    clean = re.sub(r"`[^`]*`|https?://\S+", " ", text)
    for run in re.findall(r"[A-Za-z][A-Za-z0-9'_-]*(?:\s+[A-Za-z][A-Za-z0-9'_-]*)+", clean):
        words = run.split()
        non_tech = [w for w in words if not _TECH_TOKEN_RE.match(w)]
        if len(non_tech) >= 2:
            return True
    return False


def _audit_bilingual_docs(proj: Path, cfg_data: dict, errors: list[str], warnings: list[str]) -> Path | None:
    readme_en = proj / "README.md"
    readme_cn = proj / "README_CN.md"
    emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    # Repository root README conventions are advisory only and must not block
    # firmware publication (especially for closed-source Ideas that only ship website/README.md).
    if not readme_en.is_file():
        warnings.append("Missing root README.md (recommended English repository entry per ESP-IDF convention).")
    else:
        en_txt = readme_en.read_text(encoding="utf-8", errors="replace")
        en_lines = en_txt.splitlines()
        en_no_switch = "\n".join(l for l in en_lines if "README_CN.md" not in l)
        cjk_count = len(_CJK_RE.findall(en_no_switch))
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
                warnings.append(
                    "README_CN.md uses decorative '🌐' emoji on language link; "
                    "use clean ESP-IDF '* [English Version](./README.md)'."
                )
            en_tagged_links = re.findall(r"\[[^\]]*(?:（英文）|\(English\))[^\]]*\]\((?!\.?/?README\.md)", cn_txt)
            if en_tagged_links:
                warnings.append(
                    f"README_CN.md links to English-only docs with '(英文)' tag ({len(en_tagged_links)}); "
                    "add paired *_CN.md files per ESP-IDF convention."
                )
        if cjk_count > 0:
            warnings.append(
                f"README.md contains {cjk_count} CJK character(s) outside the README_CN.md link; "
                "for open-source ESP-IDF repos, keep README.md in English and put Chinese docs in README_CN.md."
            )
        if "🌐" in en_txt:
            warnings.append(
                "README.md uses decorative '🌐' emoji on language link; "
                "use clean ESP-IDF '* [中文版](./README_CN.md)'."
            )
        if not re.search(r"Supported Targets|Supported board", "\n".join(en_lines[:15]), re.I):
            warnings.append("README.md is missing top ESP-IDF '| Supported Targets | ESP32-S31 |' header table.")


    default_locale = cfg_data.get("device", {}).get("default_locale", "zh-CN")
    proj_title = cfg_data.get("project", {}).get("title", "")
    if isinstance(proj_title, str) and proj_title and _has_mixed_non_tech_english(proj_title):
        errors.append(
            f"mosaico-ideas.json project.title mixes Chinese and English ('{proj_title}'); "
            "use a clean single-language title matching the primary locale."
        )

    web_readme_rel = cfg_data.get("website", {}).get("readme")
    web_readme_candidates = (
        [proj / web_readme_rel] if isinstance(web_readme_rel, str) and web_readme_rel
        else [proj / "website/README.md", proj / "website/readme.md"]
    )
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

    web_cl_rel = cfg_data.get("website", {}).get("changelog")
    web_cl_path = (proj / web_cl_rel) if isinstance(web_cl_rel, str) and web_cl_rel else None
    repo_zh_docs = {
        p.resolve() for p in (readme_cn, proj / "CHANGELOG_CN.md") if p is not None and p.is_file()
    }
    zh_docs_to_check = [
        p for p in (
            readme_cn, web_readme_path, web_cl_path,
            proj / "website/CHANGELOG.md", proj / "website/changelog.md", proj / "CHANGELOG_CN.md",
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
        # Repo-local Chinese docs are advisory; only published storefront docs block release.
        sink = warnings if rz in repo_zh_docs else errors
        in_fence = False
        for idx, line in enumerate(ztxt.splitlines(), 1):
            if re.match(r"^\s*```", line):
                in_fence = not in_fence
                continue
            if not in_fence and re.match(r"^#{1,3}\s+", line) and _has_mixed_non_tech_english(line):
                sink.append(f"Mixed Chinese+English heading in {zrel}:{idx}: {line.strip()[:90]}")
        clean_body = re.sub(r"```[\s\S]*?```|`[^`]*`", "", ztxt)
        paren_hits = [
            m.group(0)
            for m in redundant_paren_re.finditer(clean_body)
            if not all(_TECH_TOKEN_RE.match(tok) for tok in re.split(r"[\s/&+-]+", m.group(1)) if tok)
        ]
        if len(paren_hits) >= 3:
            sink.append(
                f"{zrel} contains {len(paren_hits)} redundant Chinese+English parentheticals "
                f"(e.g. {', '.join(paren_hits[:4])}); keep Chinese prose pure without English glosses."
            )
        elif paren_hits:
            warnings.append(f"{zrel} has Chinese+English parenthetical(s): {', '.join(paren_hits)}")

    web_covers = cfg_data.get("website", {}).get("covers", [])
    if not isinstance(web_covers, list):
        web_covers = []
    video_covers = [c for c in web_covers if isinstance(c, str) and Path(c).suffix.lower() in _VIDEO_EXTS]
    if video_covers:
        errors.append(
            f"mosaico-ideas.json website.covers contains video file(s) {video_covers[:5]}; "
            "CLI release ZIP only accepts single-frame static images. Upload demo MP4 via the "
            "mosaico.ai web editor Images gallery instead."
        )
    errors.extend(cover_errors(proj, cfg_data))

    for core_md in (
        readme_en, readme_cn, web_readme_path,
        proj / "CHANGELOG.md", proj / "CHANGELOG_CN.md", proj / "CONTRIBUTING.md",
    ):
        if core_md is not None and core_md.is_file():
            em = emoji_re.findall(core_md.read_text(encoding="utf-8", errors="replace"))
            if em:
                warnings.append(
                    f"{core_md.relative_to(proj)} contains {len(em)} decorative emoji(s) ({''.join(em[:5])}); "
                    "prefer clean ESP-IDF technical formatting."
                )
    return web_readme_path


# These are resource hints. Only a native preview or device run can verify switching.
_UI_STRING = r""""(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'"""
_UI_PAIR = re.compile(
    rf'''(?:\?|\bTR\s*\(|\breturn\s+)\s*({_UI_STRING})'''
    rf'''\s*(?::|,|;\s*(?:else\s+)?return\s+)\s*({_UI_STRING})'''
)
_UI_OUTPUT = re.compile(
    r"\b(?:lv_label_set_text(?:_fmt)?|esp_gsp_set_text|DrawText(?:Ex)?|setText|TR)\s*\("
)


def _translation_pair(zh: str, en: str) -> bool:
    return bool(_CJK_RE.search(zh) and not _CJK_RE.search(en)
                and re.search(r"[a-zA-Z]{2}", en)
                and en.strip().lower() not in {"english", "en", "en-us", "en-gb"})


def _has_inline_pair(code: str) -> bool:
    # A Latin-script branch might be French or Spanish. Require a nearby
    # English selector or the documented system language value as well.
    for match in _UI_PAIR.finditer(code):
        left, right = match[1][1:-1], match[2][1:-1]
        if not (_translation_pair(left, right) or _translation_pair(right, left)):
            continue
        condition = code[max(0, match.start() - 160):match.start()].rsplit(";", 1)[-1]
        if re.search(r"(?i)\b(?:en|english|is_en|is_english|use_en|[a-z0-9_]+_en|en-us)\b"
                     r"|\b(?:lang|language)\s*==\s*1\b", condition):
            return True
    return False


def _json_translations(data: object) -> bool:
    """Look for corresponding, nonempty messages rather than locale keys alone."""
    if isinstance(data, list):
        return any(_json_translations(item) for item in data)
    if not isinstance(data, dict):
        return False
    zh = data.get("zh-CN", data.get("zh"))
    en = data.get("en", data.get("en-US"))
    if isinstance(zh, str) and isinstance(en, str) and _translation_pair(zh, en):
        return True
    if isinstance(zh, dict) and isinstance(en, dict):
        for key in zh.keys() & en.keys():
            if isinstance(zh[key], str) and isinstance(en[key], str) and _translation_pair(zh[key], en[key]):
                return True
    return any(_json_translations(value) for value in data.values())


def _audit_ui_i18n(proj: Path, warnings: list[str]) -> dict:
    literal = re.compile(_UI_STRING)
    resource_signals: set[str] = set()
    visible_latin = False
    catalogs: dict[Path, dict[str, object]] = {}
    log_line_re = re.compile(
        r"^\s*(?:ESP_(?:EARLY_|DRAM_)?LOG[EWDIV]|printf|fprintf|puts|assert|static_assert|#)"
    )
    ui_skip_dirs = _IGNORED_DIRS | {"tests", "test", "third_party", "host", "node_modules"}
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
            dns[:] = sorted(d for d in dns if d not in ui_skip_dirs and not d.startswith(("build", ".")))
            for fn in sorted(fns):
                ext = os.path.splitext(fn)[1].lower()
                if ext not in {".c", ".h", ".cpp", ".hpp", ".json", ".js", ".mjs", ".ts"}:
                    continue
                if fn in ui_skip_names or fn.startswith(("test_", "sdkconfig")) or fn.endswith((".min.js",)):
                    continue
                if os.path.splitext(fn)[0].endswith(("_test", "_audit")):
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
                if re.search(r"\bMOSAICO_PREF_LANGUAGE\b", code_txt):
                    ui_i18n_signals.add("mosaico_pref_language")
                if re.search(r"\b(?:[A-Z0-9_]*LANG(?:UAGE)?_EN|LOCALE_EN|kLangEn|en_US|en-US)\b", code_txt):
                    ui_i18n_signals.add("LANG_EN")
                if re.search(
                    r"\b(?:[a-z0-9_]*set_language|[a-z0-9_]*get_language|[a-z0-9_]*language_read|"
                    r"[a-z0-9_]*_language(?=\s*\()|locale_override|app_locale|"
                    r"is_en|is_english|use_en|ui_lang|cur_lang|current_lang|app_lang|"
                    r"lang_is_en|lang_en|language_id|set_lang|get_lang)\b",
                    code_txt,
                ):
                    ui_i18n_signals.add("lang_api")
                if zh_en_pair_lit_re.search(code_txt) or (
                    en_lang_lit_re.search(code_txt) and zh_lang_lit_re.search(code_txt)
                ):
                    ui_i18n_signals.add("en_zh_picker_literal")

                if ext == ".json":
                    try:
                        data = json.loads(raw_txt)
                        code_txt = json.dumps(data, ensure_ascii=False)
                        if _json_translations(data):
                            resource_signals.add("json_en_zh")
                        if re.search(r'"(?:text|label|title|en|en-US)"\s*:\s*"[^"]*[A-Za-z]{2}', code_txt):
                            visible_latin = True
                        if fp.stem in {"zh", "zh-CN", "en", "en-US"}:
                            catalogs.setdefault(fp.parent, {})[fp.stem] = data
                            if fp.stem.startswith("en") and data:
                                visible_latin = True
                    except (ValueError, RecursionError):
                        pass
                    if _CJK_RE.search(code_txt):
                        ui_cjk_files.append(rel_ui)
                    continue

                ui_code = "\n".join(line for line in code_txt.splitlines() if not log_line_re.match(line))
                if any(_CJK_RE.search(m.group()) for m in literal.finditer(ui_code)):
                    ui_cjk_files.append(rel_ui)
                if _has_inline_pair(ui_code):
                    resource_signals.add("paired_literals")
                if not visible_latin:
                    visible_latin = any(
                        _UI_OUTPUT.search(line) and any(re.search(r"[A-Za-z]{2}", m.group())
                                                        for m in literal.finditer(line))
                        for line in ui_code.splitlines()
                    )

    if any(_json_translations(catalog) for catalog in catalogs.values()):
        resource_signals.add("json_en_zh")
    if ui_cjk_files and not resource_signals:
        status = "chinese_only"
        warnings.append(
            "No paired Simplified Chinese and English UI text detected. A language API or picker "
            "alone does not establish translations. Verify both modes or record the user's explicit "
            "language scope before listing supported languages."
        )
    elif ui_cjk_files:
        status = "bilingual_or_i18n"
    else:
        status = "no_cjk_ui"
        if visible_latin:
            warnings.append("UI text found without detected Simplified Chinese resources. "
                            "Check zh-CN and English coverage against the requested language scope.")

    return {
        "status": status,
        "cjk_ui_files_count": len(ui_cjk_files),
        "cjk_ui_files_sample": ui_cjk_files[:10],
        "i18n_signals": sorted(ui_i18n_signals | resource_signals),
        "resource_signals": sorted(resource_signals),
        "resource_coverage": "unverified",
        "runtime_switching": "unverified",
    }


def _audit_components_and_versions(proj: Path, errors: list[str], warnings: list[str]) -> tuple[list[dict], dict[str, str]]:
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

            inc_dir = cdir / "include"
            if inc_dir.is_dir():
                for hdr in sorted(inc_dir.rglob("*.h")):
                    htxt = hdr.read_text(encoding="utf-8", errors="replace")
                    no_cmt = re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", "", htxt)
                    if re.search(r"\)\s*;", no_cmt) and "__cplusplus" not in htxt:
                        missing_cpp_guards.append(str(hdr.relative_to(proj)))

    if missing_cpp_guards:
        errors.append(
            f"Public C header(s) missing '#ifdef __cplusplus extern \"C\"' guard ({len(missing_cpp_guards)}): "
            + ", ".join(missing_cpp_guards[:10])
        )

    for src_root in (proj / "main", comp_root):
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.rglob("*.[ch]")):
            if any(part in _IGNORED_DIRS for part in src.relative_to(proj).parts):
                continue
            head = src.read_text(encoding="utf-8", errors="replace")[:600]
            if "SPDX-License-Identifier" not in head:
                missing_spdx_files.append(str(src.relative_to(proj)))
    if missing_spdx_files:
        warnings.append(
            f"Owned C/H file(s) missing SPDX-License-Identifier header ({len(missing_spdx_files)}): "
            + ", ".join(missing_spdx_files[:8])
        )

    cmake_root = proj / "CMakeLists.txt"
    parts_csv = proj / "partitions.csv"
    main_cmake = proj / "main/CMakeLists.txt"
    if parts_csv.is_file() and main_cmake.is_file() and cmake_root.is_file():
        if "ui_apps" in parts_csv.read_text(errors="replace") and "mosaico_gsp_add_ui_bundle" in main_cmake.read_text(errors="replace"):
            if "esptool_py_flash_to_partition" not in cmake_root.read_text(errors="replace"):
                warnings.append(
                    "Project builds ui_apps.bin via mosaico_gsp_add_ui_bundle but root CMakeLists.txt lacks "
                    "esptool_py_flash_to_partition(flash \"ui_apps\" ...) for complete standalone ESP-IDF "
                    "partition registration (workspace device installs still use `mosaico.py iris system-update`)."
                )

    versions: dict[str, str] = {}
    cmake_text = cmake_root.read_text(errors="replace") if cmake_root.is_file() else ""
    if cmake_text:
        cmake_uncommented = re.sub(r"#[^\n]*", "", cmake_text)
        m = re.search(r"project\s*\([^)]*\bVERSION\s+([0-9A-Za-z._+-]+)", cmake_uncommented)
        if m and "$" not in m.group(1):
            versions["CMakeLists.txt"] = m.group(1)
        m = re.search(r'set\s*\(\s*PROJECT_VER\s+"?([^"\s\)]+)"?\s*\)', cmake_uncommented)
        if m and "$" not in m.group(1):
            versions["PROJECT_VER"] = m.group(1)
    for sdk_name in ("sdkconfig.defaults", "sdkconfig.application.defaults"):
        sdk_def = proj / sdk_name
        if sdk_def.is_file():
            m = re.search(r'^CONFIG_APP_PROJECT_VER="([^"]+)"', sdk_def.read_text(errors="replace"), re.M)
            if m:
                versions[sdk_name] = m.group(1)
    version_txt = proj / "version.txt"
    if version_txt.is_file():
        for line in version_txt.read_text(encoding="utf-8", errors="replace").splitlines():
            value = line.strip()
            if value and not value.startswith("#"):
                versions["version.txt"] = value
                break
    desc = proj / "build" / "project_description.json"
    if desc.is_file():
        try:
            project_version = json.loads(desc.read_text(encoding="utf-8")).get("project_version")
        except (OSError, json.JSONDecodeError):
            project_version = None
        if isinstance(project_version, str) and project_version and project_version not in versions.values():
            versions["project_description.json"] = project_version
    explicit_ver_keys = {"CMakeLists.txt", "sdkconfig.defaults", "sdkconfig.application.defaults"}
    if len(set(v for k, v in versions.items() if k in explicit_ver_keys)) > 1:
        errors.append(f"Version mismatch across project files: {versions}")

    return component_summary, versions


def read_irisfw_release(bundle: Path | bytes) -> str | None:
    """Return the firmware manifest release string from an .irisfw path or bytes."""
    try:
        source = io.BytesIO(bundle) if isinstance(bundle, (bytes, bytearray)) else bundle
        with zipfile.ZipFile(source) as archive:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    except (OSError, zipfile.BadZipFile, KeyError, json.JSONDecodeError, UnicodeDecodeError, TypeError):
        return None
    release = manifest.get("release") if isinstance(manifest, dict) else None
    return release if isinstance(release, str) and release else None


def collect_firmware_release(proj: Path, cfg_data: dict, versions: dict[str, str],
                             bundle: str | None = None) -> None:
    """Add a built .irisfw release string to versions when a local bundle is readable."""
    base = proj.expanduser().resolve()
    candidates: list[Path] = []
    firmware = bundle or (cfg_data.get("firmware") if isinstance(cfg_data, dict) else None)
    if isinstance(firmware, str) and firmware:
        fw_path = Path(firmware).expanduser()
        candidates.append((fw_path if fw_path.is_absolute() else base / fw_path).resolve())
    build_dir = base / "build"
    if not bundle and build_dir.is_dir():
        candidates.extend(
            p.resolve()
            for p in sorted(build_dir.glob("*.irisfw"), key=lambda item: item.stat().st_mtime, reverse=True)
        )
    seen: set[Path] = set()
    for resolved in candidates:
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        release = read_irisfw_release(resolved)
        if release:
            versions[".irisfw release"] = release
            return


def _audit_markdown_links(proj: Path, tracked_or_visible: list[Path], errors: list[str]) -> list[Path]:
    md_files = sorted(
        p for p in tracked_or_visible
        if p.is_file() and not p.is_symlink() and p.suffix.lower() == ".md"
    )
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
    return md_files


def _is_under_nested_git(proj: Path, path: Path) -> bool:
    cur = path.parent
    while cur != proj and cur.is_relative_to(proj):
        if (cur / ".git").exists():
            return True
        cur = cur.parent
    return False


def _list_repo_files(proj: Path) -> list[Path]:
    """Return only files owned by the application repository (excluding submodules/nested repos)."""
    if (proj / ".git").exists():
        ls = subprocess.run(
            ["git", "--no-optional-locks", "ls-files", "-z", "-co", "--exclude-standard"],
            cwd=proj, capture_output=True, text=True,
        )
        if ls.returncode == 0:
            files = []
            for rel in ls.stdout.split("\0"):
                if not rel:
                    continue
                p = proj / rel
                # git ls-files lists gitlink submodules as directory entries; skip them and ignored dirs.
                if not p.is_file():
                    continue
                if any(part in _IGNORED_DIRS for part in p.relative_to(proj).parts):
                    continue
                if _is_under_nested_git(proj, p):
                    continue
                files.append(p)
            if files:
                return files
    collected: list[Path] = []
    for root, dirs, filenames in os.walk(proj):
        root_path = Path(root)
        dirs[:] = [
            d for d in dirs
            if d not in _IGNORED_DIRS and not (root_path / d / ".git").exists()
        ]
        for fname in filenames:
            collected.append(root_path / fname)
    return collected


def _audit_battery(proj: Path, files: list[Path], review: list[str]) -> dict:
    """Collect call-site evidence only. Never infer physical protection from a build."""
    signals = {"start": [], "snapshot": [], "notice": [], "shutdown": [], "writes": []}
    calls = {
        "mosaico_battery_start": "start",
        "mosaico_battery_snapshot": "snapshot",
        "mosaico_battery_text": "notice",
        "bsp_power_set_shutdown": "shutdown",
        "mosaico_battery_write_begin": "writes",
    }
    pattern = re.compile(r"\b(" + "|".join(calls) + r")\s*\(")
    excluded = {"tests", "test", "fixtures", "host", "pc", "preview", "examples", "vendor",
                "third_party", "tools", "esp_mosaico_battery_guard"}
    found_source = False
    for path in files:
        rel = path.relative_to(proj)
        if (path.is_symlink() or path.suffix.lower() not in {".c", ".cc", ".cpp", ".cxx", ".ino", ".hpp", ".h"}
                or any(part.lower() in excluded or part.startswith("build-") for part in rel.parts)):
            continue
        try:
            if path.stat().st_size > 2_000_000:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Ignore comments, literals and standalone prototypes. The report is
        # deliberately a source hint, not a preprocessor or call graph.
        source = _C_COMMENT_OR_STR_RE.sub(" ", text)
        if path.suffix.lower() not in {".h", ".hpp"}:
            found_source = True
        for match in pattern.finditer(source):
            prefix = source[source.rfind("\n", 0, match.start()) + 1:match.start()]
            if re.fullmatch(r"\s*(?:(?:static|extern|inline)\s+)*(?:void|bool|esp_err_t|mosaico_battery_snapshot_t)\s+", prefix):
                continue
            paths = signals[calls[match[1]]]
            if rel.as_posix() not in paths:
                paths.append(rel.as_posix())

    if all(signals[k] for k in ("start", "snapshot", "notice")):
        status = "guard_calls_found"
    elif any(signals.values()):
        status = "manual_review"
        review.append("Battery protection requires manual review. Trace startup, notices, input control, "
                      "write completion and the shutdown path, including any custom implementation.")
    elif found_source:
        status = "no_guard_calls_found"
        review.append("No battery protection calls found in application sources. For battery-powered Ideas "
                      "verify equivalent protection or report the gap before recommending release.")
    else:
        status = "source_unavailable"
    return {"status": status, "runtime": "unverified", "signals": signals}


def _audit_hygiene(proj: Path, tracked_or_visible: list[Path], errors: list[str]) -> None:
    binary_release_exts = {".exe", ".dmg", ".pkg", ".irisfw", ".p12"} | _VIDEO_EXTS
    shared_secret_call_re = re.compile(r'\bmosaico_shared_get\s*\(\s*"([a-z0-9_]+)"')
    secret_key_name_re = re.compile(r"(?:^|_)(?:api_?key|key|token|secret|password|passwd|pwd)(?:$|_)")
    leaks: list[str] = []
    shared_secrets: list[str] = []
    forbidden_bins: list[str] = []
    for p in tracked_or_visible:
        if not p.is_file() or p.is_symlink():
            continue
        rel = str(p.relative_to(proj))
        if hit := find_leak(rel, ""):
            leaks.append(hit)
            continue
        if p.suffix.lower() in binary_release_exts:
            forbidden_bins.append(rel)
            continue
        if p.suffix.lower() in _SKIP_TEXT_EXTS or rel.endswith("test_export_components.py"):
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hit = find_leak(rel, txt, local_paths=True)
        if hit:
            leaks.append(hit)
        if p.suffix.lower() in {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"}:
            for m in shared_secret_call_re.finditer(_strip_code_comments(txt)):
                key_name = m.group(1)
                if key_name != "wifi_password" and secret_key_name_re.search(key_name):
                    shared_secrets.append(f"{rel} ('{key_name}')")
    if leaks:
        errors.append(f"Potential personal/internal leaks ({len(leaks)}): " + "; ".join(leaks[:10]))
    if shared_secrets:
        errors.append(
            "Private credential key(s) read from sysmeta/shared via mosaico_shared_get() "
            "(store personal API keys, tokens and passwords in app-private storage instead of Shared Info): "
            + ", ".join(shared_secrets[:10])
        )
    if forbidden_bins:
        errors.append(
            "Binary installer/archive/video files must not be committed to Git (use GitHub Releases for "
            "installers, or keep demo videos under gitignored dist/build and upload via mosaico.ai web editor): "
            + ", ".join(forbidden_bins[:10])
        )


_NOTICE_NAME = re.compile(r"readme|third[_-]party|licen[cs]e|notice|attribution|credits|provenance|asset[_-]manifest", re.I)


def _audit_sources(project, files, config, fonts, audio, errors, review):
    website = config.get("website", {})
    public = {"README.md", "README_CN.md", "mosaico-ideas.json", "website/README.md", "website/readme.md"}
    public.update(x for x in (website.get("readme"), website.get("changelog")) if isinstance(x, str))
    images = []
    credits = []
    for path in files:
        if path.is_symlink() or not path.is_file():
            continue
        name = path.relative_to(project).as_posix()
        if path.suffix.lower() in _IMAGE_EXTS:
            images.append(path)
            continue
        notice = _NOTICE_NAME.search(path.name) and path.suffix.lower() in ("", ".md", ".txt", ".json", ".rst")
        if name not in public and not notice:
            if path.suffix.lower() in (".md", ".txt", ".rst"):
                check_restriction(name, path.read_text(encoding="utf-8", errors="replace"), review)
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        review_document(name, text, errors, review)
        if notice:
            # A Markdown image or download link is not a credit.
            credits.extend(line for line in text.splitlines() if re.search(
                r"license|licence|original|copyright|public domain|CC0|CC[- ]BY|SPDX|OFL|"
                r"授权|原创|自制|许可|来源|作者|署名|版权", line, re.I))
    uncredited = []
    for path in sorted(images + fonts + audio):
        name = path.relative_to(project).as_posix()
        candidates = [name]
        if path.parent != project:
            candidates.append(path.parent.relative_to(project).as_posix() + "/*")
        reference = re.compile(r"(?<![\w./-])(?:" + "|".join(map(re.escape, candidates)) + r")(?![\w./-])")
        if not any(reference.search(line) for line in credits):
            uncredited.append(name)
    if uncredited:
        examples = ", ".join(uncredited[:3])
        review.append(f"No matching path credits for {len(uncredited)} assets (e.g. {examples}). "
                      "Check uncredited_assets against source records and redistribution scope.")
    return len(images), uncredited


def _audit_ip_and_licenses(
    proj: Path,
    cfg_data: dict,
    tracked_or_visible: list[Path],
    review: list[str],
    *,
    die_fn: Callable[[str], None],
    release_command_fn: Callable[[], list[str]],
    uv_env_fn: Callable[[], dict[str, str]],
) -> tuple[list[Path], list[Path]]:
    font_exts = {".ttf", ".otf", ".ttc", ".woff", ".woff2"}
    audio_exts = {".wav", ".mp3", ".ogg", ".opus", ".flac", ".aac", ".m4a", ".mid", ".midi"}
    font_files = [p for p in tracked_or_visible if p.is_file() and not p.is_symlink() and p.suffix.lower() in font_exts]
    audio_files = [p for p in tracked_or_visible if p.is_file() and not p.is_symlink() and p.suffix.lower() in audio_exts]

    proprietary_font_re = re.compile(
        r"changzhou sinotype|sinotype|apple inc|microsoft corp|monotype|founder|hanyi|dynacomware|"
        r"pingfang|heiti\s*(sc|tc)|stheiti|songti|yahei|simsun|simhei|方正|汉仪|华康|苹方",
        re.I,
    )
    allowed_font_re = re.compile(
        r"open font license|\bofl\b|apache|mit license|dejavu|bitstream|vera|adobe|google|inter|archivo|doto|lxgw|wenkai",
        re.I,
    )
    if font_files:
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
        font_env = uv_env_fn()
        font_env.setdefault("UV_OFFLINE", "1")
        fp_proc = subprocess.run(
            [*release_command_fn(), "-c", inspect_fonts_py, *[str(p) for p in font_files]],
            env=font_env, capture_output=True, text=True,
        )
        if fp_proc.returncode != 0 or not fp_proc.stdout.strip():
            die_fn("Font audit could not run: " + fp_proc.stderr[-500:])
        for rec in json.loads(fp_proc.stdout.strip().splitlines()[-1]):
            rel_f = str(Path(rec["file"]).relative_to(proj))
            if "error" in rec:
                review.append(f"Could not parse font metadata for {rel_f}: {rec['error']}")
                continue
            fam = rec.get("family", "")
            cpr = rec.get("copyright", "")
            lic = rec.get("license", "")
            lurl = rec.get("license_url", "")
            blob = f"{fam} {cpr} {lic} {lurl}"
            if proprietary_font_re.search(blob):
                review.append(
                    f"Check font distribution rights: {rel_f} (family={fam!r}, copyright={cpr[:100]!r}). "
                    "Verify the actual license or replace the font."
                )
            elif not allowed_font_re.search(blob):
                review.append(
                    f"Unclear font license metadata in {rel_f} (family={fam!r}, copyright={cpr[:80]!r}); verify provenance."
                )
            if "reserved font name 'source'" in cpr.lower() and fam.lower().startswith("source "):
                review.append(
                    f"Font {rel_f} retains Reserved Font Name '{fam}'; if subsetted/modified, rename family or use Noto Sans CJK SC."
                )

        font_dirs = {path.parent for path in font_files}
        licenses = [
            p for p in tracked_or_visible
            if not p.is_symlink() and p.is_file() and p.suffix.lower() in ("", ".txt", ".md")
            and re.search(r"(?:^|[._ -])(ofl|license)(?:[._ -]|$)", p.name, re.I)
            and (p.parent in font_dirs or "font" in str(p.relative_to(proj)).lower()
                 or "ofl" in p.name.lower())
        ]
        if not licenses:
            review.append("Bundled font files found, but no OFL/font license text file found in repository.")
        for path in licenses:
            data = path.read_bytes()
            text = " ".join(data.decode("utf-8", errors="replace").upper().split())
            grant = "PERMISSION IS HEREBY GRANTED" in text
            disclaimer = "WITHOUT WARRANTY" in text and "LIABILITY" in text
            if "SIL OPEN FONT LICENSE" in text or "ofl" in path.name.lower():
                recognized = (len(data) >= 2000 and "SIL OPEN FONT LICENSE" in text
                              and "TERMINATION" in text and "DISCLAIMER" in text)
            else:
                recognized = len(data) >= 500 and (
                    ("BITSTREAM" in text and grant and disclaimer)
                    or ("MIT LICENSE" in text and grant and disclaimer)
                    or ("APACHE LICENSE" in text and "END OF TERMS AND CONDITIONS" in text)
                )
            if not recognized:
                review.append(
                    f"Font license file {path.relative_to(proj)} appears truncated or unrecognized "
                    f"({len(data)} bytes). Verify the complete license and required notices."
                )

    copyleft_re = re.compile(r"SPDX-License-Identifier:\s*(GPL|AGPL)|CC-BY-NC|CC-BY-ND", re.I)
    static_lgpl_re = re.compile(r"libusb-1\.0\.a", re.I)
    has_third_party_notice = any(
        (proj / name).is_file() for name in ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.txt", "NOTICE", "NOTICE.md")
    )
    uses_static_libusb = False
    for p in tracked_or_visible:
        if not p.is_file() or p.is_symlink() or p.suffix.lower() in _SKIP_TEXT_EXTS:
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if copyleft_re.search(txt) and p.name not in ("LICENSE", "ideas_release_tool.py", "audit_repo.py"):
            review.append(f"Restrictive/copyleft license tag found in {p.relative_to(proj)} (review compatibility).")
        if static_lgpl_re.search(txt):
            uses_static_libusb = True
    if uses_static_libusb and not has_third_party_notice:
        review.append(
            "Build/packaging scripts statically link LGPL-2.1 libusb-1.0.a, but no THIRD_PARTY_LICENSES.md / NOTICE "
            "file was found to provide the required LGPL-2.1 notice and relinking/source disclosure."
        )

    trademark_re = re.compile(
        r"\b(lego|pokemon|pikachu|nintendo|mario|zelda|disney|pixar|finding[-_ ]?nemo|"
        r"plants[-_ ]?vs[-_ ]?zombies|pvz|qq[-_ ]?pet|travel[-_ ]?frog|minecraft|tetris|"
        r"tamagotchi|hello[-_ ]?kitty|sanrio|star[-_ ]?wars|marvel|ultraman|doraemon|gundam)\b|"
        r"(奥特曼|宝可梦|宠物小精灵|皮卡丘|关都\s*151|马里奥|超级玛丽|塞尔达|哆啦A梦|机器猫|"
        r"高达|火影忍者|海贼王|植物大战僵尸|海绵宝宝|小猪佩奇|凯蒂猫)",
        re.I,
    )
    tm_targets = [proj.name]
    if cfg_data:
        tm_targets.append(cfg_data.get("project", {}).get("title", ""))
    for sample in tm_targets:
        tm_hit = trademark_re.search(sample or "")
        if tm_hit:
            review.append(
                f"Potential third-party name in project name/title "
                f"(matched '{tm_hit.group(0)}'). Verify context and permission before publishing."
            )

    return font_files, audio_files


def _listing_checks(project, config, workspace, covers, media, version, release_command, env):
    """Run the selected Utils policy in its own Python environment."""
    if not config or config.get("project", {}).get("content_type", "software") != "software":
        return None
    try:
        tools = workspace_root(workspace) / "submodule/esp-mosaico-utils/mosaico-tools/tools"
    except ValueError:
        tools = None
    if not tools or not (tools / "mosaico_cli/ideas_listing.py").is_file():
        return {"blockers": ["Listing policy unavailable. Check the final ZIP with current Utils."]}
    script = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from mosaico_cli.ideas_listing import audit_text
from mosaico_cli.ideas_archive import source_path, read_source
website, version = json.load(sys.stdin)
def read(field, limit):
    name = website.get(field)
    if not name:
        return ""
    return read_source(source_path(Path(sys.argv[2]), name), limit).decode("utf-8")
print(json.dumps(audit_text(read("readme", 400000), read("changelog", 40000), version)))
"""
    result = subprocess.run([*release_command(), "-c", script, str(tools), str(project)],
                            input=json.dumps([config.get("website", {}), version]), env=env(),
                            capture_output=True, encoding="utf-8")
    issues = (json.loads(result.stdout) if not result.returncode else
              ["Could not check listing files. Check declared paths and requirements-ideas.txt."])
    if media["unique_native_480x480_count"] < 2:
        issues.append("Include two distinct 480x480 app screenshots in covers or resources")
    if not covers or covers[0].get("kind") != "hero_16_9":
        issues.append("Use a 16:9 first cover")
    return {"blockers": issues}


def run_audit_repo(
    args,
    *,
    die_fn: Callable[[str], None],
    release_command_fn: Callable[[], list[str]],
    uv_env_fn: Callable[[], dict[str, str]],
) -> None:
    """Audit ESP-IDF repository conventions, pure split bilingual READMEs & covers,
    component manifests & C++ headers, Markdown links/anchors, version sync,
    open-source hygiene, IP/license forensics, and optional live URLs."""
    proj = Path(args.project).expanduser().resolve()
    if not proj.is_dir():
        die_fn(f"Project directory not found: {proj}")

    errors: list[str] = []
    warnings: list[str] = []
    review: list[str] = []

    cfg_path = proj / "mosaico-ideas.json"
    cfg_data: dict = {}
    if cfg_path.is_file():
        raw_cfg = cfg_path.read_text(encoding="utf-8", errors="replace")
        if hit := find_leak("mosaico-ideas.json", raw_cfg):
            die_fn(hit)
        try:
            cfg_data = json.loads(raw_cfg)
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in mosaico-ideas.json: {exc}")

    if not isinstance(cfg_data, dict):
        errors.append("Expected an object in mosaico-ideas.json.")
        cfg_data = {}
    for section in ("project", "website", "device"):
        if section in cfg_data and not isinstance(cfg_data[section], dict):
            errors.append(f"Expected an object in {section}.")
            cfg_data[section] = {}
    tracked_or_visible = _list_repo_files(proj)
    for path in tracked_or_visible:
        if hit := find_leak(str(path.relative_to(proj)), ""):
            die_fn(hit)
    source_archives = audit_project_source_archives(
        proj, cfg_data.get("website", {}), errors, warnings, review, workspace=args.workspace
    )
    web_readme_path = _audit_bilingual_docs(proj, cfg_data, errors, warnings)
    warn_title_hygiene(cfg_data.get("project", {}), warnings)
    if web_readme_path is not None and web_readme_path.is_file():
        web_readme_txt = web_readme_path.read_text(encoding="utf-8", errors="replace")
        web_readme_rel = str(web_readme_path.relative_to(proj))
        warn_listing_spec(web_readme_rel, web_readme_txt, warnings)
        warn_source_sharing(
            web_readme_rel,
            cfg_data.get("project", {}),
            cfg_data.get("website", {}),
            web_readme_txt,
            warnings,
            source_archives=source_archives,
        )
        warn_card_summary(web_readme_rel, cfg_data.get("project", {}), web_readme_txt, warnings)
        warn_storefront_content(
            web_readme_rel,
            web_readme_txt,
            cfg_data.get("website", {}),
            args.release_kind,
            warnings,
            skip_image_count_warning=True,
        )
    elif isinstance(cfg_data.get("project"), dict):
        warn_card_summary("website/README.md", cfg_data.get("project", {}), "", warnings)
    ui_i18n = _audit_ui_i18n(proj, warnings)
    component_summary, versions = _audit_components_and_versions(proj, errors, warnings)
    collect_firmware_release(proj, cfg_data, versions, getattr(args, "bundle", None))
    warn_version_prefix(versions, warnings)
    md_files = _audit_markdown_links(proj, tracked_or_visible, errors)
    audit_readme_cli_commands(proj, md_files, args.workspace, errors)
    audit_source_consumer_guidance(
        proj, [proj / "README.md", proj / "README_CN.md"], source_archives, warnings
    )
    _audit_hygiene(proj, tracked_or_visible, errors)
    battery = _audit_battery(proj, tracked_or_visible, review)
    if not any((proj / name).is_file() for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        review.append("No root LICENSE found. Confirm code terms before publishing source. "
                      "Do not assume the project is open source.")
    font_files, audio_files = _audit_ip_and_licenses(
        proj, cfg_data, tracked_or_visible, review,
        die_fn=die_fn,
        release_command_fn=release_command_fn, uv_env_fn=uv_env_fn,
    )

    image_count, uncredited = _audit_sources(proj, tracked_or_visible, cfg_data, font_files, audio_files, errors, review)
    covers = _audit_covers(proj, cfg_data, args.workspace, errors, warnings, release_command_fn, uv_env_fn)
    resources = _audit_resource_images(proj, cfg_data, args.workspace, errors, release_command_fn, uv_env_fn)
    media_summary = summarize_and_warn_media(covers, resources, warnings)

    urls_to_check: set[str] = set()
    url_re = re.compile(r"https?://[^\s\)\]>\"'`]+")
    for doc_path in {proj / "README.md", proj / "README_CN.md", web_readme_path,
                     proj / "website/README.md", proj / "website/readme.md"}:
        if doc_path is not None and doc_path.is_file():
            for m in url_re.finditer(_strip_md_code(doc_path.read_text(encoding="utf-8", errors="replace"))):
                u = m.group(0).rstrip(".,;:")
                if not _is_loopback_url(u):
                    urls_to_check.add(u)

    if cfg_path.is_file() and cfg_data:
        for link in cfg_data.get("project", {}).get("external_links", []):
            if isinstance(link, dict) and isinstance(link.get("url"), str) and not _is_loopback_url(link["url"]):
                urls_to_check.add(link["url"])
        for loc, item in cfg_data.get("device", {}).get("presentations", {}).items():
            if not isinstance(item, dict):
                continue
            if loc.lower() == "en" or loc.lower().startswith("en-"):
                en_name = str(item.get("name") or "")
                en_desc = str(item.get("description") or "")
                if _CJK_RE.search(en_name) or _CJK_RE.search(en_desc):
                    errors.append(
                        f"device.presentations.{loc} contains CJK characters (name={en_name!r}); "
                        "relabeling Chinese as English violates the release protocol. Provide genuine English copy."
                    )
            icon_rel = item.get("icon")
            if icon_rel:
                try:
                    check_source_icon(
                        proj, icon_rel, args.workspace,
                        release_command_fn=release_command_fn, uv_env_fn=uv_env_fn,
                    )
                except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                    errors.append(f"Device source icon for {loc}: {exc}")

    url_results: dict[str, str] = {}
    if args.check_urls:
        for u in sorted(urls_to_check):
            ok_u, detail = _check_http_url(u)
            url_results[u] = detail if ok_u else f"FAIL: {detail}"
            if not ok_u:
                errors.append(f"Unreachable external URL: {u} ({detail})")

    revision = subprocess.run(["git", "-C", str(proj), "rev-parse", "HEAD"], text=True, capture_output=True)
    result = {
        "commit": revision.stdout.strip() if revision.returncode == 0 else None,
        "ok": len(errors) == 0,
        "project": str(proj),
        "versions": versions,
        "markdown_files_checked": len(md_files),
        "components_checked": len(component_summary),
        "components": component_summary,
        "fonts_checked": len(font_files),
        "audio_files_found": len(audio_files),
        "image_files_found": image_count,
        "uncredited_assets": uncredited,
        "covers": covers,
        "resources": resources,
        "media_summary": media_summary,
        "listing": _listing_checks(proj, cfg_data, args.workspace, covers, media_summary,
                                   versions.get(".irisfw release"), release_command_fn, uv_env_fn),
        "source_archives": source_archives,
        "deliverable_status": build_deliverable_status(
            proj,
            release_zip_valid=None,
            source_archives=source_archives,
        ),
        "review": review,
        "ui_i18n": ui_i18n,
        "battery_protection": battery,
        "urls_checked": len(url_results),
        "errors": errors,
        "warnings": warnings,
        "reminders": publication_reminders("audit", args.release_kind, has_cover=bool(covers)),
    }
    if args.check_urls:
        result["url_results"] = url_results
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(2)
