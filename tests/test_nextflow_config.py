"""nextflow.config must stay valid for the strict config syntax of Nextflow 26 (a `def` broke the first AWS validation)."""

import re
from pathlib import Path

CONFIG = (
    Path(__file__).resolve().parents[1] / "ansible/roles/nextflow/files/nextflow.config"
)


def test_no_variable_declaration_among_config_statements():
    # Nextflow 26.10: "Variable declarations cannot be mixed with config statements".
    lines = [
        ln for ln in CONFIG.read_text().splitlines() if not ln.lstrip().startswith("//")
    ]
    assert not [ln for ln in lines if re.match(r"\s*(def|final|var)\s", ln)]


def test_reports_are_timestamped_and_on_shared_disk():
    text = CONFIG.read_text()
    for kind in ("report", "timeline", "trace"):
        assert re.search(
            rf'{kind}\.file = "/shared/nextflow/reports/{kind}-\$\{{params\.report_suffix\}}\.',
            text,
        )


def test_task_scripts_run_with_pipefail():
    # Review finding: without pipefail a killed bwa-mem2 still let samtools sort finish a short BAM,
    # and `python ... | tee` hid the exit 1 of an empty VCF.
    assert "process.shell = ['/bin/bash', '-euo', 'pipefail']" in CONFIG.read_text()
