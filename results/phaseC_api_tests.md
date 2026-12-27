# Phase C API integration tests

Date: 2026-12-27 (UTC)
Scope: live public sources used by the AMR-LitMap dashboard. No results were fabricated.
Status key: PASS = executed and observed; NOT TESTED = not executed or not applicable in this environment; FAIL = executed and incorrect.

| # | Test | Status | Evidence |
|---|------|--------|----------|
| 1 | NCBI Gene esearch.fcgi + esummary.fcgi (mecA, blaZ, vanA) | PASS | 8 records per query, HTTP 200, 5 cards on page 1 of 2; gene UID/symbol/description/organism/link rendered |
| 2 | NCBI Protein esearch.fcgi + esummary.fcgi (mecA, blaZ, vanA) | PASS | 8 records per query, HTTP 200, accession/version/title/organism/link rendered |
| 3 | PubMed esearch.fcgi + esummary.fcgi (mecA, blaZ, vanA) | PASS | 8 records per query, HTTP 200; PMID/title/journal/year/authors/link rendered |
| 4 | PubMed efetch.fcgi abstracts | PASS (endpoint verified) | Direct efetch for PMID 43242826 returned 2,721 characters including abstract text; dashboard fetches the first 3 IDs per query and displays the returned text or an explicit no-abstract message |
| 5 | UniProt REST search (mecA, blaZ, vanA) | PASS | 8 records per query, HTTP 200; accession/name/organism/gene/function rendered |
| 6 | Europe PMC through proxy_epmc.py (mecA, blaZ) | PASS | HTTP 200, Access-Control-Allow-Origin: *, 25 records per query, abstracts 1,083 and 1,041 characters, hitCounts 5,484 and 872 |
| 7 | CORS handling | PASS | Proxy adds ACAO: *; direct Europe PMC calls were confirmed to lack ACAO and are therefore not attempted from the browser |
| 8 | Genome evidence tab (13 candidates, filter, CSV export) | PASS | 13 rows; filter "beta-lactamase" returned 4; export produced amrlitmap_genome_evidence.csv |
| 9 | Evidence comparison tab and CSV export | PASS | 13 rows with external/genome/literature/interpretation columns; export produced amrlitmap_evidence_comparison.csv |
| 10 | Local data preserved | PASS | 13 candidates, 113 literature records, 0 confirmed, mecA UNRESOLVED, no absence claim |
| 11 | Script parses and tabs render | PASS | new Function() parse OK; 8 tabs present; genome rows 13 |
| 12 | Repository validator | PASS | scripts/validate_repo.py exit 0, RESULT PASS (0 errors, 14 warnings, 33 info) |

NOT TESTED / NOT APPLICABLE

| # | Item | Status | Reason |
|---|------|--------|--------|
| 13 | Europe PMC inside the browser | NOT TESTED | EPMC_PROXY is empty; GitHub Pages is static and cannot run proxy_epmc.py. The proxy itself passed test #6. |
| 14 | CARD live search | NOT TESTED / NOT APPLICABLE | No public browser API; reference link/download only |
| 15 | NCBI AMRFinderPlus live search | NOT TESTED / NOT APPLICABLE | No public browser API; reference link/download only |
| 16 | HTTP 429 / rate-limit path | NOT TESTED | Not triggered during testing; sequential requests plus up to 3 attempts and a 2 s gap are implemented |
| 17 | Sequence search in the genome tab | NOT TESTED | The embedded dataset contains no sequence strings; filtering is by protein ID, locus tag, product, category or grading basis |
| 18 | Live CARD/AMRFinderPlus version and retrieval date | NOT TESTED | No download was performed in this session; no version is claimed |

Known transient behaviour observed during development: NCBI esearch occasionally returned zero IDs under rapid parallel calls. The runner now calls NCBI sources sequentially with a 700 ms gap and retries up to 3 times with a 2 s gap, and reports a distinct message when all attempts are empty rather than implying the term is absent.
