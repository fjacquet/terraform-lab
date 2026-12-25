"""Dell modules only accept the options they document: a wrong name stops a build on the real hardware."""

import site
from pathlib import Path

import pytest
import yaml
from aws import ANSIBLE, tasks_in

TASKS = [
    (path, module, options)
    for path in sorted([*ANSIBLE.glob("*.yml"), *ANSIBLE.glob("roles/*/tasks/*.yml")])
    for task in tasks_in(yaml.safe_load(path.read_text()))
    for module, options in task.items()
    if module.startswith("dellemc.") and isinstance(options, dict)
]


def unknown(given, documented, prefix=""):
    """Options that are not documented, at every depth."""
    for value in given if isinstance(given, list) else [given]:
        for name, inner in value.items() if isinstance(value, dict) else ():
            if name not in documented:
                yield prefix + name
            elif suboptions := documented[name].get("suboptions"):
                yield from unknown(inner, suboptions, f"{prefix}{name}.")


@pytest.mark.parametrize(
    ("path", "module", "options"), TASKS, ids=lambda v: v if isinstance(v, str) else ""
)
def test_options_exist(path, module, options):
    namespace, collection, name = module.split(".")
    file = f"ansible_collections/{namespace}/{collection}/plugins/modules/{name}.py"
    # From requirements.yml first, then the collections that come with the ansible package.
    source = next(
        folder / file
        for folder in (ANSIBLE / "collections", *map(Path, site.getsitepackages()))
        if (folder / file).is_file()
    )
    text = source.read_text().split("DOCUMENTATION = ", 1)[1]
    quotes = text.lstrip("r")[:3]
    documented = yaml.safe_load(text.split(quotes, 2)[1])
    known = documented["options"]
    if "extends_documentation_fragment" in documented:
        # Connection options come from shared fragments: only what the module itself nests is checked.
        given = {name: value for name, value in options.items() if name in known}
    else:
        given = options
    assert not [*unknown(given, known)]


def test_the_check_sees_something():
    assert len(TASKS) > 10
