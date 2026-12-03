"""
extract_progress_notes.py
Author : Lakshya
Date   : 03 Dec 2026
Purpose: Extract text from progress-note PDFs. No LLM, so output is repeatable.
         Per page: pdfplumber first. OCR (Tesseract) only if the page has
         no usable text layer.
Output : <repo root>/outputs/progress_notes/<pdf name>/<timestamp>/
         plus a combined CSV/JSON in outputs/progress_notes/_all_runs/

Requires: pip install pdfplumber pymupdf pytesseract pillow
          (Tesseract program must be installed for the OCR fallback)
Run     : python progress_notes_extract\\src\\extract_progress_notes.py ["<pdf or folder>"]
"""

import csv
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import pdfplumber


# ---------------------------------------------------------
# 1. SETTINGS
# ---------------------------------------------------------

# Default input folder (used when no path is given on the command line).
PDF_DIR = Path(
    r"C:\Users\LakshyaVarshney\Desktop\RS-Growth Ortho\ProgressNotes\Growthortho\Progress_Note"
)

# This file lives in <repo>/progress_notes_extract/src/
REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "outputs" / "progress_notes"

# A page with fewer characters than this is treated as image-only.
MIN_CHARS = 50

# Fixed OCR settings, so the same page gives the same result every run.
OCR_DPI = 300
OCR_CONFIG = "--oem 1 --psm 6"

# Set this only if Tesseract is not on PATH, for example:
# TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TESSERACT_CMD = None

COLUMNS = [
    "file_name",
    "pages",
    "chars",
    "status",
    "methods",
    "ocr_pages",
    "min_read_conf",
    "error",
    "text",
    "timestamp",
]


# ---------------------------------------------------------
# 2. OCR FALLBACK (one page)
# ---------------------------------------------------------

def ocr_page(pdf_path: Path, page_index: int) -> tuple:
    """Render one page and OCR it. Returns (text, read_confidence 0-1)."""
    import pymupdf
    import pytesseract
    from PIL import Image

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    with pymupdf.open(pdf_path) as doc:
        pix = doc[page_index].get_pixmap(dpi=OCR_DPI)

    img = Image.open(io.BytesIO(pix.tobytes("png")))

    data = pytesseract.image_to_data(
        img, config=OCR_CONFIG, output_type=pytesseract.Output.DICT
    )
    confs = [
        float(c) for w, c in zip(data["text"], data["conf"])
        if w.strip() and float(c) >= 0
    ]
    text = pytesseract.image_to_string(img, config=OCR_CONFIG).strip()
    conf = round(sum(confs) / len(confs) / 100, 3) if confs else 0.0
    return text, conf


# ---------------------------------------------------------
# 3. EXTRACT ONE PDF
# ---------------------------------------------------------

def extract_pdf(pdf_path: Path, stamp: str) -> dict:

    row = {
        "file_name": pdf_path.name,
        "pages": 0,
        "chars": 0,
        "status": "failed",
        "methods": "",
        "ocr_pages": 0,
        "min_read_conf": 0.0,
        "error": "",
        "text": "",
        "timestamp": stamp,
    }

    try:
        page_texts, methods, confs, errors = [], [], [], []

        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = (page.extract_text() or "").strip()

                if len(text) >= MIN_CHARS:
                    method, conf = "pdfplumber", 1.0
                else:
                    try:
                        text, conf = ocr_page(pdf_path, i)
                        method = "ocr"
                    except Exception as e:
                        method, conf = "ocr_failed", 0.0
                        errors.append(f"page {i + 1}: {type(e).__name__}: {e}")

                page_texts.append(text)
                methods.append(method)
                confs.append(conf)

        full_text = "\n\n".join(page_texts).strip()

        row.update(
            pages=len(page_texts),
            chars=len(full_text),
            text=full_text,
            methods=",".join(methods),
            ocr_pages=methods.count("ocr"),
            min_read_conf=min(confs) if confs else 0.0,
            error=" | ".join(errors),
            status="ok" if len(full_text) >= MIN_CHARS else "empty",
        )

    except Exception as e:
        row["error"] = f"{type(e).__name__}: {e}"

    return row


# ---------------------------------------------------------
# 4. SAVE RESULTS
# ---------------------------------------------------------

def save_one(row: dict, pdf_path: Path, stamp: str) -> Path:
    """Per-PDF folder: outputs/progress_notes/<pdf name>/<timestamp>/"""
    out = OUTPUT_DIR / pdf_path.stem / stamp
    out.mkdir(parents=True, exist_ok=True)

    (out / "text.txt").write_text(row["text"], encoding="utf-8")

    with open(out / "extraction.json", "w", encoding="utf-8") as f:
        json.dump(row, f, ensure_ascii=False, indent=2)

    (out / "run_info.txt").write_text(
        f"input_pdf: {pdf_path}\nrun_time: {stamp}\n"
        f"status: {row['status']}\nmethods: {row['methods']}\n",
        encoding="utf-8",
    )
    return out


def save_combined(rows: list, stamp: str) -> tuple:
    """One combined file for the whole run, used later for compare."""
    out = OUTPUT_DIR / "_all_runs"
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / f"progress_notes_{stamp}.json"
    csv_path = out / f"progress_notes_{stamp}.csv"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    return json_path, csv_path


# ---------------------------------------------------------
# 5. MAIN
# ---------------------------------------------------------

def main():

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else PDF_DIR

    if target.is_file():
        pdf_files = [target]
    elif target.is_dir():
        pdf_files = sorted(
            p for p in target.iterdir()
            if p.is_file() and p.suffix.lower() == ".pdf"
        )
    else:
        raise SystemExit(f"Path not found: {target}")

    if not pdf_files:
        raise SystemExit(f"No PDF files found in: {target}")

    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    print(f"\nFound {len(pdf_files)} PDF(s)")
    print(f"Input : {target}")
    print(f"Output: {OUTPUT_DIR}\n")

    rows = []

    for i, pdf_path in enumerate(pdf_files, start=1):

        row = extract_pdf(pdf_path, stamp)
        save_one(row, pdf_path, stamp)
        rows.append(row)

        print(
            f"[{i}/{len(pdf_files)}] "
            f"{row['status']:<6} "
            f"pages={row['pages']} "
            f"ocr_pages={row['ocr_pages']} "
            f"chars={row['chars']} "
            f"{row['file_name']}"
        )

    json_path, csv_path = save_combined(rows, stamp)

    ok = [r for r in rows if r["status"] == "ok"]
    empty = [r for r in rows if r["status"] == "empty"]
    failed = [r for r in rows if r["status"] == "failed"]
    used_ocr = [r for r in rows if r["ocr_pages"] > 0]

    print("\n--------------- SUMMARY ---------------")
    print(f"Total  : {len(rows)}")
    print(f"OK     : {len(ok)}")
    print(f"EMPTY  : {len(empty)}")
    print(f"FAILED : {len(failed)}")
    print(f"OCR used on: {len(used_ocr)} file(s)")

    for r in rows:
        if r["error"]:
            print(f"ERROR  : {r['file_name']} -> {r['error']}")

    print("\n--------------- OUTPUT ----------------")
    print(f"Per-PDF : {OUTPUT_DIR}\\<pdf name>\\{stamp}")
    print(f"Combined JSON: {json_path}")
    print(f"Combined CSV : {csv_path}")


if __name__ == "__main__":
    main()