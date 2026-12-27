#!/usr/bin/env python3
"""
run_all.py — staged, resumable reproduction driver for AMR-LitMap.

Stages
------
  check      Verify environment and inputs (delegates to bootstrap.py).
  proteome   Rebuild DSM20231_proteins.fasta from the two GenBank records and
             verify the record count (2,734).
  validate   Run scripts/validate_repo.py (add --strict for warnings-as-errors).
  report     Write results/reproduction_status.json with counts computed from the
             actual files on disk. This is a status report, not a claim of
             biological validation.
  all        check -> proteome -> validate -> report

What this driver deliberately does NOT do
----------------------------------------
It does not invent literature evidence, does not run AMRFinderPlus/CARD (not
installed), and does not build a network from annotation-only candidates. Those
steps require external databases and a human adjudication pass; they are
documented in docs/METHODOLOGY.md and tracked in the audit report. Running this
driver will not fabricate results to fill a gap.

Usage
-----
    python scripts/run_all.py --stage all
    python scripts/run_all.py --stage validate --strict
    python scripts/run_all.py --stage report --json results/reproduction_status.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PROTEINS = 2734


def _run(cmd, dry_run=False):
    printable = " ".join(cmd)
    if dry_run:
        return 0, f"[dry-run] would run: {printable}"
    print(f"  $ {printable}")
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.stdout.strip():
        print("\n".join("    " + ln for ln in proc.stdout.splitlines()[-40:]))
    if proc.stderr.strip():
        print("\n".join("    [stderr] " + ln for ln in proc.stderr.splitlines()[-20:]))
    return proc.returncode, proc.stdout + proc.stderr


def _count_fasta(path):
    if not path.exists() or path.stat().st_size == 0:
        return 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        return sum(1 for line in fh if line.startswith(">"))


def _count_csv(path):
    if not path.exists() or path.stat().st_size == 0:
        return 0
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return sum(1 for _ in csv.DictReader(fh))


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_check(dry_run):
    print("\n== stage: check ==")
    code, _ = _run([sys.executable, str(ROOT / "scripts/bootstrap.py")], dry_run)
    return 0 if code == 0 else code


def stage_proteome(dry_run):
    print("\n== stage: proteome ==")
    target = ROOT / "data/exports/phase24/DSM20231_proteins.fasta"
    before = _count_fasta(target)
    code, _ = _run([sys.executable, str(ROOT / "prepare_complete_proteome.py")], dry_run)
    if code != 0:
        print(f"  proteome rebuild failed (exit {code})")
        return code
    after = _count_fasta(target)
    print(f"  records before={before} after={after} expected={EXPECTED_PROTEINS}")
    if after != EXPECTED_PROTEINS:
        print("  ERROR: proteome record count mismatch — investigate before proceeding")
        return 1
    print("  OK: proteome rebuilt and verified")
    return 0


def stage_validate(strict, dry_run):
    print("\n== stage: validate ==")
    cmd = [sys.executable, str(ROOT / "scripts/validate_repo.py")]
    if strict:
        cmd.append("--strict")
    code, _ = _run(cmd, dry_run)
    return code


def stage_report(json_path, dry_run):
    print("\n== stage: report ==")
    meta = ROOT / "data/processed/metadata_complete_v2.csv"
    ev = ROOT / "data/evidence/evidence_extracted_v3.csv"
    master = ROOT / "data/exports/phase24/AMR_FINAL_INTEGRATED_MASTER.csv"
    edges = ROOT / "data/exports/phase19C_validated_edges.csv"

    status = {
        "generated_for": "AMR-LitMap reproduction status",
        "root": str(ROOT),
        "python": sys.version.split()[0],
        "git_commit": None,
        "counts": {
            "metadata_records": _count_csv(meta),
            "evidence_records": _count_csv(ev),
            "candidate_proteins": _count_csv(master),
            "validated_edge_rows": _count_csv(edges),
        },
        "checksums": {
            "metadata_complete_v2.csv": sha256(meta) if meta.exists() else None,
            "evidence_extracted_v3.csv": sha256(ev) if ev.exists() else None,
            "AMR_FINAL_INTEGRATED_MASTER.csv": sha256(master) if master.exists() else None,
        },
        "stage_status": {
            "literature_extraction": "present (113 records, 27 with any annotation)",
            "candidate_annotation": "present (annotation-based; validation pending)",
            "reference_database_validation": "NOT IMPLEMENTED - AMRFinderPlus/CARD not installed; "
                                            "mecA reference file is not a clean CDS",
            "evidence_grading": "NOT IMPLEMENTED - schema in docs/EVIDENCE_GRADING.md",
            "network": "derived; 1 edge (Staphylococcus aureus-mecA), abstract-supported only",
            "mechanism_classification": "NOT IMPLEMENTED - vocabulary in docs/EVIDENCE_GRADING.md",
        },
        "claims": {
            "confirmed_amr_genes": 0,
            "annotation_candidates": _count_csv(master),
            "validated_edge_rows": _count_csv(edges),
        },
        "disclaimer": "Status only. annotation_candidates are not confirmed AMR genes. "
                      "validated_edge_rows is the row count of the validated-edges table, "
                      "which is currently zero.",
    }

    try:
        git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                            capture_output=True, text=True)
        if git.returncode == 0:
            status["git_commit"] = git.stdout.strip()
    except OSError:
        pass

    payload = json.dumps(status, indent=2)
    if dry_run:
        print(f"[dry-run] would write {json_path or 'results/reproduction_status.json'}:")
        print(payload[:1200] + (" ..." if len(payload) > 1200 else ""))
        return 0

    out = Path(json_path) if json_path else ROOT / "results/reproduction_status.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload, encoding="utf-8")
    print(f"  wrote {out}")
    print(f"  confirmed_amr_genes={status['claims']['confirmed_amr_genes']} "
          f"annotation_candidates={status['claims']['annotation_candidates']} "
          f"validated_edge_rows={status['claims']['validated_edge_rows']}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="AMR-LitMap reproduction driver")
    ap.add_argument("--stage", default="all",
                    choices=["check", "proteome", "validate", "report", "all"])
    ap.add_argument("--strict", action="store_true", help="warnings are errors (validate stage)")
    ap.add_argument("--dry-run", action="store_true", help="show actions, write nothing")
    ap.add_argument("--json", dest="json_path", default=None, help="report output path")
    args = ap.parse_args()

    print("=" * 70)
    print(f"AMR-LitMap run_all - stage={args.stage} dry_run={args.dry_run} strict={args.strict}")
    print("=" * 70)

    order = ["check", "proteome", "validate", "report"] if args.stage == "all" else [args.stage]
    for stage in order:
        if stage == "check":
            code = stage_check(args.dry_run)
        elif stage == "proteome":
            code = stage_proteome(args.dry_run)
        elif stage == "validate":
            code = stage_validate(args.strict, args.dry_run)
        else:
            code = stage_report(args.json_path, args.dry_run)
        if code != 0:
            print(f"\nSTAGE FAILED: {stage} (exit {code})")
            return code

    print("\nRESULT: stages completed")
    if args.stage == "all":
        print("Note: reference validation and evidence grading are NOT implemented.")
        print("      See docs/METHODOLOGY.md and reports/PROJECT_AUDIT_REPORT.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
