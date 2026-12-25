"""Prometheus alert rules: loaded by monitoring.yml, valid for promtool, and they fire on bad input."""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "ansible/files/prometheus-rules"

needs_promtool = pytest.mark.skipif(
    shutil.which("promtool") is None, reason="promtool not installed"
)


def _rules(path):
    return [r for g in yaml.safe_load(path.read_text())["groups"] for r in g["rules"]]


def test_every_rule_has_a_severity_and_a_summary():
    for path in RULES.rglob("*.yml"):
        for rule in _rules(path):
            assert rule["labels"]["severity"] in {"warning", "critical"}, rule["alert"]
            assert rule["annotations"]["summary"], rule["alert"]


def test_exporter_metrics_are_only_in_the_physical_rules():
    # AWS has neither the iDRAC nor the PowerScale exporter: those rules would never see a series.
    for rule in _rules(RULES / "common/hpc.yml"):
        assert "idrac_" not in rule["expr"] and "powerscale_" not in rule["expr"]


def test_monitoring_loads_the_common_and_the_platform_folders():
    monitoring = yaml.safe_load((ROOT / "ansible/monitoring.yml").read_text())
    files = monitoring["prometheus_alert_rules_files"]
    assert any(f.endswith("prometheus-rules/common/*.yml") for f in files)
    assert any(f.endswith("prometheus-rules/{{ platform }}/*.yml") for f in files)
    assert not (RULES / "aws").exists()


@needs_promtool
def test_promtool_accepts_the_rules():
    files = [str(p) for p in RULES.rglob("*.yml")]
    result = subprocess.run(
        ["promtool", "check", "rules", *files],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@needs_promtool
def test_rules_fire_on_bad_input_and_stay_silent_on_good_input():
    result = subprocess.run(
        ["promtool", "test", "rules", str(ROOT / "tests/promtool/hpc.test.yml")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
