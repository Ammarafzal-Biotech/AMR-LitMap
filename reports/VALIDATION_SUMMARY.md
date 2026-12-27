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
