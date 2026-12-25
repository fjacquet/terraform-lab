"""validate_targets.yml against a fake Prometheus: all targets up passes, a down or a missing target fails."""

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"
INVENTORY = """[login]
login ansible_connection=local
[compute]
c1 ansible_connection=local
c2 ansible_connection=local
[all:vars]
platform=aws
ansible_python_interpreter={python}
"""


def _series(values):
    return [
        {"metric": {"instance": name}, "value": [0, value]}
        for name, value in values.items()
    ]


def _run(tmp_path, values):
    body = json.dumps(
        {"status": "success", "data": {"result": _series(values)}}
    ).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    inventory = tmp_path / "hosts.ini"
    inventory.write_text(INVENTORY.format(python=sys.executable))
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        "validate_targets.yml",
        "-i",
        str(inventory),
        "-e",
        f"validate_targets_url=http://127.0.0.1:{server.server_port}/api/v1/query?query=up",
        "-e",
        "validate_targets_retries=1 validate_targets_delay=0",
    ]
    try:
        return subprocess.run(
            cmd, check=False, cwd=ANSIBLE, capture_output=True, text=True
        )
    finally:
        server.shutdown()


# aws, 1 login + 2 compute: prometheus, slurm, 3 node exporters.
UP = {"prometheus": "1", "slurm": "1", "login": "1", "c1": "1", "c2": "1"}


def test_all_targets_up_passes(tmp_path):
    result = _run(tmp_path, UP)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "5 Prometheus targets up" in result.stdout


@pytest.mark.parametrize(
    "values, message",
    [
        ({**UP, "c2": "0"}, "down: ['c2']"),
        ({k: v for k, v in UP.items() if k != "c2"}, "expected 5 targets up, got 4"),
    ],
)
def test_a_down_or_missing_target_fails(tmp_path, values, message):
    result = _run(tmp_path, values)
    assert result.returncode != 0
    assert message in result.stdout.replace("\\n", "")
