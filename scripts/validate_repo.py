#!/usr/bin/env python3
"""
validate_repo.py — dependency-free integrity and reproducibility gate for AMR-LitMap.

Design rules
------------
* Standard library only (no pandas / numpy / streamlit) so CI can run it with a
  bare Python interpreter.
* Separates three severities:
    ERROR : an internal contradiction that makes a published number unreliable.
    WARN  : a known, tracked defect (see CHANGELOG.md) or a deferred gap.
    INFO  : reported context, not a failure.
* Exit code 0 when there are no ERRORs; exit 1 when any ERROR exists.
  Use --strict to also fail on WARN (the target state after Phase A).
* This script never modifies data. It only reads.

Usage
-----
    python scripts/validate_repo.py
    python scripts/validate_repo.py --strict
    python scripts/validate_repo.py --json report.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ERRORS: "list[OrderedDict]" = []
WARNS: "list[OrderedDict]" = []
INFOS: "list[OrderedDict]" = []

# Known false-positive tokens that must never appear as gene identifiers.
FALSE_POSITIVE_GENES = {"bladder"}
# Known priority labels used by the phase-21 adjudication.
VALID_PRIORITIES = {
    "P1_DIRECT_EXPERIMENTAL_EVIDENCE",
    "P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION",
    "P3_CONTEXT_ONLY_NOT_VALIDATED",
}
# Genuine expected values from the audited dataset (used as regression anchors).
EXPECTED_RECORDS = 113
EXPECTED_PROTEINS = 2734
EXPECTED_CHROMOSOME_CDS = 2705
EXPECTED_PLASMID_CDS = 29
EXPECTED_CANDIDATES = 13
EXPECTED_CANDIDATE_MASTER_FIXED = 12
EXPECTED_MECA_AUDIT = 182


def _add(severity: str, code: str, message: str, detail: str = "") -> None:
    bucket = {"ERROR": ERRORS, "WARN": WARNS, "INFO": INFOS}[severity]
    bucket.append(OrderedDict([("code", code), ("message", message), ("detail", detail)]))


def _read_csv(path: Path) -> "list[dict]":
    """Read a CSV tolerantly. Returns [] if missing/empty."""
    if not path.exists():
        return []
    if path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _header(path: Path) -> "list[str]":
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        first = fh.readline()
    return next(csv.reader([first]))


def _has_bom(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            return fh.read(3) == b"\xef\xbb\xbf"
    except OSError:
        return False


def _count_fasta(path: Path) -> int:
    if not path.exists() or path.stat().st_size == 0:
        return 0
    n = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith(">"):
                n += 1
    return n


def _fasta_length(path: Path) -> int:
    if not path.exists() or path.stat().st_size == 0:
        return 0
    total = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith(">"):
                continue
            total += len(line.strip())
    return total


def _translate_nucleotide(seq: str) -> str:
    """Translate a nucleotide sequence in frame 1 (standard code)."""
    bases = "TCAG"
    aas = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSSSVVVVAAAADDEEGGGG"
    table = {}
    i = 0
    for a in bases:
        for b in bases:
            for c in bases:
                table[a + b + c] = aas[i]
                i += 1
    seq = seq.upper()
    return "".join(table.get(seq[j:j + 3], "X") for j in range(0, len(seq) - 2, 3))


def _is_nucleotide(seq: str) -> bool:
    return bool(seq) and set(seq.upper()) <= {"A", "C", "G", "T", "N"}


def _count_cds(genbank: Path) -> int:
    if not genbank.exists():
        return -1
    n = 0
    with genbank.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("     CDS"):
                n += 1
    return n


def _graphml_stats(path: Path) -> "tuple[int, int]":
    if not path.exists():
        return (-1, -1)
    text = path.read_text(encoding="utf-8", errors="replace")
    return (len(re.findall(r"<node[ >]", text)), len(re.findall(r"<edge[ >]", text)))


# -----------------------------------------------------------------------------
# A. Repository hygiene
# -----------------------------------------------------------------------------
def check_hygiene() -> None:
    readme = ROOT / "README.md"
    if not readme.exists():
        _add("ERROR", "HYG-001", "README.md is missing")
    elif len(readme.read_text(encoding="utf-8", errors="replace")) < 1500:
        _add("ERROR", "HYG-001", "README.md is too short to serve as the project entry point")

    gi = ROOT / ".gitignore"
    if not gi.exists():
        _add("ERROR", "HYG-002", ".gitignore is missing")
    else:
        if _has_bom(gi):
            _add("ERROR", "HYG-003", ".gitignore starts with a UTF-8 BOM (breaks tooling)")
        text = gi.read_text(encoding="utf-8", errors="replace")
        bad = [ln.strip() for ln in text.splitlines()
               if ln.strip() in {"data/", "results/", "*.pdf", "*.fasta", "*.faa", "*.gb", "*.fna"}]
        if bad:
            _add("ERROR", "HYG-004",
                 ".gitignore contains overly broad rules that would exclude deliverables",
                 f"offending rules: {', '.join(bad)}")

    for forbidden in [".env", ".env.local", "secrets.json", "id_rsa", "id_ed25519"]:
        if (ROOT / forbidden).exists():
            _add("ERROR", "HYG-005", f"Possible secret/identity file in repo root: {forbidden}")

    big = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in {".git", "AgentScientist", "AgentScientistHome", "Temp", "Backups"}]
        for f in fn:
            p = Path(dp) / f
            try:
                if p.stat().st_size > 25_000_000:
                    big.append((str(p.relative_to(ROOT)), p.stat().st_size))
            except OSError:
                pass
    if big:
        _add("WARN", "HYG-006", "Files larger than 25 MB present (review whether Git LFS is needed)",
             "; ".join(f"{n} ({s/1e6:.1f} MB)" for n, s in big))


# -----------------------------------------------------------------------------
# B. Literature record integrity
# -----------------------------------------------------------------------------
def check_literature() -> None:
    meta_path = ROOT / "data/processed/metadata_complete_v2.csv"
    ev_path = ROOT / "data/evidence/evidence_extracted_v3.csv"
    rev_path = ROOT / "data/exports/reviewed_species_gene_evidence.csv"

    meta = _read_csv(meta_path)
    ev = _read_csv(ev_path)
    rev = _read_csv(rev_path)

    if not meta:
        _add("ERROR", "LIT-001", "metadata_complete_v2.csv missing or empty")
        return
    if len(meta) != EXPECTED_RECORDS:
        _add("WARN", "LIT-002", f"metadata row count is {len(meta)}, expected {EXPECTED_RECORDS}")

    meta_pmids = [str(r.get("PMID", "")).strip() for r in meta]
    if any(not p for p in meta_pmids):
        _add("ERROR", "LIT-003", "metadata contains rows with an empty PMID")
    if len(set(meta_pmids)) != len(meta_pmids):
        dupes = [p for p, c in Counter(meta_pmids).items() if c > 1]
        _add("ERROR", "LIT-004", f"metadata contains duplicate PMIDs: {dupes[:10]}")

    abstracts = sum(1 for r in meta if str(r.get("abstract", "")).strip() not in {"", "NA", "nan"})
    _add("INFO", "LIT-005", f"{abstracts}/{len(meta)} records have a non-empty abstract")

    if not ev:
        _add("ERROR", "LIT-010", "evidence_extracted_v3.csv missing or empty")
        return
    if len(ev) != EXPECTED_RECORDS:
        _add("WARN", "LIT-011", f"evidence row count is {len(ev)}, expected {EXPECTED_RECORDS}")
    ev_pmids = [str(r.get("PMID", "")).strip() for r in ev]
    if len(set(ev_pmids)) != len(ev_pmids):
        _add("ERROR", "LIT-012", "evidence table contains duplicate PMIDs")

    missing = set(ev_pmids) - set(meta_pmids)
    if missing:
        _add("ERROR", "LIT-013", f"{len(missing)} evidence PMIDs absent from metadata",
             ", ".join(sorted(missing)[:10]))

    if rev:
        rev_pmids = {str(r.get("PMID", "")).strip() for r in rev}
        if rev_pmids != set(ev_pmids):
            _add("WARN", "LIT-014",
                 "reviewed_species_gene_evidence.csv PMIDs differ from evidence_extracted_v3.csv",
                 f"only-in-reviewed={len(rev_pmids - set(ev_pmids))} "
                 f"only-in-v3={len(set(ev_pmids) - rev_pmids)}")

    # Per-field annotation counts + known false positive in the data layer.
    fields = ["species", "genes", "mechanisms", "antibiotics"]
    counts = {}
    for f in fields:
        if f not in (ev[0] if ev else {}):
            _add("WARN", "LIT-020", f"evidence table has no '{f}' column")
            continue
        vals = [str(r.get(f, "")) for r in ev]
        populated = [v for v in vals if v.strip().upper() not in {"NA", "NAN", "NONE", ""}]
        counts[f] = len(populated)
        hits = sorted({v.strip() for v in populated if v.strip().lower() in FALSE_POSITIVE_GENES})
        if hits:
            _add("WARN", "LIT-021",
                 f"false-positive token(s) present in the raw '{f}' column: {hits}",
                 "source preserved; normalized copy is data/evidence/evidence_extracted_v4_normalized.csv")
    _add("INFO", "LIT-022", "annotated records per field", str(counts))

    total_annotated = sum(
        1 for r in ev
        if any(str(r.get(f, "")).strip().upper() not in {"NA", "NAN", "NONE", ""} for f in fields if f in r)
    )
    both = sum(
        1 for r in ev
        if str(r.get("species", "")).strip().upper() not in {"NA", ""}
        and str(r.get("genes", "")).strip().upper() not in {"NA", ""}
    )
    _add("INFO", "LIT-023", "records with any annotation / records with species AND gene",
         f"{total_annotated}/{EXPECTED_RECORDS} and {both}")


# -----------------------------------------------------------------------------
# C. Candidate annotations and genome evidence
# -----------------------------------------------------------------------------
def check_candidates() -> None:
    master_p = ROOT / "data/exports/phase24/AMR_FINAL_INTEGRATED_MASTER.csv"
    fixed_p = ROOT / "data/exports/phase24/AMR_Candidate_Gene_Master_FIXED.csv"
    master = _read_csv(master_p)
    fixed = _read_csv(fixed_p)

    if not master:
        _add("ERROR", "CAN-001", "AMR_FINAL_INTEGRATED_MASTER.csv missing or empty")
        return
    if len(master) != EXPECTED_CANDIDATES:
        _add("WARN", "CAN-002", f"candidate master has {len(master)} rows, expected {EXPECTED_CANDIDATES}")

    pending = sum(1 for r in master if "pending" in str(r.get("EvidenceStatus", "")).lower())
    confirmed = len(master) - pending
    if confirmed:
        _add("ERROR", "CAN-003",
             f"{confirmed} candidate(s) are labelled without 'validation pending'",
             "annotation-only candidates must never read as confirmed")
    _add("INFO", "CAN-004", "candidate rows", f"{len(master)} total, {pending} pending, {confirmed} confirmed")

    cats = Counter(str(r.get("Category", "")) for r in master)
    _add("INFO", "CAN-005", "candidate categories", "; ".join(f"{k}={v}" for k, v in cats.most_common()))

    if fixed:
        master_ids = {str(r.get("ProteinID", "")).strip() for r in master}
        fixed_ids = {str(r.get("ProteinID", "")).strip() for r in fixed}
        dropped = sorted(master_ids - fixed_ids)
        if dropped:
            _add("WARN", "CAN-006",
                 f"{len(dropped)} candidate(s) in the master are absent from the FIXED gene master",
                 f"dropped: {', '.join(dropped)} (superseded by AMR_Candidate_Gene_Master_PHASEA_13.csv)")
        if len(fixed) != EXPECTED_CANDIDATE_MASTER_FIXED:
            _add("WARN", "CAN-007", f"FIXED master has {len(fixed)} rows, expected {EXPECTED_CANDIDATE_MASTER_FIXED}")

    # Summary cross-check
    s1 = ROOT / "data/exports/phase24/AMR_Evidence_Summary.csv"
    s2 = ROOT / "data/exports/phase24/AMR_FINAL_CATEGORY_SUMMARY.csv"
    a, b = _read_csv(s1), _read_csv(s2)
    if a and b:
        amap = {str(r.get("Category", "")).strip(): int(float(r.get("Count", 0) or 0)) for r in a}
        bmap = {str(r.get("Category", "")).strip(): int(float(r.get("Count", 0) or 0)) for r in b}
        if amap != bmap:
            _add("WARN", "CAN-008",
                 "AMR_Evidence_Summary.csv and AMR_FINAL_CATEGORY_SUMMARY.csv disagree",
                 f"only-in-summary={sorted(set(amap)-set(bmap))} "
                 f"only-in-final={sorted(set(bmap)-set(amap))} "
                 f"count-mismatches="
                 f"{ {k: (amap.get(k), bmap.get(k)) for k in set(amap) & set(bmap) if amap[k] != bmap[k]} } "
                 "(superseded by the *_PHASEA.csv pair, which agree and sum to 13)")
        if sum(amap.values()) != len(master):
            _add("WARN", "CAN-009",
                 f"KNOWN DEFECT (Phase A): category counts sum to {sum(amap.values())} "
                 f"but the master has {len(master)} rows",
                 "superseded by AMR_Evidence_Summary_PHASEA.csv / AMR_FINAL_CATEGORY_SUMMARY_PHASEA.csv, which are generated from the 13-row master and sum to 13")

    # mecA 182-row audit
    audit_p = ROOT / "data/exports/phase24/mecA_CORRECTED_182_RECORD_AUDIT.csv"
    audit = _read_csv(audit_p)
    if audit:
        classes = Counter(str(r.get("Classification", "")) for r in audit)
        unconf = classes.get("LOW_COVERAGE_UNCONFIRMED", 0)
        _add("INFO", "CAN-010", "mecA audit rows", f"{len(audit)} total, {unconf} LOW_COVERAGE_UNCONFIRMED")
        if unconf == len(audit):
            _add("INFO", "CAN-011",
                 "mecA audit contains zero confirming hits — expected for a self-genome search",
                 "this file must not be presented as a genome scan or as evidence of absence")
        qcov = []
        for r in audit:
            try:
                qcov.append(float(r.get("QueryCoverage", "nan")))
            except ValueError:
                pass
        over = [x for x in qcov if x > 1.0]
        if over:
            _add("WARN", "CAN-012",
                 f"KNOWN DEFECT (Phase A): {len(over)} mecA-audit rows report QueryCoverage > 1.0 "
                 f"(geometrically impossible)",
                 f"max={max(qcov):.3f} — reporting/coordinate defect, not biology")

    # BLASTP self-hit check
    hits_p = ROOT / "data/exports/phase24/AMR_BLASTP_Best_Hits.csv"
    hits = _read_csv(hits_p)
    if hits:
        self_hits = 0
        for r in hits:
            q = str(r.get("Query", "")).strip()
            s = str(r.get("Subject", "")).strip()
            if s.startswith("CP011526.1_") and s[len("CP011526.1_"):] == q:
                self_hits += 1
        _add("INFO", "CAN-013", "BLASTP best-hit rows", f"{len(hits)} total, {self_hits} are self-hits")
        if self_hits == len(hits):
            _add("WARN", "CAN-014",
                 "every reported BLASTP best hit is a self-hit (100% identity, e-value 0)",
                 "the search was intra-genome; a reference-database search is still required")


# -----------------------------------------------------------------------------
# D. Validation cascade
# -----------------------------------------------------------------------------
def check_validation() -> None:
    v_edges = ROOT / "data/exports/phase19C_validated_edges.csv"
    if v_edges.exists():
        rows = _read_csv(v_edges)
        if len(rows) == 0:
            _add("WARN", "VAL-001",
                 "phase19C_validated_edges.csv has a header but no data rows",
                 "consistent with phase21M 'validated_edges: 0', but the empty file gives no rationale")
        else:
            _add("INFO", "VAL-002", f"validated edges present: {len(rows)}")

    o = ROOT / "data/exports/phase21O/phase21O_validated_candidates.csv"
    oruns = _read_csv(o)
    if oruns:
        bad = 0
        for r in oruns:
            try:
                pos = float(str(r.get("Positive", "0")).strip())
                tot = float(str(r.get("Total", "0")).strip())
                prev = str(r.get("Prevalence", "0")).strip().rstrip("%")
                prev_f = float(prev)
                if tot <= 0:
                    bad += 1
                    continue
                expected = round(pos / tot * 100, 2)
                if abs(expected - prev_f) > 0.02:
                    bad += 1
                    _add("ERROR", "VAL-003",
                         f"prevalence mismatch for {r.get('Species')}/{r.get('Gene')}",
                         f"{pos}/{tot} = {expected}% but file says {prev_f}%")
            except (TypeError, ValueError):
                bad += 1
        if bad == 0:
            _add("INFO", "VAL-004", f"phase21O prevalence arithmetic verified for {len(oruns)} rows")
        else:
            _add("ERROR", "VAL-005", f"{bad} phase21O row(s) fail prevalence arithmetic")

    prio = ROOT / "data/exports/phase21M_priority_audit/phase21M_species_gene_priority.csv"
    prows = _read_csv(prio)
    if prows:
        unknown = {str(r.get("priority", "")) for r in prows} - VALID_PRIORITIES
        if unknown:
            _add("WARN", "VAL-006", "unrecognised priority label(s)", ", ".join(sorted(unknown)))
        _add("INFO", "VAL-007", "priority pairs", f"{len(prows)} rows; "
             f"{dict(Counter(str(r.get('priority')) for r in prows))}")

    summ = ROOT / "data/exports/phase21M_priority_audit/phase21M_summary.json"
    if summ.exists():
        try:
            d = json.loads(summ.read_text(encoding="utf-8"))
            _add("INFO", "VAL-008", "phase21M validated_edges", str(d.get("validated_edges", "n/a")))
        except Exception as exc:  # noqa: BLE001
            _add("ERROR", "VAL-009", f"phase21M_summary.json is not valid JSON: {exc}")


# -----------------------------------------------------------------------------
# E. Network state
# -----------------------------------------------------------------------------
def check_network() -> None:
    v3 = ROOT / "results/network_analysis_v3/species_gene_network.graphml"
    n3, e3 = _graphml_stats(v3)
    if n3 >= 0:
        _add("INFO", "NET-001", "network_analysis_v3 species_gene graph", f"{n3} nodes, {e3} edges")
        if e3 == 0 and n3 > 1:
            _add("ERROR", "NET-002", "graph has nodes but no edges")

    for name in ["species_gene", "gene_mech", "mech_abx"]:
        p = ROOT / f"results/network_analysis/{name}_network.graphml"
        n, e = _graphml_stats(p)
        if n == 0 and e == 0:
            _add("INFO", "NET-003", f"results/network_analysis/{name}_network.graphml", "empty (0 nodes, 0 edges)")
        elif e > 0:
            metrics = ROOT / f"results/network_analysis/{name}_metrics.csv"
            mrows = _read_csv(metrics)
            if not mrows:
                _add("ERROR", "NET-004",
                     f"{name} network has edges but its metrics file has no rows",
                     "topology metrics would be missing for a non-trivial network")

    for name in ["species_gene", "gene_mech", "mech_abx"]:
        m = ROOT / f"results/network_analysis/{name}_metrics.csv"
        if m.exists() and m.stat().st_size > 0 and len(_read_csv(m)) == 0:
            _add("INFO", "NET-005", f"{name}_metrics.csv", "header only (no nodes to score)")

    stale = []
    for d in ["phase5", "phase7", "phase12"]:
        p = ROOT / "results" / d
        if p.is_dir():
            pngs = list(p.glob("*.png"))
            if pngs:
                stale.append(f"{d} ({len(pngs)} PNGs)")
    if stale:
        _add("INFO", "NET-006", "Figures that may predate the reconciled dataset",
             "regenerate from canonical data: " + ", ".join(stale))


# -----------------------------------------------------------------------------
# F. Empty / header-only outputs
# -----------------------------------------------------------------------------
def check_empty_outputs() -> None:
    zero = []
    for dp, dn, fn in os.walk(ROOT / "data" / "exports"):
        for f in fn:
            p = Path(dp) / f
            try:
                if p.stat().st_size == 0:
                    zero.append(str(p.relative_to(ROOT)))
            except OSError:
                pass
    if zero:
        _add("WARN", "EMPTY-001", f"{len(zero)} zero-byte file(s) under data/exports",
             "; ".join(zero[:12]) + (" …" if len(zero) > 12 else ""))

    header_only = []
    for dp, dn, fn in os.walk(ROOT / "data" / "exports"):
        for f in fn:
            if not f.lower().endswith(".csv"):
                continue
            p = Path(dp) / f
            try:
                if p.stat().st_size == 0:
                    continue
                with p.open("r", encoding="utf-8-sig", errors="replace", newline="") as fh:
                    lines = [ln for ln in fh if ln.strip()]
                if len(lines) == 1:
                    header_only.append(str(p.relative_to(ROOT)))
            except OSError:
                pass
    if header_only:
        _add("WARN", "EMPTY-002", f"{len(header_only)} CSV(s) contain a header and no rows",
             "; ".join(header_only[:12]) + (" …" if len(header_only) > 12 else ""))


# -----------------------------------------------------------------------------
# G. Reproducibility anchors
# -----------------------------------------------------------------------------
def check_reproducibility() -> None:
    for script in ["scripts/bootstrap.py", "scripts/run_all.py", "scripts/validate_repo.py",
                   "scripts/fetch_reference_data.py"]:
        if not (ROOT / script).exists():
            _add("ERROR", "REPRO-001", f"required pipeline script missing: {script}")

    for req in ["requirements.txt", "requirements-lock.txt"]:
        if not (ROOT / req).exists():
            _add("WARN", "REPRO-002", f"{req} missing")

    chrom = ROOT / "data/exports/phase23/CP011526.1.gb"
    plas = ROOT / "data/exports/phase23/CP011527.1.gb"
    if chrom.exists():
        cds = _count_cds(chrom)
        if cds != EXPECTED_CHROMOSOME_CDS:
            _add("WARN", "REPRO-003", f"chromosome CDS count is {cds}, expected {EXPECTED_CHROMOSOME_CDS}")
        text = chrom.read_text(encoding="utf-8", errors="replace")
        if "2755072" not in text[:2000]:
            _add("WARN", "REPRO-004", "CP011526.1.gb does not state 2,755,072 bp in its LOCUS line")
    else:
        _add("ERROR", "REPRO-005", "CP011526.1.gb is missing")

    if plas.exists():
        cds = _count_cds(plas)
        if cds != EXPECTED_PLASMID_CDS:
            _add("WARN", "REPRO-006", f"plasmid CDS count is {cds}, expected {EXPECTED_PLASMID_CDS}")
    else:
        _add("ERROR", "REPRO-007", "CP011527.1.gb is missing")

    proteins = ROOT / "data/exports/phase24/AMR_All_Proteins.faa"
    n = _count_fasta(proteins)
    if n != EXPECTED_PROTEINS:
        _add("WARN", "REPRO-008", f"AMR_All_Proteins.faa has {n} records, expected {EXPECTED_PROTEINS}")

    combined = ROOT / "data/exports/phase24/DSM20231_proteins.fasta"
    nc = _count_fasta(combined)
    if nc != EXPECTED_PROTEINS:
        _add("WARN", "REPRO-009", f"DSM20231_proteins.fasta has {nc} records, expected {EXPECTED_PROTEINS}")

    ref = ROOT / "data/exports/phase23/mecA_resistance_reference.fasta"
    if not ref.exists():
        _add("ERROR", "REPRO-012", "mecA_resistance_reference.fasta is missing")
    else:
        if _count_fasta(ref) != 1:
            _add("WARN", "REPRO-010", "mecA_resistance_reference.fasta should contain exactly 1 record")
        # Read the sequence explicitly (the file is a nucleotide CDS, not a protein).
        seq_parts = []
        with ref.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.startswith(">"):
                    seq_parts.append(line.strip())
        seq = "".join(seq_parts)
        _add("INFO", "REPRO-011", "mecA reference length", f"{len(seq)} bp, {len(_translate_nucleotide(seq))} aa in frame 1")
        if _is_nucleotide(seq):
            if len(seq) % 3 != 0:
                _add("WARN", "REPRO-013",
                     "BLOCKER FOR PHASE B: mecA reference length is not divisible by 3, so it cannot be a complete CDS",
                     f"length={len(seq)} bp; a BLAST query built from this file will be frame-shifted")
            prot = _translate_nucleotide(seq)
            stops = prot.count("*")
            if stops > 0:
                _add("WARN", "REPRO-014",
                     f"BLOCKER FOR PHASE B: mecA reference contains {stops} internal stop codons in frame 1 and is not a clean CDS",
                     "re-download NG_047938.1 and verify the CDS (single ORF, starts with M, "
                     "~698-740 aa) before any reference-database search; the current file is not fit for use as a query")
        else:
            _add("INFO", "REPRO-015", "mecA reference is protein-formatted",
                 "length check skipped")


# -----------------------------------------------------------------------------
# H. Documentation
# -----------------------------------------------------------------------------
def check_docs() -> None:
    for doc in ["docs/DATA_DICTIONARY.md", "docs/METHODOLOGY.md", "docs/EVIDENCE_GRADING.md",
                "docs/REPRODUCIBILITY.md", "docs/GITHUB_WORKFLOW.md", "docs/AUDIT_SUMMARY.md"]:
        if not (ROOT / doc).exists():
            _add("WARN", "DOC-001", f"documentation missing: {doc}")
    ch = ROOT / "CHANGELOG.md"
    if ch.exists() and "Unreleased" not in ch.read_text(encoding="utf-8", errors="replace"):
        _add("WARN", "DOC-002", "CHANGELOG.md has no Unreleased section")



# -----------------------------------------------------------------------------
# Phase A artifacts (recovered candidate, reconciled summaries, verification,
# normalized evidence, empty-output register, blocked reference repair)
# -----------------------------------------------------------------------------
def check_phasea() -> None:
    base = ROOT / "data/exports/phase24"
    rec_p = base / "AMR_Candidate_Gene_Master_PHASEA_13.csv"
    ver_p = base / "AMR_Candidate_Verification_PHASEA.csv"
    s1 = base / "AMR_Evidence_Summary_PHASEA.csv"
    s2 = base / "AMR_FINAL_CATEGORY_SUMMARY_PHASEA.csv"
    ev4 = ROOT / "data/evidence/evidence_extracted_v4_normalized.csv"
    reg = ROOT / "data/exports/PHASEA_empty_outputs_register.csv"
    attempt = ROOT / "reports/PHASEA_mecA_reference_repair_attempt.json"

    rec = _read_csv(rec_p)
    if len(rec) != 13:
        _add("WARN", "PA-001", f"Phase A recovered master has {len(rec)} rows, expected 13")
    elif "AKJ18188.1" not in {r.get("ProteinID","") for r in rec}:
        _add("ERROR", "PA-002", "AKJ18188.1 is not present in the Phase A recovered master")
    else:
        _add("INFO", "PA-003", "Phase A recovered master", "13 rows including AKJ18188.1")

    a, b = _read_csv(s1), _read_csv(s2)
    if a and b:
        if a != b:
            _add("ERROR", "PA-004", "Phase A summary files still disagree")
        elif sum(int(r["Count"]) for r in a) != 13:
            _add("ERROR", "PA-005", "Phase A summary counts do not sum to 13")
        else:
            _add("INFO", "PA-006", "Phase A summaries", "identical and sum to 13")

    ver = _read_csv(ver_p)
    if len(ver) != 13:
        _add("WARN", "PA-007", f"Phase A verification table has {len(ver)} rows, expected 13")
    else:
        bad = [r["ProteinID"] for r in ver
               if any(r[k] != "yes" for k in ("InCandidateFASTA","InProteomeFASTA",
                                             "LengthMatches","CoordinatesValid"))]
        if bad:
            _add("ERROR", "PA-008", "Phase A verification failures", ", ".join(bad))
        else:
            _add("INFO", "PA-009", "Phase A verification", "13/13 present, lengths and coordinates consistent")
        mismatch = [r["ProteinID"] for r in ver if r["MasterBestHitMatchesBLASTPTbl"] != "yes"]
        if mismatch:
            _add("WARN", "PA-010",
                 "Phase A: master BestHit differs from the BLAST table for " + ", ".join(mismatch),
                 "master reports a self-hit while the BLAST table reports a paralog "
                 "(cosmetic circularity in the master column; not re-annotated in Phase A)")

    e4 = _read_csv(ev4)
    if e4:
        if len(e4) != 113:
            _add("WARN", "PA-011", f"normalized evidence has {len(e4)} rows, expected 113")
        if any("bladder" in str(r.get("genes","")).lower() for r in e4):
            _add("ERROR", "PA-012", "normalized evidence still contains 'bladder'")
        else:
            _add("INFO", "PA-013", "normalized evidence",
                 f"{len(e4)} rows, 'bladder' removed; populated="
                 f"{ {f: sum(1 for r in e4 if r[f]!='NA') for f in ('species','genes','mechanisms','antibiotics')} }")
    else:
        _add("ERROR", "PA-014", "normalized evidence file missing or empty")

    if reg.exists() and len(_read_csv(reg)) >= 15:
        _add("INFO", "PA-015", "empty-output register", f"{len(_read_csv(reg))} entries accounted for")
    else:
        _add("WARN", "PA-016", "empty-output register missing or short")

    if attempt.exists():
        try:
            d = json.loads(attempt.read_text(encoding="utf-8"))
            res = d["attempts"][0]["result"] if d.get("attempts") else "UNKNOWN"
            if res == "BLOCKED_BY_NETWORK":
                _add("WARN", "PA-017",
                     "mecA reference repair BLOCKED (no outbound network); original left untouched",
                     "re-run scripts/fetch_reference_data.py when network is available; "
                     "scripts/validate_repo.py --strict will keep failing until then")
            else:
                _add("INFO", "PA-018", "mecA reference repair", res)
        except Exception as exc:  # noqa: BLE001
            _add("ERROR", "PA-019", f"repair attempt file unreadable: {exc}")
    else:
        _add("WARN", "PA-020", "mecA reference repair attempt not recorded")


# -----------------------------------------------------------------------------
# Phase B artifacts (grading, discrepancy, mecA UNRESOLVED, unresolved register,
# dashboard, deck)
# -----------------------------------------------------------------------------
def check_phaseb() -> None:
    base = ROOT / "data/exports/phase24"
    grad_p = base / "AMR_Candidate_Grading_PHASEB.csv"
    disc_p = ROOT / "reports/PHASEB_AKJ18246_1_discrepancy.json"
    mec_p = ROOT / "reports/PHASEB_mecA_status_UNRESOLVED.json"
    unr_p = ROOT / "reports/PHASEB_unresolved_issues.csv"
    dash_p = ROOT / "reports/PHASEB_dashboard.html"
    deck_p = ROOT / "reports/PHASEB_Presentation.html"

    grad = _read_csv(grad_p)
    if len(grad) != 13:
        _add("WARN", "PB-001", f"grading table has {len(grad)} rows, expected 13")
    else:
        confirmed = sum(1 for r in grad if r.get("ConfirmationStatus") == "CONFIRMED")
        if confirmed:
            _add("ERROR", "PB-002", f"{confirmed} candidate(s) marked CONFIRMED without a reference search")
        else:
            _add("INFO", "PB-003", "grading results",
                 f"13 rows, {confirmed} confirmed, "
                 f"{sum(1 for r in grad if r['Grade'].startswith('G2'))} G2, "
                 f"{sum(1 for r in grad if r['Grade'].startswith('G1'))} G1")

    if (base / "PHASEB_AKJ18246_1_discrepancy.csv").exists() and disc_p.exists():
        d = json.loads((ROOT / "reports/PHASEB_AKJ18246_1_discrepancy.json").read_text(encoding="utf-8"))
        if d.get("status") == "RESOLVED_BY_DEFINITION":
            _add("INFO", "PB-004", "AKJ18246.1 discrepancy", "resolved by definition (self vs non-self hit)")
        else:
            _add("WARN", "PB-005", "AKJ18246.1 discrepancy not resolved")
    else:
        _add("WARN", "PB-006", "AKJ18246.1 discrepancy record missing")

    if mec_p.exists():
        try:
            m = json.loads(mec_p.read_text(encoding="utf-8"))
            if m.get("status") == "UNRESOLVED" and m.get("may_claim_absence") is False:
                _add("INFO", "PB-007", "mecA status", "UNRESOLVED; absence explicitly not claimed")
            else:
                _add("ERROR", "PB-008", "mecA status is not correctly recorded as UNRESOLVED")
        except Exception as exc:  # noqa: BLE001
            _add("ERROR", "PB-009", f"mecA status file unreadable: {exc}")
    else:
        _add("ERROR", "PB-010", "mecA status record missing")

    unr = _read_csv(unr_p)
    if len(unr) < 10:
        _add("WARN", "PB-011", f"unresolved register has {len(unr)} entries")
    else:
        _add("INFO", "PB-012", "unresolved register", f"{len(unr)} entries")

    if dash_p.exists():
        html = dash_p.read_text(encoding="utf-8", errors="replace")
        if "https://" in html or "http://" in html:
            _add("WARN", "PB-013", "dashboard contains an external reference")
        if "UNRESOLVED" not in html:
            _add("WARN", "PB-014", "dashboard does not state mecA UNRESOLVED")
        else:
            _add("INFO", "PB-015", "dashboard", "self-contained check passed (no external refs, states UNRESOLVED)")
    else:
        _add("WARN", "PB-016", "dashboard HTML missing")

    if deck_p.exists():
        deck = deck_p.read_text(encoding="utf-8", errors="replace")
        n = deck.count('class="slide"')
        if n != 10:
            _add("WARN", "PB-017", f"presentation has {n} slides, expected 10")
        else:
            _add("INFO", "PB-018", "presentation", "10 slides")
    else:
        _add("WARN", "PB-019", "presentation HTML missing")


# -----------------------------------------------------------------------------
# Public dashboard: index.html + dashboard/data.json (static, Pages-ready)
# -----------------------------------------------------------------------------
def check_dashboard() -> None:
    idx = ROOT / "index.html"
    dat = ROOT / "dashboard/data.json"
    if not idx.exists():
        _add("WARN", "DB-001", "index.html dashboard missing")
        return
    html = idx.read_text(encoding="utf-8", errors="replace")
    for needle, code in [("Search and filters", "DB-002"), ("Methodology", "DB-003"),
                        ("Candidates CSV", "DB-004"), ("dashboard/data.json", "DB-005")]:
        if needle not in html:
            _add("WARN", code, f"index.html missing expected element: {needle!r}")
    if "https://" in html or "http://" in html:
        _add("WARN", "DB-006", "index.html contains an external reference (should be self-contained)")
    if not dat.exists():
        _add("WARN", "DB-007", "dashboard/data.json missing")
        return
    try:
        d = json.loads(dat.read_text(encoding="utf-8"))
        n_c = len(d.get("candidates", []))
        n_l = len(d.get("literature", []))
        conf = d.get("counts", {}).get("confirmed", -1)
        if (n_c, n_l, conf) != (13, 113, 0):
            _add("ERROR", "DB-008",
                 f"dashboard data mismatch: {n_c} candidates, {n_l} literature, {conf} confirmed (expected 13, 113, 0)")
        else:
            _add("INFO", "DB-009", "dashboard data",
                 "13 candidates, 113 literature, 0 confirmed")
        if any(c.get("ConfirmationStatus") == "CONFIRMED" for c in d.get("candidates", [])):
            _add("ERROR", "DB-010", "a candidate is marked CONFIRMED without a reference search")
    except Exception as exc:  # noqa: BLE001
        _add("ERROR", "DB-011", f"dashboard/data.json unreadable: {exc}")

# -----------------------------------------------------------------------------
# Public portal: index.html features + embedded dataset counts
# -----------------------------------------------------------------------------
def check_portal() -> None:
    idx = ROOT / "index.html"
    if not idx.exists():
        _add("WARN", "PT-001", "index.html portal missing")
        return
    html = idx.read_text(encoding="utf-8", errors="replace")
    required = {
        "PT-002": "Global search input", "PT-003": 'id="cat"',
        "PT-004": "Reset control", "PT-005": "Resource library",
        "PT-006": "Local import panel", "PT-007": "Dataset explorer",
        "PT-008": "Unresolved issues section", "PT-009": "Methodology / provenance",
        "PT-010": "Download buttons",
    }
    needles = {
        "PT-002": 'id="q"', "PT-003": 'id="cat"', "PT-004": 'id="reset"',
        "PT-005": "Open-Source AMR Data", "PT-006": "impFile", "PT-007": 'id="dsBody"',
        "PT-008": 'id="unrBody"', "PT-009": "Methodology and data provenance",
        "PT-010": "dlUnr",
    }
    for code, needle in needles.items():
        if needle not in html:
            _add("WARN", code, f"portal missing expected element: {needle!r}")
    if "<script src=" in html or "<link" in html:
        _add("WARN", "PT-011", "portal references external assets (should be self-contained)")

    dat = ROOT / "dashboard/data.json"
    if not dat.exists():
        _add("WARN", "PT-012", "dashboard/data.json missing")
        return
    try:
        d = json.loads(dat.read_text(encoding="utf-8"))
        n_c, n_l = len(d.get("candidates", [])), len(d.get("literature", []))
        conf = d.get("counts", {}).get("confirmed", -1)
        n_ds = len(d.get("datasets", []))
        if (n_c, n_l, conf) != (13, 113, 0):
            _add("ERROR", "PT-013", f"embedded data mismatch: {n_c}/{n_l}/confirmed={conf}")
        elif n_ds < 100:
            _add("WARN", "PT-014", f"only {n_ds} datasets indexed")
        else:
            _add("INFO", "PT-015", "portal data",
                 f"{n_c} candidates, {n_l} literature, 0 confirmed, {n_ds} datasets")
        if any(c.get("ConfirmationStatus") == "CONFIRMED" for c in d.get("candidates", [])):
            _add("ERROR", "PT-016", "a candidate is marked CONFIRMED without a reference search")
        if d.get("mecA", {}).get("status") != "UNRESOLVED":
            _add("ERROR", "PT-017", "mecA status is not recorded as UNRESOLVED")
    except Exception as exc:  # noqa: BLE001
        _add("ERROR", "PT-018", f"dashboard/data.json unreadable: {exc}")
def main() -> int:
    ap = argparse.ArgumentParser(description="AMR-LitMap repository integrity gate")
    ap.add_argument("--strict", action="store_true",
                    help="also fail on WARN (target state after Phase A)")
    ap.add_argument("--json", metavar="PATH", help="write the report as JSON to PATH")
    args = ap.parse_args()

    for fn in [check_hygiene, check_literature, check_candidates, check_validation,
               check_network, check_empty_outputs, check_reproducibility, check_docs,
               check_phasea, check_phaseb, check_dashboard, check_portal]:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            _add("ERROR", "SYS-001", f"{fn.__name__} raised {type(exc).__name__}: {exc}")

    if args.json:
        Path(args.json).write_text(json.dumps({
            "root": str(ROOT), "errors": ERRORS, "warnings": WARNS, "info": INFOS,
            "ok": not ERRORS and not (args.strict and WARNS),
        }, indent=2), encoding="utf-8")

    print("=" * 78)
    print("AMR-LitMap repository validation")
    print("=" * 78)
    for label, bucket in [("ERROR", ERRORS), ("WARN", WARNS), ("INFO", INFOS)]:
        if not bucket:
            continue
        print(f"\n{label} ({len(bucket)})")
        for i, c in enumerate(bucket, 1):
            print(f"  [{c['code']}] {c['message']}")
            if c.get("detail"):
                print(f"         -> {c['detail']}")

    total_e, total_w = len(ERRORS), len(WARNS)
    print("\n" + "-" * 78)
    print(f"ERROR: {total_e}   WARN: {total_w}   INFO: {len(INFOS)}")
    if total_e == 0 and not (args.strict and total_w):
        print("RESULT: PASS")
        return 0
    print("RESULT: " + ("FAIL" if total_e else "FAIL (strict: warnings treated as errors)"))
    return 1


if __name__ == "__main__":
    sys.exit(main())
