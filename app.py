import streamlit as st
import requests, csv, io, json, re, subprocess, shutil, tempfile
from pathlib import Path
from Bio import SeqIO
from Bio.SeqRecord import SeqRecord
from Bio.Seq import Seq
from datetime import datetime

st.set_page_config(page_title="AMR-LitMap | Agent Scientist", page_icon="🧬", layout="wide")

ROOT = Path(r"D:\AMR-LitMap")
PHASE24 = ROOT / "data" / "exports" / "phase24"
DEFAULT_FASTA = PHASE24 / "DSM20231_proteins.fasta"
if not DEFAULT_FASTA.exists():
    candidates = list(ROOT.rglob("*.faa")) + list(ROOT.rglob("*protein*.fasta")) + list(ROOT.rglob("*proteome*.fasta"))
    candidates = [x for x in candidates if "candidate" not in x.name.lower()]
    candidates = sorted(set(candidates), key=lambda x: x.stat().st_size, reverse=True)
    DEFAULT_FASTA = candidates[0] if candidates else None

st.markdown("""
<style>
:root { color-scheme: light; }
.stApp { background: #f4f7fb; color: #172b4d; }
[data-testid="stHeader"] { background: rgba(244,247,251,.96); }
[data-testid="stSidebar"] { background: #eaf0f7; border-right: 1px solid #d5dfeb; }
.block-container { padding-top: 1.7rem; padding-bottom: 3rem; max-width: 1450px; }
h1, h2, h3 { color: #173b5e !important; }
p, label, li, .stMarkdown { color: #243b53; }
div[data-testid="stMetric"] {
  background: #ffffff; border: 1px solid #d8e2ee; padding: 16px;
  border-radius: 14px; box-shadow: 0 3px 12px rgba(24,54,85,.06);
}
div[data-testid="stMetricLabel"] { color: #52677e !important; }
div[data-testid="stMetricValue"] { color: #087e78 !important; }
.stButton > button, .stDownloadButton > button {
  background: #087e78; color: white; border: 1px solid #087e78;
  border-radius: 9px; font-weight: 600; min-height: 42px;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  background: #06645f; color: white; border-color: #06645f;
}
div[data-baseweb="tab-list"] { gap: 8px; }
button[data-baseweb="tab"] {
  background: #e7eef6; border-radius: 9px 9px 0 0; padding: 10px 16px;
}
button[data-baseweb="tab"][aria-selected="true"] {
  background: #ffffff; color: #087e78; border-bottom: 3px solid #087e78;
}
div[data-testid="stAlert"] { border-radius: 10px; }
[data-testid="stDataFrame"] { border: 1px solid #d8e2ee; border-radius: 10px; }
input, textarea { background: #ffffff !important; }
.small-note { color: #61758b; font-size: .88rem; }
</style>
""", unsafe_allow_html=True)

st.title("🧬 AMR-LitMap")
st.caption("Agent Scientist for antimicrobial-resistance genomic evidence discovery")
st.markdown(
    "<div style='background:#e2f3f1;border:1px solid #b8dfda;padding:12px 16px;"
    "border-radius:10px;color:#145b57;margin:8px 0 18px 0'>"
    "<b>Research workspace</b> · Search the complete local proteome, retrieve public records, "
    "and compare evidence without confusing database annotations with confirmed resistance.</div>",
    unsafe_allow_html=True
)
st.info("Research decision support only. Database matches are evidence, not proof of phenotype or clinical susceptibility.")

with st.sidebar:
    st.header("Project settings")
    st.write("Local project:", str(ROOT))
    st.write("Default proteome:", str(DEFAULT_FASTA) if DEFAULT_FASTA else "Not found automatically")
    st.caption("Upload your protein FASTA if the default path is not found.")
    uploaded = st.file_uploader("Upload complete protein FASTA (.faa / .fasta)", type=["faa","fasta","fa"])
    organism = st.text_input("Organism filter for public search", "Staphylococcus aureus")
    st.divider()
    st.markdown("**External sources**")
    st.markdown("- [NCBI Protein](https://www.ncbi.nlm.nih.gov/protein/)")
    st.markdown("- [UniProt](https://www.uniprot.org/)")
    st.markdown("- [CARD](https://card.mcmaster.ca/)")
    st.markdown("- [NCBI AMRFinderPlus](https://github.com/ncbi/amr)")

