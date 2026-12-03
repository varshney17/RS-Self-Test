# progress_notes_extract: design and findings

| | |
|---|---|
| **Author** | Lakshya |
| **Date** | 03 Dec 2026 |
| **Status** | Step 2 done (text extraction). Step 3 (section split) next. |

## Purpose
Read progress-note PDFs, extract the text layer, and later split it into sections and pull key fields.

## Step 2: extract_progress_notes.py
- Input: a folder of PDFs (`PDF_DIR`). Output: one JSON and one CSV, one row per PDF.
- Columns: `file_name`, `pages`, `chars`, `status`, `error`, `text`, `timestamp`.
- Status: `ok` (at least `MIN_CHARS` = 50 characters), `empty` (less, likely a scan), `failed` (error in `error`).
- Library: `pdfplumber` (https://github.com/jsvine/pdfplumber).
- Result on the 6-note sample: 6 ok, 0 empty, 0 failed. All PDFs have a text layer, so no OCR is needed for this template.
- Design is modelled on the Databricks `live_ingest` notebook (read, extract, write one row per file, per-file `try/except`).

## Findings from the 6-note sample (counts only, no patient data)
- 12 section headings appear in all 6 notes, in a fixed order.
- Every page repeats a header (patient line) and a footer (`Page X of Y Create Date`). They can fall in the middle of a section and must be removed before splitting.
- ICD-10 codes appear in the assessment lines; no CPT codes were seen in these 6 notes.

## Why the truth-sheet comparison reported mismatches
| Truth-sheet column | What the PDF has | Action |
|---|---|---|
| `HPI` (0/6 found) | Heading is `HISTORY OF PRESENT ILLNESS` (6/6) | Alias: HPI = HISTORY OF PRESENT ILLNESS |
| `BODY_PART` (0/6 found) | Not a heading. It is the sub-heading under HPI and EXAMINATION (spine, foot or ankle, knee variants) | Derived field: detect from sub-headings |
| `X-RAY REVIEW - ANKLE/FOOT` (2/6) | Sub-section inside EXAMINATION | Keep inside EXAMINATION |
| `DIAGNOSTIC TESTS` (2/6), `DISCUSSION`, `REFERRAL`, `FOLLOWUP` (1/6 each) | Sub-sections inside PLAN | Keep inside PLAN |
| `CERVICAL SPINE`, `LOWER BACK`, `THORACIC/LUMBAR SPINE`, `ANKLE/FOOT`, `RIGHT FOOT`, `LEFT FOOT`, `LEFT KNEE`, `RIGHT KNEE` | Body-part sub-headings | Not top-level sections |

Conclusion: the 12 top-level headings are `CHIEF COMPLAINTS`, `HISTORY OF PRESENT ILLNESS`, `ALLERGIES`, `MEDICATIONS HISTORY`, `MEDICAL HISTORY`, `SURGICAL HISTORY`, `FAMILY HISTORY`, `SOCIAL HISTORY`, `REVIEW OF SYSTEMS`, `EXAMINATION`, `ASSESSMENT`, `PLAN`. Split only on these. Everything else stays inside its parent section.

## Next steps
1. Step 3: remove page headers and footers, split into the 12 sections, add `BODY_PART` as a derived field, using an alias map (HPI = HISTORY OF PRESENT ILLNESS).
2. Step 4: extract key fields (MR number, date of service, signing provider, ICD-10 code, description and status).
3. Step 5: compare the output with the manual truth sheet and list every differing cell.
4. Collect 15 to 20 more notes (other providers and body parts) before treating the rules as final. Six notes is too few.

## Constraints
All real-data runs happen inside AVD only. See [DATA_HANDLING_RULES.md](DATA_HANDLING_RULES.md).