"""The generated pages say what the catalogue says."""

import runpy
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ROLES = yaml.safe_load((ROOT / "catalogue.yaml").read_text())["roles"]
PAGES = runpy.run_path(str(ROOT / "scripts/generate_docs.py"))["pages"](ROOT)


@pytest.fixture
def generated():
    return PAGES["roles.md"]


def line(page, role):
    return next(line for line in page.splitlines() if line.startswith(f"| `{role}` "))


@pytest.mark.parametrize("name", PAGES)
def test_page_is_up_to_date(name):
    assert (ROOT / "docs" / name).read_text() == PAGES[name]


def test_one_row_per_role(generated):
    assert generated.count("\n| `") == len(ROLES)


def test_row_content(generated):
    assert "| dc, guacamole |" in line(generated, "dhcp")
    assert "ready" in line(generated, "dc")


@pytest.mark.parametrize("role", ["da", "wds", "wsus"])
def test_deprecated_by_microsoft(generated, role):
    assert "deprecated by Microsoft" in line(generated, role)


def test_firewall_page_explains_backup():
    page = PAGES["firewall.md"]
    assert (
        "| `simpana-client` | `simpana` | tcp/8403 | [Commvault data and control]"
        in page
    )
    assert "| `nbu` | `nbu-client` | tcp/1556 | [NetBackup services, both ways]" in page


def test_index_has_one_short_line_per_use_case():
    rows = [r for r in PAGES["use-cases/README.md"].splitlines() if r.startswith("| [")]
    assert len(rows) == len(list((ROOT / "docs/use-cases").glob("*.md"))) - 1
    assert all(row.count("|") == 4 and len(row) < 330 for row in rows)
