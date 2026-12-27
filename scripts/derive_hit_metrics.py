#!/usr/bin/env python3
"""Derive per-query self-hit and best non-self BLAST metrics from the original audit.

Source: data/exports/phase24/AMR_BLASTP_All_Hits_Audit.csv
Output: dashboard/hit_metrics.json
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data/exports/phase24/AMR_BLASTP_All_Hits_Audit.csv")
OUT = os.path.join(ROOT, "dashboard/hit_metrics.json")

FIELDS = ("Subject", "Identity", "AlignmentLength", "QueryLength",
          "SubjectLength", "Coverage", "Evalue", "BitScore")


def clean(value):
    return (value or "").strip().strip('"').strip()


def row_metrics(row, is_self):
    aln = float(row.get("AlignmentLength") or 0)
    slen = float(row.get("SubjectLength") or 0)
    qlen = float(row.get("QueryLength") or 0)
    return {
        "subject": clean(row.get("Subject")),
        "isSelf": is_self,
        "identity": float(row.get("Identity") or 0),
        "alignmentLength": int(aln) if aln else None,
        "queryLength": int(qlen) if qlen else None,
        "subjectLength": int(slen) if slen else None,
        "queryCoverage": float(row.get("Coverage") or 0),
        "subjectCoverage": round(aln / slen * 100, 2) if slen else None,
        "evalue": row.get("Evalue") or None,
        "bitscore": float(row.get("BitScore") or 0),
    }


def main():
    with open(SRC, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        rows = [{clean(k): clean(v) for k, v in r.items()} for r in reader]
    grouped = {}
    for row in rows:
        q = clean(row.get("Query"))
        if not q:
            continue
        grouped.setdefault(q, []).append(row)

    candidates = {}
    for q, hits in grouped.items():
        self_hits = [r for r in hits if clean(r.get("Subject")).endswith("_" + q)]
        non_self = [r for r in hits if r not in self_hits]
        non_self.sort(key=lambda r: float(r.get("BitScore") or 0), reverse=True)
        candidates[q] = {
            "self": row_metrics(self_hits[0], True) if self_hits else None,
            "bestNonSelf": row_metrics(non_self[0], False) if non_self else None,
            "queryHitRows": len(hits),
        }

    out = {
        "generatedFrom": "data/exports/phase24/AMR_BLASTP_All_Hits_Audit.csv",
        "definition": "self = subject matches the query; bestNonSelf = highest-bit-score row whose subject is not the query",
        "candidates": candidates,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    print(f"wrote {OUT}: {len(candidates)} queries")


if __name__ == "__main__":
    main()
