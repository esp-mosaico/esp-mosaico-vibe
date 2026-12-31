"""High-confidence text checks. Report locations and categories only."""
from __future__ import annotations

import json
import re
from pathlib import PurePath

_RULES = (
    ("private key", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")),
    ("API key", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{17,}")),
    ("bearer token", re.compile(r"\bBearer[ \t]+(?P<value>[A-Za-z0-9._~+/-]{16,}=*)", re.I)),
    ("credential literal", re.compile(
        r"""(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|mqtt_password|wifi_password)["']?"""
        r"""[ \t]*[:=][ \t]*(?P<quote>["']?)(?P<value>[a-z0-9._~+/=-]{20,})(?=["'\s,;}]|$)"""
    )),
)
_LOCAL = re.compile(r"/Users/|/home/|C:\\Users\\|[a-z0-9.-]+\.espressif\.cn", re.I)
_EXAMPLES = re.compile(
    r"YOUR_(?:OPENAI_)?(?:API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|CLIENT_SECRET|MQTT_PASSWORD|WIFI_PASSWORD)(?:_HERE)?"
    r"|placeholder_replace_with_real_token|x{20,}", re.I
)
_REFERENCE = re.compile(
    r"CONFIG_[A-Z0-9_]+"
    r"|[a-z][a-z0-9_]*_(?:load|get|read)_[a-z0-9_]+"
    r"|[a-z_][a-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\."
    r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|(?:mqtt_|wifi_)?password|token|secret|"
    r"apiKey|accessToken|refreshToken|clientSecret|mqttPassword|wifiPassword)"
)
_CODE_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CODE_STATEMENT_TAIL = re.compile(r"[ \t]*[;,)\]}]")


_CODE_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".js", ".mjs", ".ts", ".py", ".rs", ".go"}


def _matches(text: str, suffix: str = ""):
    for category, pattern in _RULES:
        for hit in pattern.finditer(text):
            value = hit.groupdict().get("value")
            if value and _EXAMPLES.fullmatch(value):
                continue
            # INI comments and YAML separators also look like statement tails.
            # Only source files or explicit member assignments in examples get
            # the bare-identifier exemption. Filenames never get code exemptions.
            if category == "credential literal" and not hit["quote"] and value:
                source = suffix in _CODE_SUFFIXES
                member = hit.start() > 0 and text[hit.start() - 1] == "."
                if (source or suffix == ".md") and _REFERENCE.fullmatch(value):
                    continue
                if (source or (suffix == ".md" and member)) and _CODE_IDENTIFIER.fullmatch(value):
                    if _CODE_STATEMENT_TAIL.match(text, hit.end()):
                        continue
            yield category, hit.start()


def find_leak(name: str, text: str, *, local_paths: bool = False) -> str | None:
    # Check every filename rule before formatting any body finding.
    for category, _ in _matches(name):
        return f"[redacted filename]: possible {category}"
    suffix = PurePath(name).suffix.lower()
    for category, offset in _matches(text, suffix):
        line = text.count("\n", 0, offset) + 1
        return f"{name}:{line}: possible {category}"
    # Inspect decoded JSON before any caller formats titles, paths or warnings.
    # A normalized object no longer has reliable source line numbers.
    if suffix == ".json" and "\\" in text:
        try:
            decoded = json.dumps(json.loads(text.lstrip("\ufeff")), ensure_ascii=False)
        except (ValueError, RecursionError):
            pass  # The owning validator reports malformed JSON.
        else:
            for category, _ in _matches(decoded):
                return f"{name}: possible {category} in decoded JSON"
            if local_paths and _LOCAL.search(decoded):
                return f"{name}: local path or internal hostname in decoded JSON"
    if local_paths and (hit := _LOCAL.search(text)):
        line = text.count("\n", 0, hit.start()) + 1
        return f"{name}:{line}: local path or internal hostname"
    return None
