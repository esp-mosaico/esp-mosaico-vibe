# Install Mosaico Ideas Release

Keep the full `mosaico-ideas-release/` directory with its `SKILL.md`, `scripts/`, and `references/`. It uses the Agent Skills format. The release helper runs from a terminal and supports a Vibe checkout in a separate location from the application.

## Local discovery

| Client | User skill directory | Explicit invocation |
| --- | --- | --- |
| Google Antigravity | `~/.gemini/config/skills/` | `/mosaico-ideas-release` |
| Claude Code | `~/.claude/skills/` | `/mosaico-ideas-release` |
| Codex | `~/.agents/skills/` | `$mosaico-ideas-release` or the skills picker |
| Cursor | `~/.agents/skills/` or `~/.cursor/skills/` | `/mosaico-ideas-release` in Agent |

For local macOS and Linux use, keep the master in `~/.agents/skills/mosaico-ideas-release/` for Codex and Cursor. Link the same folder from the Antigravity and Claude Code directories. Run these commands after putting the master in place. Existing entries are preserved.

```sh
source_skill="$HOME/.agents/skills/mosaico-ideas-release"
test -f "$source_skill/SKILL.md" || exit 1
for skill_dir in "$HOME/.gemini/config/skills" "$HOME/.claude/skills"; do
  mkdir -p "$skill_dir"
  entry="$skill_dir/mosaico-ideas-release"
  if [ ! -e "$entry" ] && [ ! -L "$entry" ]; then
    ln -s "$source_skill" "$entry"
  fi
done
```

A directory copy works when symlinks are unavailable. On Windows PowerShell, copy the folder directly instead of using `ln -s` (`install_skills.sh --copy` requires Git Bash or WSL):

```powershell
$sourceSkill = Join-Path $HOME ".agents\skills\mosaico-ideas-release"
if (-not (Test-Path (Join-Path $sourceSkill "SKILL.md"))) { exit 1 }
foreach ($skillDir in @(
  (Join-Path $HOME ".gemini\config\skills"),
  (Join-Path $HOME ".claude\skills")
)) {
  New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
  $entry = Join-Path $skillDir "mosaico-ideas-release"
  if (-not (Test-Path $entry)) {
    Copy-Item -Recurse -Path $sourceSkill -Destination $entry
  }
}
```

Open a fresh session and confirm the skill appears in the host's skill list or slash-command picker. For a repository-local installation use its `.agents/skills/` for Antigravity, Codex, and Cursor, and `.claude/skills/` for Claude Code. For remote sessions install the skill on the worker, add it to the repository using the client's supported path, or import the folder through the client's skill settings.

[Antigravity skill locations](https://antigravity.google/docs/skills/) · [Claude Code skill locations](https://code.claude.com/docs/en/skills) · [Codex skill locations](https://developers.openai.com/codex/skills) · [Cursor Agent Skills](https://cursor.com/docs/skills)

## First run

Install Python 3.10 or newer and `uv`. Use an ESP-Mosaico Vibe workspace with initialized utilities and a compatible release CLI. Run `detect-cli` and then `inspect-fw` as shown in the [release workflow](release-workflow.md). Packaging works locally. Cloud steps require the corresponding site account and browser or supported CLI.
