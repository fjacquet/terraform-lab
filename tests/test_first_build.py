"""Defects an independent review found by reading, before the first real build. Each would have stopped a demo."""

import re

import pytest
import yaml
from aws import ANSIBLE


def text(path):
    return (ANSIBLE / path).read_text()


def test_schema_changes_run_as_domain_administrator():
    tasks = yaml.safe_load(text("roles/win_domain_pdc/tasks/main.yml"))
    needs_admin = [
        t
        for t in tasks
        if re.search("Update-LapsADSchema|Enable-ADOptionalFeature", str(t))
    ]
    assert len(needs_admin) == 2 and all(t.get("become") for t in needs_admin)
    # That account does not exist before the forest does.
    assert "become" not in next(t for t in tasks if "microsoft.ad.domain" in t)


def test_installer_is_not_requested_again_when_present():
    # The link is signed for GET; win_get_url asks HEAD first when the file exists, and S3 refuses.
    tasks = yaml.safe_load(text("roles/installers/tasks/main.yml"))
    download = next(t for t in tasks if "ansible.windows.win_get_url" in t)
    assert "stat.exists" in str(download["when"])


def test_exchange_prerequisites():
    book = text("playbooks/exchange.yml")
    assert "Server-Media-Foundation" in book
    assert re.search(r"win_stat:\n\s+path: .*UCMARedist", book)


def test_cluster_address_and_shares():
    assert "-ManagementPointNetworkType Distributed" in text("playbooks/sofs.yml")
    assert "'sofs' in group_names" in text("roles/win_server/defaults/main.yml")


def test_directaccess_keeps_the_windows_firewall():
    assert "'da' in group_names" in text("roles/win_server/defaults/main.yml")


def test_wsus_reads_the_catalogue_before_choosing_products():
    book = text("playbooks/wsus.yml")
    assert "[UpdateServices-Services, UpdateServices-WidDB]" in book
    assert "StartSynchronizationForCategoryOnly" in book
    assert book.index("StartSynchronizationForCategoryOnly") < book.index(
        "Get-WsusProduct"
    )


def test_wds_answers_clients_even_after_a_first_start():
    play = yaml.safe_load(text("playbooks/wds.yml"))[0]
    answer = next(t for t in play["tasks"] if "/AnswerClients" in str(t))
    assert "creates" not in str(answer)


@pytest.mark.parametrize("name", ["pki-rca", "pki-ica"])
def test_authority_is_configured_unless_one_is_active(name):
    # The key itself may already exist once the Windows feature is installed.
    assert "-Name Active" in text(f"playbooks/{name}.yml")
