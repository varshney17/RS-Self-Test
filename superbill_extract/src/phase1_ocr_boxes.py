r"""
Phase 1 (v2): read the printed CPT / HCPCS codes from a superbill.

What changed from v1 (which only drew boxes around every word):
  1. Black redaction bars are removed before OCR, so they stop confusing Tesseract.
  2. Only the CPT table area is read (found from the "X-RAYS" heading, with a fallback).
  3. The table is read several times (different Tesseract modes and zoom levels) and the
     results are merged, so a code missed in one pass can be caught in another.
  4. Only tokens that look like codes are kept (regex), with common OCR slips fixed
     (O -> 0, I -> 1, S -> 5, B -> 8, Z -> 2) and every fix flagged.
  5. Optional: compare against a list of codes you typed from the form (--truth),
     which gives the real measure: found / expected.

Usage : python phase1_ocr_boxes.py "path\to\superbill.pdf"
        python phase1_ocr_boxes.py "path\to\superbill.pdf" --truth truth.txt
Output: outputs\<name>_codes.csv, outputs\<name>_words.csv, outputs\<name>_annotated.png
Author: Lakshya
"""
import argparse
import csv
import os
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import pytesseract

# --- Settings -------------------------------------------------------------
WIN_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.name == "nt" and Path(WIN_TESSERACT).exists():
    pytesseract.pytesseract.tesseract_cmd = WIN_TESSERACT

PASSES = [(6, 1.0), (11, 1.0), (6, 1.5), (11, 1.5)]  # (Tesseract mode, zoom)
MIN_CONF = 60                 # below this, a code is drawn in orange and flagged
TABLE_TOP_FALLBACK = 0.42     # used only if the "X-RAYS" heading is not found (42% down the page)
# --------------------------------------------------------------------------

# CPT: 5 digits | 4 digits + F/T/U | HCPCS: letter A-V + 4 digits | optional modifier like -22
CODE_RE = re.compile(r"^(\d{5}|\d{4}[FTU]|[A-V]\d{4})(-\d{2})?$")
EMBEDDED_RE = re.compile(r"(?<!\d)(\d{5})(?!\d)")
FIX = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "|": "1", "S": "5", "s": "5", "B": "8", "Z": "2"})


def load_image(path: Path) -> np.ndarray:
    """Load PNG/JPG, or render page 1 of a PDF at 300 dpi (needs: pip install pymupdf)."""
    if path.suffix.lower() == ".pdf":
        try:
            import pymupdf
        except ImportError:
            import fitz as pymupdf
        page = pymupdf.open(path)[0]
        pix = page.get_pixmap(dpi=300)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
        if pix.n == 1:
            return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        return cv2.cvtColor(img, cv2.COLOR_RGB2BGR if pix.n == 3 else cv2.COLOR_RGBA2BGR)
    img = cv2.imread(str(path))
    if img is None:
        sys.exit(f"Could not read image: {path}")
    return img


def remove_black_bars(gray: np.ndarray):
    """Paint large solid-black blocks (redaction bars) white. Thin text strokes are kept."""
    h, w = gray.shape
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (int(0.03 * w), int(0.008 * h)))
    bars = cv2.morphologyEx(ink, cv2.MORPH_OPEN, kernel)
    bars = cv2.dilate(bars, np.ones((9, 9), np.uint8))
    cleaned = gray.copy()
    cleaned[bars > 0] = 255
    return cleaned, bars


def remove_table_lines(gray: np.ndarray) -> np.ndarray:
    """Paint long horizontal and vertical table borders white, so they stop touching the digits."""
    h, w = gray.shape
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    horiz = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(0.04 * w), 1)))
    vert = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(0.02 * h))))
    lines = cv2.dilate(cv2.bitwise_or(horiz, vert), np.ones((3, 3), np.uint8))
    out = gray.copy()
    out[lines > 0] = 255
    return out


def find_table_top(gray: np.ndarray) -> int:
    """Row (pixels from the top) where the CPT table starts, from the 'X-RAYS' heading."""
    h = gray.shape[0]
    data = pytesseract.image_to_data(gray, config="--psm 6", output_type=pytesseract.Output.DICT)
    for i, text in enumerate(data["text"]):
        if "X-RAY" in text.upper():
            return min(h - 1, data["top"][i] + data["height"][i] + int(0.004 * h))
    return int(TABLE_TOP_FALLBACK * h)


