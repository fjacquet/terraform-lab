"""wgs.nf: every process must say what it needs (the trace then shows what it used) and fit one compute node."""

import itertools
import re
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1] / "ansible/roles/nextflow/files/wgs.nf"
NODE_MEMORY_GB = 14  # m7a.xlarge has 16 GB; leave room for the OS and slurmd


def processes():
    text = PIPELINE.read_text()
    parts = re.split(r"^process (\w+) \{", text, flags=re.MULTILINE)
    # parts = [preamble, name1, body1, name2, body2, ...]; a body runs to the next `process`/end
    return dict(zip(parts[1::2], parts[2::2]))


def test_expected_processes_exist():
    assert {"FASTP", "BWA_INDEX", "ALIGN_SORT"} <= set(processes())


def test_every_process_declares_container_cpus_memory():
    for name, body in processes().items():
        for directive in ("container", "cpus", "memory"):
            assert re.search(rf"^\s*{directive}\b", body, flags=re.MULTILINE), (
                f"{name}: no {directive}"
            )


def test_memory_fits_one_node():
    for name, body in processes().items():
        m = re.search(r"^\s*memory\s+['\"](\d+)\s*GB['\"]", body, flags=re.MULTILINE)
        assert m, f"{name}: memory must be written as '<n> GB'"
        assert int(m.group(1)) <= NODE_MEMORY_GB, f"{name}: {m.group(1)} GB"


def test_images_are_pinned_and_not_alpine():
    for name, body in processes().items():
        found = re.search(r"container\s+['\"]([^'\"]+)['\"]", body)
        assert found, f"{name}: container must be a quoted image"
        image = found.group(1)
        assert "alpine" not in image, f"{name}: Nextflow needs bash in the image"
        assert not image.endswith(":latest") and ":" in image, f"{name}: pin the tag"


def test_missing_input_fails_with_a_clear_message():
    text = PIPELINE.read_text()
    assert 'error "no complete input' in text and "bash wgs-data.sh" in text


def test_calling_processes_exist():
    assert {"REF_PREP", "MARKDUP", "CALL", "MULTIQC"} <= set(processes())


def test_gatk_heap_below_8g_and_below_process_memory():
    for name, body in processes().items():
        for heap in re.findall(r"-Xmx(\d+)g", body):
            memory = int(re.search(r"memory\s+['\"](\d+)\s*GB", body).group(1))
            assert int(heap) <= 8, f"{name}: -Xmx{heap}g"
            assert int(heap) < memory, (
                f"{name}: heap {heap}g not below memory {memory} GB"
            )
    assert re.search(r"-Xmx\d+g", processes()["CALL"]), "CALL must set its heap"


def test_arrow_step_exists_and_is_shipped_with_its_script():
    assert "ARROW_SUMMARY" in processes()
    assert "wgs-arrow.py" in PIPELINE.read_text()


def test_eval_step_compares_calls_to_the_giab_truth():
    body = processes()["EVAL"]
    assert "rtg vcfeval" in body
    assert "--region chr20" in body
    assert "truth.bed" in PIPELINE.read_text()


def test_ref_prep_does_not_copy_a_file_onto_itself():
    # Real run: the input is staged under its own name (ref.fa), so `cp ref.fa ref.fa` failed.
    body = processes()["REF_PREP"]
    assert re.search(r"path\s+'input\.fa'", body)
    assert "cp -L input.fa ref.fa" in body


def test_no_params_inside_process_directives():
    # Real run: with the typed `params {}` block, `params.data` is undefined in a process directive
    # (storeDir "${params.data}/index" became "null/index"). Directives take literals.
    for name, body in processes().items():
        assert "params." not in body, f"{name}: params.* is undefined in a directive"


def test_images_have_ps_for_nextflow_metrics():
    # Real run: ARROW_SUMMARY failed with "Command 'ps' required by nextflow to collect task metrics cannot be found"
    # on python:3.13-slim-trixie. Slim images drop procps.
    for name, body in processes().items():
        found = re.search(r"container\s+['\"]([^'\"]+)['\"]", body)
        assert found and "slim" not in found.group(1), f"{name}: slim image has no ps"


