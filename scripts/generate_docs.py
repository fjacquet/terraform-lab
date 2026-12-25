"""Write the generated pages of docs/ from catalogue.yaml, ports.yaml and the use cases: uv run scripts/generate_docs.py"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
# Announced by Microsoft; still installed because demos show migrations away from them.
DEPRECATED = ("da", "wds", "wsus")
ROLES_HEADER = """# Roles

Generated from `catalogue.yaml` by `uv run scripts/generate_docs.py`. Do not edit.

- **Comes with**: roles added automatically.
- **Status**: *ready* means the installation is written and passes the offline checks. No role was verified on AWS yet.

| Role | System | Type | Comes with | Status |
|---|---|---|---|---|"""


FIREWALL_HEADER = """# Firewall

Generated from `catalogue.yaml` and `ports.yaml` by `uv run scripts/generate_docs.py`. Do not edit.

A server gets the rules of its kind and those of its role. A rule exists only when both sides are in the demo.
Sources: `me` is `allowed_ips`, `world` everyone, `vpc` the demo network, any other name a role or a kind of server.
Everything may go out: installations download a lot.
"""

USE_CASES_HEADER = """# Use cases

Generated from the pages of this folder by `uv run scripts/generate_docs.py`. Do not edit.

Every page has the same sections: what it shows, the settings to copy, the pieces, how to open it, exercises from the
simplest to the hardest, how to operate it, a reference, the points to verify and the limits. The accounts are the same
everywhere, see [accounts](../accounts.md).

| Use case | Roles | What it shows |
|---|---|---|"""


def needs(roles: dict, role: str) -> tuple[str, ...]:
    """Every role that comes along, nearest first."""
    direct = roles[role].get("needs", [])
    return tuple(
        dict.fromkeys(
            [*direct, *(far for near in direct for far in needs(roles, near))]
        )
    )


def status(role: str, entry: dict, ansible: Path) -> str:
    playbook = ansible / entry.get("playbook", f"playbooks/{role}.yml")
    ready = "ready" if playbook.is_file() else "not upgraded yet"
    return ", ".join(
        [
            ready,
            *(["needs a vendor file"] if entry.get("installer") else []),
            *(["deprecated by Microsoft"] if role in DEPRECATED else []),
        ]
    )


def row(roles: dict, role: str, ansible: Path) -> str:
    entry = roles[role]
    cells = (
        f"`{role}`",
        entry["image"],
        entry.get("size", "t3.medium"),
        ", ".join(needs(roles, role)) or "-",
        status(role, entry, ansible),
    )
    return f"| {' | '.join(cells)} |"


def flows(rules: dict[str, dict], reasons: dict) -> list[str]:
    """One line per opened port: to, from, port, reason."""
    return [
        f"| `{target}` | `{source}` | {item} | [{reasons[item]['what']}]({reasons[item]['source']}) |"
        for target, sources in rules.items()
        for source, items in sources.items()
        for item in items
        if item != "all"
    ]


def covered(page: str) -> list[str]:
    """The roles a use case is about, from its first line: <!-- roles: a, b -->."""
    found = re.match(r"<!-- roles: ?(.*?) ?-->", page)
    return [r for r in re.split(r", ?", found[1]) if r] if found else []


def facts(names: list[str], roles: dict, ansible: Path) -> str:
    """What the catalogue knows about the roles of a page."""
    table = [
        "| Role | System | Type | System disk | Other disks | Comes with | Playbook |",
        "|---|---|---|---|---|---|---|",
        *(
            f"| `{r}` | {e['image']} | {e.get('size', 't3.medium')} | {e.get('root_gb', 50)} GB | "
            f"{', '.join(f'{d} {gb} GB' for d, gb in e.get('disks', {}).items()) or '-'} | "
            f"{', '.join(needs(roles, r)) or '-'} | `ansible/{e.get('playbook', f'playbooks/{r}.yml')}` |"
            for r, e in ((name, roles[name]) for name in names)
        ),
    ]
    return "\n".join(table)


def with_facts(page: str, roles: dict, ansible: Path) -> str:
    return re.sub(
        r"<!-- facts -->.*?<!-- /facts -->",
        lambda _: (
            f"<!-- facts -->\n{facts(covered(page), roles, ansible)}\n<!-- /facts -->"
        ),
        page,
        flags=re.DOTALL,
    )


def summary(page: str) -> str:
    """First sentence of what a use case shows."""
    paragraph = page.split("## What it shows")[1].strip().split("\n\n")[0]
    return paragraph.replace("**", "").split(". ")[0].rstrip(".")


def index(cases: dict[str, str]) -> str:
    """The list of use cases: title and first sentence of each page."""
    rows = (
        f"| [{re.search(r'^# (.+)$', page, re.MULTILINE)[1]}]({name}.md) | "
        f"{', '.join(f'`{r}`' for r in covered(page)) or '-'} | "
        f"{summary(page)} |"
        for name, page in sorted(cases.items())
    )
    return "\n".join([USE_CASES_HEADER, *rows, ""])


def pages(root: Path) -> dict[str, str]:
    """File name in docs/ to content."""
    catalogue = yaml.safe_load((root / "catalogue.yaml").read_text())
    known = yaml.safe_load((root / "ports.yaml").read_text())
    roles = catalogue["roles"]
    folder = root / "docs/use-cases"
    cases = {
        p.stem: with_facts(p.read_text(), roles, root / "ansible")
        for p in folder.glob("*.md")
        if p.stem != "README"
    }
    table = "| To | From | Port | Why |\n|---|---|---|---|"
    return {
        **{f"use-cases/{name}.md": page for name, page in cases.items()},
        "use-cases/README.md": index(cases),
        # The home page of the site is the README, seen from docs/.
        "index.md": (root / "README.md")
        .read_text()
        .replace("](docs/", "](")
        .replace(
            "](LICENSE)",
            "](https://github.com/fjacquet/terraform-lab/blob/master/LICENSE)",
        ),
        "roles.md": "\n".join(
            [
                ROLES_HEADER,
                *(row(roles, r, root / "ansible") for r in sorted(roles)),
                "",
            ]
        ),
        "firewall.md": "\n".join(
            [
                FIREWALL_HEADER,
                "## Rules every server of a kind gets\n",
                table,
                *flows(catalogue["shared_firewalls"], known["ports"]),
                "\n## Rules of each role\n",
                table,
                *flows(
                    {r: roles[r].get("ports", {}) for r in sorted(roles)},
                    known["ports"],
                ),
                "\n## Pairs where every port is open\n",
                "| To | From | Why |\n|---|---|---|",
                *(
                    f"| `{e['to']}` | `{e['from']}` | [{e['why']}]({e['source']}) |"
                    for e in known["everything"]
                ),
                "",
            ]
        ),
    }


if __name__ == "__main__":
    for name, content in pages(ROOT).items():
        (ROOT / "docs" / name).write_text(content)
