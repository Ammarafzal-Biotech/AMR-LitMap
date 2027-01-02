# AMR-LitMap

An evidence-traceable literature and genome analysis workspace for antimicrobial
resistance (AMR) — built to answer one question honestly: **which resistance
associations are actually supported, and by what evidence?**

AMR-LitMap combines PubMed literature retrieval, genome/proteome extraction,
local sequence search, and a validation-tracking layer. Its central design rule is
that an annotation match or a BLAST hit is a **candidate**, never a confirmed
resistance gene.

---

## Read this first: current evidence status

As of this repository state, the audited numbers are:

| Item | Count | Status |
|---|---|---|
| Literature records with metadata | 113 | retrieved and metadata-complete (94 abstracts) |
| Records with any extracted annotation | 27 | free-text extraction |
| Records with both species and gene | 1 | co-occurrence only |
| PCR-confirmed pairs (all from one paper) | 2 | `mecA` 11/12, `intI1` 9/12 |
| Priority-flagged pairs | 3 | 1× P2, 2× P3 |
| Annotation-based candidate proteins | 13 | **0 confirmed** |
| Validated network edges | 0 | the validated-edges table is empty by design |
| Network edges (derived) | 1 | abstract-supported; downgraded to context-only |
| Confirmed AMR genes | 0 | no reference-database validation performed |

Two findings shape everything else:

1. **The single network edge is not validation.** It is abstract-level
   co-occurrence from PMID 43219936, and the project's own Phase 21M summary
   records `validated_edges: 0` and advises against creating an edge.
2. **The genome-side mecA work is a self-search, not a reference scan.** All 182
   rows in the mecA audit are `LOW_COVERAGE_UNCONFIRMED`, 181 of them against the
   project's own assembly. 12 of 13 BLASTP best hits are self-hits. These files
   must not be presented as evidence that a gene is present or absent.

This is intentional, not a gap in the narrative: the project's most useful
result so far is a precise account of what the evidence does **not** yet show.

---

## Why this project exists

Antimicrobial resistance literature is abundant, but most of it reports
co-occurrence of a species and a gene term without isolating detection,
genotype, or phenotype. Tools that count those mentions produce dense-looking
networks that overstate biological knowledge. AMR-LitMap is built around the
opposite discipline: explicit evidence grades, traceable records, and a hard
separation between candidate, supported, and confirmed.

The platform targets the full arc:

- AMR gene identification and evidence-based classification
- Protein sequence analysis
- Reference-database validation with curated resources
- Chromosome and plasmid (replicon) analysis
- Resistance mechanism classification
- Interactive scientific dashboard
- Publication-quality visualisations
- Reproducible workflow and a final research report

---

## What is in the repository

```
AMR-LitMap/
├── README.md                     this file
├── LICENSE                       MIT (code); data are research-use only
├── CHANGELOG.md                  phase history and tracked defects
├── CONTRIBUTING.md               ground rules, especially "no fabrication"
├── requirements.txt              runtime dependencies
├── requirements-lock.txt         versions used for the audited outputs
├── .gitignore / .gitattributes   hygiene and line endings
├── app.py                        Streamlit entry point (launcher path)
├── app/                          modular dashboard (app.py, dashboard_core.py)
├── scripts/                      QA gate, bootstrap, orchestrator, fetch helper
├── docs/                         data dictionary, methodology, grading, reproducibility
├── reports/
│   ├── PROJECT_AUDIT_REPORT.md   full read-only audit (24 findings)
│   └── validation/               earlier QC reports
├── data/
│   ├── raw/                      PubMed exports
│   ├── processed/                canonical metadata (113 records)
│   ├── evidence/                 extracted annotations + full-text reference
│   └── exports/                  phase outputs, curated tables, GenBank inputs
├── results/                      figures, networks, metrics, submission package
└── .github/workflows/ci.yml      integrity + syntax checks
```

### The one primary experimental source

PMID 43219936 — *Bioactive Composition and Functional Properties of Moringa
oleifera Leaf Extract … Antibacterial Activity Against Methicillin-Resistant
Staphylococcus aureus* (Chemistry & Biodiversity, 2026; CBDV-23-e72045) — reports
`mecA` in 11/12 (91.67%) and `intI1` in 9/12 (75%) of *S. aureus* isolates by
PCR, with 100% methicillin resistance. These two pairs are the only experimental
evidence in the repository and are correctly recorded in
`data/exports/phase21O/phase21O_validated_candidates.csv`.

