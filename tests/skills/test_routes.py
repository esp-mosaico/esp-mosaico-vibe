"""Static checks for route coverage and workspace navigation."""
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SKILLS = ROOT / ".agents/skills"


def test_route_case_coverage():
    cases = yaml.safe_load(Path(__file__).with_name("routing.yaml").read_text())
    rules = (ROOT / "AGENTS.md").read_text()
    routes = set(re.findall(r"\]\(\.agents/skills/([^/]+)/SKILL.md\)", rules))
    assert {case["primary"] for case in cases} == routes
    assert len({case["prompt"] for case in cases}) == len(cases)
    for case in cases:
        assert case["prompt"] and case["avoid"]
        assert set(case.get("also", [])) <= routes
        source = (SKILLS / case["primary"] / "SKILL.md").read_text()
        metadata = yaml.safe_load(source.split("---", 2)[1])
        assert case["trigger"].casefold() in metadata["description"].casefold(), case
        if "guide" in case:
            name = case["guide"] + ".md"
            assert (DOCS / name).is_file()
            assert f"]({name})" in (DOCS / "README.md").read_text()


def test_quick_starts_link_each_other_and_the_guide_index():
    for page, partner in (("README.md", "README_CN.md"), ("README_CN.md", "README.md")):
        text = (ROOT / page).read_text()
        assert f"]({partner})" in text
        assert "](docs/README.md)" in text


def heading_ids(text):
    for title in re.findall(r"^#{1,6}\s+(.+)$", text, re.M):
        yield re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def test_workspace_document_links():
    tracked = subprocess.check_output(
        ["git", "ls-files", "CONTRIBUTING.md", "docs/*.md", ".agents/skills/*/SKILL.md",
         ".agents/skills/*/references/*.md"], cwd=ROOT, text=True
    ).splitlines()
    for name in tracked + ["README.md", "README_CN.md", "AGENTS.md", "projects/AGENTS.md"]:
        if name.startswith("docs/templates/"):
            continue  # Application-relative placeholders.
        path = ROOT / name
        if name.startswith("docs/"):
            assert "](../submodule/" not in path.read_text(), name
            for ref in re.findall(r"`(submodule/[\w./-]+)`", path.read_text()):
                assert (ROOT / ref).exists(), (name, ref)
        assert "esp-mosaico-utils/blob/main/" not in path.read_text(), name
        prose = re.sub(r"```.*?```|`[^`\n]*`", "", path.read_text(), flags=re.S)
        for url in re.findall(r"\]\(([^)\s]+)\)", prose):
            if url.startswith(("http:", "https:", "mailto:")):
                continue
            local, _, anchor = url.partition("#")
            target = (path.parent / local).resolve() if local else path
            assert target.is_relative_to(ROOT), (name, url)
            assert target.exists(), (name, url)
            if anchor and target.is_relative_to(DOCS) and target.suffix == ".md":
                assert anchor in set(heading_ids(target.read_text())), (name, url)


def test_all_guides_are_discoverable_from_the_index():
    index = DOCS / "README.md"
    links = index.read_text()
    for page in DOCS.glob("*.md"):
        if page != index:
            assert f"]({page.name})" in links, page


def test_release_examples_stop_at_local_preview():
    text = (DOCS / "ideas-release.md").read_text()
    commands = re.findall(r"^python3? .+$", text, re.M)
    previews = [line for line in commands if " upload " in line]
    assert previews and all(" --preview" in line and " --yes" not in line for line in previews)
    assert text.index("project validate") < text.index(previews[0])
    for line in previews:
        assert (ROOT / line.split()[1]).is_file()


def test_settings_checklist_is_reachable_from_design_and_review():
    # Check the guidance entry points. Client behavior and renders need separate tests.
    assert "settings-screen-checklist" in set(heading_ids((DOCS / "vibe-settings.md").read_text()))
    assert "vibe-settings.md#settings-screen-checklist" in (DOCS / "development-workflow.md").read_text()
    ref = "docs/vibe-settings.md#settings-screen-checklist"
    for rule in (ROOT / "AGENTS.md", ROOT / "projects/AGENTS.md"):
        assert ref in rule.read_text(), rule
    for skill in ("ui", "game-development", "demo-port", "app-settings", "idea-review"):
        path = SKILLS / f"mosaico-{skill}" / "SKILL.md"
        assert ref in path.read_text(), path


def test_read_only_settings_review_has_no_required_companion():
    cases = yaml.safe_load(Path(__file__).with_name("routing.yaml").read_text())
    reviews = [case for case in cases if case["primary"] == "mosaico-idea-review"
               and case.get("guide") == "vibe-settings"]
    assert {case["trigger"] for case in reviews} >= {"验收", "密钥泄漏"}
    assert all(not case.get("also") for case in reviews)
