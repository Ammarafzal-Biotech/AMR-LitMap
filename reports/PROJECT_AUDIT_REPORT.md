# AMR-LitMap — Project Audit Report

**Audit date:** 2026-12-27
**Audit scope:** Read-only inventory and critical review of `D:\AMR-LitMap`
**Modification policy:** No existing file was read-modified, deleted, or overwritten. All findings below are derived from the files as they existed at audit time. This report is itself a new, additive file.

---

## 1. Executive summary

The project is a genuine, working literature-mining and sequence-analysis effort with a real primary source and a real genome assembly, but it is **not yet an AMR evidence platform**. It is a 24-phase experimental pipeline whose outputs have not been reconciled into one defensible evidence model.

Three findings dominate:

1. **The evidence base is far smaller than the record count suggests.** 113 literature records are held, but only 27 contain any extracted annotation at all, only 1 contains both a species and a gene, and 2 pairs are experimentally supported by a single paper. The whole project collapses to **one network edge** (`Staphylococcus aureus — mecA`).
2. **The single edge is abstract-level co-occurrence, not validation.** The project's own Phase 21M summary states `validated_edges: 0`. Phase 19C's `validated_edges` file contains a header and zero data rows. Phase 21O contains 2 PCR-confirmed pairs from one paper.
3. **The genome-side mecA work is correctly negative but was not described as such.** The 182-row `mecA_CORRECTED_182_RECORD_AUDIT.csv` contains 182/182 `LOW_COVERAGE_UNCONFIRMED` hits, all against the project's own assembly (CP011526.1/CP011527.1). This is an intra-genome self-search, not a reference-database search. It cannot confirm or exclude a resistance gene.

Critically, the project **does** contain correct negative determinations that should be preserved and made prominent: the `mecA`-annotated locus `AA076_04890` is a competence regulator (`NOT_RESISTANCE_mecA`, excluded from AMR count), and `FmtA`/`FmtB` are cell-wall-associated proteins, not `mecA`. These are good scientific judgments currently buried in phase-specific files.

---

## 2. Inventory

### 2.1 Scale

| Item | Count |
|---|---|
| Total files under `D:\AMR-LitMap` (excluding `.git`) | 5,088 |
| Of which under `AgentScientist/` (Hermes plugin/skill install, not project data) | 4,753 |
| Project files actually belonging to AMR-LitMap | ~335 |
| Total project size | ~354 MB (including 2.15 MB `CBDV-23-e72045.pdf` and GenBank/FASTA files) |
| Zero-byte files | 10 |

The `AgentScientist/` tree is tooling, not research data. It should be excluded from any scientific inventory and from submission packaging.

### 2.2 What exists, by category

**Literature / retrieval**
- `data/raw/pubmed_raw_20261226.xml` (2.27 MB) — raw PubMed export
- `data/raw/batch_0.xml` (259 KB) — raw batch export
- `data/processed/metadata_pilot.csv`, `metadata_complete.csv`, `metadata_complete_v2.csv` (156,505 B), `metadata_expanded.json`
- `data/evidence/References/CBDV-23-e72045.pdf` (2.15 MB) and `_extracted.txt` (85,425 B)
- Root-level `43237902_NCBI_abstract.txt`, `43237902_full_abstract.txt` (381 B each)

**Structured evidence / exports** — `data/exports/` holds 40+ files across phases 12–24, including per-phase adjudication queues, reconciliation tables, network CSVs/GraphML, and a `phase24/` subfolder with the genomic annotation outputs.

**Genomic data** — `data/exports/phase23/`:
- `CP011526.1.gb` (6.40 MB) — *S. aureus* subsp. *aureus* DSM 20231 chromosome, 2,755,072 bp, circular
- `CP011527.1.gb` (66,477 B) — DSM 20231 plasmid, 27,490 bp, circular
- `DSM20231_chromosome.fasta` (2.79 MB), `DSM20231_plasmid.fasta` (27,971 B)
- `mecA_resistance_reference.fasta` (2,393 B) — NG_047938.1, *S. aureus* N315 `mecA` complete CDS
- `DSM20231_chromosome_plasmid_combined.fasta` (2.86 MB)

**Annotation / BLAST outputs** — `data/exports/phase24/`:
- `AMR_All_Proteins.faa` (976,387 B) — 2,734 protein records
- `AMR_Candidate_Proteins.fasta` (7,791 B) — 13 protein records
- `AMR_All_CDS.fna` and `AMR_Candidate_CDS.fna` — **0 bytes (empty)**
- `AMR_All_CDS_Annotation.csv` (1.01 MB), `AMR_Candidate_Extraction.csv`, `AMR_Candidate_Gene_Master.csv`, `AMR_Candidate_Gene_Master_FIXED.csv`
- `AMR_FINAL_INTEGRATED_MASTER.csv` (13 rows), `AMR_Evidence_Summary.csv`, `AMR_FINAL_CATEGORY_SUMMARY.csv`
- `AMR_Annotation_Audit.csv`, `AMR_Candidate_QC_Audit.csv`, `AMR_BLASTP_Best_Hits.csv`, `AMR_Local_BLASTP.tsv`, `AMR_BLASTP_All_Hits_Audit.csv`
- `mecA_CORRECTED_182_RECORD_AUDIT.csv` (182 rows), `mecA_sensitive_audit.csv`, `mecA_sensitive_final.tsv`, `mecA_sensitive_search.tsv`
- `AMR_Local_Protein_DB.*` (BLASTP DB index set, no `.faa` input alongside it)
- Two HTML dashboards (`AMR_LitMap_Dashboard.html`, `AMR_LitMap_Evaluation_Dashboard.html`)

