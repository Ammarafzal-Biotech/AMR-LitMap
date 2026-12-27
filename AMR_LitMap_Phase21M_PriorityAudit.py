from pathlib import Path
import csv, json
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = Path(r"D:\AMR-LitMap\data\exports\phase21L_fulltext_adjudication")
EVIDENCE = ROOT / "phase21L_re_adjudicated_evidence.csv"
ARTICLES = ROOT / "phase21L_article_fulltext_audit.csv"
OUT = Path(r"D:\AMR-LitMap\data\exports\phase21M_priority_audit")
OUT.mkdir(parents=True, exist_ok=True)

if not EVIDENCE.exists() or not ARTICLES.exists():
    raise SystemExit("Phase 21L outputs not found. Run Phase 21L first.")

with EVIDENCE.open(encoding="utf-8-sig", newline="") as f:
    evidence = list(csv.DictReader(f))
with ARTICLES.open(encoding="utf-8-sig", newline="") as f:
    articles = list(csv.DictReader(f))

# Group records by species-gene pair while retaining article-level traceability.
groups = defaultdict(list)
for row in evidence:
    key = (row.get("species", ""), row.get("gene", ""))
    groups[key].append(row)

priority = []
for (species, gene), rows in groups.items():
    statuses = Counter(r.get("adjudication", "") for r in rows)
    direct = statuses.get("EXPERIMENTAL_GENE_DETECTION_CANDIDATE", 0)
    unresolved = statuses.get("RESISTANCE_PRODUCER_PHENOTYPE_OR_GENOTYPE_UNRESOLVED", 0)
    cooccur = statuses.get("CO_OCCURRENCE_ONLY", 0)
    neg = statuses.get("NEGATION_REVIEW_REQUIRED", 0)
    if direct:
        level = "P1_DIRECT_ASSAY_CANDIDATE_REVIEW"
        action = "Inspect methods, isolate IDs, PCR/WGS results and supplementary tables."
    elif unresolved:
        level = "P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION"
        action = "Do not infer gene detection from producer wording; locate isolate-level PCR/WGS evidence."
    elif neg:
        level = "P2_NEGATION_MANUAL_REVIEW"
        action = "Check whether the gene result is negative, absent, or merely mentioned."
    else:
        level = "P3_CONTEXT_ONLY_NOT_VALIDATED"
        action = "Keep as literature context; do not create a validated network edge."
    pmids = sorted({r.get("PMID", "") for r in rows if r.get("PMID")})
    priority.append({
        "species": species, "gene": gene, "priority": level,
        "evidence_records": len(rows), "direct_assay_candidates": direct,
        "producer_unresolved": unresolved, "cooccurrence_only": cooccur,
        "negation_review": neg, "PMIDs": ";".join(pmids), "next_action": action
    })

priority.sort(key=lambda x: (
    {"P1_DIRECT_ASSAY_CANDIDATE_REVIEW": 0,
     "P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION": 1,
     "P2_NEGATION_MANUAL_REVIEW": 2,
     "P3_CONTEXT_ONLY_NOT_VALIDATED": 3}.get(x["priority"], 9),
    -x["evidence_records"], x["species"], x["gene"]
))

def save_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

priority_file = OUT / "phase21M_species_gene_priority.csv"
save_csv(priority_file, priority, [
    "species", "gene", "priority", "evidence_records",
    "direct_assay_candidates", "producer_unresolved", "cooccurrence_only",
    "negation_review", "PMIDs", "next_action"
])

article_summary = []
for a in articles:
    status = a.get("retrieval_status", "")
    article_summary.append({
        "PMID": a.get("PMID", ""),
        "PMCID": a.get("PMCID", ""),
        "title": a.get("title", ""),
        "retrieval_status": status,
        "source": a.get("source", ""),
        "characters_screened": a.get("characters_screened", ""),
        "follow_up": (
            "Review available full text and supplementary files."
            if status == "FULL_TEXT_RETRIEVED"
            else "Check publisher/Europe PMC OA availability; abstract-only evidence is insufficient for experimental validation."
        )
    })

article_file = OUT / "phase21M_article_followup.csv"
save_csv(article_file, article_summary, [
    "PMID", "PMCID", "title", "retrieval_status", "source",
    "characters_screened", "follow_up"
])

status_counts = Counter(a.get("retrieval_status", "") for a in articles)
evidence_counts = Counter(r.get("adjudication", "") for r in evidence)
summary = {
    "phase": "21M",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "articles": len(articles),
    "evidence_records": len(evidence),
    "species_gene_pairs": len(priority),
    "article_retrieval_status_counts": dict(status_counts),
    "evidence_adjudication_counts": dict(evidence_counts),
    "priority_pairs": dict(Counter(x["priority"] for x in priority)),
    "validated_edges": 0,
    "interpretation": (
        "This phase prioritizes follow-up; it does not validate biological edges. "
        "Only direct, isolate-linked experimental gene detection supported by the "
        "primary article and/or supplementary data can be promoted after manual review."
    ),
    "outputs": [str(priority_file), str(article_file)]
}
(OUT / "phase21M_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

print("=" * 62)
print("PHASE 21M COMPLETE — PRIORITY AUDIT")
print("=" * 62)
print(f"Articles: {len(articles)}")
print(f"Evidence records: {len(evidence)}")
print(f"Species-gene pairs: {len(priority)}")
print("\nEvidence classes:")
for k, v in evidence_counts.items():
    print(f"  {k}: {v}")
print("\nPriority pairs:")
for k, v in summary["priority_pairs"].items():
    print(f"  {k}: {v}")
print("\nSaved:")
print(priority_file)
print(article_file)
print(OUT / "phase21M_summary.json")
print("\nNo biological edge has been automatically declared validated.")
