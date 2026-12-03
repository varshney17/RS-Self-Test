"""
Compare two OCR runs (CSV files made by phase1_ocr_boxes.py).

Usage : python compare_runs.py first_words.csv second_words.csv
Author: Lakshya
"""
import csv
import re
import sys

CPT_LIKE = re.compile(r"\d{5}")   # any 5-digit token (not yet checked against real CPT codes)
GOOD_CONF = 60


def metrics(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    confs = [float(r["conf"]) for r in rows]
    codes = [r for r in rows if CPT_LIKE.fullmatch(r["text"])]
    return {
        "total words": len(rows),
        f"words with conf >= {GOOD_CONF}": sum(c >= GOOD_CONF for c in confs),
        "average confidence": round(sum(confs) / len(confs), 1) if confs else 0,
        "5-digit tokens": len(codes),
        f"5-digit tokens with conf >= {GOOD_CONF}": sum(float(r["conf"]) >= GOOD_CONF for r in codes),
    }


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python compare_runs.py first_words.csv second_words.csv")
    a, b = metrics(sys.argv[1]), metrics(sys.argv[2])
    print(f"{'metric':45}{'first':>10}{'second':>10}")
    for key in a:
        print(f"{key:45}{a[key]:>10}{b[key]:>10}")


if __name__ == "__main__":
    main()