**Scripts** — `scripts/` (11 files) plus 6 phase scripts at repo root (`AMR_LitMap_Phase21K/L/M/N_R*.py`, `Phase24_Dashboard.ps1`). Tools: `amr_candidate_qc.py`, `build_dashboard.py`, `build_protein_database.py`, `extract_amr_genomes.py`, `generate_amr_fasta.py`, `inspect_genbank.py`, `diagnose_genbank.py`, `dedupe.py`, `map_evidence.py`, `fetch_literature.py`.

**Application** — `app/app.py` (296 lines), `app/dashboard_core.py` (263 lines), `app/requirements.txt`, `app/test_report_phase12.md`. Plus three static HTML dashboards in `dashboard/`.

**Results** — `results/` with `phase5/`, `phase7/`, `phase8/`, `phase9/`, `phase10/`, `phase12/`, `network_analysis/`, `network_analysis_v2/`, `network_analysis_v3/`, `figures/`, `submission_package/`.

**Reports** — `reports/` (15 files) including `reports/validation/annotation_quality_report.md`, `results/phase9/Independent_Audit_Report.md`, `results/phase8/manuscript_draft.md`, and a `submission_package/`.

**Documentation** — `README.md` (875 B), `README.txt`, `Run_AMR_LitMap.bat`, `requirements.txt` (4 packages: streamlit, biopython, requests, pandas).

### 2.3 Zero-byte files (10) — all in `data/exports/phase24/`

```
AMR_All_CDS.fna                 AMR_Candidate_CDS.fna           AMR_Candidate_Proteins.faa
mecA_blastn_raw.tsv             mecA_final_audit.tsv            mecA_independent_verification.tsv
mecA_megablast_validation.tsv   mecA_strict_verification.tsv    mecA_tblastx_results.tsv
mecA_translated_verification.tsv
```

These are the **nucleic-acid and independent-verification outputs of the mecA validation**. They are empty. The protein-side outputs exist (`AMR_Candidate_Proteins.fasta`, 7,791 B, 13 records) under a different filename from the empty `AMR_Candidate_Proteins.faa`. So the pipeline produced proteins but no nucleotide sequences, and produced no independent verification in any of the four named formats.

---

## 3. The literature evidence base — actual content

### 3.1 Record counts vs annotation counts

`data/evidence/evidence_extracted_v3.csv` (the file the dashboard loads) has 113 rows, one per PMID, with 113 unique PMIDs and no duplicates.

| Field | Rows with a value | Distinct values |
|---|---|---|
| species | 13 | 5 |
| genes | 6 | 5 |
| mechanisms | 5 | 1 |
| antibiotics | 11 | 9 |

`data/exports/reviewed_species_gene_evidence.csv` has the same 113 PMIDs but different populated counts (14 / 6 / 6 / 12). **The two tables disagree on coverage while sharing an identical PMID set.** There is no stated precedence rule between `evidence_extracted_v3.csv` and `reviewed_species_gene_evidence.csv`. The dashboard uses `evidence_extracted_v3.csv`; the reviewed file is orphaned from the pipeline.

Of the 113 records:
- **86 have no annotation in any of the four fields** (all `NA`).
- 27 have at least one field populated.
- Only **1 record** (PMID 43219936) has both a species and a gene.
- 1 record has a species only, 4 have a gene only, 5 have a mechanism only, 9 have an antibiotic only, and the remainder have single-field values.

Abstract availability: `metadata_complete_v2.csv` has 113 rows, 113 unique PMIDs, and **94 non-empty abstracts** (19 without). Every evidence PMID is present in metadata. So the metadata join is clean; the loss is at extraction, not at retrieval.

### 3.2 Content-quality defects in the extracted annotations

These are visible in the raw data and are not cosmetic:

