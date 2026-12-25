"""Static checks for route coverage and bilingual workspace navigation."""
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
            for suffix in (".md", "_CN.md"):
                name = case["guide"] + suffix
                assert (DOCS / name).is_file()
                assert f"]({name})" in (DOCS / ("README" + suffix)).read_text()


def test_bilingual_navigation():
    for page in DOCS.glob("*.md"):
        if page.stem.endswith("_CN"):
            continue
        partner = page.with_name(page.stem + "_CN.md")
        assert partner.is_file(), page
        assert f"]({partner.name})" in page.read_text(), page
        assert f"]({page.name})" in partner.read_text(), partner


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


def test_all_guides_are_discoverable_from_their_language_index():
    for page in DOCS.glob("*.md"):
        index = DOCS / ("README_CN.md" if page.stem.endswith("_CN") else "README.md")
        if page != index:
            assert f"]({page.name})" in index.read_text(), page
    en, cn = ((DOCS / name).read_text() for name in ("README.md", "README_CN.md"))
    assert set(re.findall(r"https://github.com/[^)]+", en)) == set(re.findall(r"https://github.com/[^)]+", cn))


def test_release_examples_stop_at_local_preview():
    for guide in ("ideas-release.md", "ideas-release_CN.md"):
        text = (DOCS / guide).read_text()
        commands = re.findall(r"^python3? .+$", text, re.M)
        previews = [line for line in commands if " upload " in line]
        assert previews and all(" --preview" in line and " --yes" not in line for line in previews)
        assert text.index("project validate") < text.index(previews[0])
        for line in previews:
            assert (ROOT / line.split()[1]).is_file()
