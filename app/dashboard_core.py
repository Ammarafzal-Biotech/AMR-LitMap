"""AMR-LitMap dashboard core logic (no Streamlit dependency).

Loads the validated metadata / evidence CSVs read-only, normalises extracted
terms, builds PMID-traceable co-occurrence networks and renders matplotlib
figures. Every function is unit-testable outside the Streamlit runtime.

Honesty rules encoded here:
- An edge exists ONLY when both terms are explicitly annotated in the same
  record (literature co-occurrence, never causal or experimental evidence).
- Known false-positive gene matches are removed, case variants are merged,
  and empty layers stay empty.
"""
import io
import os
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import networkx as nx
import pandas as pd

BASE_DIR = "D:/AMR-LitMap"
METADATA_CSV = os.path.join(BASE_DIR, "data", "processed", "metadata_complete_v2.csv")
EVIDENCE_CSV = os.path.join(BASE_DIR, "data", "evidence", "evidence_extracted_v3.csv")

EVIDENCE_FIELDS = ["species", "genes", "mechanisms", "antibiotics"]
FIELD_LABELS = {
    "species": "Bacterial species",
    "genes": "AMR genes",
    "mechanisms": "Resistance mechanisms",
    "antibiotics": "Antibiotic classes",
}
CATEGORY_COLORS = {
    "species": "#1f77b4",
    "genes": "#d62728",
    "mechanisms": "#2ca02c",
    "antibiotics": "#ff7f0e",
}
# English words historically matched by the broad bla* regex; not AMR genes.
FALSE_POSITIVE_GENES = {"bladder"}
# Fields whose case variants collapse to lowercase.
LOWERCASE_FIELDS = {"mechanisms", "antibiotics"}


def _is_na(v):
    s = str(v).strip()
    return s == "" or s.lower() in {"na", "nan", "none"}


def load_metadata():
    df = pd.read_csv(METADATA_CSV)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    for col in ("PMID", "DOI", "title", "journal"):
        if col in df.columns:
            df[col] = df[col].fillna("NA").astype(str)
    return df


def load_evidence():
    return pd.read_csv(EVIDENCE_CSV, keep_default_na=False, dtype=str)


def clean_terms(raw, field):
    """Split a CSV cell into normalised, non-NA terms."""
    out = []
    for t in str(raw).split(","):
        t = t.strip()
        if _is_na(t):
            continue
        if field == "genes" and t in FALSE_POSITIVE_GENES:
            continue
        if field in LOWERCASE_FIELDS:
            t = t.lower()
        if t not in out:
            out.append(t)
    return out


def cleaned_evidence(df):
    out = df.copy()
    for field in EVIDENCE_FIELDS:
        out[field] = out[field].map(
            lambda v, f=field: ", ".join(clean_terms(v, f)) or "NA"
        )
    return out


def annotated_mask(df, col):
    return df[col].map(lambda v: bool(clean_terms(v, col)))


def explode_field(df, col):
    vals = []
    for raw in df[col]:
        vals.extend(clean_terms(raw, col))
    return pd.Series(vals, dtype=str) if vals else pd.Series([], dtype=str)


def field_frequencies(df, col):
    vals = explode_field(df, col)
    return vals.value_counts()


def completeness(df):
    rows = []
    n = len(df)
    for field in EVIDENCE_FIELDS:
        m = annotated_mask(df, field)
        vals = explode_field(df, field)
        rows.append({
            "field": FIELD_LABELS[field],
            "records_annotated": int(m.sum()),
            "completeness_pct": round(100.0 * m.sum() / n, 1),
            "unique_terms": int(vals.nunique()),
        })
    return pd.DataFrame(rows)


def build_network(df, col1, col2):
    """Bipartite co-occurrence network from evidence rows.

    Edge attributes: weight = number of supporting records,
    pmids = comma-separated supporting PMIDs.
    """
    G = nx.Graph()
    for _, row in df.iterrows():
        v1 = clean_terms(row[col1], col1)
        v2 = clean_terms(row[col2], col2)
        pmid = str(row.get("PMID", "NA")).strip()
        for a in v1:
            G.add_node(a, category=col1)
        for b in v2:
            G.add_node(b, category=col2)
        for a in v1:
            for b in v2:
                if G.has_edge(a, b):
                    G[a][b]["weight"] += 1
                    if pmid and pmid not in G[a][b]["pmids"].split(", "):
                        G[a][b]["pmids"] += ", " + pmid
                else:
                    G.add_edge(a, b, weight=1, pmids=pmid)
    return G


