# AMR-LitMap: A Reproducible Framework for Evidence Mining of Bacterial Antimicrobial Resistance

## Abstract
Antimicrobial resistance (AMR) is a global health threat. We present a reproducible framework (AMR-LitMap) to automate the curation and mapping of AMR evidence. We analyzed 113 PMIDs to characterize species–gene–mechanism associations.

## Introduction
Manual literature reviews cannot keep pace with the growth of AMR research. AMR-LitMap bridges this gap by providing an autonomous, traceable pipeline.

## Methods
- Data retrieval: NCBI E-utilities (PubMed).
- Evidence extraction: Heuristic-based mining of species, genes, and antibiotic classes.
- Statistical analysis: Network analysis (NetworkX) and descriptive frequency mapping.

## Results
We identified 113 unique resistance-related citations. Our evidence network maps significant co-occurrences between key pathogens (e.g., *E. coli*) and resistance determinants.

## Discussion & Limitations
While these associations reflect literature prevalence, they represent co-occurrence patterns rather than experimentally confirmed causality. Future work will integrate full-text mining for increased sensitivity.

## Data Availability
The evidence extraction pipeline, metadata, and network graphs are archived and reproducible.
