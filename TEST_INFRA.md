# E2E Test Infrastructure & Methodology (`TEST_INFRA.md`)

## 1. Purpose & Scope
This document defines the requirement-driven, opaque-box End-to-End (E2E) test suite for the **`pashkite/blogger`** Blogger XML theme redesign ("PAshKite의 잡동사니" / `pashkite.blogspot.com`).

- **Test Target**:
  - Compiled Blogger Layouts v3 / Widget v2 XML theme: `/home/antigravity/pashkite/blogger/bloggerTheme`
  - Rendered local preview pages: `/home/antigravity/pashkite/blogger/preview/{home,study,post,rss}.html`
- **Design Principle**: Strictly **opaque-box** and **requirement-driven**, derived exclusively from:
  - `/home/antigravity/pashkite/blogger/.agents/teamwork/ORIGINAL_REQUEST.md`
  - `/home/antigravity/pashkite/blogger/PROJECT.md` (§ Feature Inventory F1–F14 & § Interface Contracts)
- **Non-Coupling**: Tests assert externally observable contracts (XML structure, DOM contracts, computed CSS/3D styles, non-neon color bounds, XSS neutralization, paginated feed behavior, interactive user journeys, layout geometry, and console error absence) without importing or coupling to `src/` internals.

---

## 2. Zero-Install Local Tooling Stack
All verification runs offline using pre-installed system tools (zero `npm install` or `pip install` required):
- **Python 3.12**: `xml.etree.ElementTree`, `http.server`, `socketserver`, `threading`, `json`, `re`, `argparse`, `unittest` / custom structured runner
- **Playwright (`playwright.sync_api` 1.65.2)**: Headless Chromium via `/opt/ms-playwright` (verified CSS 3D `matrix3d` / `preserve-3d` and WebGL support)
- **Pillow (`PIL` 13.0.0)**: Image / visual geometry & pixel sampling helpers where needed

---

## 3. Runner Interface & CLI Contract
Entry point: `/home/antigravity/pashkite/blogger/tests/e2e/run_e2e.py`

### Standard Commands
```bash
# Run all 4 tiers against real project artifacts (bloggerTheme + preview/)
python3 tests/e2e/run_e2e.py --tier all

# Run individual tiers sequentially (used in Final Milestone)
python3 tests/e2e/run_e2e.py --tier 1
python3 tests/e2e/run_e2e.py --tier 2
python3 tests/e2e/run_e2e.py --tier 3
python3 tests/e2e/run_e2e.py --tier 4

# List all registered test cases grouped by tier & feature
python3 tests/e2e/run_e2e.py --list

# Self-test the E2E suite against built-in compliant mock fixtures (for progressive verification before M3 finishes)
python3 tests/e2e/run_e2e.py --self-test --tier all

# Optional: point to custom target root (e.g., temporary mutated copy for Challenger fault-injection tests)
python3 tests/e2e/run_e2e.py --target-dir /tmp/mutated_copy --tier 1
```

### Exit Codes & Reporting
- **Exit 0**: Every executed test in the requested tier(s) passed.
- **Exit non-zero (1)**: One or more tests failed, errored, or required target artifacts were missing.
- **Output**: Clear per-test `PASS` / `FAIL` / `ERROR` status with tier/feature tags, failure assertion details, and a summary table.

---

## 4. 4-Tier Testing Methodology

