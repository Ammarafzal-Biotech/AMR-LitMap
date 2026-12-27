# AMR-LitMap — Final Project Report

Generated: 2026-12-27 (UTC)
Status: local release ready for publication; not deployed or verified on GitHub Pages at the time of writing.

## 1. Objective

AMR-LitMap is a searchable antimicrobial-resistance research and evidence-mapping platform. It connects genome-derived candidate proteins with independent reference databases and scientific literature so researchers can discover, compare and evaluate AMR-related evidence. It does not automatically declare resistance.

The project's governing rule is that annotation, sequence similarity, a local self-hit and a paper mention are not, by themselves, evidence of a confirmed resistance determinant.

## 2. Datasets (preserved, unchanged)

- 13 curated candidates from data/exports/phase24/AMR_Candidate_Grading_PHASEB.csv (8 G1 annotation-only, 5 G2 paralog-supported).
- 113 literature records from data/processed/metadata_complete_v2.csv and data/evidence/evidence_extracted_v4_normalized.csv.
- 0 candidates classified CONFIRMED; all 13 are NOT_CONFIRMED.
- mecA status is UNRESOLVED; absence is not claimed.
- The mecA-named locus AKJ16851.1 / AA076_04890 is a competence negative regulator, not canonical methicillin-resistance mecA.
- The internal UNRES-001..012 QA register was removed from the public dashboard and data.json and preserved in reports/internal_qa_register.md.

## 3. Workflow

1. Genome annotation and candidate extraction (existing phases).
2. Reference-independent grading: annotation-only vs paralog-supported, using self-hit and best non-self hit metrics only.
3. Literature extraction and normalisation (PMID/DOI/abstract/species/genes/mechanisms/antibiotics).
4. Public dashboard: global search, external live queries, genome evidence, comparison and interpretation, pagination and CSV export.
5. QA: repository validator, browser tests, API status log, documentation.

## 4. External integrations (tested)

| Source | Mechanism | Test result |
|---|---|---|
| NCBI Gene | E-utilities esearch/esummary | 8 records for mecA, blaZ, vanA, tetM, Staphylococcus aureus; HTTP 200 |
| NCBI Protein | E-utilities esearch/esummary | 8 records per query; HTTP 200 |
| PubMed | E-utilities esearch/esummary + efetch XML for abstracts | 8 records per query; abstracts retrieved for the first 3 IDs |
| UniProt | REST uniprotkb/search | 8 records per query; HTTP 200 |
| Europe PMC | proxy_epmc.py (CORS) + scoped TITLE/ABSTRACT query | Proxy tested: 25 records, abstracts present, CORS *; not enabled in the static browser build by default |
| CARD | Official website/downloads, no browser API | Reference link only; not claimed live |
| NCBI AMRFinderPlus | Official tool/downloads, no browser API | Reference link only; not claimed live |

Each live record carries a source, identifier, title/description, organism, link and retrieval timestamp. The UI records HTTP status in window.__apiLog.

## 5. Classification and interpretation

- Confirmed: not used for any candidate.
- Candidate: G2 paralog-supported (5).
- Annotation-only: G1 (8).
- Unresolved: mecA (the resistance gene) and any item without sufficient evidence.
- Local self-hits are labelled as self-hit bitscores and are never treated as independent confirmation.
- The comparison table shows external reference evidence, project genome evidence, literature evidence and interpretation separately, with no composite score.

## 6. Test evidence

- mecA, blaZ, vanA, tetM and Staphylococcus aureus: 8 NCBI Gene, 8 NCBI Protein, 8 PubMed and 8 UniProt records each, 5 cards per page, all API calls HTTP 200.
- Local results for mecA: 1 candidate and 2 literature records; tetM: 0/1; Staphylococcus aureus: 0/6; blaZ and vanA: 0/0 (honest no-result states).
- Genome panel: 13 candidates at rest; follows the global query (1 row for mecA, a no-match row for queries without a candidate).
- CSV export, pagination (page 1 of 2 to page 2), filters and API status logging tested.
- Responsive: no page-level horizontal overflow at 390px; all 15 sections visible.
- Repository validator: exit 0, RESULT PASS (0 errors, 16 warnings, 33 info). The warnings include checks for the intentionally removed public unresolved section/export.

## 7. Limitations

- Europe PMC is not enabled in the browser by default because GitHub Pages is static and cannot run proxy_epmc.py; the proxy itself passed testing.
- CARD and AMRFinderPlus are reference/download resources, not live browser APIs; no version or retrieval date is claimed.
- PubMed abstracts are fetched for 3 IDs per query.
- Rate-limit and network-failure paths are implemented but were not triggered in these runs.
- The embedded dataset has no sequence strings, so the genome panel filters by ID, locus, product or annotation rather than sequence.
- No curated reference-database match was computed locally; no candidate is confirmed.

## 8. Deployment

Not deployed or verified. The last push was blocked because gh is unavailable and no credential is present. To publish: authenticate, commit, push, enable Pages, then load the live URL and re-test mecA and check section order and the absence of UNRES text.
