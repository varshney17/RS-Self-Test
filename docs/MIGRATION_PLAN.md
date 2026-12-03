# Migration Plan: move work into AVD

| | |
|---|---|
| **Author** | Lakshya |
| **Date** | 03 Dec 2026 |
| **Status** | Draft. No step starts without manager or IT approval. |
| **Source of rules** | [DATA_HANDLING_RULES.md](DATA_HANDLING_RULES.md) |

## Goal
Everything for this work (code, PDFs, extracts, spreadsheets, documents) ends up inside AVD, and nothing client-related remains on a laptop, in personal OneDrive, or in a personal GitHub repo.

## Principles
1. Inventory first, move later. Nothing is moved, copied, renamed or deleted until the manager or IT approves the method.
2. Use only the transfer method they approve. No USB, personal drive, email or screenshots.
3. Inventory output lists counts and sizes, never file names.

## Steps
| # | Step | Owner | Done |
|---|---|---|---|
| 0 | Tell the manager what is on the laptop and OneDrive, and ask for the approved cleanup and transfer method | Lakshya | [ ] |
| 1 | Run `tools/folder_inventory.py` on each location below (counts only) and fill the table | Lakshya | [ ] |
| 2 | Manager or IT decides per location: move to AVD, delete, or keep | Manager / IT | [ ] |
| 3 | Move what is approved, using the approved method | Lakshya / IT | [ ] |
| 4 | Verify in AVD: same file counts and sizes as the inventory | Lakshya | [ ] |
| 5 | Delete the originals as instructed, and get confirmation | Lakshya / IT | [ ] |
| 6 | Review the existing GitHub repo (single commit): confirm it holds no data or client names, then follow the manager's decision on its future | Lakshya / Manager | [ ] |
| 7 | Update these documents | Lakshya | [ ] |

## Location inventory (fill from step 1)
| Location | Content type | Files | Size | Client data? | Decision | Approved by / date | Done |
|---|---|---|---|---|---|---|---|
| Laptop: repo folder (RS-Self-Test) | Code, docs | | | | | | |
| Laptop: progress-note PDF folder | Client PDFs | | | Yes | | | |
| Laptop: extracted output folder | JSON and CSV extracts | | | Yes | | | |
| Laptop: manual truth sheet (Excel) | Content typed from real notes | | | Yes | | | |
| OneDrive: documents folder(s) | Documents | | | | | | |
| GitHub: RS-Self-Test (1 commit) | Code | | | | | | |
| Databricks: cloned notebook | Code | | | | | | |
| AVD: target folders | | | | | | | |

## Open questions for the manager
- Which transfer method is approved for moving files into AVD?
- Is it permitted to use public AI tools for code-only help with invented data?
- What happens to the existing GitHub repo?