@st.cache_data(show_spinner=False)
def load_proteome(path_str, uploaded_bytes=None):
    if uploaded_bytes is not None:
        handle = io.StringIO(uploaded_bytes.decode("utf-8", errors="replace"))
        return [(r.id, r.description, str(r.seq)) for r in SeqIO.parse(handle, "fasta")]
    p = Path(path_str)
    if p.exists():
        return [(r.id, r.description, str(r.seq)) for r in SeqIO.parse(str(p), "fasta")]
    return []

if uploaded:
    proteins = load_proteome("", uploaded.getvalue())
elif DEFAULT_FASTA and Path(DEFAULT_FASTA).exists():
    proteins = load_proteome(str(DEFAULT_FASTA))
else:
    proteins = []


# Curated high-value aliases. Add project-specific aliases here as needed.
GENE_ALIASES = {
    "p53": "TP53",
    "tp53": "TP53",
    "akt-1": "AKT1",
    "akt1": "AKT1",
    "meca": "mecA",
    "bla-z": "blaZ",
    "blaz": "blaZ",
    "tet-m": "tetM",
    "tetm": "tetM",
}
ORGANISM_TAXIDS = {
    "homo sapiens": "9606",
    "human": "9606",
    "staphylococcus aureus": "1280",
    "escherichia coli": "562",
    "pseudomonas aeruginosa": "287",
    "klebsiella pneumoniae": "573",
    "mycobacterium tuberculosis": "1773",
}

def resolve_gene(term):
    raw = term.strip()
    return GENE_ALIASES.get(raw.lower(), raw)

def organism_taxid(name):
    return ORGANISM_TAXIDS.get(name.strip().lower())

def ncbi_search(term, organism_name, retmax=12):
    gene = resolve_gene(term)
    # Avoid All Fields: use gene-name / protein-name / accession-specific fields.
    # Only treat recognizable database accession formats as accessions.
    # Gene symbols such as TP53 and AKT1 must remain gene-name searches.
    accession_pattern = r"(?:[A-Z]{1,2}_\\d{5,}(?:\\.\\d+)?|[A-Z]{2,}\\d{5,}(?:\\.\\d+)?)"
    if re.fullmatch(accession_pattern, gene, flags=re.IGNORECASE):
        target = f'"{gene}"[Accession]'
    else:
        # For p53, include the canonical protein name as an additional exact phrase.
        protein_terms = {
            "TP53": '"cellular tumor antigen p53"[Protein Name]',
            "AKT1": '"RAC-alpha serine/threonine-protein kinase"[Protein Name]',
            "mecA": '"PBP2a"[Protein Name]',
        }
        name_clause = f'"{gene}"[Gene Name]'
        if gene in protein_terms:
            name_clause = f'({name_clause} OR {protein_terms[gene]})'
        target = name_clause
    q = f'({target}) AND "{organism_name}"[Organism]'
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    r = requests.get(url, params={"db":"protein","term":q,"retmode":"json","retmax":retmax}, timeout=30)
    r.raise_for_status()
    ids = r.json().get("esearchresult",{}).get("idlist",[])
    if not ids:
        return [], q
    fetch = requests.get(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
        params={"db":"protein","id":",".join(ids),"retmode":"json"}, timeout=30
    )
    fetch.raise_for_status()
    result = fetch.json().get("result",{})
    rows = [result[i] for i in ids if i in result]
    # Rank records with canonical gene/protein terms first; don't pretend all results are exact.
    canonical = gene.lower()
    def relevance(x):
        title = str(x.get("title","")).lower()
        accession = str(x.get("accessionversion","")).lower()
        score = 0
        if canonical in title: score += 4
        if gene == "TP53" and ("p53" in title or "tumor antigen" in title): score += 5
        if gene == "AKT1" and ("akt" in title or "rac-alpha" in title): score += 5
        if gene == "mecA" and ("pbp2a" in title or "methicillin resistance" in title): score += 5
        if accession == term.lower(): score += 10
        return score
    rows.sort(key=relevance, reverse=True)
    return rows, q

