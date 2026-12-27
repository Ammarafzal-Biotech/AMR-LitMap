import pandas as pd
from pathlib import Path

out = Path(r"D:\AMR-LitMap\data\exports\phase24")

df = pd.read_csv(out / "AMR_Candidate_Extraction.csv")

def classify(product):
    p = str(product).lower()
    if "methicillin resistance" in p:
        return "Methicillin-associated"
    if "beta-lactamase" in p:
        return "Beta-lactamase"
    if "penicillin-binding" in p:
        return "Penicillin-binding"
    if "multidrug resistance" in p:
        return "Multidrug-associated"
    return "Other resistance-associated"

df["Evidence_Category"] = df["Product"].apply(classify)
df["Translation_Present"] = df["Translation"].notna() & (df["Translation"].str.len() > 0)
df["Internal_Stop"] = df["Translation"].fillna("").str[:-1].str.contains("*", regex=False)
df["Duplicate_Protein"] = df["Translation"].duplicated(keep=False)

df["QC_Status"] = "Review"
df.loc[~df["Translation_Present"], "QC_Status"] = "Missing translation"
df.loc[df["Internal_Stop"], "QC_Status"] = "Internal stop codon"

path = out / "AMR_Candidate_QC_Audit.csv"
df.to_csv(path, index=False, encoding="utf-8-sig")

print("\n===== AMR CANDIDATE QC =====")
print("Candidates:", len(df))
print("Translations present:", df["Translation_Present"].sum())
print("Internal stop flags:", df["Internal_Stop"].sum())
print("Duplicate protein entries:", df["Duplicate_Protein"].sum())
print("\nCATEGORY SUMMARY")
print(df["Evidence_Category"].value_counts())
print("\nCANDIDATE TABLE")
print(df[["Product","LocusTag","ProteinID","ProteinLength","Evidence_Category","QC_Status"]].to_string(index=False))
print("\nSAVED:", path)
