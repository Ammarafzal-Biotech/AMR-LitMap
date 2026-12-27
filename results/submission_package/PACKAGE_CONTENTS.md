# AMR-LitMap - BoltzHack 2026 Submission Package

## Contents
- app/app.py
- app/dashboard_core.py
- app/requirements.txt
- app/README.md
- app/test_report_phase12.md
- data/metadata_complete_v2.csv
- data/evidence_extracted_v3.csv
- figures/species_gene_network.png
- figures/gene_mech_network.png
- figures/mech_abx_network.png
- figures/integrated_network.png
- graphs/integrated_network.graphml
- graphs/species_gene_network.graphml
- reports/Phase12_Recovery_Checkpoint.json
- reports/Phase12_Test_Report.md
- reports/Day1_Sprint_Checkpoint.json

## How to run
    cd app
    pip install -r requirements.txt
    streamlit run app.py

## Key honest numbers
- 113 validated literature records (abstract-level evidence mapping)
- Supported co-occurrence edges: species-gene 1, gene-mechanism 0, mechanism-antibiotic 0
- All associations are literature co-occurrences, NOT causal/experimental claims