def uniprot_search(term, organism_name, size=12):
    gene = resolve_gene(term)
    taxid = organism_taxid(organism_name)
    if taxid:
        query = f'(gene_exact:{gene}) AND (organism_id:{taxid})'
    else:
        # Exact gene field plus organism name; do not search every field.
        safe_org = organism_name.replace('"', '')
        query = f'(gene_exact:{gene}) AND (organism_name:"{safe_org}")'
    url = "https://rest.uniprot.org/uniprotkb/search"
    r = requests.get(url, params={"query":query,"format":"json","size":size}, timeout=30)
    r.raise_for_status()
    out=[]
    for x in r.json().get("results",[]):
        genes=x.get("genes",[])
        gene_names=[]
        for g in genes:
            for k in ("geneName","synonyms","orderedLocusNames","orfNames"):
                item=g.get(k,{})
                if isinstance(item,dict) and item.get("value"):
                    gene_names.append(item["value"])
                elif isinstance(item,list):
                    gene_names.extend(y.get("value","") for y in item if y.get("value"))
        rec={
            "Accession":x.get("primaryAccession",""),
            "Protein":x.get("proteinDescription",{}).get("recommendedName",{}).get("fullName",{}).get("value",""),
            "Gene names":", ".join(dict.fromkeys(y for y in gene_names if y)),
            "Organism":x.get("organism",{}).get("scientificName",""),
            "Entry type":x.get("entryType",""),
            "Length (aa)":x.get("sequence",{}).get("length",""),
            "URL":"https://www.uniprot.org/uniprotkb/"+x.get("primaryAccession","")
        }
        out.append(rec)
    return out, query

def local_search(term, proteome):
    q=term.lower().strip()
    return [{"Protein ID":pid,"Description":desc,"Length (aa)":len(seq)}
            for pid,desc,seq in proteome if q in pid.lower() or q in desc.lower()]

def find_blastp():
    paths=[
        r"D:\blast-2.17.0+\bin\blastp.exe",
        shutil.which("blastp")
    ]
    return next((p for p in paths if p and Path(p).exists()), None)

def run_local_blastp(query_seq, proteome, evalue="1e-5"):
    exe=find_blastp()
    if not exe or not proteome: return None, "BLASTP or local proteome not available."
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); q=td/"query.faa"; db=td/"proteome.faa"; out=td/"hits.tsv"
        q.write_text(">query\n"+query_seq+"\n",encoding="utf-8")
        with db.open("w",encoding="utf-8") as f:
            for pid,desc,seq in proteome:
                f.write(f">{pid} {desc}\n{seq}\n")
        makeblastdb=Path(exe).with_name("makeblastdb.exe")
        if not makeblastdb.exists(): return None, "makeblastdb.exe not found beside blastp.exe."
        subprocess.run([str(makeblastdb),"-in",str(db),"-dbtype","prot","-out",str(td/"db")],
                       capture_output=True,text=True,timeout=120,check=True)
        subprocess.run([exe,"-query",str(q),"-db",str(td/"db"),"-out",str(out),
                        "-outfmt","6 qseqid sseqid pident length qlen slen evalue bitscore",
                        "-evalue",evalue,"-max_target_seqs","20"],
                       capture_output=True,text=True,timeout=180,check=True)
        lines=out.read_text().strip().splitlines() if out.exists() else []
        parsed=[]
        for line in lines:
            a=line.split("\t")
            if len(a)==8:
                parsed.append({"Subject":a[1],"Identity %":float(a[2]),"Alignment length":int(a[3]),
                               "Query coverage %":round(100*int(a[3])/int(a[4]),2),
                               "E-value":a[6],"Bit score":float(a[7])})
        return parsed, "BLASTP completed against local proteome."


