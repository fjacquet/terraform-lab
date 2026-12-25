"""wgs-data.sh fetches the GIAB HG002 chr20 inputs; it must be pinned, safe and idempotent."""

import os
import subprocess
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "ansible/roles/nextflow/files/wgs-data.sh"
)
OUTPUTS = (
    "ref.fa",
    "reads_1.fq.gz",
    "reads_2.fq.gz",
    "truth.vcf.gz",
    "truth.vcf.gz.tbi",
    "truth.bed",
    ".done",
)


def test_script_is_strict_and_pins_the_truth_set():
    text = SCRIPT.read_text()
    assert "set -euo pipefail" in text
    assert "HG002.GRCh38.300x.bam" in text
    assert "NISTv4.2.1/GRCh38" in text
    # truth files are checked, not trusted
    assert text.count("sha256sum -c") >= 1
    assert "fba9a57c36ec88e5d14ea3e259c8866c7935f4998d3ec0fa2d6c3962da5b5575" in text
    assert subprocess.run(["bash", "-n", str(SCRIPT)], check=False).returncode == 0


def test_no_work_when_all_outputs_exist(tmp_path):
    # Stubs that fail loudly: any download or samtools call would break the test.
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for tool in ("curl", "samtools", "wget"):
        (stubs / tool).write_text("#!/bin/sh\necho called $0 >&2\nexit 99\n")
        (stubs / tool).chmod(0o755)
    data = tmp_path / "data"
    data.mkdir()
    for name in OUTPUTS:
        (data / name).write_text("x")
    env = {**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"}
    done = subprocess.run(
        ["bash", str(SCRIPT), str(data)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert "called" not in done.stderr


def test_usage_error_without_output_dir():
    done = subprocess.run(
        ["bash", str(SCRIPT)], capture_output=True, text=True, check=False
    )
    assert done.returncode != 0


def test_known_sites_are_optional_and_checked():
    text = SCRIPT.read_text()
    # only fetched when asked for (BQSR=1), and pinned like the truth set
    assert "BQSR:-0" in text
    assert "Homo_sapiens_assembly38.dbsnp138.vcf.gz" in text
    assert "Mills_and_1000G_gold_standard.indels.hg38.vcf.gz" in text
    assert "04d74d585c2adbcc601e159d6c610d479598779749d7e67a26e35af6cf58a97c" in text
    assert "e11195ef119927518f01965bfe63591ec4c761b727ed26e72f17fed23a6739e5" in text


def test_interrupted_download_is_not_complete(tmp_path):
    # Review finding: a half-written reads_1.fq.gz used to count as complete. Only the final .done marker does.
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for tool in ("curl", "samtools"):
        (stubs / tool).write_text("#!/bin/sh\necho called $0 >&2\nexit 99\n")
        (stubs / tool).chmod(0o755)
    data = tmp_path / "data"
    data.mkdir()
    for name in OUTPUTS:
        if name != ".done":
            (data / name).write_text("half")
    env = {**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"}
    done = subprocess.run(
        ["bash", str(SCRIPT), str(data)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode != 0 and "called" in done.stderr


def test_reads_are_written_under_temporary_names_that_still_end_in_fq_gz():
    # Real run: with `reads_1.fq.gz.tmp` samtools fastq wrote plain text (it picks gzip from the extension)
    # and fastp then refused the "gzip" file. The temporary name must keep the .fq.gz ending.
    text = SCRIPT.read_text()
    assert "-1 reads_1.part.fq.gz -2 reads_2.part.fq.gz" in text
    assert "mv reads_1.part.fq.gz reads_1.fq.gz" in text
    assert ".fq.gz.tmp" not in text


def test_snpeff_database_is_optional_pinned_and_unpacked_safely():
    text = SCRIPT.read_text()
    assert "SNPEFF:-0" in text
    assert "snpEff_v5_4_GRCh38.mane.1.5.ensembl.zip" in text
    assert "422641d795ea2018f2b6f90e2c8c39c004adaea2d6cccf5cb0147f2172143ea1" in text
    # unpacked with the standard library (no unzip needed on the login), marker written last
    assert "python3 -m zipfile -e" in text and "snpeff-db/.done" in text
