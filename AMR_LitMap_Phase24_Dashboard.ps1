# AMR-LitMap: Phase 24 BLAST validation + evaluation dashboard
# Run from PowerShell: powershell -ExecutionPolicy Bypass -File "D:\AMR-LitMap\run_phase24_dashboard.ps1"

$ErrorActionPreference = "Stop"

$root = "D:\AMR-LitMap"
$phase23 = Join-Path $root "data\exports\phase23"
$outDir = Join-Path $root "data\exports\phase24"
$blastBin = "D:\blast-2.17.0+\bin"

$blastn = Join-Path $blastBin "blastn.exe"
$makeblastdb = Join-Path $blastBin "makeblastdb.exe"

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# Verify BLAST+ executables
foreach ($exe in @($blastn, $makeblastdb)) {
    if (-not (Test-Path -LiteralPath $exe)) {
        throw "Required executable not found: $exe. Check the BLAST+ installation folder."
    }
}

$chromosome = Join-Path $phase23 "DSM20231_chromosome.fasta"
$plasmid = Join-Path $phase23 "DSM20231_plasmid.fasta"
$query = Join-Path $phase23 "mecA_resistance_reference.fasta"

foreach ($file in @($chromosome, $plasmid, $query)) {
    if (-not (Test-Path -LiteralPath $file)) {
        throw "Required FASTA file not found: $file"
    }
    if ((Get-Item -LiteralPath $file).Length -eq 0) {
        throw "FASTA file is empty: $file"
    }
}

Write-Host "`n[1/6] BLAST+ version" -ForegroundColor Cyan
& $blastn -version
if ($LASTEXITCODE -ne 0) { throw "blastn version check failed." }

Write-Host "`n[2/6] Preparing combined chromosome + plasmid reference" -ForegroundColor Cyan
$combined = Join-Path $outDir "DSM20231_chromosome_plasmid_combined.fasta"
Get-Content -LiteralPath $chromosome, $plasmid | Set-Content -LiteralPath $combined -Encoding ascii

Write-Host "`n[3/6] Building nucleotide database" -ForegroundColor Cyan
$dbPrefix = Join-Path $outDir "DSM20231_nucl_db"
& $makeblastdb -in $combined -dbtype nucl -parse_seqids -out $dbPrefix -title "S. aureus DSM20231 chromosome and plasmid"
if ($LASTEXITCODE -ne 0) { throw "makeblastdb failed. Review the output above." }

Write-Host "`n[4/6] Running mecA reference BLASTn" -ForegroundColor Cyan
$rawTsv = Join-Path $outDir "mecA_blastn_raw.tsv"
$outfmt = "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen"
& $blastn -query $query -db $dbPrefix -task blastn -evalue 1e-10 -dust no -max_target_seqs 50 -outfmt $outfmt -out $rawTsv
if ($LASTEXITCODE -ne 0) { throw "blastn alignment failed. Review the output above." }

# Convert tabular BLAST output to a readable CSV with query coverage and cautious interpretation.
$hits = @()
if ((Test-Path $rawTsv) -and (Get-Item $rawTsv).Length -gt 0) {
    $hits = Get-Content -LiteralPath $rawTsv | ForEach-Object {
        $f = $_ -split "`t"
        if ($f.Count -ge 14) {
            $pident = [double]$f[2]
            $alnLength = [int]$f[3]
            $evalue = [double]::Parse($f[10], [Globalization.CultureInfo]::InvariantCulture)
            $qlen = [int]$f[12]
            $slen = [int]$f[13]
            $qcov = if ($qlen -gt 0) { [math]::Round(100 * $alnLength / $qlen, 2) } else { 0 }
            $interpretation = if ($pident -ge 95 -and $qcov -ge 90 -and $evalue -le 1e-20) {
                "HIGH_SIMILARITY_CANDIDATE_REQUIRES_MANUAL_REVIEW"
            } elseif ($pident -ge 80 -and $qcov -ge 50) {
                "PARTIAL_OR_MODERATE_HOMOLOGY_REQUIRES_REVIEW"
            } else {
                "LOWER_SIMILARITY_HIT_REQUIRES_REVIEW"
            }
            [PSCustomObject]@{
                Query_ID = $f[0]
                Subject_ID = $f[1]
                Percent_Identity = $pident
                Alignment_Length = $alnLength
                Mismatches = [int]$f[4]
                Gap_Openings = [int]$f[5]
                Query_Start = [int]$f[6]
                Query_End = [int]$f[7]
                Subject_Start = [int]$f[8]
                Subject_End = [int]$f[9]
                E_value = $f[10]
                Bit_Score = $f[11]
                Query_Length = $qlen
                Subject_Length = $slen
                Query_Coverage_Percent = $qcov
                Interpretation = $interpretation
            }
        }
    }
}