def fetch_ncbi_protein_fasta(accession):
    """Retrieve a protein FASTA record from NCBI Protein by accession."""
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    r = requests.get(
        url,
        params={"db": "protein", "id": accession, "rettype": "fasta", "retmode": "text"},
        timeout=35
    )
    r.raise_for_status()
    fasta = r.text.strip()
    if not fasta.startswith(">"):
        raise ValueError("NCBI did not return a FASTA protein record for this accession.")
    seq = "".join(line.strip() for line in fasta.splitlines() if not line.startswith(">"))
    seq = re.sub(r"[^A-Za-z*]", "", seq).upper()
    if len(seq) < 50:
        raise ValueError("Returned sequence is unexpectedly short; inspect the accession.")
    return fasta, seq


def resolve_executable(user_value, candidates):
    """Resolve a user-entered executable path or a command on PATH."""
    value = (user_value or "").strip()
    if value:
        p = Path(value.strip('"'))
        if p.exists():
            return str(p)
        found = shutil.which(value)
        if found:
            return found
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found
    return None

def write_proteome_fasta(proteome, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        for pid, description, sequence in proteome:
            safe_id = str(pid).replace("\\t", "_").replace(" ", "_")
            handle.write(f">{safe_id} {description}\\n")
            seq = str(sequence).replace("*", "")
            for i in range(0, len(seq), 70):
                handle.write(seq[i:i+70] + "\\n")
    return destination

def run_external_command(command, timeout_seconds=1800):
    """Run a local bioinformatics command without shell interpolation."""
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=timeout_seconds,
        shell=False, encoding="utf-8", errors="replace"
    )
    return result.returncode, result.stdout, result.stderr

def make_csv(rows):
    if not rows: return ""
    keys=list(rows[0].keys())
    s=io.StringIO(); w=csv.DictWriter(s,fieldnames=keys); w.writeheader(); w.writerows(rows)
    return s.getvalue()

tabs=st.tabs(["Overview","Search any gene","Complete proteome","PBP2a validation","CARD + AMRFinderPlus"])

with tabs[0]:
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Local proteins loaded",f"{len(proteins):,}")
    c2.metric("Initial annotation candidates","13")
    c3.metric("Public databases","NCBI + UniProt")
    c4.metric("Local BLASTP","Available" if find_blastp() else "Not detected")
    st.subheader("Research question")
    st.write("Can publicly curated antimicrobial-resistance knowledge and sequence-comparison methods identify candidate resistance determinants in the complete DSM20231 proteome, while separating database annotations from evidence observed in the study genome?")
    st.subheader("Evidence workflow")
    st.code("Complete proteome → Gene query → NCBI / UniProt retrieval → Local sequence comparison → Evidence grading → Exportable report", language="text")
    st.warning("CARD RGI and NCBI AMRFinderPlus remain specialist validation stages. This application does not claim their results until those tools and current databases are actually run.")


