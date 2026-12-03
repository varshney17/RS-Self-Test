"""Compares headings found in extracted text with the column names of the truth Excel.
Prints only headings and counts, no patient text.
Author: Lakshya | Date: 2026-12-03
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TRUTH = ROOT / "progress_notes_extract" / "truth" / "Abhishek_sir_call_progressnote_extractText.xlsx"
RUNS = ROOT / "outputs" / "progress_notes" / "_all_runs"
SKIP = {"CLAIM NO", "TEXT", "FILE NAME", "TIMESTAMP"}

# An uppercase label at the start of a line, followed by a colon
HEADING = re.compile(r"^[ \t]*([A-Z][A-Z0-9 /&()\-]{2,60}?)[ \t]*:", re.M)


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().rstrip(":").strip().upper()


truth_cols = [norm(c) for c in pd.read_excel(TRUTH, dtype=str).columns
              if norm(c) not in SKIP]

latest = sorted(RUNS.glob("progress_notes_*.json"))[-1]
rows = json.loads(latest.read_text(encoding="utf-8"))
print(f"Run file : {latest.name}")
print(f"PDFs     : {len(rows)}")
print(f"Truth columns ({len(truth_cols)}): {truth_cols}\n")

found_count = {c: 0 for c in truth_cols}
extra_count = {}

for r in rows:
    found = {norm(h) for h in HEADING.findall(r["text"])}
    missing = [c for c in truth_cols if c not in found]
    extra = sorted(found - set(truth_cols))
    for c in truth_cols:
        if c in found:
            found_count[c] += 1
    for h in extra:
        extra_count[h] = extra_count.get(h, 0) + 1
    print(f"{r['file_name']}")
    print(f"   truth columns NOT found in PDF text : {missing}")
    print(f"   headings in PDF NOT in truth columns: {extra}")

print("\n--- Per truth column: found in how many PDFs ---")
for c, n in found_count.items():
    print(f"{c:30} {n}/{len(rows)}")

print("\n--- Headings seen in PDFs but not in truth columns ---")
for h, n in sorted(extra_count.items(), key=lambda x: -x[1]):
    print(f"{h:40} {n}/{len(rows)}")