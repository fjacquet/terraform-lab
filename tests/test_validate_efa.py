"""The EFA check of validate.sh must not start a Slurm job on a cluster without EFA (it left a FAILED job in the history)."""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/validate.sh"


def _part5(tmp_path, with_efa):
    # srun is a stub that records that it was called; part5 is the only function run, and fi_info is looked up under efa_dir.
    stub = tmp_path / "srun"
    stub.write_text(f"#!/bin/bash\necho called >> {tmp_path}/calls\n")
    stub.chmod(0o755)
    efa = tmp_path / "efa"
    (efa / "bin").mkdir(parents=True)
    if with_efa:
        (efa / "bin/fi_info").write_text("#!/bin/bash\n")
        (efa / "bin/fi_info").chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "NODES": "2"}
    body = f'sed -n "/^part5()/,/^}}/p" {SCRIPT} | sed "s#/opt/amazon/efa#{efa}#g"'
    code = f"source <({body}); expect() {{ :; }}; part5"
    out = subprocess.run(
        ["bash", "-c", code], env=env, capture_output=True, text=True, check=False
    )
    return out, (tmp_path / "calls").exists()


def test_without_efa_no_job_is_started(tmp_path):
    out, called = _part5(tmp_path, with_efa=False)
    assert out.returncode == 0 and "EFA check skipped" in out.stdout
    assert not called


def test_with_efa_the_providers_are_counted(tmp_path):
    out, called = _part5(tmp_path, with_efa=True)
    assert called and "skipped" not in out.stdout
