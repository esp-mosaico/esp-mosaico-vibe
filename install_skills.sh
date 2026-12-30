#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR/.agents/skills"
MASTER_DIR="${HOME}/.agents/skills"
LINK_TARGETS=("${HOME}/.gemini/config/skills" "${HOME}/.claude/skills")

CORE_SKILLS=(
  "mosaico-app-settings"
  "mosaico-idea-review"
  "mosaico-ideas-release"
  "mosaico-demo-port"
  "mosaico-frame-perf"
)
ICON_SKILLS=(
  "mosaico-idea-icons"
)
LEGACY_SKILLS=(
  "mosaico-idea-review-release"
)

MODE=""
REQUESTED=()
LIST_ONLY=0
USE_COPY=0
DRY_RUN=0
FORCE=0
UPDATE=0
CHECK_ONLY=0
CODEX_LEGACY=0

usage() {
  cat <<'EOF'
Usage: ./install_skills.sh [options]

Install, check, or update the optional Vibe application skills for repositories
opened outside the workspace (default: 6 skills including mosaico-idea-icons).

Options:
  --list          List available skills without installing anything
  --skill NAME    Select only named skills (repeatable, replaces the default pack)
  --core-only     Select the 5 core application skills (app-settings, review, ideas-release, demo-port, frame-perf)
  --vibe-only     Select all 6 optional application skills (same as default; kept for compatibility)
  --check         Inspect installed skill status without modifying files (exit 1 if changes needed)
  --update        Update only recorded, unmodified copies. Preserve legacy and edited entries
  --copy          Copy into client skill directories instead of symlinking from ~/.agents/skills
  --codex-legacy  Also link/copy into ~/.codex/skills (for older Codex builds that ignore ~/.agents/skills)
  --force         Overwrite existing skill entries including locally modified ones
  --dry-run       Print planned actions without modifying files
  -h, --help      Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --list) LIST_ONLY=1 ;;
    --skill)
      if [[ $# -lt 2 || ! "$2" =~ ^[a-z0-9][a-z0-9-]*$ || -L "$SRC_DIR/$2" || ! -f "$SRC_DIR/$2/SKILL.md" ]]; then
        echo "Expected a skill name from --list" >&2
        exit 2
      fi
      REQUESTED+=("$2")
      shift
      ;;
    --core-only) MODE="core" ;;
    --vibe-only) MODE="vibe" ;;
    --check) CHECK_ONLY=1 ;;
    --update) UPDATE=1 ;;
    --copy) USE_COPY=1 ;;
    --codex-legacy) CODEX_LEGACY=1 ;;
    --force) FORCE=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [[ $CODEX_LEGACY -eq 1 ]]; then
  LINK_TARGETS+=("${HOME}/.codex/skills")
fi

if [[ $LIST_ONLY -eq 1 ]]; then
  for folder in "$SRC_DIR"/*; do
    if [[ -f "$folder/SKILL.md" && ! -L "$folder" ]]; then
      echo "${folder##*/}"
    fi
  done
  exit 0
fi

