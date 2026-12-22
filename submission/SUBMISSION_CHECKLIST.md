# Submission Package Checklist

- **Target Journal**:
- **Free / No-APC Route Verified**: `[ ]`
- **Backup Created (`submission/backup_pre_format/`)**: `[ ]`

## Manuscript Formatting
- `[ ]` File format matches official guide (LaTeX `.cls/.bst` or Word `.docx`)
- `[ ]` Abstract structure & word count verified programmatically
- `[ ]` Keywords count verified
- `[ ]` Total word/page count & reference count within limit
- `[ ]` Reference style matches journal requirement (abbreviations, DOIs if required)
- `[ ]` Line numbering / double-spacing applied (if required)
- `[ ]` Blinded copy prepared with identifiers removed (if double-blind)
- `[ ]` Figures meet DPI, format, width, and count limits (`check_figure.py --strict`); tables formatted cleanly
- `[ ]` `manuscript-typesetting-qa` passed on main manuscript **and** every companion `.docx`/`.pdf` deliverable (Cover Letter, Title Page, Highlights, Declarations, Rebuttal, ESM)

## Submission Materials (`submission/package/`) — Same Skill Rigor as Main Text
- `[ ]` `cover_letter.md` (title, numbers, conditional caveats `P3`, and hybrid non-OA reminder synced; passed `evidence-calibrated-writing` + `academic-humanizer-gate`)
- `[ ]` `title_page.md` (title matches `main.tex` verbatim; figure/table/ref/word counts computed programmatically; `TODO_USER` fields filled)
- `[ ]` `highlights.md` (bullet count & char limits verified by `submission_qa.py`; restrained verbs + boundary/caveat parity `P3`)
- `[ ]` `declarations.md` (CRediT, COI, Funding, Ethics, Data Availability, AI Disclosure synced with `logs/writing_log.md`)
- `[ ]` `graphical_abstract_brief.md` (if required/recommended; no fake data curves; labels audited for parity & restraint)
- `[ ]` `suggested_reviewers.md` (filled with real reviewers by author — never AI-invented)
- `[ ]` `response_to_reviewers.md` (if revision submission; restrained non-sycophantic tone; verbatim revised quotes match `manuscript/`)

## Full-Package Parity & Independent Quality Gates
- `[ ]` `numeric_consistency.py --root . [--strict-user-todos]` passed (`hard failures: 0`, `0` submission/ESM prose or numeric warnings) & diff vs backup checked
- `[ ]` `submission_qa.py --root . [--strict-user-todos] [--forbid-terms "..."] [--highlights-max-chars N]` passed (`failures: 0`: `.md`, `.docx`, blinded copies, `.bbl`, `.pdf`, `.zip` — zero hype/AI-tell hits, title/count/numeric parity, zero dropped stars/split corporate authors/blinded leaks)
- `[ ]` Isolated `red-team-reviewer` **submission-package audit** completed (`reviews/submission_review.md`: `Fatal = 0`, `Major = 0`)
- `[ ]` Cross-model full-bundle review completed (`build_review_bundle.py` + `CROSS_MODEL_PROMPT.md` + PNG figures on a second model family)
- `[ ]` Target journal portal guidelines cross-checked one final time before clicking Submit
