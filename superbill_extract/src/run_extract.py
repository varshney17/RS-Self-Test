"""Runs phase1_ocr_boxes.py on one PDF or every PDF in a folder.
Each run gets its own folder: outputs/<pdf_name>/<date_time>/
Author: Lakshya | Date: 2026-12-02
"""
import subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # superbill_extract/
SCRIPT = ROOT / "src" / "phase1_ocr_boxes.py"
TRUTH = ROOT / "truth" / "truth.txt"

def run_one(pdf: Path, stamp: str):
    out = ROOT / "outputs" / pdf.stem / stamp
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_info.txt").write_text(
        f"input_pdf: {pdf}\nrun_time: {stamp}\ntruth_file: {TRUTH}\n",
        encoding="utf-8")
    cmd = [sys.executable, str(SCRIPT), str(pdf), "--out", str(out)]
    if TRUTH.exists():
        cmd += ["--truth", str(TRUTH)]
    print(f"\n=== {pdf.name} -> {out}")
    subprocess.run(cmd, check=False)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Usage: python src\\run_extract.py "<pdf or folder>"')
    target = Path(sys.argv[1])
    pdfs = sorted(target.glob("*.pdf")) if target.is_dir() else [target]
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    for p in pdfs:
        run_one(p, stamp)