if [[ ${#REQUESTED[@]} -gt 0 ]]; then
  if [[ -n "$MODE" ]]; then
    echo "--skill cannot be combined with a pack selector" >&2
    exit 2
  fi
  SELECTED=()
  for name in "${REQUESTED[@]}"; do
    if [[ " ${SELECTED[*]:-} " != *" $name "* ]]; then
      SELECTED+=("$name")
    fi
  done
else
  SELECTED=("${CORE_SKILLS[@]}")
  if [[ "$MODE" != "core" ]]; then
    SELECTED+=("${ICON_SKILLS[@]}")
  fi
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

SOURCE_COMMIT="unknown"
if command -v git >/dev/null 2>&1 && [[ -e "$SCRIPT_DIR/.git" ]]; then
  SOURCE_COMMIT="$(git -C "$SCRIPT_DIR" rev-parse --short HEAD 2>/dev/null || echo unknown)"
fi

run() {
  if [[ $DRY_RUN -eq 1 ]]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

dir_hash() {
  local target="$1"
  if [[ -z "$PYTHON_BIN" ]]; then
    echo ""
    return
  fi
  "$PYTHON_BIN" - "$target" <<'PY'
import hashlib, json, sys
from pathlib import Path

root = Path(sys.argv[1])
if not root.is_dir():
    sys.exit(0)
skip = {".mosaico-source-root", ".mosaico-install.json"}
entries = []
for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(root)
    if "__pycache__" in rel.parts or p.suffix == ".pyc" or p.name in skip:
        continue
    entries.append((rel.as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()))
print(hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest())
PY
}

recorded_hash() {
  local manifest="$1/.mosaico-install.json"
  if [[ -z "$PYTHON_BIN" || ! -f "$manifest" ]]; then
    echo ""
    return
  fi
  "$PYTHON_BIN" - "$manifest" <<'PY'
import json, sys
from pathlib import Path
try:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(data.get("content_hash", ""))
except Exception:
    print("")
PY
}

# Returns one of: not-installed | up-to-date | outdated | modified | legacy
classify_installed() {
  local src="$1" dst="$2" mode="${3:-copy}"
  if [[ -L "$dst" ]]; then
    if [[ "$dst" == "$MASTER_DIR/"* || "$(readlink "$dst")" != "$MASTER_DIR/${src##*/}" ]]; then
      echo legacy
    elif [[ "$mode" == link ]]; then
      echo up-to-date
    else
      echo outdated
    fi
    return
  fi
  if [[ ! -e "$dst" && ! -L "$dst" ]]; then
    echo "not-installed"
    return
  fi
  local src_h cur_h rec_h
  src_h="$(dir_hash "$src")"
  cur_h="$(dir_hash "$dst")"
  rec_h="$(recorded_hash "$dst")"
  if [[ -n "$rec_h" && -n "$cur_h" ]]; then
    if [[ "$cur_h" == "$rec_h" ]]; then
      if [[ "$mode" != copy || "$cur_h" != "$src_h" ]]; then
        echo outdated
      elif [[ "${src##*/}" == mosaico-ideas-release ]] &&
           ! cmp -s "$dst/.mosaico-source-root" <(source_path); then
        echo outdated
      else
        echo up-to-date
      fi
    else
      echo "modified"
    fi
  else
    echo "legacy"
  fi
}

source_path() {
  local source_root="$SCRIPT_DIR"
  # Windows Python needs a native path when the installer runs under Git Bash.
  if command -v cygpath >/dev/null 2>&1; then
    source_root="$(cygpath -m "$source_root")"
  fi
  printf '%s\n' "$source_root"
}

record_source() {
  source_path > "$1/.mosaico-source-root"
}

write_manifest() {
  local name="$1" dst="$2" mode="$3" hash_val="$4"
  if [[ $DRY_RUN -eq 1 ]]; then
    printf '[dry-run] write manifest %q\n' "$dst/.mosaico-install.json"
    return
  fi
  if [[ -n "$PYTHON_BIN" ]]; then
    "$PYTHON_BIN" - "$dst/.mosaico-install.json" "$name" "$SOURCE_COMMIT" "$hash_val" "$mode" <<'PY'
import json, sys
from pathlib import Path
Path(sys.argv[1]).write_text(
    json.dumps(
        {
            "skill": sys.argv[2],
            "source_commit": sys.argv[3],
            "content_hash": sys.argv[4],
            "install_mode": sys.argv[5],
        },
        indent=2,
    ) + "\n",
    encoding="utf-8",
)
PY
  fi
}

copy_skill() {
  local name="$1" dst="$2" mode="$3"
  local src_h
  src_h="$(dir_hash "$SRC_DIR/$name")"
  run cp -R "$SRC_DIR/$name" "$dst"
  if [[ $DRY_RUN -eq 0 ]]; then
    find "$dst" \( -name "__pycache__" -o -name ".pytest_cache" \) -type d -exec rm -rf {} + 2>/dev/null || true
    find "$dst" -name "*.pyc" -type f -delete 2>/dev/null || true
  fi
  if [[ "$name" == "mosaico-ideas-release" ]]; then
    run record_source "$dst"
  fi
  write_manifest "$name" "$dst" "$mode" "$src_h"
}

check_legacy_skills() {
  local found=0
  local root legacy path
  for legacy in "${LEGACY_SKILLS[@]}"; do
    for root in "$MASTER_DIR" "${LINK_TARGETS[@]}"; do
      path="$root/$legacy"
      if [[ -e "$path" || -L "$path" ]]; then
        echo "LEGACY: deprecated skill present at $path (superseded by mosaico-idea-review + mosaico-ideas-release; remove it to avoid stale workflow conflicts)"
        found=1
      fi
    done
  done
  return "$found"
}

UPDATED_COUNT=0
SKIPPED_OUTDATED=0
SKIPPED_MODIFIED=0

install_master() {
  local name="$1"
  local src="$SRC_DIR/$name"
  local dst="$MASTER_DIR/$name"
  if [[ ! -f "$src/SKILL.md" ]]; then
    echo "ERROR: missing $src/SKILL.md" >&2
    exit 1
  fi
  local state
  state="$(classify_installed "$src" "$dst")"
  if [[ $CHECK_ONLY -eq 1 ]]; then
    printf 'CHECK master %-24s %s (%s)\n' "$name" "$state" "$dst"
    [[ "$state" == "up-to-date" ]] && return 0 || return 1
  fi
  run mkdir -p "$MASTER_DIR"
  case "$state" in
    not-installed)
      copy_skill "$name" "$dst" "copy"
      UPDATED_COUNT=$((UPDATED_COUNT + 1))
      if [[ $DRY_RUN -eq 1 ]]; then
        echo "[dry-run] PLAN master (install): $dst"
      else
        echo "OK master (installed): $dst"
      fi
      ;;
    up-to-date)
      if [[ $FORCE -eq 1 ]]; then
        run rm -rf "$dst"
        copy_skill "$name" "$dst" "copy"
        UPDATED_COUNT=$((UPDATED_COUNT + 1))
        if [[ $DRY_RUN -eq 1 ]]; then
          echo "[dry-run] PLAN master (reinstall): $dst"
        else
          echo "OK master (reinstalled): $dst"
        fi
      else
        echo "UP-TO-DATE master: $dst"
      fi
      ;;
    outdated)
      if [[ $FORCE -eq 1 || $UPDATE -eq 1 ]]; then
        run rm -rf "$dst"
        copy_skill "$name" "$dst" "copy"
        UPDATED_COUNT=$((UPDATED_COUNT + 1))
        if [[ $DRY_RUN -eq 1 ]]; then
          echo "[dry-run] PLAN master (update from $state): $dst"
        else
          echo "OK master (updated from $state): $dst"
        fi
      else
        SKIPPED_OUTDATED=$((SKIPPED_OUTDATED + 1))
        echo "OUTDATED master ($state): $dst (re-run with --update to upgrade)"
      fi
      ;;
    modified|legacy)
      if [[ $FORCE -eq 1 ]]; then
        run rm -rf "$dst"
        copy_skill "$name" "$dst" "copy"
        UPDATED_COUNT=$((UPDATED_COUNT + 1))
        if [[ $DRY_RUN -eq 1 ]]; then
          echo "[dry-run] PLAN master (overwrite local edits): $dst"
        else
          echo "OK master (overwrote local edits): $dst"
        fi
      else
        SKIPPED_MODIFIED=$((SKIPPED_MODIFIED + 1))
        echo "PRESERVED master ($state): $dst (back up before using --force)"
      fi
      ;;
  esac
}

