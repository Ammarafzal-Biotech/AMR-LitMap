import csv, json, html
from pathlib import Path
from collections import Counter

root = Path(r"D:\AMR-LitMap\data\exports\phase24")
source = root / "AMR_FINAL_INTEGRATED_MASTER.csv"
output = root / "AMR_LitMap_Dashboard.html"

with open(source, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

categories = Counter(r.get("Category", "Unclassified") for r in rows)

data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
cats = json.dumps([{"name": k, "count": v} for k,v in categories.items()])

page = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMR-LitMap | Genomic Evidence Dashboard</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0b1120;color:#e5edf8;font-family:Segoe UI,Arial,sans-serif}
header{padding:28px 5%;background:linear-gradient(120deg,#102d45,#14213d);border-bottom:1px solid #29445b}
h1{margin:0;font-size:30px;letter-spacing:1px}
.sub{color:#9db6ca;margin-top:8px}
main{max-width:1450px;margin:auto;padding:25px 4%}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:15px}
.card{background:#142237;border:1px solid #263d56;padding:20px;border-radius:12px}
.number{font-size:32px;font-weight:700;color:#55d6b0}
.small{font-size:12px;color:#9db2c8;margin-top:7px}
section{margin-top:25px;background:#111d30;border:1px solid #263d56;border-radius:12px;padding:20px}
h2{font-size:19px;margin:0 0 18px}
.bar{margin:12px 0}
.barhead{display:flex;justify-content:space-between;font-size:13px;margin-bottom:6px}
.track{height:9px;background:#26374d;border-radius:8px;overflow:hidden}
.fill{height:100%;background:linear-gradient(90deg,#18a999,#59d7b5);border-radius:8px}
.controls{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:15px}
input,select,button{background:#1b2b41;color:#eaf2fc;border:1px solid #38516b;border-radius:7px;padding:10px}
input{flex:1;min-width:220px}
button{cursor:pointer}
button:hover{background:#28506a}
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13px;min-width:950px}
th,td{text-align:left;padding:12px 9px;border-bottom:1px solid #26374d}
th{color:#83d8ca;background:#17283e;position:sticky;top:0}
tr:hover{background:#192c43}
.tag{color:#75dbc0}
.warning{color:#ffc66d}
footer{padding:25px;color:#8296ad;text-align:center;font-size:12px}
.note{line-height:1.6;color:#b5c5d7;font-size:13px}
</style>
</head>
<body>
<header>
<h1>AMR-LitMap</h1>
<div class="sub">Antimicrobial Resistance Genomic Evidence Intelligence Platform</div>
<div class="sub">Genome annotation · Protein evidence · Candidate prioritisation</div>
</header>
<main>
<div class="cards">
<div class="card"><div class="number" id="total">0</div><b>Candidate proteins</b><div class="small">Annotation-derived records</div></div>
<div class="card"><div class="number" id="cats">0</div><b>Annotation categories</b><div class="small">Distinct candidate groups</div></div>
<div class="card"><div class="number">2</div><b>GenBank records</b><div class="small">Genome inputs processed</div></div>
<div class="card"><div class="number">182</div><b>mecA short alignments</b><div class="small">Maximum query coverage: 2.628%</div></div>
</div>
<section>
<h2>Candidate annotation distribution</h2>
<div id="chart"></div>
</section>
<section>
<h2>Candidate evidence explorer</h2>
<div class="controls">
<input id="search" placeholder="Search protein, annotation, locus tag..." oninput="render()">
<select id="category" onchange="render()"><option value="">All categories</option></select>
<button onclick="downloadCSV()">Export filtered CSV</button>
<button onclick="location.reload()">Reset</button>
</div>
<div class="tablewrap">
<table>
<thead><tr>
<th>Protein ID</th><th>Product annotation</th><th>Category</th>
<th>Length (aa)</th><th>Locus tag</th><th>Coordinates</th>
<th>BLASTP hits</th><th>Best identity</th><th>Evidence status</th>
</tr></thead>
<tbody id="body"></tbody>
</table>
</div>
<div class="small" id="shown"></div>
</section>
<section>
<h2>Scientific interpretation</h2>
<p class="note"><b class="warning">mecA:</b> No convincing full-length match was demonstrated in the current nucleotide search. The maximum observed query coverage was 2.628% across 182 short alignments. This does not prove gene absence.</p>
<p class="note">The competence negative regulator MecA is distinct from the canonical methicillin-resistance mecA gene. FmtA, FmtB, generic penicillin-binding proteins and other annotation matches must not automatically be interpreted as confirmed resistance determinants.</p>
<p class="note">Local BLASTP against the same genome's proteome is a sequence consistency check, not independent validation against a curated AMR reference database. No experimentally confirmed resistance phenotype is established by this dashboard.</p>
</section>
</main>
<footer>AMR-LitMap · Phase 24 · Reproducible genomic evidence workspace</footer>
<script>
const DATA = __DATA__;
const CATEGORIES = __CATS__;
document.getElementById('total').textContent=DATA.length;
document.getElementById('cats').textContent=CATEGORIES.length;

const category=document.getElementById('category');
CATEGORIES.forEach(c=>{
 let o=document.createElement('option');o.value=c.name;o.textContent=c.name;category.appendChild(o);
});
document.getElementById('chart').innerHTML=CATEGORIES.map(c=>
 `<div class="bar"><div class="barhead"><span>${esc(c.name)}</span><b>${c.count}</b></div><div class="track"><div class="fill" style="width:${100*c.count/DATA.length}%"></div></div></div>`
).join('');

function esc(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function filtered(){
 const q=document.getElementById('search').value.toLowerCase();
 const c=category.value;
 return DATA.filter(r=>(!c||r.Category===c)&&JSON.stringify(r).toLowerCase().includes(q));
}
function render(){
 const rows=filtered();
 document.getElementById('body').innerHTML=rows.map(r=>`<tr>
 <td class="tag">${esc(r.ProteinID)}</td><td>${esc(r.Product)}</td>
 <td>${esc(r.Category)}</td><td>${esc(r.ProteinLength)}</td>
 <td>${esc(r.LocusTag)}</td><td>${esc(r.Start)}–${esc(r.End)}</td>
 <td>${esc(r.LocalBLASTHits)}</td><td>${esc(r.Identity||'—')}</td>
 <td class="warning">${esc(r.EvidenceStatus)}</td></tr>`).join('');
 document.getElementById('shown').textContent=`Showing ${rows.length} of ${DATA.length} candidates`;
}
function downloadCSV(){
 const rows=filtered();if(!rows.length)return;
 const keys=Object.keys(rows[0]);
 const quote=v=>'"'+String(v??'').replace(/"/g,'""')+'"';
 const csv=[keys.map(quote).join(','),...rows.map(r=>keys.map(k=>quote(r[k])).join(','))].join('\r\n');
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
 a.download='AMR_LitMap_Filtered_Candidates.csv';a.click();
 URL.revokeObjectURL(a.href);
}
render();
</script>
</body></html>'''

page = page.replace("__DATA__", data).replace("__CATS__", cats)
output.write_text(page, encoding="utf-8")

print("DASHBOARD GENERATED SUCCESSFULLY")
print("Candidates:", len(rows))
print("Categories:", len(categories))
print("Saved:", output)