$hitsCsv = Join-Path $outDir "mecA_blastn_results.csv"
$hits | Export-Csv -LiteralPath $hitsCsv -NoTypeInformation -Encoding UTF8

Write-Host "`n[5/6] Reading manual verification evidence" -ForegroundColor Cyan
$manualFile = Join-Path $phase23 "phase23_manual_verification.csv"
$manualRows = @()
if (Test-Path -LiteralPath $manualFile) {
    $manualRows = @(Import-Csv -LiteralPath $manualFile)
}
$manualCount = $manualRows.Count
$manualCompleted = @($manualRows | Where-Object { $_.Manual_Verification -eq "COMPLETED" }).Count

$bestHit = $null
if ($hits.Count -gt 0) {
    $bestHit = $hits | Sort-Object Percent_Identity, Query_Coverage_Percent -Descending | Select-Object -First 1
}
$bestIdentity = if ($bestHit) { $bestHit.Percent_Identity } else { $null }
$bestCoverage = if ($bestHit) { $bestHit.Query_Coverage_Percent } else { $null }
$bestSubject = if ($bestHit) { $bestHit.Subject_ID } else { "No significant hit reported" }

# Count alignment subjects by accession prefix to show chromosome/plasmid context.
$chromHits = @($hits | Where-Object { $_.Subject_ID -match "CP011526" }).Count
$plasmidHits = @($hits | Where-Object { $_.Subject_ID -match "CP011527" }).Count

$report = [PSCustomObject]@{
    project = "AMR-LitMap"
    generated = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    blastVersion = "2.17.0+"
    referenceGenome = "Staphylococcus aureus subsp. aureus DSM 20231"
    queryReference = "NG_047938.1 mecA reference from S. aureus N315"
    hitCount = $hits.Count
    bestIdentity = $bestIdentity
    bestCoverage = $bestCoverage
    bestSubject = $bestSubject
    chromosomeHits = $chromHits
    plasmidHits = $plasmidHits
    manualRecordCount = $manualCount
    manualCompletedCount = $manualCompleted
    hits = @($hits)
    manualRows = @($manualRows)
    criteria = @(
        @{ name = "Scientific relevance and problem identification"; weight = 20; status = "Evidence assembled; interpretation requires validated sequence results" },
        @{ name = "Agent Scientist utilisation"; weight = 25; status = "Record actual Agent Scientist prompts, outputs and human checks before claiming completion" },
        @{ name = "Research workflow and execution"; weight = 20; status = "BLAST database and sequence comparison workflow executed by this script" },
        @{ name = "Results and scientific interpretation"; weight = 20; status = "BLAST metrics displayed; resistance call remains subject to manual review" },
        @{ name = "Presentation and demonstration"; weight = 15; status = "Interactive local HTML dashboard generated" }
    )
}