Caution: the root-level `43237902_*abstract.txt` files contain text from an
unrelated paper (CRISPR soil detection). The PDF and its extracted text are
correct. Do not cite the abstract files.

### Genome inputs

- `data/exports/phase23/CP011526.1.gb` — *S. aureus* subsp. *aureus* DSM 20231
  chromosome, 2,755,072 bp, 2,705 CDS
- `data/exports/phase23/CP011527.1.gb` — DSM 20231 plasmid, 27,490 bp, 29 CDS
- `data/exports/phase24/AMR_All_Proteins.faa` — 2,734 proteins (sum of the above)

A known blocker: `mecA_resistance_reference.fasta` is 2,207 bp, not divisible by
3, and contains internal stops in frame 1. It is not a clean CDS and must not be
used as a BLAST query. Re-fetch NG_047938.1 and verify before reference searches.

---

## Quick start

### Option A — launcher (Windows)

Double-click `Run_AMR_LitMap.bat`, or:

```powershell
python -m pip install -r requirements.txt
python prepare_complete_proteome.py
python -m streamlit run app.py
```

### Option B — reproducible pipeline (recommended for review)

```bash
python scripts/bootstrap.py          # environment + inputs + integrity
python scripts/run_all.py --stage all
```

Stages: `check` → `proteome` → `validate` → `report`.
Use `--strict` to treat warnings as failures (the Phase A target), and `--dry-run`
to preview without writing.

### Option C — integrity gate only

```bash
python scripts/validate_repo.py       # dependency-free; exits non-zero on ERROR
python scripts/validate_repo.py --strict
```

The gate checks PMID uniqueness/joins, prevalence arithmetic, category-sum
reconciliation, self-hit and impossible-coverage patterns, zero-byte/header-only
files, GenBank CDS counts, proteome size, reference-CDS sanity, and `.gitignore`
hygiene. It never modifies data.

### Which app to run

Two entry points exist. `app.py` (root) is the launcher-facing application with
NCBI/UniProt lookup and local BLASTP. `app/app.py` with `app/dashboard_core.py` is
the modular, tested dashboard (AppTest-verified) that reads the canonical CSVs and
encodes the honesty rules (edges only from co-occurrence, `bladder` filtered,
case variants merged). Documenting the split is a tracked task; pick one as
canonical before the next release.

---

## Data model

```
PMID (record)
  ├─ annotations: species, genes, mechanisms, antibiotics   (free text → normalised)
  ├─ evidence_grade: ABSTRACT_MENTION | ISOLATE_DETECTION | PHENOTYPE_RESISTANCE
  │                 | NEGATIVE_RESULT | CONTEXT_ONLY | REFERENCE_DB | GENOME_ANNOTATION
  └─ (if permitted) network edge: species — gene, with grade, method, counts, snippet

Protein (GenBank protein ID)
  ├─ genome / replicon / coordinates / length
  ├─ QC: translation present, internal stops, duplicates
  └─ protein_class: REFERENCE_HIT_CONFIRMING | SELF_GENOME_PARALOG_ONLY | NO_MEANINGFUL_HIT
```

Full column-level documentation, including known defects, is in
`docs/DATA_DICTIONARY.md`. The grading rules and adjudication workflow are in
`docs/EVIDENCE_GRADING.md`.

---

## Reproducibility

- `scripts/run_all.py --stage report` writes
  `results/reproduction_status.json` with SHA-256 checksums of the canonical
  tables, the Python version, the git commit, and explicit `NOT IMPLEMENTED`
  status for reference validation and evidence grading.
- `scripts/fetch_reference_data.py` re-downloads NCBI accessions
  (`CP011526.1`, `CP011527.1`, `NG_047938.1`). Default is dry-run; existing files
  are never overwritten without `--force`; downloads are verified (CDS counts,
  clean-ORF checks) and rejected if verification fails.
- `requirements-lock.txt` pins the audited environment.

Clean-room test: clone at a tag, install from `requirements.txt`, run
`python scripts/run_all.py --stage all`, and compare the counts and checksums in
`results/reproduction_status.json`.