with tabs[1]:
    st.subheader("Search any gene, protein or accession")
    term=st.text_input("Gene / protein / accession",placeholder="e.g. mecA, blaZ, tetM, TP53, AKJ16851.1",key="gene_query")
    go=st.button("Run Agent Scientist search",type="primary",disabled=not term.strip())
    if go:
        st.session_state["last_query"]=term.strip()
        resolved = resolve_gene(term)
        st.markdown(f"**Interpreted query:** `{term.strip()}` → `{resolved}`")
        if resolved != term.strip():
            st.caption("A known alias was normalised to its canonical gene symbol before database retrieval.")
        with st.spinner("Searching exact gene fields and organism-specific public records..."):
            local=local_search(term,proteins)
            if resolved.lower() != term.strip().lower():
                local += [x for x in local_search(resolved,proteins) if x not in local]
            st.markdown("### 1. Local proteome — annotation text search")
            st.write(f"Annotation / identifier matches: **{len(local)}**")
            if local:
                st.dataframe(local,use_container_width=True)
            else:
                st.info("No local annotation-text match. This does not establish gene absence; sequence comparison against reference sequences is a separate step.")

            if resolved.lower() == "meca":
                meca_rows = [x for x in local if "competence negative regulator" in x.get("Description", "").lower()]
                if meca_rows:
                    st.warning(
                        "Naming collision: AKJ16851.1 is annotated as competence negative regulator MecA. "
                        "It is not canonical methicillin-resistance mecA/PBP2a."
                    )
                st.caption("Canonical methicillin-resistance mecA must be assessed using PBP2a-specific sequence evidence and curated AMR models.")

            try:
                ncbi, ncbi_query = ncbi_search(term,organism)
                st.markdown("### 2. NCBI Protein — gene-specific query")
                st.caption("NCBI query: " + ncbi_query)
                if ncbi:
                    nr=[{"Accession":x.get("accessionversion",""),"Title":x.get("title",""),
                         "Organism":x.get("organism",""),"Length (aa)":x.get("slen",""),
                         "Record URL":"https://www.ncbi.nlm.nih.gov/protein/"+str(x.get("accessionversion",""))}
                        for x in ncbi]
                    st.dataframe(nr,use_container_width=True)
                    st.caption("Results are ranked by gene/protein-name relevance. Review accession and title before interpretation.")
                else:
                    st.info("No NCBI protein records matched the gene-specific query and selected organism.")
            except Exception as e:
                ncbi=[]
                st.error("NCBI query error: "+str(e))

            try:
                uni, uni_query = uniprot_search(term,organism)
                st.markdown("### 3. UniProtKB — exact gene field")
                st.caption("UniProt query: " + uni_query)
                if uni:
                    st.dataframe(uni,use_container_width=True)
                else:
                    st.info("No UniProtKB records matched the exact gene and organism filters.")
            except Exception as e:
                uni=[]
                st.error("UniProt query error: "+str(e))

            st.markdown("### 4. Agent Scientist interpretation")
            if resolved.upper() == "TP53" and organism.lower().strip() in ("homo sapiens","human"):
                st.success("Expected reference identity: human TP53 / cellular tumor antigen p53. Confirm that returned records are TP53/p53 records, not interacting proteins such as MDM2.")
            elif resolved.lower() == "meca":
                st.warning("MecA is an ambiguous name. Distinguish competence regulator MecA from methicillin-resistance mecA/PBP2a.")
            elif local:
                st.info("A local annotation match exists. It is a candidate for further sequence and curated-model validation, not proof of resistance.")
            else:
                st.info("Public reference retrieval and local annotation search are separate. A public hit does not mean the gene is present in DSM20231.")

            report = [
                {"Query":term.strip(),"Resolved query":resolved,"Organism filter":organism,
                 "Local annotation matches":len(local),"NCBI records":len(ncbi),"UniProt records":len(uni),
                 "Interpretation":"Reference records and local annotations must be assessed separately."}
            ]
            st.download_button("Download search summary CSV",make_csv(report),
                               file_name="AMR_LitMap_search_summary.csv",mime="text/csv")
    st.caption("NCBI E-utilities and UniProt REST API require an internet connection. Gene aliases are currently handled through a small curated alias map.")

with tabs[2]:
    st.subheader("Complete proteome explorer")
    if proteins:
        q=st.text_input("Filter all proteins",key="all_protein_filter")
        filtered=[{"Protein ID":p[0],"Description":p[1],"Length (aa)":len(p[2])}
                  for p in proteins if not q or q.lower() in (p[0]+" "+p[1]).lower()]
        st.write(f"Showing **{len(filtered):,}** of **{len(proteins):,}** proteins")
        st.dataframe(filtered,use_container_width=True,height=500)
        st.download_button("Export filtered proteome index",make_csv(filtered),
                           file_name="AMR_LitMap_complete_proteome_index.csv",mime="text/csv")
    else:
        st.error("Complete protein FASTA not found. Upload the full translated proteome FASTA in the sidebar.")
        st.code("Expected example: D:\\AMR-LitMap\\data\\exports\\phase24\\DSM20231_proteins.fasta")


