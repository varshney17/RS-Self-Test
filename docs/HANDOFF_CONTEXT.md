# Handoff context (no client or patient data)

| | |
|---|---|
| **Author** | Lakshya |
| **Date** | 03 Dec 2026 |
| **Use** | Paste into a fresh chat or share with a colleague to resume without re-explaining |

## Background
Lakshya has a software, AI and backend background and recently joined healthcare revenue cycle management (RCM). The current work is Revenue Shield for Growth Ortho: extracting data from progress notes (and later superbills) to compare against billing.

## Done so far
- Reviewed a Databricks ingest notebook: reads PDFs, extracts text, writes one row per PDF to a table. It stores raw text only and does not extract CPT or ICD codes.
- Wrote and ran a local extractor on 6 sample notes: 6 ok, 0 empty, 0 failed.
- Compared a hand-made truth sheet with the PDF headings. Differences are naming (HPI vs HISTORY OF PRESENT ILLNESS) and a derived field (BODY_PART). Details in `progress_notes_extract.md`.

## Rules (management, 03 Dec 2026)
All work, data and outputs stay inside AVD. No laptop copies, no copying data out, no public AI tools with data, no installs without approval. See `DATA_HANDLING_RULES.md`.

## Open items
1. Report the earlier local processing to the manager and follow their cleanup instructions.
2. Get approval on the transfer method into AVD (`MIGRATION_PLAN.md`).
3. Ask whether public AI tools may be used for code-only help with invented data.
4. Decide what happens to the existing GitHub repo (one commit).
5. Then build Step 3 (section split) on invented notes, and run on real notes only inside AVD.

## Rules for any assistant chat
Share code and invented examples only. Never share real names, DOBs, MR numbers, file names with MR numbers, note text, screenshots or outputs from real files.