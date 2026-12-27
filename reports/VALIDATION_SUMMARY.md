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


## 2026-12-27 — API error handling and resilience (final QA)

- fetchJSON now defaults to a 10 s timeout and throws a clear timeout error instead of an opaque abort. HTTP 429, non-2xx, network/DNS and timeout are distinct messages.
- renderSource distinguishes: successful zero hits ("0 records (successful response; not absence)"), API error/network failure with source-specific message and a Retry button, and success with record counts.
- Clearing the search now runs the invalid-query path and resets local results to 13 candidates / 113 literature records, instead of leaving stale external results.
- One provider failure no longer blocks others: NCBI Gene/Protein/PubMed/UniProt run sequentially with 700 ms spacing, then Europe PMC; each has its own status and retry.
- EPMC errors from runSource are passed through friendlyError; a closed proxy port shows "Network or DNS failure..." with a retry button while the other four sources remain at 8 records each.

Test results:
- mecA, blaZ, vanA, tetM and Staphylococcus aureus with EPMC proxy: NCBI Gene 8, NCBI Protein 8, PubMed 8, UniProt 8, Europe PMC 25, 5 cards per source, HTTP 200.
- Closed EPMC proxy: EPMC "API error — Network or DNS failure (Failed to fetch)" with 1 retry button; Gene and UniProt still 8 records.
- Empty query: "Invalid query: enter a gene, protein accession or organism." and local 13/113.
- Mobile 390 px: no page overflow (scrollWidth 413 = innerWidth 413); CSV export fires; counts return to 1/2 for mecA.
- Validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).


## 2026-12-27 — production fixes (EPMC unavailable, search wording, error panels)

- With no public proxy configured, Europe PMC shows one "Europe PMC unavailable" panel (no duplicate text, no retry) and status "Europe PMC: unavailable (no public HTTPS proxy)"; local development instructions are shown, and localhost is never presented as a public endpoint.
- modeNote now states: "Embedded dataset search (13 candidates + 113 literature records) ... External NCBI/PubMed/UniProt/Europe PMC searches run separately."
- TP53: embedded 0 candidates / 0 literature; UniProt 8 records; Europe PMC 25 records; NCBI Gene/Protein/PubMed returned API errors (network/rate-limit at that moment), not zero records. The embedded zero result is not presented as absence from the literature.
- Zero-result query zzqxzz: UniProt 0 and Europe PMC 0 with "successful response; not absence"; NCBI returned network errors with retry buttons. Error and zero states are distinct.
- Failed API test (closed proxy port): EPMC API-error panel with retry; clicking retry issued a new request (api log entry) and kept the error; UniProt remained at 8 records. Retry buttons are per source (gene, protein, pubmed, epmc).
- Validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).


## 2026-12-27 — linkage map and mecA panel repair (final)

- #mecA now uses height:auto, min-height:0, align-self:start, margin-top:8px, padding:10px 12px; the grid uses align-items:start. Measured panel height 130 px with computed min-height 0 (content height, no fixed/min height).
- mecA message is exactly: "mecA UNRESOLVED" plus the required presence/absence sentence; status remains UNRESOLVED.
- Added a linkage map section below the search bar: explicit 100% width / 420 px height (320 px on mobile), SVG rendering, force-directed layout, zoom/pan/fit/reset, clickable nodes with a detail panel, and duplicate-free node/edge IDs.
- Map nodes: genome candidates, literature records, external database records, organisms and terms mentioned in records. Edges only for candidate–literature matches, literature–organism, literature–mentioned term, candidate–source organism, and external–organism where the record supplies an organism.
- Search, clear and filters rebuild the map; after live queries complete it rebuilds again. No Cytoscape dependency; no invented edges.
- Tests: mecA 6 nodes/5 edges; TP53 67/24 (embedded 0/0, external 8/8/8/8/25); Staphylococcus aureus 81/35 (0/6 local); blaZ 74/24 and vanA 80/24 after external load (0/0 local); tetM 2/1 (0/1 local). Empty map state shows "No matching nodes for this search."; no-edge case shows the required "No validated relationships..." message.
- Mobile 390 px: no page overflow (scrollWidth 413 = innerWidth 413), map height 318 px, CSV export fires.
- Validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).


## 2026-12-27 — dynamic Gene Relationship Map (final feature)

- Section retitled "Gene Relationship Map" with the required description, legend (gene/protein/mechanism/antibiotic/organism/literature), PNG and Graph CSV controls.
- Graph now uses distinct shapes/colors: circle gene, square protein/database gene-protein, diamond mechanism, triangle antibiotic, hexagon organism, star literature; edge labels show the relationship; metadata includes source, evidence category and validation status.
- Edges are record-supported only: candidate–literature, literature–organism, literature–mentioned terms, external–organism. Candidate–organism edge removed so a lone gene yields the no-validated-relationships message.
- Exports: gene_relationship_map.csv (nodes + edges with metadata) and PNG rasterization (verified "PNG export ready"; download interception in headless harness missed the async anchor, but generation succeeded).
- Tests: mecA 6 nodes/4 edges/4 labels; TP53 67/24 (embedded 0/0; external 8/8/8/8/25); Staphylococcus aureus 81/35 (0/6); blaZ 74/24; vanA 80/24; tetM 2/1 (0/1); gyrA 82/25 (0/1 local); rpoB 82/24 (0/1 local). Zero query zzqxzz: 0 nodes/0 edges with "No supported relationships were found for this search. Try another gene or explore the available literature."
- Mobile 390 px: no overflow (413/413), map height 318 px.
- Validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info).
