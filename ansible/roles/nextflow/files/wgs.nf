// Whole-genome sequencing demo on chr20 of Genome in a Bottle HG002 (inputs: bash wgs-data.sh /shared/nextflow/wgs-data).
// Every process states cpus and memory: the trace/timeline in reports/ then shows which resource each step really uses.
params {
    data: String = '/shared/nextflow/wgs-data'
    // Base quality score recalibration, off by default: needs BQSR=1 bash wgs-data.sh first
    bqsr: Boolean = false
    // Functional annotation of the calls with SnpEff, off by default: needs SNPEFF=1 bash wgs-data.sh first
    snpeff: Boolean = false
}

workflow {
    if( !file("${params.data}/.done").exists() )
        error "no complete input in ${params.data}: run 'bash wgs-data.sh ${params.data}' first"

    reads = channel.of( tuple('HG002', file("${params.data}/reads_1.fq.gz"), file("${params.data}/reads_2.fq.gz")) )
    FASTP(reads)
    BWA_INDEX(file("${params.data}/ref.fa"))
    ALIGN_SORT(FASTP.out.reads, BWA_INDEX.out.index)
    REF_PREP(file("${params.data}/ref.fa"))
    MARKDUP(ALIGN_SORT.out.bam)
    // chr20 (64444167 bases) cut in 10 Mb shards, one HaplotypeCaller task each, so the five compute nodes work at once
    shards = channel.of(
        tuple('01', 'chr20:1-10000000'),
        tuple('02', 'chr20:10000001-20000000'),
        tuple('03', 'chr20:20000001-30000000'),
        tuple('04', 'chr20:30000001-40000000'),
        tuple('05', 'chr20:40000001-50000000'),
        tuple('06', 'chr20:50000001-60000000'),
        tuple('07', 'chr20:60000001-64444167')
    )
    calling_bam = MARKDUP.out.bam
    if( params.bqsr ) {
        BQSR(
            MARKDUP.out.bam,
            REF_PREP.out.ref,
            file("${params.data}/known-sites/Homo_sapiens_assembly38.dbsnp138.vcf.gz", checkIfExists: true),
            file("${params.data}/known-sites/Homo_sapiens_assembly38.dbsnp138.vcf.gz.tbi", checkIfExists: true),
            file("${params.data}/known-sites/Mills_and_1000G_gold_standard.indels.hg38.vcf.gz", checkIfExists: true),
            file("${params.data}/known-sites/Mills_and_1000G_gold_standard.indels.hg38.vcf.gz.tbi", checkIfExists: true)
        )
        calling_bam = BQSR.out.bam
    }
    CALL(calling_bam.combine(shards), REF_PREP.out.ref)
    MERGE_VCFS(CALL.out.vcf.groupTuple())
    MULTIQC(FASTP.out.json.mix(MARKDUP.out.metrics).collect())
    if( params.snpeff ) {
        SNPEFF(MERGE_VCFS.out.vcf, file("${params.data}/snpeff-db", checkIfExists: true))
    }
    ARROW_SUMMARY(MERGE_VCFS.out.vcf, file("${projectDir}/wgs-arrow.py"))
    EVAL(
        MERGE_VCFS.out.vcf,
        file("${params.data}/ref.fa"),
        file("${params.data}/truth.vcf.gz", checkIfExists: true),
        file("${params.data}/truth.vcf.gz.tbi", checkIfExists: true),
        file("${params.data}/truth.bed", checkIfExists: true)
    )
}

// Trim adapters and low-quality tails. Mostly CPU (compression), reads and writes the FASTQ once.
process FASTP {
    container 'quay.io/biocontainers/fastp:1.4.0--h43da1c4_0'
    cpus 4
    memory '4 GB'

    input:
    tuple val(sample), path(r1), path(r2)

    output:
    tuple val(sample), path("${sample}_1.trim.fq.gz"), path("${sample}_2.trim.fq.gz"), emit: reads
    path "${sample}.fastp.json", emit: json

    script:
    """
    fastp -i $r1 -I $r2 -o ${sample}_1.trim.fq.gz -O ${sample}_2.trim.fq.gz \\
        -w ${task.cpus} -j ${sample}.fastp.json -h ${sample}.fastp.html
    """
}

