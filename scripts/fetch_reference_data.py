#!/usr/bin/env python3
"""
fetch_reference_data.py — re-download the small set of reference inputs from NCBI.

Purpose
-------
The audited repository contains the GenBank/FASTA inputs needed by the analysis.
This script makes those inputs reproducible from accession numbers instead of
depending on local copies, and it VERIFIES them after download.

Design constraints (deliberate)
------------------------------
* Default is --dry-run: print exactly what would be fetched and write nothing.
* Existing files are NEVER overwritten unless --force is passed. Research data
  is preserved by default.
* Every download is verified against an expected shape (CDS count, or, for the
  mecA CDS, length divisibility by 3 and absence of internal stops).
* If a download or verification fails, the script exits non-zero and leaves the
  previous file untouched. It never writes a placeholder.

Accessions
----------
  CP011526.1  S. aureus subsp. aureus DSM 20231 chromosome, complete genome
  CP011527.1  S. aureus subsp. aureus DSM 20231 plasmid, complete sequence
  NG_047938.1 S. aureus N315 mecA (PBP2a) gene, complete CDS

Usage
-----
    python scripts/fetch_reference_data.py --dry-run
    python scripts/fetch_reference_data.py --force --outdir data/exports/phase23
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("requests is required: pip install requests")

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
POLITE_DELAY = 0.34  # <= 3 requests/sec without an NCBI API key

TARGETS = [
    {
        "accession": "CP011526.1",
        "filename": "CP011526.1.gb",
        "expected_cds": 2705,
        "expected_marker": "2755072",
    },
    {
        "accession": "CP011527.1",
        "filename": "CP011527.1.gb",
        "expected_cds": 29,
        "expected_marker": "27490",
    },
    {
        "accession": "NG_047938.1",
        "filename": "mecA_resistance_reference.fasta",
        "expected_cds": None,       # validated by translation instead
        "expected_marker": None,
    },
]


def fetch(accession: str, timeout: int = 60) -> str:
    params = {
        "db": "nuccore",
        "id": accession,
        "rettype": "gb" if accession.endswith((".1", ".2")) and accession.startswith("CP") else "fasta",
        "retmode": "text",
    }
    resp = requests.get(EUTILS, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def count_cds(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.startswith("     CDS"))


def count_fasta(path: Path) -> int:
    if not path.exists() or path.stat().st_size == 0:
        return 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        return sum(1 for line in fh if line.startswith(">"))


def fasta_length(path: Path) -> int:
    if not path.exists() or path.stat().st_size == 0:
        return 0
    total = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.startswith(">"):
                total += len(line.strip())
    return total


def verify_nucleotide_cds(path: Path) -> "tuple[bool, str]":
    """A usable protein-coding CDS must be divisible by 3 and stop-codon free in frame 1."""
    parts = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.startswith(">"):
                parts.append(line.strip())
    seq = "".join(parts).upper()
    if not seq:
        return False, "empty sequence"
    if set(seq) - set("ACGTN"):
        return False, "not a pure nucleotide sequence"
    if len(seq) % 3 != 0:
        return False, f"length {len(seq)} is not divisible by 3 (not a complete CDS)"

    bases = "TCAG"
    aas = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSSSVVVVAAAADDEEGGGG"
    table, i = {}, 0
    for a in bases:
        for b in bases:
            for c in bases:
                table[a + b + c] = aas[i]
                i += 1
    prot = "".join(table.get(seq[j:j + 3], "X") for j in range(0, len(seq) - 2, 3))
    stops = prot.count("*")
    if stops:
        return False, f"{stops} internal stop codon(s) in frame 1"
    if not prot.startswith("M"):
        return False, "frame 1 does not start with M (possible wrong strand/frame)"
    return True, f"{len(seq)} bp / {len(prot)} aa, single ORF starting with M"


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch AMR-LitMap reference inputs from NCBI")
    ap.add_argument("--dry-run", action="store_true", default=True,
                    help="print actions only (default)")
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    ap.add_argument("--outdir", default="data/exports/phase23", help="output directory")
    ap.add_argument("--include-meca-fasta", action="store_true",
                    help="also fetch NG_047938.1 as FASTA (the default local copy is a FASTA)")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    if not args.dry_run:
        outdir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("fetch_reference_data.py")
    print("=" * 70)
    if args.dry_run:
        print("MODE: dry-run (no files will be written)\n")
    else:
        print("MODE: live fetch\n")

    failures = 0
    for tgt in TARGETS:
        dest = outdir / tgt["filename"]
        print(f"- {tgt['accession']}  ->  {dest}")
        if dest.exists() and not args.force and not args.dry_run:
            print(f"    exists and --force not given; leaving untouched (preserve)")
            continue

        if args.dry_run:
            print(f"    would GET {EUTILS} (db=nuccore, id={tgt['accession']})")
            continue

        try:
            text = fetch(tgt["accession"])
        except Exception as exc:  # noqa: BLE001
            print(f"    FETCH FAILED: {exc}")
            failures += 1
            continue

        if tgt["expected_cds"] is not None:
            found = count_cds(text)
            if found != tgt["expected_cds"]:
                print(f"    VERIFY FAILED: {found} CDS features, expected {tgt['expected_cds']}")
                failures += 1
                continue
            if tgt["expected_marker"] and tgt["expected_marker"] not in text[:2000]:
                print(f"    VERIFY FAILED: LOCUS marker {tgt['expected_marker']} not found")
                failures += 1
                continue
            print(f"    verified: {found} CDS, marker {tgt['expected_marker']} present")
        else:
            # Nucleotide FASTA: verify it is a clean CDS before accepting it.
            tmp = outdir / ".tmp_fetch_check"
            tmp.write_text(text, encoding="utf-8")
            ok, msg = verify_nucleotide_cds(tmp)
            tmp.unlink(missing_ok=True)
            if not ok:
                print(f"    VERIFY FAILED: {msg}")
                print("    Refusing to replace the existing reference. Re-download manually and")
                print("    confirm the CDS coordinates before using it as a BLAST query.")
                failures += 1
                continue
            print(f"    verified: {msg}")

        if args.dry_run:
            continue
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(dest)  # atomic-ish replace
        print(f"    wrote {dest} ({dest.stat().st_size:,} B)")

        time.sleep(POLITE_DELAY)

    print("\n" + "-" * 70)
    if failures:
        print(f"RESULT: {failures} target(s) failed; existing files were not replaced")
        return 1
    print("RESULT: all targets verified" if not args.dry_run else "RESULT: dry-run complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