with tabs[3]:
    st.subheader("Canonical mecA / PBP2a sequence validation")
    st.write(
        "Retrieve a canonical PBP2a protein reference from NCBI and compare its sequence "
        "against every protein in the loaded DSM20231 proteome using local BLASTP."
    )
    st.warning(
        "This analysis tests protein-sequence similarity. A positive match requires review "
        "of coverage, identity, accession and curated AMR evidence; a negative result is not "
        "absolute proof of gene absence."
    )
    accession = st.text_input(
        "NCBI PBP2a protein accession",
        value="",
        help="Enter a verified full-length PBP2a accession from NCBI Protein. Do not use a partial record."
    )
    st.caption(
        "Use a full-length canonical PBP2a reference. The accession shown is a placeholder only; "
        "replace it with a verified accession from the NCBI records displayed in Search any gene."
    )
    if st.button("Fetch reference and run local BLASTP", type="primary", key="pbp2a_validate"):
        if not proteins:
            st.error("The complete local proteome is not loaded.")
        elif not accession.strip():
            st.error("Enter an NCBI protein accession.")
        else:
            try:
                with st.spinner("Retrieving reference sequence from NCBI..."):
                    fasta_text, ref_seq = fetch_ncbi_protein_fasta(accession.strip())
                st.success(f"Reference retrieved: {len(ref_seq)} amino acids.")
                st.code(fasta_text[:1200], language="text")
                st.session_state["pbp2a_ref_seq"] = ref_seq
                st.session_state["pbp2a_ref_fasta"] = fasta_text
                st.session_state["pbp2a_ref_acc"] = accession.strip()
                with st.spinner("Comparing reference against all local proteins using BLASTP..."):
                    hits, message = run_local_blastp(ref_seq, proteins)
                st.write(message)
                if hits:
                    st.dataframe(hits, use_container_width=True)
                    st.download_button(
                        "Download PBP2a BLASTP evidence",
                        make_csv(hits),
                        file_name="AMR_LitMap_PBP2a_BLASTP_evidence.csv",
                        mime="text/csv"
                    )
                    best = hits[0]
                    identity = float(best.get("Identity %", 0))
                    coverage = float(best.get("Query coverage %", 0))
                    st.markdown("### Evidence interpretation")
                    st.write(
                        f"Top local hit: **{best.get('Subject','')}** · "
                        f"identity **{identity:.2f}%** · query coverage **{coverage:.2f}%** · "
                        f"E-value **{best.get('E-value','')}**."
                    )
                    if identity >= 90 and coverage >= 80:
                        st.success(
                            "High-similarity, high-coverage protein match detected. "
                            "Review the matched protein annotation and validate with CARD/AMRFinderPlus "
                            "before calling canonical mecA present."
                        )
                    elif identity >= 50 and coverage >= 50:
                        st.warning(
                            "Moderate sequence similarity detected. This is not sufficient by itself "
                            "to identify canonical PBP2a; inspect domain/family evidence and curated models."
                        )
                    else:
                        st.info(
                            "No strong full-length PBP2a-like match is evident from the top reported hit "
                            "under these screening thresholds. This is not definitive proof of absence."
                        )
                elif hits == []:
                    st.info("No BLASTP hits passed the configured E-value threshold.")
                else:
                    st.warning(message)
            except Exception as e:
                st.error("PBP2a validation could not be completed: " + str(e))

    if "pbp2a_ref_seq" in st.session_state:
        st.caption(
            f"Last retrieved reference: {st.session_state.get('pbp2a_ref_acc','')} "
            f"({len(st.session_state['pbp2a_ref_seq'])} aa)."
        )

