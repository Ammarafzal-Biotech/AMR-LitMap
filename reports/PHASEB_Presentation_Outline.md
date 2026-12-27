# AMR-LitMap Phase B — 10-slide outline

## Slide 1: AMR-LitMap — Phase B
Reference-independent candidate grading · AKJ18246.1 discrepancy resolved · mecA UNRESOLVED<br>No network downloads · No GitHub push · 2026-12-27

## Slide 2: What Phase B could and could not use
- Existing verified local data only: 113 metadata records, 2,734-protein proteome, 37 BLASTP all-hit rows, 13 candidate annotations.
- Not used: AMRFinderPlus/CARD (not installed), NCBI/UniProt (no network), a validated mecA reference (file is not a clean CDS).
- Therefore: no reference-database confirmation was possible. Grading is reference-independent by design.
- Consequence: 0 confirmed AMR genes. This is a finding, not a gap to be filled with guesswork.

## Slide 3: The evidence cascade — the ratio is the finding
113 retrieved → 113 metadata-complete → 27 annotated → 16 curated → 13 graded → 0 validated edges.

![slide 3](figures/phasecb_cascade.png)

## Slide 4: AKJ18246.1: discrepancy resolved by definition
- All-hit audit for AKJ18246.1: self-hit bitscore 837 (100%, 416/416) vs non-self AKJ17109.1 bitscore 516 (60.591%, 406/414, 98%).
- Master.BestHit = top hit including self (consistent). AMR_BLASTP_Best_Hits.csv = best non-self hit (also consistent).
- Verdict: definitional difference, not a data error. The pair is a reciprocal best-hit paralog pair at 60.591% / 98%.
- Action: carry BestNonSelfHit and a self-hit flag explicitly; never treat a self-hit as evidence.

## Slide 5: Reference-independent grading: method
- Grade each candidate from annotation + local paralog evidence only.
- G2 paralog-supported = non-self hit ≥30% identity AND ≥50% coverage. G1 annotation-only. G3 unresolved.
- No threshold was tuned against a reference, because no reference exists.
- ConfirmationStatus is NOT_CONFIRMED for every row. 0 confirmed.

## Slide 6: Grading results
- 5 G2 paralog-supported · 8 G1 annotation-only · 0 confirmed · 0 G3.
- Strongest paralog signals: AKJ17109.1 and AKJ18246.1 (60.591%, 98%); AKJ16765.1 (37.31%, 99%); AKJ17705.1 (34.34%, 52%); AKJ17985.1 (34.15%, 77%).
- Paralog support indicates a real protein family, not AMR function.
- Full table: data/exports/phase24/AMR_Candidate_Grading_PHASEB.csv

![slide 6](figures/phasecb_grading.png)

## Slide 7: mecA: UNRESOLVED — never absent
- No reference-database search was run, so presence and absence are both undetermined.
- Only mecA-named locus: AA076_04890 / AKJ16851.1, 'competence negative regulator MecA'; manual verification says NOT_RESISTANCE_mecA.
- The 182-row mecA audit is an intra-genome self-search (181/182 hits vs CP011526.1) — not a genome scan.
- mecA_resistance_reference.fasta is invalid as a query (2,207 bp, not divisible by 3, 108 internal stops).
- Explicit statement: this report does not claim mecA is absent.

## Slide 8: Dashboard and figures
- reports/PHASEB_dashboard.html — self-contained (no external assets, no build step), 13/13 data checks pass.
- Three publication-sized PNGs in reports/figures/: cascade, grading, network.
- The dashboard encodes the guardrails: UNRESOLVED mecA, 0 confirmed, self-hits flagged, no topology metrics.

## Slide 9: Unresolved issues (12 registered)
- OPEN_BLOCKED: mecA status; 108 rows with impossible QueryCoverage > 1.0.
- OPEN_PARTIAL: 10 zero-byte outputs / 5 header-only CSVs; biofilm/bladder legacy values; strain conflation.
- OPEN: headerless BLAST TSV; two app entry points; wrong abstract files; placeholder API key.
- RESOLVED in Phase A/B: AKJ18188.1 recovery, summary drift, AKJ18246.1 definition, discrepancy.
- Full register: reports/PHASEB_unresolved_issues.csv

## Slide 10: Conclusions and next steps
- Phase B delivered: discrepancy resolved, reference-independent grading complete, dashboard built and tested, mecA explicitly UNRESOLVED.
- Not delivered (honestly): any reference-database confirmation; any mecA presence/absence call; nucleotide-level verification.
- Next: verified reference CDS + thresholded search; re-run mecA search to fix QueryCoverage; migrate canonical tables to v4; designate one app entry point.
- Reproduce: python scripts/run_all.py --stage all · Gate: python scripts/validate_repo.py --strict
