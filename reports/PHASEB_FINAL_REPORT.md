# Phase B — Final Report (reference-independent, no network)

Date: 2026-12-27
Constraints honoured: no network downloads, no GitHub push/remote, originals unmodified,
minimal resource use (stdlib + matplotlib only; no python-pptx available).

## What was asked and what happened

| Request | Outcome |
|---|---|
| Investigate AKJ18246.1 BLASTP discrepancy | RESOLVED — definitional, not a data error |
| Keep mecA UNRESOLVED; never claim absence | DONE — explicit UNRESOLVED record, may_claim_absence=false |
| Complete reference-independent candidate grading | DONE — 5 G2 / 8 G1 / 0 confirmed / 0 G3 |
| Build and test a lightweight dashboard | DONE — self-contained HTML, 13/13 data assertions pass |
| Generate report, CSVs, figures, README, 10-slide presentation | DONE (slides as HTML deck + Markdown outline; no .pptx because python-pptx and LibreOffice are absent) |
| Document unresolved issues honestly | DONE — 12-item register |
| No GitHub push | HONOURED — no remote, no push |

## 1. AKJ18246.1 discrepancy

Evidence (data/exports/phase24/AMR_BLASTP_All_Hits_Audit.csv):
- self-hit CP011526.1_AKJ18246.1: 100% identity, 416/416, 100% coverage, e=0.0, bitscore 837
- non-self CP011526.1_AKJ17109.1: 60.591% identity, 406/414, 98% coverage, e=0.0, bitscore 516

AMR_FINAL_INTEGRATED_MASTER.BestHit = self-hit (top by bit score).
AMR_BLASTP_Best_Hits.csv = AKJ17109.1 (best non-self).
Verdict: both files are consistent under different definitions. The pair is a reciprocal
best-hit paralog pair. Recorded in reports/PHASEB_AKJ18246_1_discrepancy.csv/.json.
Recommendation: export BestNonSelfHit and a self-hit flag; never treat self-hits as evidence.

Related minor defect: AMR_Local_BLASTP.tsv has no header row.

## 2. mecA status: UNRESOLVED

- Presence and absence are both undetermined.
- Only mecA-named locus: AA076_04890 / AKJ16851.1, "competence negative regulator MecA";
  phase23_manual_verification.csv records NOT_RESISTANCE_mecA and excludes it from the AMR count.
- The 182-row audit is an intra-genome self-search (181/182 hits vs CP011526.1), not a genome scan.
- mecA_resistance_reference.fasta is not a clean CDS (2,207 bp, not divisible by 3, 108 internal stops in frame 1).
- Explicit statement in reports/PHASEB_mecA_status_UNRESOLVED.json: this report does not claim mecA is absent.

## 3. Reference-independent grading (no reference database)

Rule: G2 = non-self hit with >=30% identity and >=50% coverage; G1 = annotation only; G3 = unresolved.
Thresholds were not tuned against a reference because none exists.

Result (data/exports/phase24/AMR_Candidate_Grading_PHASEB.csv):
- G2_CANDIDATE_PARALOG_SUPPORTED: 5
- G1_CANDIDATE_ANNOTATION_ONLY: 8
- CONFIRMED: 0
Interpretation: paralog support shows a real protein family, not AMR function.
Top signals: AKJ17109.1 / AKJ18246.1 (60.591%, 98%), AKJ16765.1 (37.31%, 99%),
AKJ17705.1 (34.34%, 52%), AKJ17985.1 (34.15%, 77%).

## 4. Dashboard and figures

- reports/PHASEB_dashboard.html — single file, zero external requests, no build step.
  Automated checks: JSON parses, 13 candidates match the grading CSV, 5/8/0 counts,
  cascade consistent, mecA UNRESOLVED with may_claim_absence=false, discrepancy resolved,
  12 unresolved rows, 1 network edge, no http(s) references, no script/link tags,
  all element targets present, no candidate labelled CONFIRMED. All pass.
- reports/figures/phasecb_cascade.png, phasecb_grading.png, phasecb_network.png

## 5. Presentation

- reports/PHASEB_Presentation.html — exactly 10 slides, 16:9, images referenced locally.
- reports/PHASEB_Presentation_Outline.md — same content as Markdown for paste into PowerPoint.
- No .pptx was produced: python-pptx is not installed and there is no network to install it.

## 6. Unresolved issues (12)

OPEN_BLOCKED: mecA status (UNRESOLVED); 108 rows with QueryCoverage > 1.0.
OPEN_PARTIAL: 10 zero-byte + 5 header-only outputs; biofilm/bladder legacy values; strain conflation.
OPEN: headerless BLAST TSV; two app entry points; mismatched abstract files; placeholder API key.
RESOLVED_PHASEA/B: AKJ18188.1 recovery; summary drift; AKJ18246.1 definition; discrepancy record.
Register: reports/PHASEB_unresolved_issues.csv

## 7. Gate status

- Non-strict: PASS (0 errors).
- Strict: FAIL while OPEN_BLOCKED items remain (warnings treated as errors).
This asymmetry is intended: CI green, strict = target state after blockers close.

## 8. Preservation and VCS

- No original research file was modified. Phase A/B fixes are additive, versioned files.
- Backups/phaseA_20261227 remains on disk (9 files, SHA-256 verified) and is gitignored.
- Local commits only; no remote configured; nothing pushed or published.