with tabs[4]:
    st.subheader("Sequence evidence workflow")
    st.write("Paste a protein sequence to compare it against all proteins in the loaded local proteome.")
    seq=st.text_area("Protein sequence (FASTA header optional)",height=140,placeholder="MKK... or >query\\nMKK...")
    if st.button("Run local BLASTP",type="primary",key="blast_run"):
        cleaned="".join(x.strip() for x in seq.splitlines() if not x.startswith(">"))
        cleaned=re.sub(r"[^A-Za-z*]","",cleaned).upper()
        if len(cleaned)<20: st.error("Enter a protein sequence of at least 20 amino acids.")
        else:
            with st.spinner("Running BLASTP against the complete local proteome..."):
                try:
                    hits,msg=run_local_blastp(cleaned,proteins)
                    st.write(msg)
                    if hits:
                        st.dataframe(hits,use_container_width=True)
                        st.download_button("Download alignment hits",make_csv(hits),
                                           file_name="AMR_LitMap_local_blastp_hits.csv",mime="text/csv")
                    elif hits==[]: st.info("No hits passed the selected E-value.")
                    else: st.warning(msg)
                except Exception as e: st.error("BLASTP error: "+str(e))
    st.divider()
    st.markdown("**Specialist AMR validation**")
    st.markdown("- [NCBI AMRFinderPlus installation and database](https://github.com/ncbi/amr)")
    st.markdown("- [CARD RGI documentation](https://github.com/arpcard/rgi)")
    st.caption("AMRFinderPlus and RGI should be run on the genome/proteome with their own current curated databases. Import their output here in a later integration stage.")