1. **Case variants are not normalized in the source data.** `methicillin`, `Methicillin`, `penicillin`, `Penicillin`, `Carbapenem`, `carbapenem` all appear as separate values. Normalization exists only in the dashboard layer (`LOWERCASE_FIELDS = {"mechanisms", "antibiotics"}`), not in the evidence table. Any analysis downstream of the CSV will double-count.
2. **Multi-value cells are unparsed free text.** `blaTEM, tetC, blaOXA` is one cell; `blaCTX, blaNDM, blaKPC` is one. Counting "genes" without splitting on the delimiter is meaningless, and splitting is only done at render time.
3. **`bladder` is present as a gene** in PMID 43225403. This is a false positive (body site / non-target token). It is filtered only in the dashboard via `FALSE_POSITIVE_GENES = {"bladder"}`. **The raw evidence table still contains it**, so the filter lives in the presentation layer, not the data layer. Any export, statistic, or publication figure computed from the CSV will re-include it. The Phase 6.2 report claiming "False-positive gene matches (e.g. 'bladder') filtered: PASS" is therefore true only of the dashboard, not of the data.
4. **`biofilm formation` is used as a resistance mechanism** in 5 records. Biofilm formation is a tolerance/persistence phenotype, not a canonical AMR mechanism (it is not in the standard mechanistic categories: enzymatic inactivation, target alteration, efflux, permeability/porin loss, bypass). Coding it as a resistance mechanism inflates mechanism counts and misrepresents the biology. It should be a separate "tolerance/persistence" tag or excluded from mechanism tallies.
5. **Species are multi-value free text** (`Klebsiella pneumoniae, Acinetobacter baumannii, Staphylococcus aureus` in one cell), so a "species" count is really a token count, not an isolate count.
6. **No evidence-level field.** There is no column distinguishing abstract-level mention, isolate-level detection, or phenotypic resistance. Everything is treated as equivalent annotation. This is the single most important structural gap.

### 3.3 The one well-sourced experimental claim

PMID 43219936 (Chemistry & Biodiversity 2026, CBDV-23-e72045) is a real, relevant paper: *"Bioactive Composition and Functional Properties of Moringa oleifera Leaf Extract … Antibacterial Activity Against Methicillin-Resistant Staphylococcus aureus."* Its full text contains:

- S. aureus isolated from 75.76% of samples
- `mecA` detected in 91.67% (11/12) of isolates by PCR
- `intI1` in 75% (9/12) by PCR
- All isolates methicillin-resistant (100%) → MRSA
- 25 S. aureus isolates total; 10 assigned to biofilm assay

So `phase21O_validated_candidates.csv` (2 rows: `mecA` 11/12 91.67%, `intI1` 9/12 75%, `DIRECT_PCR_EVIDENCE`, DOI 10.1002/cbdv.72045) is **correct and properly sourced**. This is the project's one defensible experimental pair.

**However**, the abstract text files at the repo root (`43237902_NCBI_abstract.txt`, `43237902_full_abstract.txt`, 381 B each) are about an unrelated topic — CRISPR/Cas12a detection of agricultural soil bacteria. They do not match PMID 43237902 or this paper. The PDF is correct; the abstract extract is not. If any workflow re-derives metadata from the abstract file, it will attach the wrong paper. This is a provenance defect that must be fixed before the record is cited.

### 3.4 Negative and non-evidential records correctly flagged

`data/exports/phase21G_biological_evidence.csv` and `phase21D_species_gene_evidence.csv` (16 rows each) apply sensible statuses:

- PMID 43231649 — *"We detected no carbapenemase, CTX-M, or mecA targets in post-travel samples."* Captured as `GENE_ONLY`, `manual_review=True`, `biological_relationship_confirmed=False`. A negative result must never create an edge; the flagging is correct.
- PMID 43228139 — `blaCTX | blaNDM | blaKPC` with **no species**; `GENE_ONLY`. Correct not to assert a species–gene link.
- PMID 43237958 — `tetM` in *N. gonorrhoeae* with `title_similarity = 0.392` (weak), gene-only. Weak-link flagging present.

These are the right instincts. The problem is that these status fields exist in the phase-21 working files but are **not carried into the master tables** (`phase19C_reconciled_master.csv` has `final_status` but only 16 rows and no evidence-grade column).

---

## 4. Genome-side analysis: what was actually done

### 4.1 Inputs and coverage

- `CP011526.1.gb`: 2,705 CDS, 2,755,072 bp — *S. aureus* subsp. *aureus* DSM 20231, complete chromosome, circular.
- `CP011527.1.gb`: 29 CDS, 27,490 bp — DSM 20231 plasmid, complete.
- Sum: 2,734 CDS = exactly the 2,734 records in `AMR_All_Proteins.faa`.

So the proteome is complete and correctly combined (chromosome + plasmid). This part of the work is sound.

- Reference: `mecA_resistance_reference.fasta` = NG_047938.1, *S. aureus* N315 `mecA`, labelled complete CDS. **However**, the sequence is 2,207 bp (the file is 2,393 bytes including its header), which is not divisible by 3, and it translates with 108 internal stop codons in frame 1; no reading frame yields a clean PBP2a-length ORF. It is therefore **not** a usable reference query, and this is a blocker for Phase B.

### 4.2 The candidate set

`AMR_FINAL_INTEGRATED_MASTER.csv`: 13 proteins, all from CP011526.1 (chromosome only). Categories:

| Category | n |
|---|---|
| Beta-lactamase candidate | 3 |
| Cell-wall-associated protein | 2 |
| Penicillin-binding protein | 2 |
| Methicillin-associated candidate | 2 |
| Efflux/multidrug-associated candidate | 2 |
| Non-AMR competence regulator | 1 |
| Metallo-beta-lactamase candidate | 1 |

Every row has `EvidenceStatus = "Annotation-based candidate; independent AMR reference validation pending"`. **Zero rows are validated.** That is the honest state and it is stated correctly in the data.

