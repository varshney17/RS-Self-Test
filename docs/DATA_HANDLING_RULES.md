# Data Handling Rules

| | |
|---|---|
| **Author** | Lakshya |
| **Date** | 03 Dec 2026 |
| **Source** | Management "Always and never" rules slide, received 03 Dec 2026 (internal) |

## Always
1. Sign in to AVD before any Growth Ortho work.
2. Open EMR, Azure and Git only inside AVD.
3. Clone, commit and push code only inside AVD.
4. Run every query and analysis inside AVD.
5. Keep all data and outputs inside AVD.
6. Lock or sign out of AVD when you step away.

## Never
1. Access EMR, Azure or Git from a local machine.
2. Keep repos, extracts or client files on a laptop.
3. Download, copy out, email or screenshot data.
4. Use USB, personal drives or public AI tools.
5. Share your login, MFA or AVD session.
6. Install or change anything without approval.

## What this means for this repo
- Only code and documentation are committed. Nothing derived from a real note (text, file names containing MR numbers, counts per patient, screenshots) goes into the repo, an issue, a commit message or a chat.
- Test logic with invented (synthetic) notes. Run on real notes only inside AVD.
- Installing a library (for example `pdfplumber`) needs approval first.

## Before every commit
- [ ] Only `.py` and `.md` files are staged (`git status`).
- [ ] No file names, names, DOBs, MR numbers or note text appear in the code, comments or docs.
- [ ] Working inside AVD.