attach_target() {
  local target_root="$1"
  local name="$2"
  local src="$SRC_DIR/$name"
  local master="$MASTER_DIR/$name"
  local dst="$target_root/$name"

  local state mode=link
  if [[ $USE_COPY -eq 1 ]]; then mode=copy; fi
  state="$(classify_installed "$src" "$dst" "$mode")"
  if [[ $CHECK_ONLY -eq 1 ]]; then
    printf 'CHECK target %-24s %s (%s)\n' "$name" "$state" "$dst"
    [[ "$state" == "up-to-date" ]] && return 0 || return 1
  fi

  run mkdir -p "$target_root"
  if [[ -e "$dst" || -L "$dst" ]]; then
    case "$state" in
      up-to-date)
        if [[ $FORCE -eq 0 ]]; then
          echo "UP-TO-DATE target: $dst"
          return
        fi
        ;;
      outdated)
        if [[ $FORCE -eq 0 && $UPDATE -eq 0 ]]; then
          SKIPPED_OUTDATED=$((SKIPPED_OUTDATED + 1))
          echo "OUTDATED target ($state): $dst (re-run with --update to upgrade)"
          return
        fi
        ;;
      modified|legacy)
        if [[ $FORCE -eq 0 ]]; then
          SKIPPED_MODIFIED=$((SKIPPED_MODIFIED + 1))
          echo "PRESERVED target ($state): $dst (back up before using --force)"
          return
        fi
        ;;
    esac
    run rm -rf "$dst"
  fi
  if [[ $USE_COPY -eq 1 ]]; then
    copy_skill "$name" "$dst" "copy"
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "[dry-run] PLAN copy: $dst"
    else
      echo "OK copy: $dst"
    fi
  else
    run ln -s "$master" "$dst"
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "[dry-run] PLAN link: $dst -> $master"
    else
      echo "OK link: $dst -> $master"
    fi
  fi
}

for name in "${SELECTED[@]}"; do
  [[ -f "$SRC_DIR/$name/SKILL.md" ]] || { echo "Missing Skill: $name" >&2; exit 1; }
done

CHECK_RC=0
for name in "${SELECTED[@]}"; do
  if [[ $CHECK_ONLY -eq 1 ]]; then
    install_master "$name" || CHECK_RC=1
    for target in "${LINK_TARGETS[@]}"; do
      attach_target "$target" "$name" || CHECK_RC=1
    done
  else
    install_master "$name"
    for target in "${LINK_TARGETS[@]}"; do
      attach_target "$target" "$name"
    done
  fi
done

LEGACY_FOUND=0
check_legacy_skills || LEGACY_FOUND=1

if [[ $CHECK_ONLY -eq 1 ]]; then
  if [[ $CHECK_RC -ne 0 || $LEGACY_FOUND -ne 0 ]]; then
    exit 1
  fi
  echo "All ${#SELECTED[@]} skill(s) up to date."
  exit 0
fi

if [[ $DRY_RUN -eq 1 ]]; then
  echo "Dry-run complete (${#SELECTED[@]} skill(s); planned=${UPDATED_COUNT}, outdated_skipped=${SKIPPED_OUTDATED}, modified_kept=${SKIPPED_MODIFIED}; no files were modified)."
else
  echo "Done (${#SELECTED[@]} skill(s); updated=${UPDATED_COUNT}, outdated_skipped=${SKIPPED_OUTDATED}, modified_kept=${SKIPPED_MODIFIED}). Start a new session in Antigravity / Claude Code / Codex / Cursor to pick them up."
fi
