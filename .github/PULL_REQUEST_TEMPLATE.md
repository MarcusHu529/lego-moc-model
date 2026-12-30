## Linked RFC / Ticket
- RFC: `docs/rfcs/RFC-00X-*.md` (Status: Approved)
- Ticket: `PR #N` — one-line goal

## Summary (Target: 200–400 effective LoC)
- Key changes:
- Out of scope:
- Diff stat: `git diff --stat main...HEAD`

## Edge Cases & Rollback
- Edge cases covered:
- Rollback plan:

## Local Verification & CI
- [ ] `ruff check .` passed
- [ ] `ruff format --check .` passed
- [ ] `pytest` passed (attach summary)
- [ ] ML Eval Gate report added under `eval/reports/` (if data/training/decoding changed)

## Independent Code Review (Context-Isolated)
- [ ] Reviewed in a fresh session via `code-review-skill` using only the approved RFC + `git diff main...HEAD`
- [ ] All 🔴 `[blocking]` resolved; all 🟡 `[important]` resolved or explicitly waived