// Build the BWA-MEM2 index of the reference (20 s on chr20, 1.3 GB). -resume caches it while the reference does not change.
process BWA_INDEX {
    container 'community.wave.seqera.io/library/bwa-mem2_htslib_samtools:db98f81f55b64113'
    cpus 1
    memory '12 GB'

    input:
    path ref

    output:
    path 'idx.*', emit: index

    script:
    """
    bwa-mem2 index -p idx $ref
    """
}

// Align, then sort in the same pipe: no SAM on disk (the biggest I/O saving of the pipeline). The most CPU-hungry step.
process ALIGN_SORT {
    container 'community.wave.seqera.io/library/bwa-mem2_htslib_samtools:db98f81f55b64113'
    cpus 4
    memory '12 GB'
    scratch true // sort temp files on the node's own disk, not on /shared (NFS)

    input:
    tuple val(sample), path(r1), path(r2)
    path index

    output:
    tuple val(sample), path("${sample}.sorted.bam"), path("${sample}.sorted.bam.bai"), emit: bam

    script:
    """
    bwa-mem2 mem -t ${task.cpus} -R '@RG\\tID:${sample}\\tSM:${sample}\\tPL:ILLUMINA' idx $r1 $r2 \\
        | samtools sort -@ ${task.cpus} -o ${sample}.sorted.bam -
    samtools index ${sample}.sorted.bam
    """
}

// GATK wants the reference next to a .fai and a .dict.
process REF_PREP {
    container 'community.wave.seqera.io/library/bwa-mem2_htslib_samtools:db98f81f55b64113'
    cpus 1
    memory '2 GB'

    input:
    path 'input.fa'

    output:
    path 'ref.*', emit: ref

    script:
    """
    cp -L input.fa ref.fa
    samtools faidx ref.fa
    samtools dict ref.fa -o ref.dict
    """
}

// Flag PCR/optical duplicates by comparing read positions. Memory and temp-disk heavy (sorts and holds read pairs), little CPU.
process MARKDUP {
    container 'docker.io/broadinstitute/gatk:4.7.0.0'
    cpus 2
    memory '10 GB'

    input:
    tuple val(sample), path(bam), path(bai)

    output:
    tuple val(sample), path("${sample}.md.bam"), path("${sample}.md.bai"), emit: bam
    path "${sample}.md.metrics.txt", emit: metrics

    script:
    """
    gatk --java-options "-Xmx8g" MarkDuplicates -I $bam -O ${sample}.md.bam -M ${sample}.md.metrics.txt --CREATE_INDEX true
    """
}

// Base quality score recalibration (optional): learns the sequencer's systematic base-quality errors from known variant sites,
// then rewrites the qualities. Two passes over the whole BAM, one task.
process BQSR {
    container 'docker.io/broadinstitute/gatk:4.7.0.0'
    cpus 2
    memory '10 GB'

    input:
    tuple val(sample), path(bam), path(bai)
    path ref
    path dbsnp
    path dbsnp_tbi
    path mills
    path mills_tbi

    output:
    tuple val(sample), path("${sample}.bqsr.bam"), path("${sample}.bqsr.bai"), emit: bam

    script:
    """
    gatk --java-options "-Xmx8g" BaseRecalibrator -R ref.fa -I $bam --known-sites $dbsnp --known-sites $mills -O recal.table
    gatk --java-options "-Xmx8g" ApplyBQSR -R ref.fa -I $bam --bqsr-recal-file recal.table -O ${sample}.bqsr.bam
    """
}

// Variant calling on one 10 Mb shard: re-assembles reads in active regions. Peak memory in the unsharded run was 1.7 GB.
// On AWS (CR_CPU) Slurm places tasks by cpus, so two shards share a 4 vCPU node; the memory request is not reserved there.
process CALL {
    container 'docker.io/broadinstitute/gatk:4.7.0.0'
    cpus 2
    memory '7 GB'

    input:
    tuple val(sample), path(bam), path(bai), val(shard), val(interval)
    path ref

    output:
    tuple val(sample), path("${sample}.part${shard}.vcf.gz"), path("${sample}.part${shard}.vcf.gz.tbi"), emit: vcf

    script:
    """
    gatk --java-options "-Xmx5g" HaplotypeCaller -R ref.fa -I $bam -L $interval -O ${sample}.part${shard}.vcf.gz --native-pair-hmm-threads ${task.cpus}
    """
}

