#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR/.agents/skills"
MASTER_DIR="${HOME}/.agents/skills"
LINK_TARGETS=("${HOME}/.gemini/config/skills" "${HOME}/.claude/skills")

CORE_SKILLS=(
  "mosaico-idea-review"
  "mosaico-ideas-release"
  "mosaico-demo-port"
  "mosaico-frame-perf"
)
ICON_SKILLS=(
  "mosaico-idea-icons"
)

MODE="all"
USE_COPY=0
DRY_RUN=0
FORCE=0
CODEX_LEGACY=0

usage() {
  cat <<'EOF'
Usage: ./install_skills.sh [options]

Options:
  --core-only     Install the 4 core Vibe skills (review, ideas-release, demo-port, frame-perf)
  --vibe-only     Install the 5 Vibe Idea skills (core 4 + mosaico-idea-icons)
  --copy          Copy into client skill directories instead of symlinking from ~/.agents/skills
  --codex-legacy  Also link/copy into ~/.codex/skills (for older Codex builds that ignore ~/.agents/skills)
  --force         Overwrite existing skill entries of the same name
  --dry-run       Print planned actions without modifying files
  -h, --help      Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --core-only) MODE="core" ;;
    --vibe-only) MODE="vibe" ;;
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

SELECTED=("${CORE_SKILLS[@]}")
if [[ "$MODE" == "vibe" || "$MODE" == "all" ]]; then
  SELECTED+=("${ICON_SKILLS[@]}")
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

record_source() {
  local source_root="$SCRIPT_DIR"
  # Windows Python needs a native path when the installer runs under Git Bash.
  if command -v cygpath >/dev/null 2>&1; then
    source_root="$(cygpath -m "$source_root")"
  fi
  printf '%s\n' "$source_root" > "$1/.mosaico-source-root"
}

copy_skill() {
  local name="$1" dst="$2"
  run cp -R "$SRC_DIR/$name" "$dst"
  if [[ "$name" == "mosaico-idea-review" || "$name" == "mosaico-ideas-release" ]]; then
    run record_source "$dst"
  fi
}

install_master() {
  local name="$1"
  local src="$SRC_DIR/$name"
  local dst="$MASTER_DIR/$name"
  if [[ ! -f "$src/SKILL.md" ]]; then
    echo "ERROR: missing $src/SKILL.md" >&2
    exit 1
  fi
  run mkdir -p "$MASTER_DIR"
  if [[ -e "$dst" || -L "$dst" ]]; then
    if [[ $FORCE -eq 0 ]]; then
      echo "SKIP master (exists): $dst"
      return
    fi
    run rm -rf "$dst"
  fi
  copy_skill "$name" "$dst"
  echo "OK master: $dst"
}

attach_target() {
  local target_root="$1"
  local name="$2"
  local master="$MASTER_DIR/$name"
  local dst="$target_root/$name"
  run mkdir -p "$target_root"
  if [[ -e "$dst" || -L "$dst" ]]; then
    if [[ $FORCE -eq 0 ]]; then
      echo "SKIP target (exists): $dst"
      return
    fi
    run rm -rf "$dst"
  fi
  if [[ $USE_COPY -eq 1 ]]; then
    copy_skill "$name" "$dst"
    echo "OK copy: $dst"
  else
    run ln -s "$master" "$dst"
    echo "OK link: $dst -> $master"
  fi
}

for name in "${SELECTED[@]}"; do
  [[ -f "$SRC_DIR/$name/SKILL.md" ]] || { echo "Missing Skill: $name" >&2; exit 1; }
done

for name in "${SELECTED[@]}"; do
  install_master "$name"
  for target in "${LINK_TARGETS[@]}"; do
    attach_target "$target" "$name"
  done
done

echo "Done (${#SELECTED[@]} skill(s)). Start a new session in Antigravity / Claude Code / Codex / Cursor to pick them up."
