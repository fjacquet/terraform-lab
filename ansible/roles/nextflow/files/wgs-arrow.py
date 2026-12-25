"""Count the variants of a VCF per chromosome. Oxbow reads the VCF straight into Arrow, Polars aggregates it.

Usage: python wgs-arrow.py calls.vcf.gz   (prints "chrom<TAB>count", exits 1 if there is no variant)
"""

import sys

import oxbow
import polars as pl


def summarize(path: str) -> dict[str, int]:
    # Only the columns we need: no INFO, no genotypes, so Arrow does not build what we never read.
    frame = oxbow.from_vcf(path, fields=["chrom"], info_fields=[], samples=[]).pl()
    counts = frame.group_by("chrom").agg(pl.len().alias("n")).sort("chrom")
    return {str(chrom): n for chrom, n in counts.iter_rows()}


if __name__ == "__main__":
    counts = summarize(sys.argv[1])
    if not counts:
        sys.exit("no variant in " + sys.argv[1])
    for chrom, n in counts.items():
        print(f"{chrom}\t{n}")
