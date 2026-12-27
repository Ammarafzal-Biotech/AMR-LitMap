from pathlib import Path
from Bio import SeqIO
from Bio.GenBank.Scanner import GenBankScanner

folder = Path(r"D:\AMR-LitMap\data\exports\phase23")

for p in sorted(folder.glob("CP01152*.gb")):
    print("\n==========", p.name, "==========")

    with open(p, "r", encoding="utf-8-sig", errors="replace") as f:
        lines = [next(f, "") for _ in range(15)]

    for i, line in enumerate(lines, 1):
        print(f"{i}: {line.rstrip()[:150]!r}")

    with open(p, "rb") as f:
        print("FIRST 40 BYTES:", repr(f.read(40)))

    print("LOCUS lines:", sum(
        line.startswith("LOCUS") for line in p.read_text(
            encoding="utf-8-sig", errors="replace"
        ).splitlines()
    ))

    try:
        records = list(SeqIO.parse(str(p), "genbank"))
        print("BIOPYTHON RECORDS:", len(records))
    except Exception as e:
        print("PARSER ERROR:", repr(e))
