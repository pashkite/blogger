# E2E Test Suite Ready

## Test Runner
- Command: `python3 tests/e2e/run_e2e.py --tier all` (supports `--tier 1|2|3|4|all`, `--list`, `--self-test`, `--target-dir <path>`, `--filter <substr>`)
- Expected: all 162 tests pass with exit code 0

## Verification Summary (E2E Track Iteration 2 Gate — PASS)
- `iter2_auditor`: **CLEAN** (`.agents/teamwork/sub_orch_e2e/iter2_auditor/handoff.md`)
- `iter2_reviewer_1`: **APPROVE** — 162/162 PASS in `--self-test --tier all` (`66.69s`) (`.agents/teamwork/sub_orch_e2e/iter2_reviewer_1/handoff.md`)
- `iter2_reviewer_2`: **APPROVE** — 18/18 targeted PASS + 5/5 mobile/clip edge cases (`.agents/teamwork/sub_orch_e2e/iter2_reviewer_2/handoff.md`)
- `iter2_challenger_1`: **CONFIRMED** — Probes 5a/5b/5c + XSS/Neon regressions verified (`.agents/teamwork/sub_orch_e2e/iter2_challenger_1/handoff.md`)
- `iter2_challenger_2`: **CONFIRMED** — Multi-page mobile overflow & UI regression probes verified (`.agents/teamwork/sub_orch_e2e/iter2_challenger_2/handoff.md`)

## Coverage Summary
| Tier | Count | Description |
|------|------:|-------------|
| 1. Feature Coverage | 72 | >=5 tests per feature across F1–F14 |
| 2. Boundary & Corner | 72 | >=5 boundary, security (XSS), non-neon, & edge-case tests per feature across F1–F14 |
| 3. Cross-Feature | 10 | Pairwise cross-feature combinations (dark mode, 3D, search, study, post, reduced-motion, nav) |
| 4. Real-World Application | 8 | End-to-end user journeys (reader, learner, subscriber, mobile, a11y, deployment, visual geometry) |
| **Total** | **162** | **All 14 features (F1–F14) covered** |

## Feature Checklist
| Feature | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---------|:------:|:------:|:------:|:------:|
| F1 — Valid Blogger XML v3/v2 & Build Pipeline | 5+ | 5+ | ✓ | ✓ |
| F2 — Scope-Correct SEO & SSR Architecture | 5+ | 5+ | ✓ | ✓ |
| F3 — Non-Neon Editorial Light & Dark Theme | 5+ | 5+ | ✓ | ✓ |
| F4 — Sticky Header, Nav & Search Popover | 5+ | 5+ | ✓ | ✓ |
| F5 — Hero Banner with 3D Architectural Stage | 5+ | 5+ | ✓ | ✓ |
| F6 — 2-Column Layout & Sidebar Widgets (10 UI Fixes) | 5+ | 5+ | ✓ | ✓ |
| F7 — Study Space (`공부`) & 3D Flashcards | 5+ | 5+ | ✓ | ✓ |
| F8 — 3D Card Tilt, Matte Sheen & Scroll Reveals | 5+ | 5+ | ✓ | ✓ |
| F9 — Single Post View & Reader Utilities | 5+ | 5+ | ✓ | ✓ |
| F10 — RSS / Subscribe & Static Pages (`/p/...`) | 5+ | 5+ | ✓ | ✓ |
| F11 — Hardened DOMParser Allowlist Sanitizer | 5+ | 5+ | ✓ | ✓ |
| F12 — Paginated Blogger Feed API Client | 5+ | 5+ | ✓ | ✓ |
| F13 — Native Blogger Comments (No Cross-Origin Hack) | 5+ | 5+ | ✓ | ✓ |
| F14 — Responsive Layout & Motion Accessibility | 5+ | 5+ | ✓ | ✓ |