### Tier 1 — Feature Coverage (>= 5 tests per feature across F1–F14, >= 70 tests total)
Verifies every requirement in `PROJECT.md § Feature Inventory`:
- **F1 (Valid Blogger XML v3/v2 & Build Pipeline)**: `ET.parse('bloggerTheme')`, XHTML/Blogger namespaces (`xmlns`, `xmlns:b`, `xmlns:data`, `xmlns:expr`), `b:css='false'`, `b:js` not disabled (`b:js='false'` absent), single `<b:skin>`, `<b:template-skin>`, unique `<b:section>`/`<b:widget>` IDs, required widgets (`Header1`, `Blog1` locked, `PopularPosts1`, `Label1`, `BlogArchive1`, nav widget).
- **F2 (Scope-Correct SEO & SSR Architecture)**: Zero `data:post.*` references inside `<head>`, `all-head-content` / `data:view.*` meta tags, SSR `<article>` markup inside `Blog1`, `.jsonEscaped` or `postMetadataJSON` `BlogPosting` JSON-LD inside `Blog1`, `WebSite` JSON-LD.
- **F3 (Non-Neon Editorial Light & Dark Theme)**: Initial light theme & `[data-theme-toggle]` switching `html[data-theme]`, `localStorage['pk-theme']` persistence across reload, `#metaThemeColor` sync, `window.PKTheme.setTheme`, non-neon light & dark palette verification.
- **F4 (Sticky Header, Nav & Search Popover)**: Sticky `.site-header`, brand `PAshKite의 잡동사니`, nav links (`home`, `study`, `all`, `rss`), accurate `.is-active` matching (e.g., `rss` / `/p/` does NOT highlight `home`), search popover open via button / `/` / `⌘K`, live search results with `.title-hl` highlighting.
- **F5 (Hero Banner with 3D Architectural Stage)**: `.hero-section` 50/50 split with `.hero-copy` and populated `.hero-stage`, `perspective`, `.hero-scene` with `transform-style: preserve-3d`, >=3 `.hero-layer[data-depth]` planes at distinct `translateZ` / `matrix3d` transforms, CTAs functional.
- **F6 (2-Column Layout & Sidebar Widgets — 10 UI Fixes)**: `.page-shell` 2-column `main.main-column` + `aside.sidebar-column`, `주요 카테고리` >=2 cards, deduplicated `주목할 만한 글` vs `최신 글`, sidebar `블로그 소개`, expandable `카테고리` tree, non-empty `인기 글`, clean `월별 글 목록` count badges.
- **F7 (Study Space & 3D Flashcards)**: `.study-filter-bar` inside `main.main-column` (not above sidebar), category filter updates visible cards, leaf tag pills (`JLPT N5`, `문법`, etc.) via `parseHierarchicalLabel`, dates & aspect-safe thumbnails, 3D flashcards (`.flashcard-scene`, `button.flashcard-inner`, `aria-pressed`, `.is-flipped` `rotateY(180deg)`, `backface-visibility: hidden`).
- **F8 (3D Card Tilt, Matte Sheen & Scroll Reveals)**: `[data-tilt]` cards present with `.card-sheen`, desktop pointermove produces non-identity 3D `matrix3d` tilt within clamped angle bounds (`±5–8deg`), `pointerleave` resets tilt, `html.motion-ready` + `[data-reveal]` elements become visible (`opacity: 1`).
- **F9 (Single Post View & Reader Utilities)**: `#readingProgress` updates on scroll, `#postToc` auto-generated from `h2`/`h3`, `.code-copy-btn` copies `<code>` text cleanly, `#lightbox` opens on post image click and closes, `#shareModal` opens/closes cleanly, unique `#relatedPosts` ID, keyboard `Enter`/`Space` card activation.
- **F10 (RSS / Subscribe & Static Pages)**: `preview/rss.html` renders static page content without redirecting to post list, unified pill button styling (consistent padding/border-radius across email & RSS CTAs), RSS URL input + copy action, Feedly subscribe link, correct active nav state.
- **F11 (Hardened DOMParser Allowlist Sanitizer)**: `window.PKTheme.sanitizeHtml` exists, preserves safe formatting tags (`p`, `strong`, `em`, `code`, `a` with `https:`), enforces `rel="noopener noreferrer nofollow"` on external links, strips `<script>` and `<style>`, static check confirms no regex-only `sanitizeCommentHtml` in `bloggerTheme`.
- **F12 (Paginated Blogger Feed API Client)**: `window.PKTheme.fetchAllFeedPosts` exists, requests `/feeds/posts/summary` with `alt=json`, `redirect=false`, `max-results=150`, `start-index=1`, loops across multiple pages using `openSearch$totalResults`, caches in `sessionStorage`, static check confirms no single-shot `max-results=500`.
- **F13 (Native Blogger Comments)**: `#comments` native container present in `bloggerTheme` & `preview/post.html`, Blogger comment includables present in `Blog1`, zero `contentDocument` or `applyCommentFrameStyles` cross-origin iframe hacks in `bloggerTheme` or preview JS.
- **F14 (Responsive Layout & Motion Accessibility)**: Desktop (`1280×800`), tablet (`768×1024`), mobile (`375×812`) viewports render cleanly with zero horizontal overflow, `@media (prefers-reduced-motion: reduce)` CSS rules present, reduced-motion mode keeps `[data-reveal]` visible (`opacity: 1`) and disables 3D tilts/flips.