def ocr_pass(img: np.ndarray, psm: int, zoom: float, y_offset: int):
    """One Tesseract pass over the table crop. Returns words in full-page coordinates."""
    work = img if zoom == 1.0 else cv2.resize(img, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)
    data = pytesseract.image_to_data(work, config=f"--psm {psm}", output_type=pytesseract.Output.DICT)
    words = []
    for i, text in enumerate(data["text"]):
        text = text.strip()
        conf = float(data["conf"][i])
        if not text or conf < 0:
            continue
        words.append({
            "text": text, "conf": conf,
            "x": int(data["left"][i] / zoom), "y": int(data["top"][i] / zoom) + y_offset,
            "w": int(data["width"][i] / zoom), "h": int(data["height"][i] / zoom),
            "pass": f"psm{psm}x{zoom}",
        })
    return words


def merge(words, tolerance: int):
    """Same text at nearly the same place in different passes = one word; keep the best confidence."""
    kept = []
    for w in sorted(words, key=lambda r: -r["conf"]):
        cx, cy = w["x"] + w["w"] / 2, w["y"] + w["h"] / 2
        duplicate = any(
            k["text"] == w["text"] and abs(cx - (k["x"] + k["w"] / 2)) < tolerance
            and abs(cy - (k["y"] + k["h"] / 2)) < tolerance for k in kept
        )
        if not duplicate:
            kept.append(w)
    return kept


def normalise(token: str):
    """Return (code, fixed_flag, embedded_flag) or None if the token is not code-like."""
    tok = token.strip(".,:;|[]()'\"")
    m = re.match(r"^(.*?)(-\d{2})?$", tok)
    core, mod = m.group(1), m.group(2) or ""
    if CODE_RE.match(core + mod):
        return core + mod, False, False
    if len(core) == 5 and sum(c.isdigit() for c in core) >= 3:
        fixed = core.translate(FIX)
        if fixed.isdigit():
            return fixed + mod, True, False
        if core[0].isalpha() and core[0].upper() in "ABCDEFGHIJKLMNOPQRSTUV" and core[1:].translate(FIX).isdigit():
            return core[0].upper() + core[1:].translate(FIX) + mod, True, False
    e = EMBEDDED_RE.search(tok)          # a code stuck to a neighbouring word, e.g. FINGER20550
    if e:
        return e.group(1), False, True
    return None


