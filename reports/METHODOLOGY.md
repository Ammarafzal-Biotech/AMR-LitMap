# Methodology

## 1. Data sources

- Candidate grading: data/exports/phase24/AMR_Candidate_Grading_PHASEB.csv and the supporting extraction/QC exports.
- Literature: data/processed/metadata_complete_v2.csv and data/evidence/evidence_extracted_v4_normalized.csv.
- Dashboard data: dashboard/data.json (13 candidates, 113 literature records, counts, mecA status, network/discrepancy metadata, methodology, datasets).
- Internal QA: reports/internal_qa_register.md (not rendered publicly).

## 2. Candidate grading

Grades are reference-independent:
- G1_CANDIDATE_ANNOTATION_ONLY: annotation plus local context, no paralog support.
- G2_CANDIDATE_PARALOG_SUPPORTED: annotation plus a best non-self hit with identity/coverage/E-value.

Self-hit bitscores are recorded separately from best non-self hits. A self-hit is a match to the candidate itself and is not independent evidence. A non-self hit is a local comparison, not a curated database match. Confirmation status is NOT_CONFIRMED for all 13 because no curated reference-database match was computed.

## 3. Evidence classes used in the UI

Annotation-only, sequence similarity (paralog-supported), curated reference-database match, literature-supported association, experimental evidence, unresolved. The interface labels candidates by these classes and never converts similarity or literature mention into confirmation.

## 4. External queries

- NCBI E-utilities: esearch.fcgi then esummary.fcgi; efetch.fcgi (XML) for up to three PubMed abstracts.
- UniProt REST: uniprotkb/search with fields for accession, name, organism, gene, function, length and review status.
- Europe PMC: a small stdlib CORS proxy forwards scoped TITLE/ABSTRACT queries to the Europe PMC REST search and returns the JSON with Access-Control-Allow-Origin: *.
- Requests are sequential for NCBI (to reduce esearch throttling), with up to three attempts and 2 s gaps, and a distinct message when all attempts return nothing.

## 5. Presentation rules

- External and project evidence are separate sections with source labels and links.
- Literature is filtered by the query and never mixed with genome evidence.
- The comparison table has four columns (external, genome, literature, interpretation) and no score.
- All records show retrieval timestamps; cards include direct links.
- CSV export covers live results, genome evidence and the comparison.

## 6. Reproducibility

Run scripts/validate_repo.py, serve the repository root over HTTP, search mecA/blaZ/vanA/tetM/Staphylococcus aureus, and compare counts with reports/VALIDATION_SUMMARY.md. The API test matrix and the mecA report are in results/ and reports/.