def integrated_network(df):
    return nx.compose_all([
        build_network(df, "species", "genes"),
        build_network(df, "genes", "mechanisms"),
        build_network(df, "mechanisms", "antibiotics"),
    ])


def network_metrics(G):
    n, m = G.number_of_nodes(), G.number_of_edges()
    density = float(nx.density(G)) if n > 1 else 0.0
    components = nx.number_connected_components(G) if n else 0
    isolated = sum(1 for _, d in G.degree() if d == 0)
    if n == 0:
        table = pd.DataFrame()
    else:
        bet = nx.betweenness_centrality(G) if n > 2 else {x: 0.0 for x in G.nodes()}
        rows = [{
            "node": node,
            "category": data.get("category", "?"),
            "degree": G.degree(node),
            "weighted_degree": G.degree(node, weight="weight"),
            "betweenness": round(float(bet.get(node, 0.0)), 4),
        } for node, data in G.nodes(data=True)]
        table = pd.DataFrame(rows).sort_values(
            ["degree", "node"], ascending=[False, True]
        ).reset_index(drop=True)
    return {
        "nodes": n, "edges": m, "density": round(density, 4),
        "components": components, "isolated_nodes": isolated,
        "node_table": table,
    }


def pmid_doi_map(meta):
    return dict(zip(meta["PMID"].astype(str), meta["DOI"].astype(str)))


def edges_table(G, doi_map=None):
    rows = []
    for u, v, d in G.edges(data=True):
        pmids = [p.strip() for p in str(d.get("pmids", "")).split(",") if p.strip()]
        dois = [doi_map.get(p, "NA") for p in pmids] if doi_map else []
        rows.append({
            "source": u,
            "source_category": G.nodes[u].get("category", "?"),
            "target": v,
            "target_category": G.nodes[v].get("category", "?"),
            "co_occurrence_count": int(d.get("weight", 1)),
            "supporting_pmids": ", ".join(pmids),
            "supporting_dois": ", ".join(dois) if dois else "NA",
        })
    return pd.DataFrame(rows)


def network_figure(G, title, highlight=None, categories=None):
    """Matplotlib render. Empty layers render an explicit honesty note."""
    H = G
    if categories:
        keep = [n for n, d in G.nodes(data=True) if d.get("category") in categories]
        H = G.subgraph(keep).copy() if keep else nx.Graph()
    fig, ax = plt.subplots(figsize=(9, 7))
    if H.number_of_nodes() == 0:
        ax.text(0.5, 0.5,
                "No supported nodes or edges in this layer.\n"
                "Built only from explicitly annotated evidence -\n"
                "nothing is fabricated to fill the graph.",
                ha="center", va="center", fontsize=12, color="#555555")
        ax.set_title(title, fontsize=13)
        ax.axis("off")
        return fig
    if H.number_of_edges():
        pos = nx.spring_layout(H, seed=42, k=1.2)
    else:
        pos = {n: (i % 4, i // 4) for i, n in enumerate(H.nodes())}
    sizes = [300 + 120 * H.degree(n) for n in H.nodes()]
    colors = [CATEGORY_COLORS.get(H.nodes[n].get("category"), "#888888") for n in H.nodes()]
    if highlight:
        q = highlight.lower()
        colors = ["#f0c000" if q in str(n).lower() else c
                  for n, c in zip(H.nodes(), colors)]
    nx.draw_networkx_edges(H, pos, edge_color="#999999", width=1.5, ax=ax)
    nx.draw_networkx_nodes(H, pos, node_color=colors, node_size=sizes,
                           linewidths=0.8, edgecolors="white", ax=ax)
    nx.draw_networkx_labels(H, pos, font_size=9, ax=ax)
    if 0 < H.number_of_edges() <= 12:
        labels = {(u, v): "x%d" % d.get("weight", 1) for u, v, d in H.edges(data=True)}
        nx.draw_networkx_edge_labels(H, pos, edge_labels=labels, font_size=8, ax=ax)
    legend = [Patch(color=c, label=FIELD_LABELS[f])
              for f, c in CATEGORY_COLORS.items()
              if any(d.get("category") == f for _, d in H.nodes(data=True))]
    if legend:
        ax.legend(handles=legend, loc="lower left", fontsize=9, frameon=False)
    ax.set_title(title, fontsize=13)
    ax.axis("off")
    return fig


def figure_bytes(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def graphml_bytes(G):
    fd, path = tempfile.mkstemp(suffix=".graphml", prefix="amr_litmap_")
    os.close(fd)
    try:
        nx.write_graphml(G, path)
        with open(path, "rb") as fh:
            return fh.read()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