def extract_codes(words, page_w: int, page_h: int):
    """Turn raw OCR words into one reading per printed code.

    The same printed code is read in several passes, sometimes differently (29065 / 29085).
    Readings at the same spot are grouped and the one seen by most passes wins; the other
    readings are listed in 'alternatives' so a human can check them.
    """
    cands = []
    for w in words:
        result = normalise(w["text"])
        if not result:
            continue
        code, fixed, embedded = result
        x, ww = w["x"], w["w"]
        if embedded and len(w["text"]) > 5:          # estimate where inside the token the code sits
            start = w["text"].find(code)
            x = x + int(ww * start / len(w["text"]))
            ww = int(ww * 5 / len(w["text"]))
        cands.append({**w, "code": code, "fixed": fixed, "embedded": embedded, "x": x, "w": ww})

    tol_x, tol_y = int(0.02 * page_w), int(0.006 * page_h)
    clusters = []
    for c in sorted(cands, key=lambda r: -r["conf"]):
        cx, cy = c["x"] + c["w"] / 2, c["y"] + c["h"] / 2
        for cl in clusters:
            rx, ry = cl[0]["x"] + cl[0]["w"] / 2, cl[0]["y"] + cl[0]["h"] / 2
            if abs(cx - rx) < tol_x and abs(cy - ry) < tol_y:
                cl.append(c)
                break
        else:
            clusters.append([c])

    codes = []
    for cl in clusters:
        by_code = {}
        for c in cl:
            by_code.setdefault(c["code"], []).append(c)
        # winner: most passes agree, then highest confidence
        best_code = max(by_code, key=lambda k: (len({m["pass"] for m in by_code[k]}), max(m["conf"] for m in by_code[k])))
        members = by_code[best_code]
        b = max(members, key=lambda m: m["conf"])
        votes = len({m["pass"] for m in members})
        others = sorted(k for k in by_code if k != best_code)
        needs_review = b["conf"] < MIN_CONF or b["fixed"] or b["embedded"] or votes < 2 or bool(others)
        codes.append({
            "code": best_code, "conf": round(b["conf"], 1), "votes": f"{votes}/{len(PASSES)}",
            "alternatives": " ".join(others),
            "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"],
            "x_pct": round(100 * b["x"] / page_w, 2), "y_pct": round(100 * b["y"] / page_h, 2),
            "raw": b["text"], "ocr_fixed": b["fixed"], "embedded_in_word": b["embedded"],
            "review": "yes" if needs_review else "",
        })
    return sorted(codes, key=lambda c: (c["y"] // 25, c["x"]))   # reading order


def write_csv(path: Path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def compare_with_truth(codes, truth_path: Path):
    expected = {ln.strip().upper() for ln in truth_path.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")}
    found = {c["code"] for c in codes}
    good = {c["code"] for c in codes if c["conf"] >= MIN_CONF}
    print("\n--- Comparison with your list ---")
    print(f"Expected: {len(expected)}   Found: {len(expected & found)}   "
          f"Found with conf >= {MIN_CONF}: {len(expected & good)}")
    print(f"Read rate: {100 * len(expected & found) / max(1, len(expected)):.0f}%")
    print("Missing :", ", ".join(sorted(expected - found)) or "none")
    unexpected = sorted(found - expected)
    print("Not in your list (check these, may be wrong reads or codes you skipped):",
          ", ".join(unexpected) or "none")
    missing = expected - found
    for u in unexpected:      # one wrong digit away from a code you expected but we did not find
        near = [e for e in missing if len(e) == len(u) and sum(a != b for a, b in zip(e, u)) == 1]
        if near:
            print(f"  {u} is probably {', '.join(sorted(near))} (one character differs)")


def main():
    ap = argparse.ArgumentParser(description="Read printed CPT/HCPCS codes from a superbill.")
    ap.add_argument("file", help="superbill PDF/PNG/JPG")
    ap.add_argument("--truth", help="text file: one code per line, typed from the form by eye")
    ap.add_argument("--out", default="outputs", help="output folder (default: outputs)")
    args = ap.parse_args()

    path = Path(args.file)
    img = load_image(path)
    page_h, page_w = img.shape[:2]
    print(f"Image size: {page_w} x {page_h} pixels")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cleaned, bars = remove_black_bars(gray)
    cleaned = remove_table_lines(cleaned)
    top = find_table_top(cleaned)
    print(f"CPT table starts at row {top} ({100 * top / page_h:.0f}% down the page)")

    crop = cleaned[top:, :]
    words = []
    for psm, zoom in PASSES:
        got = ocr_pass(crop, psm, zoom, top)
        print(f"  pass psm={psm} zoom={zoom}: {len(got)} words")
        words += got
    words = merge(words, tolerance=int(0.012 * page_w))
    codes = extract_codes(words, page_w, page_h)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / f"{path.stem}_words.csv", sorted(words, key=lambda r: (r["y"], r["x"])))
    write_csv(out / f"{path.stem}_codes.csv", codes)

    annotated = img.copy()
    annotated[bars > 0] = (annotated[bars > 0] * 0.5 + np.array([128, 128, 128]) * 0.5).astype(np.uint8)
    cv2.line(annotated, (0, top), (page_w, top), (255, 0, 0), 3)
    for n, c in enumerate(codes, 1):
        colour = (0, 160, 0) if c["conf"] >= MIN_CONF else (0, 140, 255)   # green / orange (BGR)
        cv2.rectangle(annotated, (c["x"], c["y"]), (c["x"] + c["w"], c["y"] + c["h"]), colour, 3)
        cv2.putText(annotated, f"{n}:{c['code']}", (c["x"], max(20, c["y"] - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 2)
    cv2.imwrite(str(out / f"{path.stem}_annotated.png"), annotated)

    print(f"\nCode-like tokens found: {len(codes)}  "
          f"(conf >= {MIN_CONF}: {sum(c['conf'] >= MIN_CONF for c in codes)}, "
          f"need review: {sum(1 for c in codes if c['review'])})")
    for n, c in enumerate(codes, 1):
        print(f"{n:3}. {c['code']:9} conf {c['conf']:5} votes {c['votes']}  x {c['x_pct']:5}%  y {c['y_pct']:5}%  "
              f"{('also read: ' + c['alternatives']) if c['alternatives'] else ''}")
    print(f"\nSaved to folder: {out.resolve()}")

    if args.truth:
        compare_with_truth(codes, Path(args.truth))


if __name__ == "__main__":
    main()