"""Every web page of a demo is reached through Traefik, with a Let's Encrypt certificate."""

import pytest
import yaml
from aws import ANSIBLE, play

ROLE = ANSIBLE / "roles/traefik"
DOMAIN = "198-51-100-9.sslip.io"
PAGES = [
    {"name": "guacamole", "host": f"guacamole.{DOMAIN}", "url": "http://127.0.0.1:8080"},
    {"name": "wac", "host": f"wac.{DOMAIN}", "url": "https://10.0.51.20:443"},
]  # fmt: skip


def render(folder, name, **extra):
    task = {"src": str(ROLE / f"templates/{name}.j2"), "dest": str(folder / "out")}
    defaults = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
    values = defaults | {"traefik_pages": PAGES} | extra
    play(folder, "guacamole", [{"ansible.builtin.template": task}], vars=values)
    return yaml.safe_load((folder / "out").read_text())


@pytest.fixture(scope="module")
def dynamic(tmp_path_factory):
    return render(tmp_path_factory.mktemp("dynamic"), "dynamic.yml")["http"]


def test_one_route_per_page(dynamic):
    routers = dynamic["routers"].values()
    assert {r["rule"] for r in routers} == {f"Host(`{p['host']}`)" for p in PAGES}
    assert all(r["tls"] == {"certResolver": "letsencrypt"} for r in routers)
    assert all(r["entryPoints"] == ["websecure"] for r in routers)


def test_pages_lead_to_their_server(dynamic):
    urls = {
        name: service["loadBalancer"]["servers"][0]["url"]
        for name, service in dynamic["services"].items()
    }
    assert urls == {page["name"]: page["url"] for page in PAGES}


def test_self_signed_servers_behind_the_entrance_are_accepted(dynamic):
    assert dynamic["serversTransports"]["inside"] == {"insecureSkipVerify": True}
    assert dynamic["services"]["wac"]["loadBalancer"]["serversTransport"] == "inside"


@pytest.mark.parametrize(
    ("staging", "server"),
    [
        (False, "https://acme-v02.api.letsencrypt.org/directory"),
        (True, "https://acme-staging-v02.api.letsencrypt.org/directory"),
    ],
)
def test_certificates_are_real_unless_asked(tmp_path, staging, server):
    static = render(tmp_path, "traefik.yml", letsencrypt_staging=staging)
    acme = static["certificatesResolvers"]["letsencrypt"]["acme"]
    assert acme["caServer"] == server


def test_guacamole_is_not_published_beside_the_entrance():
    assert '"127.0.0.1:8080:8080"' in (ANSIBLE / "playbooks/guacamole.yml").read_text()
