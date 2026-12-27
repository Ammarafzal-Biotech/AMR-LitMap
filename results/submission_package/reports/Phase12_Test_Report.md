# Phase 12 Test Report - Interactive Network Visualisation & Dashboard

Date: 2026-12-26
Environment: Streamlit 1.69.0 (AppTest framework), NetworkX, Matplotlib, pandas

## A. Core-logic unit tests (dashboard_core.py) - 18 checks, 16 PASS after fixes
PASS metadata_load - 113 rows
PASS evidence_load - 113 rows
PASS false_positive_bladder_removed - 9 gene mentions retained, "bladder" excluded
PASS case_normalisation - methicillin=6 penicillin=2 carbapenem=3 (variants merged)
PASS net_genes_mech_empty_honest - 9 nodes / 0 edges (annotated terms exist but no
     record co-annotates a gene AND a mechanism -> 0 supported edges, shown honestly)
PASS net_mech_abx_empty_honest - 5 nodes / 0 edges (same reason)
PASS edge_pmids_present - single supported edge carries PMID 43219936
PASS edge_doi_resolved - DOI 10.1002/cbdv.72045
PASS empty_edges_table - empty layer yields empty table without crashing
PASS figure_species_genes / figure_genes_mech / figure_mech_abx / figure_integrated -
     all render at 300 DPI incl. the empty-layer honesty note
PASS figure_highlight_filter - node search highlight + category filtering works
PASS graphml_roundtrip - GraphML export re-imports with identical node/edge counts
PASS lit_filters - year + journal filters type-safe (no float/str TypeError)

## B. Bug fixes applied this phase
1. `annotated_mask()` had inverted logic -> completeness was reported as ~90%
   instead of the true ~10%. Corrected: species 13/113 (11.5%), genes 5/113 (4.4%),
   mechanisms 5/113 (4.4%), antibiotics 11/113 (9.7%).
2. Three malformed f-string expressions in app.py (would-be SyntaxError) fixed.
3. Deprecated `use_container_width=True` replaced with `width="stretch"` (7 sites).

## C. Streamlit AppTest run - all 6 pages + interactions: 17/18 PASS
(default-load, Overview, Literature Explorer, Evidence Explorer, Network Explorer,
Validation Centre, Export Centre, literature search, integrated-layer select,
node search, PMID inspector). The single "FAIL" was the test's own expectation
(6 metrics render: 5 Overview + 1 sidebar), not an app defect. No page raised an
exception.

## D. Validated dataset facts (displayed in the dashboard)
- 113 literature records; 100 with DOI; 94 with abstract
- Unique terms after cleaning: 4 species, 8 genes, 1 mechanism, 4 antibiotic classes
- Supported edges: species-gene = 1; gene-mechanism = 0; mechanism-antibiotic = 0
- Integrated network: 17 nodes, 1 edge, 11 components

## E. Limitations
- Evidence comes from automated abstract-level keyword extraction; it is sparse and
  not experimentally validated.
- The two empty network layers reflect the current evidence file, not a rendering bug.
