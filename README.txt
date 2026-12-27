# AMR-LitMap Agent Scientist

## Install
1. Extract this folder.
2. Copy `app.py`, `requirements.txt`, and `Run_AMR_LitMap.bat` into `D:\AMR-LitMap\`.
3. Double-click `Run_AMR_LitMap.bat`.
4. Open the local Streamlit URL shown in the terminal.

## Proteome input
The app looks for a translated protein FASTA in `D:\AMR-LitMap\data\exports\phase24\DSM20231_proteins.fasta`.
If the file has a different name or location, upload the complete `.faa` / `.fasta` file using the sidebar.

## Current capabilities
- Loads and searches the complete local protein FASTA.
- Queries NCBI Protein through Entrez E-utilities.
- Queries UniProtKB through its REST API.
- Runs local BLASTP if BLAST+ is installed at the path configured in the app.
- Exports local search and alignment tables.

## Important limitations
- NCBI/UniProt results are public reference records, not proof that a gene is present in the study genome.
- Text search is not sequence detection.
- CARD RGI and NCBI AMRFinderPlus are linked specialist tools; this prototype does not claim to run them automatically.
- Do not interpret a negative text search or short/weak alignment as proof of gene absence.
- Do not infer phenotypic resistance without validated susceptibility evidence.

## Automatic full-proteome preparation
The launcher runs `prepare_complete_proteome.py` first. It reads:
- data\exports\phase23\CP011526.1.gb
- data\exports\phase23\CP011527.1.gb

It extracts every CDS translation and writes:
- data\exports\phase24\DSM20231_proteins.fasta

The previously reported extraction yielded 2,734 translated proteins. The script prints the actual count and warns if it differs.

## Version 2 interface and MecA interpretation
This version uses a higher-contrast, light blue/teal interface for improved readability.
For a query of `mecA`, it explicitly warns that the local `competence negative regulator MecA`
annotation (AKJ16851.1) is not canonical methicillin-resistance mecA/PBP2a.

## Final search-engine upgrade
- `P53` is normalised to `TP53`.
- `AKT-1` is normalised to `AKT1`.
- NCBI searches use Gene Name / Protein Name / Accession fields instead of broad All Fields.
- UniProt searches use exact gene symbol and organism filters where supported.
- Search output explicitly separates local annotation matches from public reference records.
- Human TP53 interpretation warns against treating interacting proteins such as MDM2 as TP53.
- The current alias dictionary is intentionally conservative; add validated aliases before using them in publication-grade analyses.

## Hotfix: gene symbol vs accession detection
The NCBI query builder previously misclassified `TP53` as an accession because it contains digits.
The accession recogniser now requires database-style accession patterns (for example NP_000તાં or WP_...),
so `TP53` is searched as a gene symbol and its canonical p53 protein name is included.

## PBP2a sequence validation tab
A new PBP2a validation tab retrieves a user-specified NCBI protein accession in FASTA format,
then runs local BLASTP against the complete loaded DSM20231 protein FASTA. It reports identity,
query coverage, E-value and the best local hit. The user must select a verified full-length
canonical PBP2a accession from NCBI; the tool intentionally does not hardcode an unverified accession.
Interpretation is screening-level and must be followed by curated CARD/AMRFinderPlus validation.

## CARD RGI and NCBI AMRFinderPlus integration
A dedicated tab runs both tools locally against the complete loaded protein FASTA.
The software executables and reference databases are not bundled. Install RGI and load a
compatible CARD database; install AMRFinderPlus and run amrfinder_update before analysis.
The app detects executable availability, records command output and exit codes, and exposes
generated result files for download. For RGI, local database mode is used. For AMRFinderPlus,
protein-only mode is used, with an organism option when selected. Results are predictions and
require manual review; they are not clinical susceptibility calls.

## Dashboard presentation cleanup
The public-facing dashboard navigation no longer includes the "Methods & scoring" tab.
Internal hackathon evaluation reminders and scoring notes are intentionally kept out of the
judge-facing application interface. The visible tabs focus on the working research product:
Overview, Search any gene, Complete proteome, PBP2a validation, CARD + AMRFinderPlus, and AMR workflow.

## User-facing dashboard simplification
Removed the AMR workflow / scientific evaluation-alignment tab from the dashboard.
The hackathon criteria and internal reminders are not displayed in the user-facing product.
The remaining navigation focuses on the actual research features.
