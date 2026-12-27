"""AMR-LitMap interactive dashboard (Streamlit).

Run from the app directory:
    streamlit run app.py

Data sources (read-only, never modified by the app):
    data/processed/metadata_complete_v2.csv  - 113 validated literature records
    data/evidence/evidence_extracted_v3.csv  - validated abstract-level evidence

Scientific honesty: every association shown is a literature co-occurrence
from the validated evidence file - not causal, not experimentally validated.
Empty network layers are displayed as empty.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import streamlit as st

import dashboard_core as core

st.set_page_config(page_title="AMR-LitMap", layout="wide")


@st.cache_data(show_spinner=False)
def get_metadata():
    return core.load_metadata()


@st.cache_data(show_spinner=False)
def get_evidence():
    return core.cleaned_evidence(core.load_evidence())


meta = get_metadata()
evi = get_evidence()
doi_map = core.pmid_doi_map(meta)

st.sidebar.title("AMR-LitMap")
st.sidebar.caption("BoltzHack 2026 - abstract-level AMR evidence mapping")
page = st.sidebar.radio(
    "Navigate",
    ["Overview", "Literature Explorer", "Evidence Explorer",
     "Network Explorer", "Validation Centre", "Export Centre"],
)
st.sidebar.divider()
st.sidebar.metric("Literature records", len(meta))
st.sidebar.caption("Co-occurrence is not causation. Every annotation traces to a PMID.")

HONESTY = (
    "Evidence was extracted by automated abstract-level text mining. All associations in "
    "this dashboard are **literature co-occurrences**, not causal or experimentally "
    "validated relationships. Unmentioned fields remain NA - nothing is inferred."
)

# ---------------------------------------------------------------- Overview
if page == "Overview":
    st.title("AMR-LitMap - Scientific Overview")
    st.info(HONESTY)
    freqs = {f: core.field_frequencies(evi, f) for f in core.EVIDENCE_FIELDS}
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Literature records", len(evi))
    c2.metric("Bacterial species", int(freqs["species"].size))
    c3.metric("AMR genes", int(freqs["genes"].size))
    c4.metric("Resistance mechanisms", int(freqs["mechanisms"].size))
    c5.metric("Antibiotic classes", int(freqs["antibiotics"].size))

    st.subheader("Field-wise evidence completeness")
    st.dataframe(core.completeness(evi), width="stretch", hide_index=True)

    st.subheader("Network layers (supported edges only)")
    layers = {
        "Species - AMR genes": ("species", "genes"),
        "AMR genes - mechanisms": ("genes", "mechanisms"),
        "Mechanisms - antibiotic classes": ("mechanisms", "antibiotics"),
    }
    rows = []
    for name, (a, b) in layers.items():
        G = core.build_network(evi, a, b)
        m = core.network_metrics(G)
        rows.append({"layer": name, "nodes": m["nodes"], "edges": m["edges"],
                     "density": m["density"], "components": m["components"]})
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.subheader("Top reported terms per field")
    cols = st.columns(2)
    for i, f in enumerate(core.EVIDENCE_FIELDS):
        with cols[i % 2]:
            top = freqs[f].head(10)
            if len(top):
                st.markdown(f"**{core.FIELD_LABELS[f]}**")
                st.bar_chart(top)
            else:
                st.markdown(f"**{core.FIELD_LABELS[f]}** - no annotations")

# -------------------------------------------------------- Literature Explorer
elif page == "Literature Explorer":
    st.title("Literature Explorer")
    st.caption("113 validated records. Table columns are sortable; DOI links open the publisher page.")
    q = st.text_input("Search PMID, DOI or title", "")
    years = sorted(int(y) for y in meta["year"].dropna().unique())
    sel_years = st.multiselect("Publication year", years)
    journals = sorted(j for j in meta["journal"].unique() if j != "NA")
    sel_journals = st.multiselect("Journal", journals)

    df = meta.copy()
    if q:
        ql = q.lower()
        mask = df.apply(
            lambda r: ql in str(r["title"]).lower()
            or ql in str(r["PMID"]).lower()
            or ql in str(r["DOI"]).lower(), axis=1)
        df = df[mask]
    if sel_years:
        df = df[df["year"].isin(sel_years)]
    if sel_journals:
        df = df[df["journal"].isin(sel_journals)]

    st.write(f"Showing **{len(df)}** of {len(meta)} records")
    st.download_button("Download filtered records (CSV)",
                       df.to_csv(index=False).encode("utf-8"),
                       "amr_litmap_filtered_records.csv", "text/csv")

    rows_per_page = st.slider("Rows per page", 10, 100, 50, 10)
    max_page = max(1, math.ceil(len(df) / rows_per_page)) if len(df) else 1
    pg = st.number_input("Page", 1, max_page, 1)
    start = int(pg - 1) * rows_per_page
    view = df.iloc[start:start + rows_per_page].copy()
    view["year"] = view["year"].astype(str)
    display = view.copy()
    display["DOI"] = display["DOI"].map(
        lambda d: "https://doi.org/" + d if d not in ("NA", "") else "not available")
    st.dataframe(
        display,
        width="stretch", hide_index=True,
        column_config={
            "DOI": st.column_config.LinkColumn("DOI", display_text="**Open DOI**"),
            "abstract": st.column_config.TextColumn("Abstract", width="large"),
        })

# -------------------------------------------------------- Evidence Explorer
elif page == "Evidence Explorer":
    st.title("Evidence Explorer")
    st.caption("Validated annotations per record. NA means the abstract had no explicit mention - never inferred.")
    df = evi.copy()
    for f in core.EVIDENCE_FIELDS:
        terms = sorted(core.field_frequencies(evi, f).index.tolist())
        if terms:
            sel = st.multiselect(f"Filter: {core.FIELD_LABELS[f]}", terms)
            if sel:
                df = df[df[f].map(lambda v, s=set(sel): any(t in v for t in s))]
    st.write(f"Matching records: **{len(df)}** of {len(evi)}")
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button("Download filtered evidence (CSV)",
                       df.to_csv(index=False).encode("utf-8"),
                       "amr_litmap_filtered_evidence.csv", "text/csv")

# -------------------------------------------------------- Network Explorer
elif page == "Network Explorer":
    st.title("Network Explorer")
    st.warning(HONESTY)
    layer = st.selectbox(
        "Network layer",
        ["Species - AMR genes", "AMR genes - mechanisms",
         "Mechanisms - antibiotic classes", "Integrated (all layers)"])
    if layer == "Integrated (all layers)":
        G = core.integrated_network(evi)
        layer_cats = core.EVIDENCE_FIELDS
    else:
        a, b = {"Species - AMR genes": ("species", "genes"),
                "AMR genes - mechanisms": ("genes", "mechanisms"),
                "Mechanisms - antibiotic classes": ("mechanisms", "antibiotics")}[layer]
        G = core.build_network(evi, a, b)
        layer_cats = [a, b]

    cats = [c for c in layer_cats
            if st.checkbox(f"Show {core.FIELD_LABELS[c]}", value=True)]
    q = st.text_input("Highlight nodes containing (search)", "")
    m = core.network_metrics(G)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Nodes", m["nodes"])
    c2.metric("Edges", m["edges"])
    c3.metric("Density", m["density"])
    c4.metric("Components", m["components"])
    c5.metric("Isolated nodes", m["isolated_nodes"])
    if m["edges"] == 0:
        st.warning("This layer has **0 supported edges** in the validated dataset. "
                   "The empty graph is shown honestly - no synthetic edges are added.")

    fig = core.network_figure(G, layer, highlight=q or None,
                              categories=set(cats) if len(cats) < len(layer_cats) else None)
    st.pyplot(fig)

    if m["nodes"]:
        st.subheader("Node metrics (degree, weighted degree, betweenness)")
        st.dataframe(m["node_table"], width="stretch", hide_index=True)
    et = core.edges_table(G, doi_map)
    if len(et):
        st.subheader("Edges with supporting PMIDs / DOIs")
        st.dataframe(et, width="stretch", hide_index=True)
        st.download_button("Download edge table (CSV)",
                           et.to_csv(index=False).encode("utf-8"),
                           f"amr_litmap_{layer.replace(' ', '_').lower()}_edges.csv", "text/csv")
        node = st.selectbox("Inspect a node (neighbours + evidence)", sorted(G.nodes()))
        if node:
            for nb in sorted(G.neighbors(node)):
                pmids = G[node][nb].get("pmids", "NA")
                dois = ", ".join(doi_map.get(p, "NA") for p in pmids.split(", "))
                st.markdown(f"- **{node}** - **{nb}** (x{G[node][nb].get('weight', 1)}) "
                            f"- PMIDs: {pmids} - DOIs: {dois}")
    st.download_button("Download GraphML",
                       core.graphml_bytes(G), "amr_litmap_network.graphml",
                       "application/xml")
    st.download_button("Download figure (PNG, 300 DPI)",
                       core.figure_bytes(core.network_figure(G, layer)),
                       "amr_litmap_network.png", "image/png")

# -------------------------------------------------------- Validation Centre
elif page == "Validation Centre":
    st.title("Validation Centre")
    st.caption("Every annotation is traceable to its source record. Cleaning applied at display time only: "
               "case variants merged, known false-positive words (e.g. 'bladder') removed. Source CSVs are never modified.")
    st.subheader("Field completeness")
    st.dataframe(core.completeness(evi), width="stretch", hide_index=True)

    st.subheader("Record inspector")
    pmid = st.selectbox("PMID", evi["PMID"].tolist())
    row = evi[evi["PMID"] == pmid].iloc[0]
    for f in core.EVIDENCE_FIELDS:
        val = row[f]
        if val == "NA":
            st.markdown(f"- {core.FIELD_LABELS[f]}: `{val}` (no explicit mention in abstract)")
        else:
            st.markdown(f"- {core.FIELD_LABELS[f]}: **{val}**")
    mrow = meta[meta["PMID"] == pmid]
    if len(mrow):
        m = mrow.iloc[0]
        st.markdown(f"**Title:** {m['title']}")
        st.markdown(f"**Journal:** {m['journal']} ({m['year']}) | **DOI:** {m['DOI']}")
        with st.expander("Abstract (source text)"):
            st.write(m["abstract"] if str(m["abstract"]) != "nan" else "Abstract not available for this record.")

    st.subheader("Records lacking annotations")
    no_ev = (evi[core.EVIDENCE_FIELDS] == "NA").all(axis=1).sum()
    st.metric("Records with no annotations at all", int(no_ev))
    st.caption("These records were kept for transparency - they matched the search "
               "but contained no explicit species/gene/mechanism/antibiotic mentions.")

# -------------------------------------------------------- Export Centre
elif page == "Export Centre":
    st.title("Export Centre")
    st.caption("All exports are generated from the validated read-only datasets.")
    st.subheader("Datasets")
    st.download_button("Metadata (113 records, CSV)",
                       meta.to_csv(index=False).encode("utf-8"),
                       "amr_litmap_metadata.csv", "text/csv")
    st.download_button("Evidence (cleaned, CSV)",
                       evi.to_csv(index=False).encode("utf-8"),
                       "amr_litmap_evidence_cleaned.csv", "text/csv")
    st.download_button("Evidence (raw v3 file)",
                       open(core.EVIDENCE_CSV, "rb").read(),
                       "evidence_extracted_v3.csv", "text/csv")
    for f in core.EVIDENCE_FIELDS:
        freq = core.field_frequencies(evi, f)
        if len(freq):
            st.download_button(f"Frequencies: {core.FIELD_LABELS[f]}",
                               freq.rename("count").to_csv().encode("utf-8"),
                               f"amr_litmap_{f}_frequencies.csv", "text/csv")

    st.subheader("Network artefacts (300 DPI PNG / GraphML / CSV)")
    for name, (a, b) in {"species_genes": ("species", "genes"),
                         "genes_mechanisms": ("genes", "mechanisms"),
                         "mechanisms_antibiotics": ("mechanisms", "antibiotics")}.items():
        G = core.build_network(evi, a, b)
        et = core.edges_table(G, doi_map)
        c1, c2, c3 = st.columns(3)
        c1.download_button(f"{name}: PNG",
                           core.figure_bytes(core.network_figure(G, name)),
                           f"{name}.png", "image/png")
        c2.download_button(f"{name}: GraphML",
                           core.graphml_bytes(G), f"{name}.graphml", "application/xml")
        c3.download_button(f"{name}: edges CSV",
                           et.to_csv(index=False).encode("utf-8"),
                           f"{name}_edges.csv", "text/csv",
                           disabled=len(et) == 0)

    st.subheader("Project reports")
    rep_dir = os.path.join(core.BASE_DIR, "reports")
    for fn in sorted(os.listdir(rep_dir)):
        fp = os.path.join(rep_dir, fn)
        if os.path.isfile(fp) and os.path.getsize(fp) < 2_000_000:
            st.download_button(fn, open(fp, "rb").read(), fn)
