# Gene-specific evidence report: mecA

Generated: 2026-12-27 (UTC)
Query: mecA
Scope: live public sources plus the 13 curated AMR-LitMap candidates. No records were invented.

## 1. External database results (live, per query)

| Source | Records returned | Page 1 cards | HTTP | Notes |
|--------|------------------|--------------|------|-------|
| NCBI Gene | 8 | 5 | 200 | esearch/esummary; includes UIDs, symbols, descriptions, organisms |
| NCBI Protein | 8 | 5 | 200 | esearch/esummary; accession.version, title, organism |
| PubMed | 8 | 5 | 200 | esearch/esummary; abstracts via efetch for the first 3 IDs |
| UniProt | 8 | 5 | 200 | REST search; accession, name, organism, gene, function |
| Europe PMC | 0 in browser | 0 | n/a | EPMC_PROXY is empty; direct browser calls are CORS-blocked. The standalone proxy returned 25 records for mecA with abstracts, hitCount 5,484 |

A zero in the browser means "not queried/not configured", not "no records exist".

## 2. Our genome evidence (13 curated candidates)

The dataset contains 13 candidates. One mecA-named locus is present:

- AKJ16851.1 / AA076_04890 — "competence negative regulator MecA", Category "Non-AMR competence regulator", Grade G1_CANDIDATE_ANNOTATION_ONLY, ConfirmationStatus NOT_CONFIRMED, SelfHitBitscore 492, no non-self hit (empty fields), ReferenceDB "not run (no AMR database, no network)".

The other 12 candidates are not mecA-named. Their best non-self hits, identities, coverages, E-values and bitscores are shown in the Genome evidence tab and exported to amrlitmap_genome_evidence.csv.

Interpretation: the only mecA-named locus in the curated set is a competence negative regulator, not a canonical methicillin-resistance determinant. This is consistent with the required distinction between MecA the regulator and mecA the resistance gene.

## 3. Literature evidence

- Local dataset: 2 records mention mecA in title/genes/mechanisms/antibiotics/species.
- Live PubMed for mecA: 8 records retrieved (page 1 shows 5).
- Live Europe PMC for mecA: not configured in the browser; the standalone proxy returned 25 records with abstracts.

A paper mentioning mecA does not show that this genome contains a canonical mecA resistance gene, and a local hit does not validate resistance.

## 4. Classification

- mecA (the resistance gene): UNRESOLVED. Presence and absence are both undetermined; this report does not claim mecA is absent.
- AKJ16851.1 / AA076_04890: NOT_CONFIRMED, G1 annotation-only, a non-AMR competence regulator.
- No candidate is CONFIRMED; no curated reference-database match was computed for any candidate (ReferenceDB: not run).

## 5. Limitations

- No curated reference-database match was computed (no AMR database was run locally in this session).
- Europe PMC is not live in the browser without a hosted proxy.
- PubMed abstracts are fetched for 3 IDs per query.
- Rate-limit and network-failure paths are implemented but were not triggered in these tests.
- The report is a snapshot; live counts change with the databases and with page size (8 per query, 5 per page).

## 6. Reproduction

1. Open index.html and search mecA.
2. Open Genome evidence to inspect AKJ16851.1 and the other candidates.
3. Open Comparison to read external vs genome vs literature side by side.
4. Export amrlitmap_genome_evidence.csv and amrlitmap_evidence_comparison.csv.
5. See results/phaseC_api_tests.md for PASS/NOT TESTED statuses.
