import pandas as pd
from pathlib import Path

from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
from Bio import SeqIO

out = Path(r"D:\AMR-LitMap\data\exports\phase24")

df = pd.read_csv(out / "AMR_Candidate_QC_Audit.csv")

records = []

for _, r in df.iterrows():
    seq = str(r["Translation"]).strip()

    if not seq or seq.lower() == "nan":
        continue

    identifier = str(r["ProteinID"])
    record = SeqRecord(
        Seq(seq),
        id=identifier,
        description=f'{r["LocusTag"]} | {r["Product"]}'
    )
    records.append(record)

fasta = out / "AMR_Candidate_Proteins.fasta"

SeqIO.write(records, fasta, "fasta")

print("\n===== PROTEIN FASTA COMPLETE =====")
print("Protein sequences:", len(records))
print("Total amino acids:", sum(len(r.seq) for r in records))
print("FASTA saved:", fasta)
print("\nSequence preview:")

for r in records:
    print(r.id, len(r.seq), str(r.seq[:20]))

