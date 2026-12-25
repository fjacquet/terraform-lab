"""One role runs every containerised application."""

import re

import pytest
import yaml
from aws import ANSIBLE, PASSWORD, play

PRODUCTS = yaml.safe_load((ANSIBLE.parent / "versions.yaml").read_text())["products"]
PLAYBOOKS = {
    path.stem: yaml.safe_load(path.read_text())
    for path in (ANSIBLE / "playbooks").glob("*.yml")
    if "container_apps" in path.read_text()
}
APP = {
    "name": "shop",
    "image": "docker.io/shop:1",
    "after": ["shop-db"],
    "ports": ["80:8080"],
    "env": {"PASSWORD": "{{ demo_password }}", "RATE": "5%"},
    "volumes": ["shop:/data"],
    "command": "serve --all",
}


@pytest.fixture(scope="module")
def unit(tmp_path_factory):
    folder = tmp_path_factory.mktemp("unit")
    template = {
        "src": str(ANSIBLE / "roles/container_apps/templates/container.j2"),
        "dest": str(folder / "out"),
    }
    play(folder, "redis", [{"ansible.builtin.template": template}], vars={"item": APP})
    return (folder / "out").read_text().splitlines()


@pytest.mark.parametrize(
    "line",
    [
        "Image=docker.io/shop:1",
        "ContainerName=shop",
        "After=shop-db.service",
        "PublishPort=80:8080",
        "Volume=shop:/data",
        "Exec=serve --all",
        f'Environment="PASSWORD={PASSWORD}"',
        'Environment="RATE=5%%"',  # systemd reads a single % as a variable
    ],
)
def test_unit_content(unit, line):
    assert line in unit


def test_applications():
    assert set(PLAYBOOKS) >= {"guacamole", "glpi", "vault", "redis"}


@pytest.mark.parametrize("name", PLAYBOOKS)
def test_images_are_pinned_in_versions_yaml(name):
    images = re.findall(r"image: (.+)", (ANSIBLE / f"playbooks/{name}.yml").read_text())
    assert images
    for image in images:
        product = re.search(r"\{\{ products\.(\w+)\.version \}\}", image)
        assert product and product[1] in PRODUCTS


def test_an_application_that_failed_to_start_is_started_by_the_next_build():
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/container_apps/tasks/main.yml").read_text()
    )
    last = tasks[-1]["ansible.builtin.systemd_service"]
    assert last["state"] == "started" and last["daemon_reload"] is True
    assert tasks[-2]["ansible.builtin.meta"] == "flush_handlers"