Write-Host "`n[6/6] Building dashboard and Agent Scientist evidence templates" -ForegroundColor Cyan
$json = $report | ConvertTo-Json -Depth 8 -Compress
$html = @'
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMR-LitMap | Research Dashboard</title>
<style>
:root{--bg:#0b1220;--panel:#121d30;--panel2:#17243a;--text:#eaf0fb;--muted:#aab8cc;--line:#2a3a55;--accent:#70b7ff;--good:#42d392;--warn:#f6c76b}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(135deg,#08101d,#101c31);color:var(--text);font:15px/1.5 Segoe UI,Arial,sans-serif}
.wrap{max-width:1250px;margin:auto;padding:28px}.top{display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:30px;margin:0}.sub{color:var(--muted);margin-top:5px}.tag{border:1px solid #315174;color:#a9d4ff;border-radius:99px;padding:7px 12px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:24px 0}.card,.section{background:rgba(18,29,48,.96);border:1px solid var(--line);border-radius:16px;padding:18px}
.metric{font-size:27px;font-weight:700;margin-top:7px}.label{color:var(--muted);font-size:13px}
.section{margin:16px 0}.section h2{font-size:19px;margin:0 0 14px}.note{color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:10px;border-bottom:1px solid var(--line);vertical-align:top}th{color:#b9d9fb;background:#17243a}
.pill{display:inline-block;padding:4px 8px;border-radius:99px;background:#25354d;color:#dcecff;font-size:12px}
.bar{height:9px;background:#26364d;border-radius:99px;overflow:hidden;margin:8px 0}.bar>span{display:block;height:100%;background:linear-gradient(90deg,#3995ff,#42d392)}
.criterion{padding:12px 0;border-bottom:1px solid var(--line)}.criterion:last-child{border:0}.criterion-head{display:flex;justify-content:space-between;gap:12px}
.callout{border-left:4px solid var(--warn);padding:12px 14px;background:#282719;border-radius:8px;color:#f8e8bd}
.footer{color:var(--muted);font-size:12px;margin:22px 0}.actions{display:flex;gap:10px;flex-wrap:wrap}button{background:#1d6fba;color:white;border:0;border-radius:9px;padding:9px 13px;cursor:pointer}
@media(max-width:850px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:520px){.grid{grid-template-columns:1fr}.wrap{padding:16px}h1{font-size:24px}}
</style>
</head>
<body><main class="wrap">
<header class="top"><div><h1>AMR-LitMap</h1><div class="sub">Antimicrobial resistance evidence mapping · Sequence validation dashboard</div></div><div class="tag">LOCAL RESEARCH PROTOTYPE</div></header>
<div id="metrics" class="grid"></div>
<section class="section"><h2>Project status & scientific interpretation</h2><div id="summary"></div>
<div class="callout" style="margin-top:14px"><b>Interpretation safeguard:</b> A BLAST similarity hit alone does not prove phenotypic resistance. Confirm full-length coverage, sequence integrity, gene context and reliable annotation. The reference query is from strain N315 and the target genome is DSM 20231.</div></section>
<section class="section"><h2>BLASTn alignment results</h2><div class="note">Sorted by identity and query coverage. Query coverage is alignment length divided by query length for each reported HSP.</div><div style="overflow:auto;margin-top:12px"><table><thead><tr><th>Subject</th><th>Identity</th><th>Query coverage</th><th>Alignment</th><th>E-value</th><th>Interpretation</th></tr></thead><tbody id="hits"></tbody></table></div></section>
<section class="section"><h2>Manual verification evidence</h2><div id="manual"></div></section>
<section class="section"><h2>Hackathon evaluation criteria</h2><div id="criteria"></div><p class="note">Weights reproduce the evaluation rubric supplied by the project team. Status labels describe evidence available; they are not awarded scores.</p></section>
<section class="section"><h2>Agent Scientist utilisation evidence</h2><p>For the 25% criterion, preserve actual Agent Scientist prompts, generated outputs, dates and your independent scientific checks. Do not claim agent execution unless it was genuinely performed.</p><div class="actions"><button onclick="downloadPrompt()">Download Agent Scientist prompt</button><button onclick="downloadLog()">Download evidence log template</button></div></section>
<div class="footer" id="footer"></div>
</main>
<script>
const data = __REPORT_JSON__;
const el = id => document.getElementById(id);
const fmt = v => (v===null || v===undefined || v==="") ? "—" : v;
const cards = [
 ["BLASTn hits",data.hitCount,"Reported local alignments"],
 ["Best identity",data.bestIdentity===null?"—":data.bestIdentity+"%","Highest reported percent identity"],
 ["Best query coverage",data.bestCoverage===null?"—":data.bestCoverage+"%","Per-HSP coverage estimate"],
 ["Manual records",data.manualCompletedCount+"/"+data.manualRecordCount,"Completed entries in phase 23 audit"]
];
el("metrics").innerHTML=cards.map(c=>`<div class="card"><div class="label">${c[0]}</div><div class="metric">${c[1]}</div><div class="note">${c[2]}</div></div>`).join("");
el("summary").innerHTML=`<p><b>Reference genome:</b> ${data.referenceGenome}</p><p><b>Query:</b> ${data.queryReference}</p><p><b>Top subject:</b> ${fmt(data.bestSubject)}</p><p><b>Chromosome subject hits:</b> ${data.chromosomeHits} &nbsp; <b>Plasmid subject hits:</b> ${data.plasmidHits}</p><p class="note">Generated ${data.generated} · BLAST+ ${data.blastVersion}</p>`;
if(data.hits.length){
 el("hits").innerHTML=data.hits.map(h=>`<tr><td>${h.Subject_ID}</td><td>${h.Percent_Identity}%</td><td>${h.Query_Coverage_Percent}%</td><td>${h.Alignment_Length} bp</td><td>${h.E_value}</td><td><span class="pill">${h.Interpretation}</span></td></tr>`).join("");
}else{el("hits").innerHTML='<tr><td colspan="6">No alignments were reported at the configured E-value threshold. This is not proof that the strain is susceptible.</td></tr>';}
if(data.manualRows.length){
 const keys=Object.keys(data.manualRows[0]);
 el("manual").innerHTML=`<p>${data.manualCompletedCount} of ${data.manualRecordCount} manual record(s) marked COMPLETED.</p><div style="overflow:auto"><table><thead><tr>${keys.map(k=>`<th>${k}</th>`).join("")}</tr></thead><tbody>${data.manualRows.map(r=>`<tr>${keys.map(k=>`<td>${fmt(r[k])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}else{el("manual").innerHTML='<p>No phase23_manual_verification.csv was found. Add documented manual review before final submission.</p>';}
el("criteria").innerHTML=data.criteria.map(c=>`<div class="criterion"><div class="criterion-head"><b>${c.name}</b><b>${c.weight}%</b></div><div class="bar"><span style="width:${c.weight}%"></span></div><div class="note">${c.status}</div></div>`).join("");
el("footer").textContent="AMR-LitMap · Outputs stored in data/exports/phase24 · This dashboard is a research aid, not a clinical diagnostic report.";
function saveFile(name,text,type){const a=document.createElement("a");const blob=new Blob([text],{type});a.href=URL.createObjectURL(blob);a.download=name;a.click();URL.revokeObjectURL(a.href);}
function downloadPrompt(){saveFile("Agent_Scientist_AMR_LitMap_Prompt.txt", "You are assisting an AMR literature and sequence-evidence mapping project. Review the attached, actual project outputs only. Do not invent results or claim wet-lab confirmation. For each candidate gene, distinguish gene-name matches, homologous sequence evidence, curated resistance determinants, genomic context and phenotypic resistance. Identify limitations, conflicting evidence and the next validation steps. Return a structured evidence table with source identifiers, confidence rationale and a concise scientific interpretation. Explicitly flag the mecA competence-negative-regulator naming ambiguity versus the methicillin-resistance mecA/PBP2a determinant. Cite sources and separate observed data from inference.", "text/plain");}
function downloadLog(){saveFile("Agent_Scientist_Evidence_Log_Template.csv","Date,Agent_Scientist_Prompt,Output_File,Scientific_Contribution,Human_Verification,Reviewer_Notes\r\n", "text/csv");}
</script></body></html>
'@
$html = $html.Replace("__REPORT_JSON__", $json)
$dashboard = Join-Path $outDir "AMR_LitMap_Evaluation_Dashboard.html"
Set-Content -LiteralPath $dashboard -Value $html -Encoding UTF8

$promptFile = Join-Path $outDir "Agent_Scientist_AMR_LitMap_Prompt.txt"
@'
You are assisting an AMR literature and sequence-evidence mapping project. Review the attached, actual project outputs only. Do not invent results or claim wet-lab confirmation. For each candidate gene, distinguish gene-name matches, homologous sequence evidence, curated resistance determinants, genomic context and phenotypic resistance. Identify limitations, conflicting evidence and next validation steps. Return a structured evidence table with source identifiers, confidence rationale and concise scientific interpretation. Explicitly flag the mecA competence-negative-regulator naming ambiguity versus the methicillin-resistance mecA/PBP2a determinant. Cite sources and separate observed data from inference.
'@ | Set-Content -LiteralPath $promptFile -Encoding UTF8

$logFile = Join-Path $outDir "Agent_Scientist_Evidence_Log_Template.csv"
"Date,Agent_Scientist_Prompt,Output_File,Scientific_Contribution,Human_Verification,Reviewer_Notes" |
    Set-Content -LiteralPath $logFile -Encoding UTF8

Write-Host "`nPHASE 24 COMPLETE" -ForegroundColor Green
Write-Host "BLAST results: $hitsCsv"
Write-Host "Dashboard:     $dashboard"
Write-Host "Agent prompt:  $promptFile"
Write-Host "Evidence log:  $logFile"
Write-Host "`nOpen the dashboard with:"
Write-Host "Start-Process `"$dashboard`""
