"""wgs-arrow.py reads the called VCF with Oxbow (Arrow) and counts variants per chromosome with Polars."""

import importlib.util
import subprocess
import sys
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "ansible/roles/nextflow/files/wgs-arrow.py"
)

VCF = (
    "##fileformat=VCFv4.2\n"
    "##contig=<ID=chr20,length=64444167>\n"
    "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
    "chr20\t100\t.\tA\tG\t50\tPASS\t.\n"
    "chr20\t200\t.\tAT\tA\t50\tPASS\t.\n"
    "chr21\t300\t.\tC\tT\t50\tPASS\t.\n"
)
HEADER_ONLY = VCF.split("chr20\t100")[0]


def load():
    spec = importlib.util.spec_from_file_location("wgs_arrow", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_summarize_counts_variants_per_chromosome(tmp_path):
    vcf = tmp_path / "calls.vcf"
    vcf.write_text(VCF)
    assert load().summarize(str(vcf)) == {"chr20": 2, "chr21": 1}


def test_zero_variants_is_an_error(tmp_path):
    vcf = tmp_path / "empty.vcf"
    vcf.write_text(HEADER_ONLY)
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(vcf)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1
    assert "no variant" in done.stderr
