<!-- roles:  -->

# Genome sequencing on the cluster

## What it shows

A real medical pipeline: from the reads of a sequencer to the list of variants, checked against a reference truth. Every step has its measured duration, and shows which resource limits it.

## Settings

```hcl
roles = { hpc-compute = 5 } # same cluster as the page "Computing cluster"
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Data | `wgs-data.sh` | sample HG002 of Genome in a Bottle, chromosome 20, about 30x: 12.5 million reads, 1.6 GB |
| `FASTP` | fastp 1.4.0 | removes adapters and poor ends of reads |
| `ALIGN_SORT` | bwa-mem2 2.2.1, samtools 1.22.1 | places each read on the reference, and sorts |
| `MARKDUP` | GATK 4.7.0.0 | marks duplicates |
| `BQSR`, option | GATK | corrects the quality scores |
| `CALL` | GATK HaplotypeCaller | finds the variants, in 7 slices of 10 Mb at once |
| `MERGE_VCFS` | GATK | puts the slices back together |
| `EVAL` | RTG Tools 3.13 | compares with the truth: precision and sensitivity |
| `SNPEFF`, option | SnpEff 5.4.0c | says which gene each variant touches, and how |
| `ARROW_SUMMARY`, `MULTIQC` | Polars, MultiQC | counts and reports |

A whole genome at 30x would be about 100 GB of reads: hence one chromosome.

## Open it

```bash
ssh ubuntu@<login>
cd /shared/nextflow
```

## Exercises

### 1. Prepare the data

```bash
bash wgs-data.sh /shared/nextflow/wgs-data   # once, about 3 minutes
```

Files are checked by checksum. Running it again does nothing.

### 2. Run the pipeline

```bash
nextflow run wgs.nf                          # about 14 minutes on five nodes
```

Watch `squeue`: the alignment uses one whole node, then the seven slices of `CALL` spread over the cluster. Results are in `/shared/nextflow/results/wgs`.

### 3. Is the answer right?

Open the output of `EVAL`: precision 0.9896, sensitivity 0.9909, for 127,209 variants. A pipeline can finish and be wrong: this step is what makes it credible.

### 4. Read the measures

`/shared/nextflow/reports/` has a report, a timeline and a trace for each run. Find the longest step, and what limits it: processor, memory or disk.

### 5. Trade time for accuracy

```bash
BQSR=1 bash wgs-data.sh /shared/nextflow/wgs-data   # 1.6 GB more
nextflow run wgs.nf --bqsr true
```

About five more minutes for 100 fewer false positives out of 867. Is it worth it? That is the customer's question.

### 6. Say what a variant does

```bash
SNPEFF=1 bash wgs-data.sh /shared/nextflow/wgs-data # 406 MB more
nextflow run wgs.nf --snpeff true
```

In `HG002.effects.tsv`: 65.7 % between genes, 27.5 % inside introns, 210 that change a protein. One example: gene `DEFB127`, `p.Gly31Arg`.

## Operate it

- `nextflow run wgs.nf -resume` only runs what changed.
- Disk used on the login at the end: 13 GB, of which `work/` is 4.2 GB. Remove `work/` when you no longer need to resume.
- `sacct`, `seff` and `sstat` give nothing here: read the trace files.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

Measured on AWS on 2026-11-01, five `m7a.xlarge` nodes, one run each. Orders of magnitude, not statistics.

| Step | Asked: CPUs, memory | Time | CPU used | Peak memory |
|---|---|---|---|---|
| `BWA_INDEX` | 1, 12 GB | 20 s | 87 % | 1.3 GB |
| `FASTP` | 4, 4 GB | 38 s | 299 % | 1.1 GB |
| `ALIGN_SORT` | 4, 12 GB | 5 min 58 s | 386 % | 4.4 GB |
| `MARKDUP` | 2, 10 GB | 58 s | 141 % | 6.2 GB |
| `CALL`, one task | 4, 12 GB | 12 min 18 s | 308 % | 1.7 GB |
| `EVAL` | 2, 6 GB | 8 s | 172 % | 2.5 GB |
| `SNPEFF` | 2, 6 GB | 43 s | 75 % | 3.5 GB |

| Change tried | Result |
|---|---|
| `CALL` in 7 slices | 12 min 18 s down to 5 min 25 s; whole pipeline from about 20 min 30 s to 14 min; same accuracy; 14 variants fewer out of 127,223 |
| Temporary files on the local disk | nothing measurable: the alignment is limited by the processor |
| Correction of quality scores | 5 min 14 s more; precision from 0.9895 to 0.9907 |

Slices 3 and 4 take about four times longer than the others, in every run. The cause is not known.

A second run on a new cluster gave the same 127,209 variants and the same times.

## Points to verify

| # | Point | Check | Result in November |
|---|---|---|---|
| 1 | The pipeline runs to its end | exercise 2 | OK |
| 2 | The result matches the truth | exercise 3 | OK: 0.9896 and 0.9909 |
| 3 | The result is the same on a new cluster | run it twice | OK |
| 4 | Every variant is annotated | sum of `effects.tsv` | OK: 127,209 |
| 5 | 100 GB of disk are enough | `df -h /` on the login | OK: 13 GB used |
| 6 | It still works since HPC joined this kit | exercises 1 to 3 | to verify |

## Limits

- One chromosome, one sample: times do not simply multiply for a whole genome.
- No medical interpretation: that needs clinical databases and an expert.
- No GPU. The speeds announced by vendors were not reproduced here.
- `ARROW_SUMMARY` downloads its libraries at each run: the nodes need the Internet.
