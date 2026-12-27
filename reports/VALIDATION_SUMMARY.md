# Validation Summary

Date: 2026-12-27 (UTC)

## Repository validator

`python scripts/validate_repo.py` — exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).

## Data integrity

- 13 candidates, 113 literature records.
- Grades: 8 G1 annotation-only, 5 G2 paralog-supported.
- Confirmation statuses: 13 NOT_CONFIRMED, 0 CONFIRMED.
- mecA: UNRESOLVED; absence not claimed.
- UNRES-001..012: removed from the public dashboard and data.json; preserved in reports/internal_qa_register.md.

## Search tests (browser, live)

| Query | NCBI Gene | NCBI Protein | PubMed | UniProt | Local candidates | Local literature | Genome rows |
|---|---|---|---|---|---|---|---|
| mecA | 8 | 8 | 8 | 8 | 1 | 2 | 1 |
| blaZ | 8 | 8 | 8 | 8 | 0 | 0 | 0 (no-match row) |
| vanA | 8 | 8 | 8 | 8 | 0 | 0 | 0 (no-match row) |
| tetM | 8 | 8 | 8 | 8 | 0 | 1 | 0 (no-match row) |
| Staphylococcus aureus | 8 | 8 | 8 | 8 | 0 | 6 | 0 (no-match row) |

Each source returned 5 cards on page 1 of 2. All API calls in the log returned HTTP 200. Europe PMC was tested through proxy_epmc.py separately: 25 records with abstracts for mecA and blaZ, ACAO *.

## UI and behavior tests

- CSV export: amrlitmap_live_results.csv fired.
- Pagination: gene pager moved from page 1 of 2 to page 2 of 2.
- Filters: genome filter "beta-lactamase" returned 1 row.
- Links: 18 external source links rendered for mecA; domains are NCBI/UniProt.
- Responsive: 390px width, no page-level horizontal overflow (scrollWidth 413 = innerWidth 413); 15 sections visible.
- No UNRES- text in the rendered page.

## Known warnings / not tested

- Validator warnings (16) include checks for the intentionally removed public unresolved section/export.
- Europe PMC in the browser: NOT TESTED (proxy not configured; static Pages limitation).
- CARD and AMRFinderPlus live search: NOT TESTED / not applicable (no browser API).
- HTTP 429 path: NOT TESTED (not triggered).
- Sequence search in the genome panel: NOT TESTED (no sequence strings in the dataset).

## Deployment

Not pushed or verified. Push is blocked without gh/credentials. After deployment, re-run the mecA test and check section order and absence of UNRES text.


## 2026-12-27 — self-hit verification, EPMC proxy and UI fixes

- scripts/derive_hit_metrics.py parses data/exports/phase24/AMR_BLASTP_All_Hits_Audit.csv and writes dashboard/hit_metrics.json (13 queries, 37 hit rows). No displayed BLAST value is hardcoded.
- AKJ18246.1: FASTA length 416; self row 100% identity, 416/416, 100% coverage, E=0.0, bitscore 837; best non-self AKJ17109.1 60.591% identity, 406 alignment, 98% query coverage, 98.07% subject coverage, E=0.0, bitscore 516.
- AKJ17109.1: FASTA length 414; self row 100% identity, 414/414, 100% coverage, E=0.0, bitscore 801; best non-self AKJ18246.1 60.591% identity, 406 alignment, 98% query coverage, 97.6% subject coverage, E=2.26e-173, bitscore 487.
- Genome panel now has separate non-self and self-QC columns with identity, alignment length, query coverage, subject coverage, E-value and bitscore; self-hit is labelled QC and excluded from independent evidence.
- Network card replaced by a "Network evidence status" panel: validated 0, abstract-supported 1, context-only 1, explicitly non-additive, no statistic or diagram.
- Badge replaced with "13 candidates + 113 literature records · 133 dataset files indexed".
- Footer no longer links the internal unresolved register or the legacy Phase B dashboard.
- Europe PMC is wired to proxy_epmc.py (25 records, 5 cards for mecA) when ?epmc=<proxy base> is supplied; the static build shows "not configured" rather than a false zero.
- Latest browser run: NCBI E-utilities returned ERR (DNS failure from this environment) while UniProt 8 and Europe PMC 25 succeeded. An earlier run returned 8/8/8 for NCBI Gene/Protein/PubMed. This is an API availability error, not a fabricated result.
- Empty query zzzqqqnomatch: 0 candidates/0 literature, external 0 with explicit no-result handling.
- Validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).