**Not reproducible yet, and stated as such:** AMRFinderPlus/CARD reference
validation (tools not installed), evidence grading (schema defined, not applied),
and any network statistic from a one-edge graph.

---

## Scientific limitations (read before citing)

1. Annotation matches and local BLAST similarities do not establish AMR.
2. No reference-database validation (AMRFinderPlus/CARD) has been performed.
3. The mecA audit is an intra-genome self-search; it is not a genome scan and is
   not evidence of absence.
4. The mecA reference file is not a clean CDS and must not be used as a query.
5. Abstract-level co-occurrence is not experimental validation.
6. `biofilm formation` is currently coded as a mechanism; it is a tolerance
   phenotype.
7. `bladder` remains in the raw gene column; filtering exists only in the dashboard.
8. Case variants are not normalised in source tables; summaries can double-count.
9. Full text was available for only a subset of records; 19 records lack abstracts.
10. DSM 20231 (CP011526.1/CP011527.1) and ST228 (NC_0205xx) are different
    strains and must not be merged.
11. Two application entry points exist with different features.
12. Nothing in this repository is clinical or diagnostic information.

---

## Roadmap

| Phase | Scope | State |
|---|---|---|
| A | Canonical evidence model, grading schema, data-layer fixes | Documented; application pending |
| B | Reference-database validation (AMRFinderPlus/CARD or curated reference + controls) | Not started; reference file blocked |
| C | Replicon-resolved genome analysis, strain provenance | Inputs ready; analysis pending |
| D | Mechanism/phenotype classification with controlled vocabulary | Documented; not applied |
| E | Dashboard/figures reading canonical tables only | Dashboard exists; needs canonical source |
| F | Orchestration, pinning, versioning, clean-room re-run | `run_all.py` and lock added; clean-room pending |

See `reports/PROJECT_AUDIT_REPORT.md` §11 for the detailed plan and exit
criteria.

---

## For BoltzHack 2026

**Problem.** AMR literature-mining tools output dense species–gene networks from
abstract co-occurrence, which reads as evidence but is usually not detection.

**Approach.** Keep the mining, add the missing control: an explicit evidence-grade
layer, a reference-database validation step with pre-registered thresholds, and a
QA gate that fails on self-hits, impossible coverage, and empty exports presented
as complete.

**What is validated.** The repository's own inventory, the 113-record join, the
two PCR pairs and their arithmetic, the 2,734-protein proteome (2,705 + 29 CDS),
and the defect inventory — all reproduced by `scripts/validate_repo.py`.

**What is deliberately not claimed.** Zero confirmed AMR genes, zero validated
edges, and no reference-database results. The single edge is labelled
abstract-supported and was downgraded to context-only by the project's own
priority audit.

**Demo.** `python scripts/bootstrap.py` then `python scripts/run_all.py --stage all`
shows the environment check, the proteome rebuild (2,734), the integrity report,
and a status file that states `confirmed_amr_genes: 0` and `validated_edge_rows: 0`.
The dashboard provides the interactive view; the QA output is the trust signal.

**Next.** Phase A (canonical grading + data-layer fixes) and Phase B (verified
reference CDS + thresholded reference search) convert candidates into defensible
claims.

---

## Contributing

See `CONTRIBUTING.md`. The non-negotiable rules: preserve source data, never
fabricate, annotation is not confirmation, self-hits are not evidence, and one
source of truth. Run `python scripts/validate_repo.py` before opening a PR.

## License

Code: MIT (`LICENSE`). Research data and literature-derived tables: research and
evaluation use only; not clinical or diagnostic guidance.

## Citation

If you use this workspace, cite the underlying primary sources individually
(notably PMID 43219936 for the experimental pairs) and the genome accessions
(CP011526.1, CP011527.1, NG_047938.1). Do not cite the repository as evidence of
AMR prevalence.

---

## Phase B (2026-12-27) — reference-independent, no network

Completed with existing verified local data only: no downloads, no push.

- AKJ18246.1 discrepancy **resolved by definition**: master reports the top hit including self
  (bitscore 837); `AMR_BLASTP_Best_Hits.csv` reports the best non-self paralog AKJ17109.1
  (60.591% identity, 98% coverage). Reciprocal pair. See `reports/PHASEB_AKJ18246_1_discrepancy.csv`.