QC: `TranslationPresent` all True, `InternalStop` all False, `DuplicateProtein` all False. So no assembly/translational artifacts in the 13.

Notable biology-level observations:
- `AA076_04890` "competence negative regulator MecA" (239 aa) is correctly classified `Non-AMR competence regulator`. This is the same locus that `phase23_manual_verification.csv` records as `AMR_Interpretation = NOT_RESISTANCE_mecA`, `Include_in_AMR_Count = False`. **The project already made the correct call**; it just needs to be surfaced as a first-class finding rather than a single CSV row.
- `AA076_10935` "methicillin resistance protein FmtB" is **2,478 aa**. FmtB is a small cell-wall protein; a 2,478-aa product is a strong outlier and suggests a mis-annotation, read-through, or fusion. It should be flagged for manual review rather than counted as a resistance-associated candidate.
- `AA076_05875` "penicillin-binding protein" at 744 aa is large but plausible for a PBP with additional domains; `AA076_07890` at 691 aa similar. These need reference-DB confirmation, not length alone.

### 4.3 The BLASTP design is circular

`AMR_BLASTP_Best_Hits.csv` (13 rows) shows a best hit of the form `CP011526.1_<same protein>` at **100% identity, 100% coverage, e-value 0.0** for 12 of the 13 queries. The exception is `AKJ18246.1`, whose best hit is `AKJ17109.1` at 60.591% identity (98% coverage) — an intra-genome paralog, not a reference hit. The subject identifier is the query protein prefixed with the genome accession, i.e. the query matched itself or a near-identical copy in the same assembly.

The `.tsv` (37 rows) contains the useful secondary hits, e.g.:
- AKJ16765.1 → AKJ17705.1, 37.3% identity, 193/188 aa, 99% coverage, e = 3.59e-24 (two beta-lactamase paralogs)
- AKJ16910.1 → AKJ18284.1, 32.5% identity, 47% coverage, e = 2.31e-22
- AKJ17040.1 → AKJ17436.1, 25.9% identity, 53% coverage, e = 3.76e-11 (two PBPs)
- AKJ18246.1 → AKJ17109.1, 60.6% identity, 98% coverage, e = 0.0 (two "methicillin resistance protein" copies)

These are genuine intra-genome paralog relationships and are scientifically informative. But the pipeline reports only the self-hit as `BestHit`, which is circular and cannot support any claim that a protein is an AMR gene. **A self-search answers "does this protein match itself?" — always yes.**

The correct design is BLASTP against an independent AMR protein reference (AMRFinderPlus ortholog DB, CARD protein protein.fasta, or a curated mecA/mecC/PBP2a/blaX set), with the self-genome either excluded or reported separately as "paralog within genome."

### 4.4 The 182-record mecA audit is a noise artefact, and is self-referential

`mecA_CORRECTED_182_RECORD_AUDIT.csv`: 182 rows, **182/182 `LOW_COVERAGE_UNCONFIRMED`**.

- QueryLength = 2207 for all 182 rows
- AlignmentLength 16–58 aa
- QueryCoverage 0.725–2.628, with **108 of the 182 rows above 1.0**. Values >1.0 are geometrically impossible for a single local alignment and indicate a coordinate/query-orientation defect in the reporting, not just in the biology
- Identity 74.1–100%, but on 16–58 aa fragments
- Subject: 181 × `gb|CP011526.1|`, 1 × `gb|CP011527.1|` — **the project's own assembly**

So this file is a record of 182 weak, short, self-genome matches. It is not a search against AMR databases. It cannot establish that DSM 20231 lacks `mecA`, and it must not be presented as a negative genome scan. The correct negative statement would require BLASTP/DIAMOND of the 2,734-protein proteome against AMRFinderPlus's ortholog or CARD's protein database with explicit coverage/identity thresholds, plus a plasmid-vs-chromosome breakdown.

The >1.0 QueryCoverage values are a data-integrity bug in the audit reporting and should be fixed or the column dropped.

### 4.5 Reference-database validation was planned but not executed

`README.md` states the platform should "Integrate CARD and NCBI AMRFinderPlus." It is not integrated:

- `requirements.txt` contains only streamlit, biopython, requests, pandas. No `amrfinderplus`, no `card`, no DB-tooling package.
- No AMRFinderPlus, ABRicate, or DIAMOND executable is present on the system. BLAST+ 2.17.0+ (`blastp.exe`, `makeblastdb.exe`) **is** available.
- No AMR protein reference FASTA beyond the single N315 `mecA` CDS exists.
- The `AMR_Local_Protein_DB.*` index set has no accompanying `.faa` in `phase24/`, so the database is orphaned relative to its input; the input proteome is `AMR_All_Proteins.faa` (2,734 records) elsewhere.

Consequence: the README describes capability that does not exist. That is a documentation accuracy problem with scientific consequence — a reader would assume CARD/AMRFinderPlus validation was performed.

---

## 5. Validation results: the real cascade

Tracing the actual numbers across phases:

