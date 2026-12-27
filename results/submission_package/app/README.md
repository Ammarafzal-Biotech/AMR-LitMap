# AMR-LitMap Dashboard

Interactive evidence-mapping dashboard for the AMR-LitMap project (BoltzHack 2026).

## Launch
    cd app
    pip install -r requirements.txt
    streamlit run app.py

## Pages
- **Overview** - dataset metrics, field completeness, network-layer summary, top-term bar charts
- **Literature Explorer** - search (PMID/DOI/title), year + journal filters, clickable DOI links,
  pagination, filtered CSV download
- **Evidence Explorer** - validated annotations per record with term filters and CSV export
- **Network Explorer** - three co-occurrence layers + integrated network with node search,
  category filters, node metrics (degree/weighted degree/betweenness), edge tables with
  supporting PMIDs/DOIs, PNG + GraphML + CSV downloads
- **Validation Centre** - record inspector showing each annotation with source abstract and DOI
- **Export Centre** - all datasets, frequency tables, network artefacts and project reports

## Architecture
- `app.py` - Streamlit UI (all data sources opened read-only)
- `dashboard_core.py` - importable, unit-testable logic: term cleaning, network
  construction, metrics, matplotlib figures

## Scientific honesty rules
1. Edges exist ONLY for terms explicitly co-annotated in the same record -
   literature co-occurrence, never causal or experimentally validated relationships.
2. Empty layers are shown as empty (gene-mechanism and mechanism-antibiotic have
   0 supported edges in the validated dataset).
3. Known false-positive gene matches (e.g. "bladder") are filtered at display time;
   case variants of terms are merged. Source CSVs are never modified.
4. Every annotation traces to a PMID; DOI is shown where available.
