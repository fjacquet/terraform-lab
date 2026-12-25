"""Every variable a playbook, role or template reads is defined somewhere. An undefined one stops a build halfway."""

import re

import jinja2
import pytest
import yaml
from aws import ANSIBLE, HOSTS, INVENTORY, tasks_in
from jinja2 import meta, nodes

ROOT = ANSIBLE.parent
SOURCES = sorted(
    path
    for path in ANSIBLE.rglob("*")
    if path.suffix in {".yml", ".j2"}
    and not {"collections", "files", ".ansible"} & set(path.relative_to(ANSIBLE).parts)
    and path.name != "vault.yml"
)
DOCUMENTS = {
    path: yaml.safe_load(path.read_text())
    for path in [*SOURCES, ROOT / "versions.yaml"]
    if path.suffix != ".j2"
}
# Keywords that hold an expression without {{ }}.
EXPRESSIONS = ("when", "until", "failed_when", "changed_when", "that")
ANSIBLE_OWN = {
    "ansible_check_mode", "ansible_config_file", "ansible_facts", "ansible_managed", "group_names", "groups",
    "hostvars", "inventory_dir", "inventory_hostname", "item", "lookup", "now", "omit", "play_hosts", "playbook_dir",
    "query", "role_path",
}  # fmt: skip
# Given on the command line by the demo command.
COMMAND = {"tunnel_port", "reinstall"}

# Read only by a task that first looks whether it is defined.
OPTIONAL = {"nfs_rdma_slot_table_entries"}


def as_list(value):
    return value if isinstance(value, list) else [value]


def names_defined():
    mappings = [node for document in DOCUMENTS.values() for node in tasks_in(document)]
    files = [
        name
        for path, document in DOCUMENTS.items()
        if isinstance(document, dict)
        and ({"defaults", "vars", "group_vars"} & set(path.parts) or path.parent in (ANSIBLE, ROOT))
        for name in document
    ]  # fmt: skip
    return {
        *ANSIBLE_OWN,
        *COMMAND,
        *OPTIONAL,
        *files,
        *INVENTORY["all"]["vars"],
        *(name for hosts in HOSTS.values() for host in hosts.values() for name in host),
        *(node["register"] for node in mappings if "register" in node),
        *(
            name
            for node in mappings
            for key in ("vars", "ansible.builtin.set_fact", "hosts")
            if isinstance(node.get(key), dict)
            for name in node[key]
        ),
        # Variables of the hosts of the physical inventory.
        *(
            name
            for node in mappings
            if isinstance(node.get("hosts"), dict)
            for host in node["hosts"].values()
            for name in host or {}
        ),
        *(
            node["loop_control"][key]
            for node in mappings
            for key in ("loop_var", "index_var")
            if key in node.get("loop_control", {})
        ),
    }


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            if key in EXPRESSIONS:
                yield from (
                    f"{{{{ {text} }}}}" for text in as_list(value) if isinstance(text, str)
                )  # fmt: skip
            else:
                yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def names_read(path):
    texts = [path.read_text()] if path.suffix == ".j2" else [*strings(DOCUMENTS[path])]
    parser = jinja2.Environment(extensions=["jinja2.ext.do"])
    for text in texts:
        optional = set(
            re.findall(r"\b(\w+)\s*(?:\|\s*default|is (?:not )?defined)", text)
        )
        tree = parser.parse(text)
        # The filters and tests of Ansible: only their names matter here.
        parser.filters |= {node.name: str for node in tree.find_all(nodes.Filter)}
        parser.tests |= {node.name: bool for node in tree.find_all(nodes.Test)}
        yield from meta.find_undeclared_variables(tree) - optional


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: str(p.relative_to(ANSIBLE)))
def test_every_variable_is_defined(path):
    assert not set(names_read(path)) - names_defined()


def test_the_sample_inventory_has_the_variables_opentofu_writes():
    written = re.search(
        r"vars = \{\n(.*?)\n      \}",
        (ROOT / "tf/inventory.tf").read_text(),
        re.DOTALL,
    )
    assert written
    assert set(re.findall(r"^\s+(\w+)\s+=", written[1], re.MULTILINE)) == set(
        INVENTORY["all"]["vars"]
    )
