"""Reports, per PDF, whether it has an embedded text layer (no OCR needed).
Accepts a single PDF or a folder.
Author: Lakshya | Date: 2026-12-02
"""
import sys
from pathlib import Path
import pymupdf

target = Path(sys.argv[1])
pdfs = sorted(target.rglob("*.pdf")) if target.is_dir() else [target]

if not pdfs:
    sys.exit(f"No PDFs found at: {target}")

for pdf in pdfs:
    try:
        d = pymupdf.open(pdf)
        chars = [len(p.get_text().strip()) for p in d]
        has_text = sum(1 for c in chars if c > 50)
        print(f"{pdf.name} | pages={len(d)} | pages_with_text={has_text} | chars_p1={chars[0]}")
    except Exception as e:
        print(f"{pdf.name} | ERROR {e}")