// Join the shards back, in genome order (shard numbers 1 to 7 sort the same way as the positions).
process MERGE_VCFS {
    container 'docker.io/broadinstitute/gatk:4.7.0.0'
    cpus 1
    memory '4 GB'
    publishDir '/shared/nextflow/results/wgs', mode: 'copy'

    input:
    tuple val(sample), path(parts), path(tbis)

    output:
    tuple val(sample), path("${sample}.vcf.gz"), path("${sample}.vcf.gz.tbi"), emit: vcf

    script:
    """
    inputs=\$(ls ${sample}.part*.vcf.gz | sort | sed 's/^/-I /' | tr '\\n' ' ')
    gatk --java-options "-Xmx3g" MergeVcfs \$inputs -O ${sample}.vcf.gz
    """
}

// One HTML report of the fastp and duplicate metrics.
process MULTIQC {
    container 'quay.io/biocontainers/multiqc:1.35--pyhdfd78af_2'
    cpus 1
    memory '2 GB'
    publishDir '/shared/nextflow/results/wgs', mode: 'copy'

    input:
    path inputs

    output:
    path 'multiqc_report.html'

    script:
    """
    multiqc .
    """
}

// Variants per chromosome: Oxbow reads the VCF into Arrow, Polars counts. Small and fast; the point is the Arrow route, not the CPU.
// shortcut: pip installs oxbow and polars at every run (needs internet on the compute); bake an image if this step is kept.
process ARROW_SUMMARY {
    container 'docker.io/library/python:3.13-trixie'
    cpus 1
    memory '2 GB'
    publishDir '/shared/nextflow/results/wgs', mode: 'copy'

    input:
    tuple val(sample), path(vcf), path(tbi)
    path script

    output:
    path "${sample}.variants_per_chrom.tsv"

    script:
    """
    pip install --quiet oxbow polars
    python $script $vcf | tee ${sample}.variants_per_chrom.tsv
    """
}

// Accuracy: compare our calls with the GIAB truth set inside its high-confidence regions (RTG vcfeval: precision, sensitivity).
process EVAL {
    container 'quay.io/biocontainers/rtg-tools:3.13--hdfd78af_0'
    cpus 2
    memory '6 GB'
    publishDir '/shared/nextflow/results/wgs', mode: 'copy'

    input:
    tuple val(sample), path(vcf), path(tbi)
    path ref
    path truth
    path truth_tbi
    path truth_bed

    output:
    path "${sample}.eval_summary.txt"

    script:
    """
    export RTG_MEM=4g
    rtg format -o ref.sdf $ref
    rtg vcfeval -b $truth -c $vcf -t ref.sdf -e $truth_bed --region chr20 -o eval
    cp eval/summary.txt ${sample}.eval_summary.txt
    """
}

// Functional annotation (optional): for each variant, which gene it falls in and what it does to the protein
// (missense, synonymous, intron, intergenic...) and an impact class. MANE database: one reference transcript per gene.
// Not a medical interpretation (that needs clinical databases such as ClinVar and an expert).
process SNPEFF {
    container 'quay.io/biocontainers/snpeff:5.4.0c--hdfd78af_0'
    cpus 2
    memory '6 GB'
    publishDir '/shared/nextflow/results/wgs', mode: 'copy'

    input:
    tuple val(sample), path(vcf), path(tbi)
    path db

    output:
    path "${sample}.snpeff.vcf.gz"
    path "${sample}.effects.tsv"
    path "${sample}.snpeff.html"

    script:
    """
    snpEff -Xmx4g -dataDir ${db} -stats ${sample}.snpeff.html GRCh38.mane.1.5.ensembl ${vcf} > ${sample}.snpeff.vcf
    # first annotation of each variant is the most severe one; pipefail makes this fail if nothing carries ANN=
    grep -v '^#' ${sample}.snpeff.vcf | grep -o 'ANN=[^;[:space:]]*' | awk -F'|' '{print \$2}' | sort | uniq -c | sort -rn | awk '{print \$2 "\t" \$1}' > ${sample}.effects.tsv
    # an unknown contig gives an empty effect or ERROR_*: a naming mismatch must fail, not pass silently
    awk -F'\\t' '\$1=="" || \$1 ~ /^ERROR/ {bad=1} END {exit bad}' ${sample}.effects.tsv
    gzip ${sample}.snpeff.vcf
    """
}
