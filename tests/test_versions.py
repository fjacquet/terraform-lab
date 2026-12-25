"""versions.yaml: everything a demo installs is still supported, and the next long sleep is noticed early."""

from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "versions.yaml"
VERSIONS = yaml.safe_load(PATH.read_text()) if PATH.is_file() else {}
ENTRIES = {**VERSIONS.get("images", {}), **VERSIONS.get("products", {})}
IMAGE_KEYS = {"windows", "sql", "debian", "ubuntu", "rhel", "rhel9", "freebsd"}


def test_image_keys():
    assert set(VERSIONS.get("images", {})) == IMAGE_KEYS


def test_freebsd_user_is_the_one_of_the_ec2_image():
    assert VERSIONS["images"]["freebsd"]["user"] == "ec2-user"


def test_images_are_complete():
    assert all(
        {"owner", "name", "user", "os", "eol", "source"} <= set(image)
        and image["os"] in ("windows", "linux")
        for image in VERSIONS["images"].values()
    )


@pytest.mark.parametrize("name", ENTRIES)
def test_supported_through_2027_and_not_about_to_expire(name):
    entry = ENTRIES[name]
    assert entry["source"].startswith("https://")
    if entry["eol"] is None:
        # No published end date: someone must have looked within a year.
        assert date.today() - entry["checked"] < timedelta(days=365)
        return
    assert entry["eol"] > date(2027, 12, 31)
    assert entry["eol"] - date.today() > timedelta(days=182)
