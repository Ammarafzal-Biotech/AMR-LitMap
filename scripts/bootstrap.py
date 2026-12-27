#!/usr/bin/env python3
"""
bootstrap.py — verify the AMR-LitMap environment and inputs before running.

Checks, in order:
  1. Python version (>= 3.10).
  2. Required repository files exist and are non-empty.
  3. Optional third-party tools are reported (never fatal): blastp, makeblastdb.
  4. Optional Python packages are reported (never fatal): streamlit, Bio, pandas,
     networkx, matplotlib.
  5. Delegates integrity enforcement to scripts/validate_repo.py.

This script never modifies data or code. Exit codes: 0 ok, 1 missing critical
file, 2 validation failures, 3 partial (optional components missing).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PY = (3, 10)

CRITICAL_FILES = [
    "README.md",
    ".gitignore",
    "requirements.txt",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "data/evidence/evidence_extracted_v3.csv",
    "data/processed/metadata_complete_v2.csv",
    "data/exports/phase24/AMR_FINAL_INTEGRATED_MASTER.csv",
    "data/exports/phase23/CP011526.1.gb",
    "data/exports/phase23/CP011527.1.gb",
    "data/exports/phase23/mecA_resistance_reference.fasta",
    "data/exports/phase24/AMR_All_Proteins.faa",
    "scripts/validate_repo.py",
]

OPTIONAL_TOOLS = ["blastp", "makeblastdb", "diamond"]
OPTIONAL_PACKAGES = ["streamlit", "Bio", "pandas", "networkx", "matplotlib"]


def _ok(msg: str) -> None:
    print(f"  [ OK ] {msg}")


def _warn(msg: str) -> None:
    print(f"  [WARN] {msg}")


def _bad(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def check_python() -> bool:
    print("\n[1] Python")
    if sys.version_info >= MIN_PY:
        _ok(f"Python {sys.version.split()[0]} (>= {MIN_PY[0]}.{MIN_PY[1]})")
        return True
    _bad(f"Python {sys.version.split()[0]} found; >= {MIN_PY[0]}.{MIN_PY[1]} required")
    return False


def check_files() -> bool:
    print("\n[2] Critical repository files")
    good = True
    for rel in CRITICAL_FILES:
        p = ROOT / rel
        if not p.exists():
            _bad(f"missing: {rel}")
            good = False
        elif p.stat().st_size == 0:
            _bad(f"empty (0 bytes): {rel}")
            good = False
        else:
            _ok(f"{rel} ({p.stat().st_size:,} B)")
    return good


def check_tools() -> bool:
    print("\n[3] Command-line tools (optional)")
    any_found = False
    for tool in OPTIONAL_TOOLS:
        path = shutil.which(tool)
        if path:
            _ok(f"{tool} -> {path}")
            any_found = True
        else:
            _warn(f"{tool} not found (needed for reference-database searches, not for QA)")
    if not any_found:
        _warn("No BLAST+ / DIAMOND found. Install BLAST+ 2.17+ to run Phase B reference searches.")
    return True


def check_packages() -> bool:
    print("\n[4] Python packages (optional)")
    import importlib.util

    found_any = False
    for pkg in OPTIONAL_PACKAGES:
        # 'Bio' is the biopython import name; map pip name for messaging.
        present = importlib.util.find_spec(pkg) is not None
        if present:
            _ok(pkg)
            found_any = True
        else:
            _warn(f"{pkg} not installed (pip install -r requirements.txt)")
    if not found_any:
        _warn("No analysis packages installed. The QA gate still runs (stdlib only).")
    return True


def main() -> int:
    print("=" * 70)
    print("AMR-LitMap bootstrap")
    print("=" * 70)
    print(f"root: {ROOT}")

    py_ok = check_python()
    files_ok = check_files()
    check_tools()
    check_packages()

    print("\n[5] Integrity gate (scripts/validate_repo.py)")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate_repo.py")],
        cwd=str(ROOT), capture_output=True, text=True,
    )
    tail = [ln for ln in result.stdout.splitlines() if ln.startswith(("ERROR:", "WARN:", "RESULT:"))]
    for line in tail:
        print("    " + line)
    if result.returncode == 0:
        _ok("integrity gate passed (non-strict)")
    else:
        _bad("integrity gate reported errors; see output above")

    print("\n" + "-" * 70)
    if not py_ok or not files_ok:
        print("BOOTSTRAP: INCOMPLETE (critical file/tool problem)")
        return 1
    if result.returncode != 0:
        print("BOOTSTRAP: VALIDATION FAILURES PRESENT")
        return 2
    print("BOOTSTRAP: READY")
    return 0


if __name__ == "__main__":
    sys.exit(main())
