#!/usr/bin/env bash
# Inputs of wgs.nf: Genome in a Bottle HG002 (https://www.nist.gov/programs-projects/genome-bottle), GRCh38, chr20 only.
#   ref.fa          chr20 of the GRCh38 no-alt analysis set (same coordinates as the reference of the BAM, checked: chr20 LN 64444167)
#   reads_{1,2}.fq.gz  paired Illumina reads of chr20, sampled from the 300x novoalign BAM (FRACTION 0.1 = about 30x)
#   truth.vcf.gz(.tbi), truth.bed  GIAB v4.2.1 high-confidence calls and regions (sha256 pinned below)
# BQSR=1 also fetches the GATK known-sites files (dbSNP 138 about 1.6 GB, Mills indels) into <outdir>/known-sites, for wgs.nf --bqsr true.
# SNPEFF=1 also fetches the SnpEff database GRCh38.mane.1.5.ensembl (406 MB, MANE transcripts, chr-prefixed names) into <outdir>/snpeff-db, for wgs.nf --snpeff true.
# Needs samtools and curl. Measured on AWS: about 3 minutes, 1.6 GB of FASTQ. Idempotent: the .done file is written last, so an interrupted run starts over.
# Usage: bash wgs-data.sh <outdir>
set -euo pipefail

out=${1:?usage: wgs-data.sh <outdir>}
FRACTION=${FRACTION:-0.1}
SEED=${SEED:-42}
REGION=${REGION:-chr20} # narrow it (chr20:1000000-1100000) for a quick check

GIAB=https://ftp-trace.ncbi.nlm.nih.gov/ReferenceSamples/giab
BAM=$GIAB/data/AshkenazimTrio/HG002_NA24385_son/NIST_HiSeq_HG002_Homogeneity-10953946/NHGRI_Illumina300X_AJtrio_novoalign_bams/HG002.GRCh38.300x.bam
REF=$GIAB/release/references/GRCh38/GCA_000001405.15_GRCh38_no_alt_analysis_set.fasta.gz
TRUTH=$GIAB/release/AshkenazimTrio/HG002_NA24385_son/NISTv4.2.1/GRCh38

# Optional: known sites for base quality score recalibration (BQSR=1), same pinned-checksum rule as the truth set
if [ "${BQSR:-0}" = 1 ] && [ ! -e "$out/known-sites/.done" ]; then
  KS=https://storage.googleapis.com/gcp-public-data--broad-references/hg38/v0
  mkdir -p "$out/known-sites"
  (
    cd "$out/known-sites"
    for f in Homo_sapiens_assembly38.dbsnp138.vcf.gz Homo_sapiens_assembly38.dbsnp138.vcf.gz.tbi \
      Mills_and_1000G_gold_standard.indels.hg38.vcf.gz Mills_and_1000G_gold_standard.indels.hg38.vcf.gz.tbi; do
      curl -fsSL -o "$f" "$KS/$f"
    done
    sha256sum -c - <<'EOF2'
04d74d585c2adbcc601e159d6c610d479598779749d7e67a26e35af6cf58a97c  Homo_sapiens_assembly38.dbsnp138.vcf.gz
12c86c71249bd7a29059b213807e3681aadb3237c0ef60188fc144eabad7514f  Homo_sapiens_assembly38.dbsnp138.vcf.gz.tbi
e11195ef119927518f01965bfe63591ec4c761b727ed26e72f17fed23a6739e5  Mills_and_1000G_gold_standard.indels.hg38.vcf.gz
6856f5ad5690e1f095960ecee450e26a67f9486a8336aa08be4f599d958c1bac  Mills_and_1000G_gold_standard.indels.hg38.vcf.gz.tbi
EOF2
    touch .done
  )
fi

# Optional: SnpEff annotation database (SNPEFF=1). The MANE database accepts our chr-prefixed names (checked on 4,297 chr20 calls).
if [ "${SNPEFF:-0}" = 1 ] && [ ! -e "$out/snpeff-db/.done" ]; then
  mkdir -p "$out/snpeff-db"
  (
    cd "$out/snpeff-db"
    curl -fsSL -o mane.zip https://snpeff-public.s3.amazonaws.com/databases/v5_4/snpEff_v5_4_GRCh38.mane.1.5.ensembl.zip
    echo "422641d795ea2018f2b6f90e2c8c39c004adaea2d6cccf5cb0147f2172143ea1  mane.zip" | sha256sum -c -
    python3 -m zipfile -e mane.zip unpacked
    mv unpacked/data/GRCh38.mane.1.5.ensembl .
    rm -rf unpacked mane.zip
    touch .done
  )
fi

if [ -e "$out/.done" ]; then
  echo "wgs-data: $out already complete"
  exit 0
fi

mkdir -p "$out"
cd "$out"

# Truth set: small, checked
curl -fsSL -o truth.vcf.gz "$TRUTH/HG002_GRCh38_1_22_v4.2.1_benchmark.vcf.gz"
curl -fsSL -o truth.vcf.gz.tbi "$TRUTH/HG002_GRCh38_1_22_v4.2.1_benchmark.vcf.gz.tbi"
curl -fsSL -o truth.bed "$TRUTH/HG002_GRCh38_1_22_v4.2.1_benchmark_noinconsistent.bed"
sha256sum -c - <<'EOF'
adb4d4a50048aa13353a06b84fcfcbca09a5d17525efaa4cea44f8822e81175c  truth.vcf.gz
23162712553413b10f88916c28bd1238deb703a7237be2910440773beea71894  truth.vcf.gz.tbi
fba9a57c36ec88e5d14ea3e259c8866c7935f4998d3ec0fa2d6c3962da5b5575  truth.bed
EOF

# Reference: only chr20, read remotely through the .fai/.gzi next to the bgzip file
samtools faidx "$REF" chr20 > ref.fa.tmp
mv ref.fa.tmp ref.fa

# Reads: region query on the remote BAM (needs the .bai next to it), subsample by read name (-s keeps pairs together), name-sort, split in FASTQ
samtools view -u -s "$SEED$(printf '%s' "$FRACTION" | sed 's/^0//')" "$BAM" "$REGION" \
  | samtools collate -u -O - collate \
  | samtools fastq -F 0x900 -1 reads_1.part.fq.gz -2 reads_2.part.fq.gz -0 /dev/null -s /dev/null -n -
mv reads_1.part.fq.gz reads_1.fq.gz
mv reads_2.part.fq.gz reads_2.fq.gz
# A narrowed REGION is a quick check, not a full dataset: it is never marked complete
[ "$REGION" = chr20 ] && touch .done
echo "wgs-data: done in $out"
