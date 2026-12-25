"""Every use case is documented to the same standard, the one HPC set."""

import re
import runpy
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs/use-cases"
ROLES = yaml.safe_load((ROOT / "catalogue.yaml").read_text())["roles"]
PAGES = {
    path.stem: path.read_text() for path in FOLDER.glob("*.md") if path.stem != "README"
}
SECTIONS = [
    "What it shows", "Settings", "The pieces", "Open it", "Exercises",
    "Operate it", "Reference", "Points to verify", "Limits",
]  # fmt: skip
covered = runpy.run_path(str(ROOT / "scripts/generate_docs.py")).get("covered")


def section(page: str, name: str) -> str:
    return PAGES[page].split(f"\n## {name}\n")[1].split("\n## ")[0]


def test_every_role_has_one_page():
    documented = sorted(role for page in PAGES.values() for role in covered(page))
    assert documented == sorted(ROLES)


@pytest.mark.parametrize("page", PAGES)
def test_page_meets_the_standard(page):
    assert re.findall(r"^## (.+)$", PAGES[page], re.MULTILINE) == SECTIONS
    # At least three exercises, each with something to type or to click.
    assert (
        len(re.findall(r"^### \d+\. ", section(page, "Exercises"), re.MULTILINE)) >= 3
    )
    # A table of checks somebody can replay.
    assert section(page, "Points to verify").count("\n| ") >= 4
    assert "```hcl" in section(page, "Settings")
    assert "| Piece | Where | Role |" in section(page, "The pieces")


def links(text: str) -> list[str]:
    return [
        link
        for link in re.findall(r"\]\(([^)\s]+)\)", text)
        if not link.startswith(("http", "mailto"))
    ]


def anchors(text: str) -> set[str]:
    titles = re.findall(
        r"^#+ (.+)$", re.sub(r"```.*?```", "", text, flags=re.DOTALL), re.MULTILINE
    )
    return {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titles}


@pytest.mark.parametrize(
    "path",
    [
        *ROOT.glob("*.md"),
        *(
            p
            for p in (ROOT / "docs").rglob("*.md")
            if not {"superpowers", "archive"} & set(p.parts)
        ),
    ],
    ids=lambda p: str(p.relative_to(ROOT)),
)
def test_links_lead_somewhere(path):
    for link in links(path.read_text()):
        name, _, anchor = link.partition("#")
        target = (path.parent / name).resolve() if name else path
        assert target.exists(), link
        assert not anchor or anchor in anchors(target.read_text()), link


def test_every_page_is_in_the_menu_of_the_site():
    menu = set(
        re.findall(r": ([\w/-]+\.md)$", (ROOT / "mkdocs.yml").read_text(), re.MULTILINE)
    )
    pages = {
        str(p.relative_to(ROOT / "docs"))
        for p in (ROOT / "docs").rglob("*.md")
        if not {"superpowers", "archive"} & set(p.parts)
    }
    assert menu == pages