with tabs[4]:
    st.subheader("Curated AMR validation — CARD RGI + NCBI AMRFinderPlus")
    st.write(
        "Run two independent, curated AMR detection systems against the complete local protein FASTA. "
        "The tools must be installed locally and their reference databases prepared before execution."
    )
    st.warning(
        "A database hit is a computational prediction, not proof of expressed resistance or clinical susceptibility. "
        "Review allele, coverage, identity, model type and organism context."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### CARD / RGI")
        rgi_path_input = st.text_input(
            "RGI executable or full path", value="rgi",
            help="Example: rgi, or the full path to rgi.exe / rgi command wrapper."
        )
        st.caption("Requires RGI installed and the CARD database loaded locally.")
    with col2:
        st.markdown("### NCBI AMRFinderPlus")
        amrfinder_path_input = st.text_input(
            "AMRFinderPlus executable or full path", value="amrfinder",
            help="Example: amrfinder, or the full path to amrfinder.exe."
        )
        amr_org = st.selectbox(
            "AMRFinderPlus organism", 
            ["Staphylococcus_aureus", "Escherichia_coli", "Klebsiella_pneumoniae",
             "Pseudomonas_aeruginosa", "Enterococcus_faecalis", "Enterococcus_faecium",
             "Listeria_monocytogenes", "Mycobacterium_tuberculosis", "Other / omit organism"]
        )

    st.markdown("### Database and input readiness")
    rgi_exe = resolve_executable(rgi_path_input, ["rgi"])
    amr_exe = resolve_executable(amrfinder_path_input, ["amrfinder", "amrfinder.exe"])
    status_cols = st.columns(3)
    status_cols[0].metric("Local proteins", len(proteins))
    status_cols[1].metric("RGI command", "Found" if rgi_exe else "Not found")
    status_cols[2].metric("AMRFinderPlus", "Found" if amr_exe else "Not found")
    if not proteins:
        st.error("No local protein FASTA is loaded. Load the complete proteome before running AMR tools.")
    if not rgi_exe:
        st.info("RGI was not found. Install CARD RGI and ensure its command is available in PATH, or enter its executable path.")
    if not amr_exe:
        st.info("AMRFinderPlus was not found. Install NCBI AMRFinderPlus and ensure its executable is available in PATH, or enter its path.")

    st.markdown("### Run analyses")
    st.caption("Both tools will receive the complete loaded protein FASTA, not only the 13 preliminary annotation candidates.")
    run_card = st.checkbox("Run CARD RGI", value=True)
    run_amr = st.checkbox("Run NCBI AMRFinderPlus", value=True)
    if st.button("Run selected curated AMR analyses", type="primary", disabled=(not proteins or not (run_card or run_amr))):
        out_dir = ROOT / "results" / "curated_AMR"
        out_dir.mkdir(parents=True, exist_ok=True)
        input_fasta = write_proteome_fasta(proteins, out_dir / "DSM20231_complete_proteome.faa")
        run_records = []

        if run_card:
            if not rgi_exe:
                st.error("CARD RGI skipped: executable not found.")
            else:
                rgi_prefix = out_dir / "DSM20231_CARD_RGI"
                cmd = [rgi_exe, "main", "-i", str(input_fasta), "-o", str(rgi_prefix),
                       "--input_type", "protein", "--local"]
                with st.spinner("Running CARD RGI against the complete proteome..."):
                    try:
                        rc, stdout, stderr = run_external_command(cmd)
                        run_records.append(("CARD RGI", rc, stdout, stderr, cmd))
                        if rc == 0:
                            st.success("CARD RGI completed.")
                        else:
                            st.error(f"CARD RGI exited with code {rc}. Check database setup and logs.")
                    except Exception as exc:
                        st.error("CARD RGI execution failed: " + str(exc))

        if run_amr:
            if not amr_exe:
                st.error("AMRFinderPlus skipped: executable not found.")
            else:
                amr_output = out_dir / "DSM20231_AMRFinderPlus.tsv"
                cmd = [amr_exe, "-p", str(input_fasta), "-o", str(amr_output)]
                if amr_org != "Other / omit organism":
                    cmd.extend(["-O", amr_org])
                with st.spinner("Running NCBI AMRFinderPlus against the complete proteome..."):
                    try:
                        rc, stdout, stderr = run_external_command(cmd)
                        run_records.append(("NCBI AMRFinderPlus", rc, stdout, stderr, cmd))
                        if rc == 0:
                            st.success("NCBI AMRFinderPlus completed.")
                        else:
                            st.error(f"AMRFinderPlus exited with code {rc}. Check database setup and logs.")
                    except Exception as exc:
                        st.error("AMRFinderPlus execution failed: " + str(exc))

        for tool_name, rc, stdout, stderr, cmd in run_records:
            st.markdown(f"#### {tool_name} execution log")
            st.code("Command: " + subprocess.list2cmdline(cmd) + f"\\nExit code: {rc}\\n\\nSTDOUT:\\n{stdout[-12000:]}\\n\\nSTDERR:\\n{stderr[-12000:]}", language="text")
        st.session_state["curated_amr_output_dir"] = str(out_dir)
        st.session_state["curated_amr_run_records"] = [(x[0], x[1]) for x in run_records]

    if "curated_amr_output_dir" in st.session_state:
        result_dir = Path(st.session_state["curated_amr_output_dir"])
        st.markdown("### Generated result files")
        if result_dir.exists():
            result_files = sorted(
                [p for p in result_dir.iterdir() if p.is_file() and p.name != "DSM20231_complete_proteome.faa"],
                key=lambda p: p.name.lower()
            )
            if result_files:
                for file_path in result_files:
                    st.write(f"**{file_path.name}** · {file_path.stat().st_size:,} bytes")
                    st.download_button(
                        f"Download {file_path.name}",
                        data=file_path.read_bytes(),
                        file_name=file_path.name,
                        key="download_" + re.sub(r"[^A-Za-z0-9_]", "_", file_path.name)
                    )
            else:
                st.caption("No result files have been created yet.")

    with st.expander("Installation and database preparation notes"):
        st.markdown("""
**CARD RGI**
- Install RGI using the official CARD RGI installation instructions.
- Download/load a compatible CARD database using the RGI database setup workflow.
- Confirm `rgi` works from the same PowerShell environment that launches Streamlit.
- This app runs `rgi main` in protein mode with the local CARD database (`--local`).

**NCBI AMRFinderPlus**
- Install AMRFinderPlus using the official NCBI instructions.
- Download/update the AMRFinderPlus database using `amrfinder_update`.
- Confirm `amrfinder -V` works in the same PowerShell environment.
- This app runs protein-only detection and supplies the selected organism with `-O`.

Official resources:
- CARD: https://card.mcmaster.ca/
- RGI: https://github.com/arpcard/rgi
- NCBI AMRFinderPlus: https://github.com/ncbi/amr

If a tool is not installed or its database is not prepared, the application will report the error rather than fabricate results.
        """)

