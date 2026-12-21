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
- `[ ]` Figures meet DPI, format, width, and count limits; tables formatted cleanly
- `[ ]` `numeric_consistency.py` passed (`hard failures: 0`, `0` warnings; incl. `.bib` corporate-author hygiene & `ESM.md` leftovers) & diff vs backup checked
- `[ ]` `submission_qa.py` passed (`failures: 0`: `.docx` / blinded `.docx` / `.bbl` / `.pdf` / `.zip` — zero stray `\`, `$`, `**`, backticks, dropped metric stars like `LSA*`, split corporate authors, author leaks, or corrupt archives)
- `[ ]` Cross-model full-bundle review completed (`build_review_bundle.py` + `CROSS_MODEL_PROMPT.md` + PNG figures on a second model family)

## Submission Materials (`submission/package/`)
- `[ ]` `cover_letter.md` (with non-OA free-route reminder if hybrid)
- `[ ]` `title_page.md` (`TODO_USER` fields filled by author)
- `[ ]` `highlights.md` (character counts verified programmatically)
- `[ ]` `declarations.md` (CRediT, COI, Funding, Ethics, Data Availability, AI Disclosure)
- `[ ]` `graphical_abstract_brief.md` (if required/recommended)
- `[ ]` `suggested_reviewers.md` (filled with real reviewers by author — never AI-invented)
- `[ ]` Target journal portal guidelines cross-checked one final time before clicking Submit