CHR20_LENGTH = (
    64444167  # from the BAM header and the reference .fai, checked on the real files
)


def test_sort_uses_local_scratch():
    assert re.search(
        r"^\s*scratch\s+true", processes()["ALIGN_SORT"], flags=re.MULTILINE
    )


def test_call_shards_cover_chr20_without_gap_or_overlap():
    text = PIPELINE.read_text()
    shards = [(int(a), int(b)) for a, b in re.findall(r"chr20:(\d+)-(\d+)", text)]
    assert len(shards) >= 4, "CALL must be scattered"
    assert shards == sorted(shards)
    assert shards[0][0] == 1 and shards[-1][1] == CHR20_LENGTH
    for (_, end), (start, _) in itertools.pairwise(shards):
        assert start == end + 1, f"gap or overlap between {end} and {start}"


def test_scattered_call_is_merged_and_two_shard_requests_fit_a_node():
    # On AWS (CR_CPU, no cgroup) Slurm places tasks by cpus; the memory request is not reserved. Keep it honest anyway.
    procs = processes()
    assert "MERGE_VCFS" in procs and "MergeVcfs" in procs["MERGE_VCFS"]
    assert " -L " in procs["CALL"]
    memory = int(re.search(r"memory\s+['\"](\d+)\s*GB", procs["CALL"]).group(1))
    assert 2 * memory <= NODE_MEMORY_GB


def test_bqsr_is_optional_and_off_by_default():
    text = PIPELINE.read_text()
    assert re.search(r"bqsr:\s*Boolean\s*=\s*false", text)
    assert "if( params.bqsr )" in text
    body = processes()["BQSR"]
    assert "BaseRecalibrator" in body and "ApplyBQSR" in body


def test_no_storedir_a_new_reference_needs_a_new_index():
    # Review finding: a hardcoded storeDir reused an index built for another reference. -resume caches the 20 s step.
    assert "storeDir" not in PIPELINE.read_text()


def test_every_data_file_is_checked_up_front():
    # Review finding: a missing truth set only failed after 14 minutes, in EVAL.
    text = PIPELINE.read_text()
    for name in (
        "truth.vcf.gz",
        "truth.vcf.gz.tbi",
        "truth.bed",
        "dbsnp138.vcf.gz",
        "Mills_and_1000G",
    ):
        line = next(ln for ln in text.splitlines() if name in ln and "file(" in ln)
        assert "checkIfExists: true" in line, name


def test_shard_numbers_sort_as_text():
    # MERGE_VCFS sorts the part file names: 10 would sort before 2 without zero padding.
    ids = re.findall(r"tuple\('(\d+)', 'chr20:", PIPELINE.read_text())
    assert (
        len(ids) >= 4 and ids == sorted(ids) and all(len(i) == len(ids[0]) for i in ids)
    )


def test_only_align_sort_uses_scratch():
    # MarkDuplicates writes its temp files to java.io.tmpdir (/tmp of the container, already local): scratch moved nothing.
    assert "scratch" not in processes()["MARKDUP"]


def test_snpeff_is_optional_and_off_by_default():
    text = PIPELINE.read_text()
    assert re.search(r"snpeff:\s*Boolean\s*=\s*false", text)
    assert "if( params.snpeff )" in text
    assert "snpeff-db" in text and "checkIfExists: true" in text


def test_snpeff_uses_the_mane_database_that_matches_chr_names():
    # Checked on 4,297 real chr20 calls: the MANE database (406 MB) accepts our chr-prefixed contig names.
    # The full Ensembl database GRCh38.115 (807 MB) was not tested.
    body = processes()["SNPEFF"]
    assert "GRCh38.mane.1.5.ensembl" in body
    assert "quay.io/biocontainers/snpeff:5.4.0c--hdfd78af_0" in body


def test_snpeff_counts_effects_and_fails_without_annotation():
    body = processes()["SNPEFF"]
    assert "ANN=" in body and "effects.tsv" in body


def test_snpeff_fails_when_variants_are_not_annotated():
    # Real check: a variant on an unknown contig gave an empty effect and exit 0, so a naming mismatch passed silently.
    assert "exit bad" in processes()["SNPEFF"]