| Stage | Artifact | n |
|---|---|---|
| Literature records | `evidence_extracted_v3.csv` / `metadata_complete_v2.csv` | 113 |
| Records with any annotation | derived | 27 |
| Records with species + gene | derived (PMID 43219936) | 1 |
| Curated candidate rows | `phase21D` / `phase21G` | 16 |
| Validated candidates (PCR) | `phase21O_validated_candidates.csv` | 2 (both from one PMID) |
| Priority-flagged pairs | `phase21M_species_gene_priority.csv` | 3 |
| Reconciliation master | `phase19C_reconciled_master.csv` | 16 |
| **Validated edges** | `phase19C_validated_edges.csv` | **0 (header only)** |
| Network edges | `phase18_network_edges.csv`, `network_analysis_v3` GraphML | **1** |

Key contradictions and gaps:

1. **`phase19C_validated_edges.csv` is empty.** Its sibling `phase19C_reconciled_master.csv` has 16 rows, all `HELD_FOR_REVIEW` or `ABSTRACT_SUPPORTED_CANDIDATE`, with `canonical_network_eligible = False` for every row. So the "validated edges" table was intentionally left empty — consistent with Phase 21M's `validated_edges: 0`. Good, but the empty file gives no explanation; a reader cannot distinguish "deliberately zero" from "query failed."
2. **Phase 21M explicitly downgrades the mecA pair**: `Staphylococcus aureus, mecA, P3_CONTEXT_ONLY_NOT_VALIDATED, 4 evidence_records, 0 direct_assay_candidates, 3 cooccurrence_only`, next_action *"Keep as literature context; do not create a validated network edge."* Meanwhile `phase21O` labels the same pair `DIRECT_PCR_EVIDENCE` with 11/12. These are different scopes (21M counts co-occurrence records across the 113; 21O is specific to the CBDV paper's PCR data), but the project contains **no adjudication rule** that reconciles them. For the same PMID and gene, two phases give opposite epistemic labels. A downstream consumer cannot tell which is authoritative.
3. **`phase21M` also flags K. pneumoniae blaOXA-48-like as `P2_PRODUCER_LABEL_REQUIRES_GENOTYPE_CONFIRMATION`** with `producer_unresolved = 3` of 3 records. This is exactly the correct classification — a "producer" wording is not genotype confirmation. It should be the template for all such rows.
4. **`phase22_species_gene_matches.csv`** has 20 NCBI Gene records for `mecA`, all `RETRIEVED_REQUIRES_MANUAL_REVIEW`, from *S. aureus* ST228 (NC_020533.1/36/37/64/66/68) and two other strains. These are reference-database retrievals, not literature evidence. They are correctly statused, but they are mixed into the same export family as the literature tables without a source-type column. A `source_type` dimension (literature / reference-database / genome-annotation) is needed everywhere.
5. **`phase23_genomic_locations.csv`** lists 19 `mecA` locus rows across six ST228 chromosome accessions with `GENOMIC_LOCATION_RETRIEVED`, but the `Strand` column is **empty on every row**, and several rows have `Gene_Stop < Gene_Start` (e.g. 40658→38652) without a strand value. So 19 genomic locations cannot be interpreted as oriented features. This matters for downstream chromosome/plasmid analysis.
7. **The category summaries do not reconcile to the candidate master.** `AMR_Evidence_Summary.csv` sums to 12 while `AMR_FINAL_INTEGRATED_MASTER.csv` has 13 rows; `AMR_FINAL_CATEGORY_SUMMARY.csv` uses different labels and a different efflux count. One candidate is therefore unaccounted for in the summary.

6. **Two different genomes are in play and the project never says so.** The candidate screen used DSM 20231 (CP011526.1). The `mecA` reference loci and Phase 22/23 records use *S. aureus* ST228 (NC_020533.1 etc.). These are different strains. Conflating them in a single "mecA in S. aureus" narrative would be a taxonomic/strains error. The audit must make the strain distinction explicit.

---

## 6. Network and figure state

- `results/network_analysis_v3/species_gene_network.graphml`: **2 nodes, 1 edge** (`Staphylococcus aureus` — `mecA`). This is the only real network in the project.
- `results/network_analysis/species_gene_network.graphml`, `gene_mech_network.graphml`, `mech_abx_network.graphml`: **0 nodes, 0 edges** — empty graphs.
- `results/network_analysis/*_metrics.csv`: headers only (`degree, weighted_degree, betweenness`), **zero data rows** for all three layers. Empty metrics for empty networks is internally consistent but the files look like failures.
- `results/phase5/species_gene_matrix.csv`: contains only a `species` header, no rows — an empty matrix from a pipeline run that produced no matrix.
- `results/phase12/`, `phase7/`, `phase5/` PNGs exist (50–156 KB each) and are plausible figures, but they were generated from earlier, denser intermediate states. They must be regenerated from the reconciled data or they will overstate the current evidence.

**Conclusion: the project has one edge and several empty artifacts plus stale figures.** Any dashboard or manuscript that plots the network will show a single edge, while stale PNGs in `results/phase5|7|12` may imply a richer structure.

---

## 7. Inconsistencies and defects (consolidated)

| # | Severity | Finding | Evidence |
|---|---|---|---|
| 1 | High | 113 records != 113 evidence-bearing records. 86 have no annotation; 1 has species+gene; 2 PCR pairs from 1 paper | `evidence_extracted_v3.csv`, `metadata_complete_v2.csv` |
| 2 | High | Zero validated network edges; the one edge is abstract-supported and later downgraded to context-only | `phase19C_validated_edges.csv` (0 rows), `phase19C_reconciled_master.csv` (all ineligible), `phase21M_summary.json` (`validated_edges: 0`), `phase21M_species_gene_priority.csv` (P3) |
| 3 | High | Opposite epistemic labels for the same pair (43219936 / mecA): `DIRECT_PCR_EVIDENCE` (21O) vs `P3_CONTEXT_ONLY_NOT_VALIDATED` (21M), no reconciliation rule | `phase21O`, `phase21M` |
| 4 | High | mecA "182-record audit" is an intra-genome self-search, 182/182 low-coverage, no external reference | `mecA_CORRECTED_182_RECORD_AUDIT.csv` |
| 5 | High | BLASTP best hits are self-hits at 100% identity/e=0; paralog signal discarded | `AMR_BLASTP_Best_Hits.csv`, `AMR_Local_BLASTP.tsv` |
| 6 | High | CARD / AMRFinderPlus not integrated, not installed, absent from requirements, despite README claiming integration | `README.md`, `requirements.txt`, PATH check |
| 7 | High | No AMR reference protein database beyond one N315 `mecA` CDS; no thresholded reference scan | `mecA_resistance_reference.fasta` only |
| 8 | Medium | `bladder` false positive lives in the raw evidence table; filtering is dashboard-only | `evidence_extracted_v3.csv` vs `dashboard_core.FALSE_POSITIVE_GENES` |
| 9 | Medium | Case variants (`methicillin`/`Methicillin`, etc.) not normalized in source data | `evidence_extracted_v3.csv` |
| 10 | Medium | `biofilm formation` coded as a resistance mechanism (5 records) — biologically a tolerance phenotype | `evidence_extracted_v3.csv` |
| 11 | Medium | No evidence-grade / source-type / study-design column anywhere in the master tables | all master CSVs |
| 12 | Medium | `phase19C_validated_edges.csv` empty with no rationale; indistinguishable from failure | file has header only |
| 13 | Medium | `phase23_genomic_locations.csv`: `Strand` empty on all rows; stop<start on several rows | file |
| 14 | Medium | Two different strains (DSM 20231 CP011526.1 vs ST228 NC_0205xx) used without explicit distinction | `CP011526.1.gb` vs `phase23_genomic_locations.csv` |
| 15 | Medium | 13 candidate proteins vs 12 in `AMR_Candidate_Gene_Master_FIXED.csv` — AKJ18188.1 silently dropped | file diff |
| 16 | Medium | `AMR_Evidence_Summary.csv` and `AMR_FINAL_CATEGORY_SUMMARY.csv` disagree: efflux candidate 1 vs 2; category names differ ("Cell-wall resistance-associated" vs "Cell-wall-associated protein") | both files |
| 17 | Medium | 10 zero-byte files, including all nucleotide CDS outputs and all four independent mecA verification formats | `data/exports/phase24/` |
| 18 | Medium | `AMR_Candidate_Proteins.faa` empty but `.fasta` populated (7,791 B) — naming ambiguity breaks reproducibility | phase24 |
| 19 | Low | PMID 43237902 abstract files are for an unrelated CRISPR/soil paper; PDF is correct | root `43237902_*abstract.txt` vs PDF |
| 20 | Low | `AMR_Annotation_Audit.csv` treats raw protein sequence lines as "Annotation" and categorizes them as resistance-associated annotations | file rows 21758, 29300, 37287 |
| 21 | Low | QueryCoverage >1.0 (up to 2.628) in the 182-row audit is geometrically impossible | same file |
| 22 | Low | No git history (repo has zero commits); results are not versioned or provenance-stamped | `git log` empty |
| 23 | Low | README claims 2,734 proteins (correct) and CARD/AMRFinderPlus integration (not true) | `README.md` |
| 24 | Low | Stale figures in `results/phase5|7|12` from denser earlier states; empty metrics CSVs; empty `species_gene_matrix.csv` | results tree |

---

## 8. Missing analyses

Grounded in what the data can and cannot support:

1. **Reference-based resistance-gene identification** (AMRFinderPlus / CARD / curated DB) with explicit identity, coverage, and e-value thresholds, and a separate "self-genome paralog" report. This is the single highest-value missing analysis.
2. **Evidence-grade classification** per record: (a) abstract mention, (b) isolate-level detection with method, (c) phenotypic resistance with method, (d) negative result, (e) background/proposed context. Only (b)/(c) should create edges.
3. **Normalization and tokenization at the data layer**, not the presentation layer: case folding, delimiter splitting, synonym tables (mecA/PBP2a/mecA1; blaKPC/KPC; tetM/tetM), and a controlled vocabulary for mechanisms that excludes biofilm from "resistance mechanism."
4. **Negation and hedging detection** (e.g. "no mecA targets", "not detected", "suggesting") so negative and hypothetical statements do not become positives.
5. **Strain/accession provenance**: which genome, which accession, chromosome vs plasmid, and a strain field so DSM 20231 and ST228 are never merged.
6. **Chromosome vs plasmid analysis**: per-replicon gene counts, plasmid-localized AMR candidates, and an explicit statement that the 29 plasmid CDS were screened and yielded 0 candidates (a real, reportable negative).
7. **Resistance mechanism classification** using a controlled scheme (e.g. enzymatic inactivation / target alteration / efflux / permeability & porin / bypass) mapped from gene and product names, with "unknown" as a legitimate class.
8. **Statistical treatment**: with 1 edge, no network metric (degree/betweenness/centrality) is computable. The project should report "insufficient data for topology analysis" rather than emitting empty centrality tables. Any prevalence estimate must carry its denominator (11/12, 9/12, 25 isolates) and its study design.
9. **Reproducible pipeline**: a single orchestrator with pinned versions, inputs -> processing -> outputs, checksums, and run manifests. Currently ~17 ad-hoc phase scripts plus `.ps1` wrappers, no orchestration, no pinned environment (4 packages, no lock file), no git history.
10. **Provenance and QC reporting per record**: PMID -> DOI -> abstract/full-text -> extraction -> adjudication, with the ability to reproduce any number in any table.
11. **Validation harness**: unit tests for the NA/empty mask, delimiter splitting, false-positive gene removal, and the "no edge without two annotated terms" rule. The dashboard core already has these rules in code but no visible tests.
12. **Independent verification paths**: the four named TSV formats are all empty. Define one verification schema and produce it.

---

## 9. What must not happen (guardrails for the plan)

- Do not present the 13 annotation-based candidates as confirmed AMR genes. All 13 carry "independent AMR reference validation pending."
- Do not present the 182-hit mecA audit as a genome scan or as evidence of absence.
- Do not count `biofilm formation` as a resistance mechanism.
- Do not merge DSM 20231 and ST228 records.
- Do not treat abstract-level co-occurrence as experimental validation.
- Do not use the 43237902 abstract text (wrong paper) for the CBDV record.
- Do not export the raw evidence table without the `bladder` filter, or case normalization will be lost downstream.
- Do not compute or publish network centrality from a one-edge graph.

---

## 10. Preservation status

- No existing file was modified, moved, or deleted during this audit.
- All reads were read-only. No writes were made to `data/`, `results/`, existing `reports/` content, or scripts.
- 10 zero-byte files were identified and left untouched; they are reported here as defects to be repaired by regenerating outputs, not by manual editing.
- The one new file created by this audit is this report: `D:\AMR-LitMap\reports\PROJECT_AUDIT_REPORT.md`.

Recommended preservation practice going forward: snapshot the current tree before any remediation, and keep all phase-specific exports immutable with a manifest of checksums so that any reclassification can be traced back to the exact file version that produced it.

---

## 11. Proposed platform plan (for review — not yet executed)

**Design principle:** the platform's core output is a *graded evidence table*, not a network. Edges are a derived, optional view that appears only when the grading supports them. Every number must be traceable to PMID + accession + method + threshold.

### Phase A — Foundation and truth consolidation (no new science, only reconciliation)
1. Freeze and hash the current tree; create an immutable `data/immutable/` snapshot.
2. Build one canonical record table (113 PMIDs) with: PMID, DOI, title, journal, year, abstract availability, abstract text, full-text availability, extraction source, extraction date, extractor version.
3. One evidence table with a controlled vocabulary and an `evidence_grade` column: `ABSTRACT_MENTION`, `ISOLATE_DETECTION`, `PHENOTYPE_RESISTANCE`, `NEGATIVE_RESULT`, `CONTEXT_ONLY`, `REFERENCE_DB`, `GENOME_ANNOTATION`.
4. Fix the data-layer defects: case normalization, delimiter splitting, `bladder` removal at source, `biofilm formation` reclassified out of resistance mechanisms, synonym mapping.
5. Resolve the 43219936/43237902 abstract mismatch by re-extracting from the PDF and storing the PDF hash.
6. Produce a reconciliation report that states, for every disputed row, which phase said what and why one value wins.

*Exit criteria:* a single authoritative evidence table; zero unresolved duplicate-PMID conflicts; a written adjudication rule for every conflicting pair; every value reproducible from a named input.

### Phase B — Reference-database validation (the core scientific gap)
7. Install/use AMRFinderPlus and/or CARD protein databases; where unavailable, build a local curated AMR protein reference from AMR genes plus a negative control set of non-AMR homologous proteins (e.g. competence regulators, cell-wall proteins).
8. Run BLASTP/DIAMOND of all 2,734 proteins against the reference with explicit thresholds; report **three** result classes per protein: `REFERENCE_HIT_CONFIRMING`, `SELF_GENOME_PARALOG_ONLY`, `NO_MEANINGFUL_HIT`.
9. Re-run the mecA search properly: query = N315 mecA protein (from NG_047938.1), subject = the 2,734-protein proteome, plus the reverse; report coverage/identity distribution and the top hits with coordinates. Replace the 182-row artefact with a thresholded result table and an explicit statement of what was and was not found.
10. Correct the reporting bug for QueryCoverage >1.0; validate coordinates against the GenBank features.
11. Add unit/integration tests for the threshold logic and for the self-hit exclusion.

*Exit criteria:* every one of the 13 candidates has a defensible classification; the mecA query returns a documented result with coordinates; no self-hit is ever reported as a confirmation.

### Phase C — Genome and replicon analysis
12. Parse both GenBank files programmatically; verify 2,705 + 29 CDS and the 2,755,072 / 27,490 bp lengths.
13. Annotate chromosome vs plasmid separately; produce per-replicon tables and a plasmid-candidate report (expect 0, but state it).
14. Resolve the `Strand`/coordinate defects in `phase23_genomic_locations.csv` against the actual GenBank features, and separate DSM 20231 from ST228 records by a `strain` field.
15. Manual review queue for the outliers (notably the 2,478-aa "FmtB") with an explicit accept/reject/needs-review disposition.

*Exit criteria:* replicon-resolved annotation tables; every feature has strand and coordinates verified against the GenBank file; strain provenance on every row.

### Phase D — Mechanism and resistance classification
16. Map genes/products to a controlled mechanism scheme (enzymatic inactivation; target alteration/protection; efflux; permeability/porin; bypass; unknown) with an explicit `unknown` class.
17. Separate resistance mechanism from tolerance/persistence (biofilm) into a different field.
18. Add a phenotype field where the source reports susceptibility (e.g. 100% methicillin resistance in PMID 43219936) and keep genotype and phenotype as separate, non-interchangeable columns.
19. Produce a classification summary that sums to the candidate total, with a reconciliation check (the current `AMR_Evidence_Summary` vs `AMR_FINAL_CATEGORY_SUMMARY` mismatch must be impossible by construction).

*Exit criteria:* mechanism assignments are traceable to a gene/product; summary tables are generated from one query and cannot disagree; unknown is allowed and counted.

### Phase E — Dashboard and publication figures
20. Keep the current dashboard structure (Overview / Literature / Evidence / Network / Validation / Export) but make every panel read the canonical tables only.
21. Network view: show edges only where `evidence_grade` permits, display the grade on each edge, and render an explicit "insufficient data for topology metrics" state when n < 3. Remove empty metrics CSVs from exports or generate them only when computable.
22. Figures: regenerate all plots from canonical data; apply colorblind-safe palettes; label denominators and n on every bar; add a "data completeness" panel (113 records -> 27 annotated -> graded edges).
23. Add a validation centre that shows, per record, the extraction -> adjudication -> grade chain, and a "records lacking annotations" view (the 86).
24. Export package: manifest with checksums, data dictionary, and a limitations page stating annotation-vs-confirmed status.

*Exit criteria:* dashboard numbers equal canonical table aggregates (automated cross-check); every figure has a caption with n and grade; no figure implies more evidence than exists.

### Phase F — Reproducibility and report
25. One orchestrator (`run_all.py` or Snakemake/Nextflow) with pinned dependencies (lock file), fixed input paths, and run manifests (git SHA, tool versions, timestamps, checksums).
26. Version results (`results/vN/`) and never overwrite; keep phase exports as historical artefacts with a pointer to the canonical version.
27. Final report structure: question; data sources and retrieval dates; PRISMA-style flow (records identified -> deduplicated -> screened -> extracted -> graded -> included); evidence table; genome analysis; what is confirmed vs candidate vs unknown; limitations (no full-text for most records, single primary experimental source, one genome, no phenotypic dataset); reproducibility instructions; explicit statement that no annotation-only candidate is reported as confirmed.
28. Independent re-run verification: a second person/process re-executes the pipeline from clean inputs and the numbers match.

*Exit criteria:* clean-room re-run reproduces all headline counts; report contains an explicit confirmed/candidate/unknown breakdown; no unverified claim appears in the abstract or conclusions.

### Sequencing and effort note
Phases A and B are the ones that change scientific conclusions. C-E are engineering and presentation. F is what makes A-E citable. I would not start C before B, because genome analysis design (reference choice, thresholds, replicon handling) depends on the validation standard established in B.

---

## 12. Immediate next five actions (smallest high-value set)

1. Write the evidence-grade schema and reclassify the 27 annotated records; this alone determines how many edges are defensible (expected: 1-2, both from PMID 43219936).
2. Run a thresholded BLASTP of the 2,734-protein proteome against a real AMR protein reference (or a justified curated surrogate), and replace the 182-row self-hit audit with a coordinate-level result table.
3. Fix the ten zero-byte outputs by regenerating them through the pipeline, and decide a single filename for candidate proteins (`.faa` vs `.fasta`).
4. Re-extract and store the PMID 43237902 abstract from the PDF; do not delete the misleading root abstract files until the correct text is archived elsewhere (preserve research data).
5. Add a reconciliation/QA script that asserts: record counts, sum-to-total category counts, no edge without two annotated terms, no self-hit as confirmation, and no empty file exported as if complete. Run it before any dashboard or report is produced.