### Tier 2 — Boundary, Security & Corner Cases (>= 5 tests per feature across F1–F14, >= 70 tests total)
- **XSS Security Matrix**: `<img src=x onerror=alert(1)>`, `<svg/onload=alert(1)>`, `<a href="javascript:alert(1)">`, `data:text/html;base64,...`, `<iframe>`, `<object>`, `<embed>`, `<form>`, `style="background:url(javascript:...)"`, nested/malformed `<scr<script>ipt>` tags — zero executable vectors survive `sanitizeHtml`.
- **Non-Neon Aesthetic Enforcement**: Parses `<b:skin>` CSS tokens and computed light/dark styles; rejects neon hexes (`#00ffff`, `#ff00ff`, `#00ff00`, `#00cec9`, `#ff00aa`, etc.) and high-saturation neon `box-shadow` glows (`rgba` with high chroma + large blur).
- **Feed Pagination Edge Cases**: 0 posts (`feed.entry` undefined), exact 150 posts (1 page), 320 posts (3 pages: `start-index=1, 151, 301`), duplicate post IDs deduplicated, HTTP 500 / network error graceful rejection/fallback.
- **Label Parsing & Overflow Edge Cases**: Deeply nested (`a-b-c-d`), single-segment (`블로그`), empty/whitespace, special characters, overflow `+N` badge ensuring `.tag-list` single-line height.
- **Post & Interaction Corner Cases**: Lightbox close via `.lightbox-close` button, backdrop click, AND `Escape` key; Code copy excludes `"COPY"` button text; Cached image (`img.complete === true`) has `opacity: 1`; Coarse-pointer/touch device disables sticky 3D tilt; `prefers-reduced-motion: reduce` disables 3D transforms without hiding content; Responsive viewports (`1280×800`, `768×1024`, `375×812`) have `scrollWidth <= clientWidth`.

### Tier 3 — Cross-Feature Combinations (Pairwise Coverage)
- Dark mode + Hero 3D stage + Card 3D tilt + Non-neon computed style check.
- Search popover (`/` & `⌘K`) + Korean query + `.title-hl` highlight + keyboard navigation.
- Study Space category filter + leaf tags + 3D flashcard flip (click + keyboard) + sidebar top alignment.
- Single Post view + TOC scroll + reading progress + code copy + lightbox (open/close) + share modal.
- `prefers-reduced-motion: reduce` + Dark mode + Mobile viewport (`375×812`) across pages.
- Theme persistence across navigation (`home` → `study` → `post` → `rss`) + active nav states.

### Tier 4 — Real-World Application Scenarios (>= 7 End-to-End User Journeys)
1. **Reader Journey**: Home → Search popover (Korean query) → Post → TOC & Reading Progress → Code Copy → Lightbox open/close → Share modal → Native Comments container.
2. **Learner Journey**: Home → Hero CTA → Study Space → Filter `일본어` / `JLPT N5` → Flip 3D Flashcards (click & keyboard) → Toggle Dark Mode & verify persistence.
3. **Subscriber Journey**: Home → RSS Subscribe Page → Verify `홈` is NOT active → Verify unified pill button styling (`이메일로 새 글 받기` vs `주소 복사` / `Feedly`) → Copy RSS URL.
4. **Mobile Reader Journey (`375×812`)**: Navigate Home, Study, Post, RSS with zero horizontal overflow, touch-safe cards (no stuck 3D tilt), and accessible navigation.
5. **Accessibility & Reduced-Motion Journey**: `prefers-reduced-motion: reduce` + keyboard-only (`Tab`, `Enter`, `Space`, `Escape`) navigation across cards, search, flashcards, and lightbox with all content visible (`opacity: 1`).
6. **Blogger Deployment Readiness Journey**: `ET.parse('bloggerTheme')` + static Blogger v3 lint (namespaces, widgets, no `data:post.` in `<head>`, no `contentDocument`, no duplicate IDs/functions) + JSON-LD extraction & `json.loads()` validation + zero console/page errors across all 4 preview pages.
7. **Visual Regression & Layout Geometry Journey**: Bounding-box verification confirming Hero right-half `.hero-stage` is populated, `.study-filter-bar` stays inside `main.main-column` (does not push `aside.sidebar-column` down), `.tag-list` pills stay single-line height, `인기 글` is non-empty, and `주요 카테고리` has >= 2 cards.

---

## 5. Module Layout under `tests/e2e/`
```
tests/e2e/
├── run_e2e.py                  # CLI runner (--tier 1|2|3|4|all, --list, --self-test, --target-dir)
├── harness.py                  # Local http.server, Playwright browser/context helpers, XML/CSS/color utilities
├── mock_fixtures.py            # Self-contained compliant mock bloggerTheme + preview/*.html for --self-test
├── test_tier1_features.py      # Tier 1: >=5 tests per feature (F1–F14)
├── test_tier2_boundaries.py    # Tier 2: >=5 boundary/security/corner tests per feature (F1–F14)
├── test_tier3_combinations.py  # Tier 3: Cross-feature pairwise combinations
└── test_tier4_journeys.py      # Tier 4: >=7 real-world end-to-end user journeys
```
