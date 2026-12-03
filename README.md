# RS-Self-Test

| | |
|---|---|
| **Author** | Lakshya |
| **Date** | 03 Dec 2026 |
| **Version** | 0.1 (draft) |

## Purpose
Self-test code for the Revenue Shield work on Growth Ortho: extract text and fields from progress-note PDFs, and (on hold) extract fields from superbills.

## Rules for this repo
Source: management "Always and never" rules, received 03 Dec 2026. Full text: [docs/DATA_HANDLING_RULES.md](docs/DATA_HANDLING_RULES.md).
- This repo holds **code and documentation only**. PDFs, extracts, spreadsheets and any client or patient data are never committed. `.gitignore` blocks the common data file types.
- Clone, commit, push and run code **only inside AVD**.

## Structure
| Folder | Purpose | Status |
|---|---|---|
| `progress_notes_extract/` | Text extraction and section split for progress-note PDFs | Text extraction done (Step 2). Section split is next (Step 3). |
| `superbill_extract/` | Superbill field extraction | On hold |
| `docs/` | Documentation | See below |
| `tools/` | Helper scripts (no data) | `folder_inventory.py` |

## Run (inside AVD only)
1. Get approval to install dependencies.
2. `pip install pdfplumber`
3. In `extract_progress_notes.py`, set `PDF_DIR` to the AVD data folder.
4. `python extract_progress_notes.py`

## Documents
- [docs/DATA_HANDLING_RULES.md](docs/DATA_HANDLING_RULES.md): what is allowed and not allowed
- [docs/MIGRATION_PLAN.md](docs/MIGRATION_PLAN.md): steps and approvals for moving work into AVD
- [docs/progress_notes_extract.md](docs/progress_notes_extract.md): design and findings for the extractor
- [docs/HANDOFF_CONTEXT.md](docs/HANDOFF_CONTEXT.md): context summary for resuming work