- Candidate grading (`data/exports/phase24/AMR_Candidate_Grading_PHASEB.csv`):
  5 G2 paralog-supported, 8 G1 annotation-only, **0 confirmed**, 0 unresolved.
  Rule: G2 = non-self hit >=30% identity and >=50% coverage. Not tuned against any reference.
- **mecA status: UNRESOLVED.** Presence and absence are both undetermined. This repository does not claim mecA is absent.
  The only mecA-named locus (AA076_04890) is a competence regulator annotated NOT_RESISTANCE_mecA;
  the 182-row mecA audit is an intra-genome self-search, not a scan; the reference FASTA is not a clean CDS.
- Dashboard: `reports/PHASEB_dashboard.html` (self-contained, no external assets, data assertions pass).
- Figures: `reports/figures/phasecb_{cascade,grading,network}.png`.
- Slides: `reports/PHASEB_Presentation.html` (10 slides) and `reports/PHASEB_Presentation_Outline.md`.
  No `.pptx` (python-pptx and LibreOffice not installed; installing would be a package download, which is out of scope here).
- Unresolved register: `reports/PHASEB_unresolved_issues.csv` (12 items).
- Full report: `reports/PHASEB_FINAL_REPORT.md`.

Gate: non-strict PASS; strict FAIL while OPEN_BLOCKED items remain (by design).

## Searchable research dashboard (static, GitHub Pages ready)

`index.html` is a self-contained searchable dashboard: gene/protein/locus search,
organism and literature search, grade/confirmation/organism/mechanism/antibiotic
filters, CSV export of filtered results, and a methodology section. It reads only
`dashboard/data.json` (derived from existing verified data) and has no external
assets or build step. Verified locally with a headless browser: 13/13 candidate rows,
113/113 literature rows, search and filters behave, all three CSV exports trigger,
mobile width has no horizontal overflow. Nothing is confirmed as an AMR gene.

## Deployment status (2026-12-27): NOT DEPLOYED

Repository creation, push, and Pages deployment require GitHub authentication,
which is not configured in this environment. Nothing is published and no public
URL exists. When authentication is available, the intended sequence is:

```bash
gh auth login                 # or set GITHUB_TOKEN / git credentials
gh repo create AMR-LitMap --public --source=. --remote=origin --push
# then enable Pages in Settings -> Pages (Source: Deploy from a branch, main / root)
```

The current public dashboard is `index.html`, backed by `dashboard/data.json`. It queries NCBI E-utilities (Gene, Protein, PubMed) and UniProt live, uses a CORS proxy for Europe PMC, and keeps local genome evidence and literature separate. It is not self-contained: it loads `dashboard/data.json` and calls public APIs, so it must be served over HTTP(S), not opened as a file.

Deployment status at 2026-12-27: committed locally but not pushed or verified. The live GitHub Pages URL must be checked before any deployment claim. See reports/FINAL_PROJECT_REPORT.md, reports/VALIDATION_SUMMARY.md and reports/DATABASES_AND_API_LIMITATIONS.md.


## Current dashboard status (2026-12-27)

- Entry point: `index.html` + `dashboard/data.json` (13 candidates, 113 literature records, 0 confirmed, mecA UNRESOLVED).
- Live external search: NCBI Gene, NCBI Protein, PubMed (with abstracts for up to 3 IDs) and UniProt; Europe PMC through `proxy_epmc.py` when configured.
- Separate genome evidence and comparison views; CSV exports; pagination; loading/error/empty states.
- Tests: mecA, blaZ, vanA, tetM and Staphylococcus aureus each returned 8 records per live source (5 cards per page, HTTP 200). Validator passes with 0 errors.
- The internal UNRES-001..012 register is not shown publicly; it is in reports/internal_qa_register.md.
- Deployment: not verified. Push requires gh authentication or a credential; after pushing, check the live URL.


## Project creator

**Ammar Afzal** — MSc Biotechnology; interested in bioinformatics, computational biology and AI-assisted life-sciences research.

- GitHub: https://github.com/Ammarafzal-Biotech
- LinkedIn: https://www.linkedin.com/in/ammar-afzal-854934215/
- Live platform: https://ammarafzal-biotech.github.io/AMR-LitMap/

AMR-LitMap is an exploratory research platform. Candidate annotations are not confirmed AMR determinants and require independent validation.
