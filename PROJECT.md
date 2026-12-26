# Project: pashkite/blogger — Blogger XML Theme Redesign

## Overview
Complete SSR-first Blogger Layouts v3 / Widget v2 XML theme redesign for **"PAshKite의 잡동사니"** (`pashkite.blogspot.com`), delivering a visually striking yet clean editorial aesthetic with tasteful, non-neon 3D animations, fixing all prior SEO, XSS, JavaScript, and UI/screenshot defects, and verified end-to-end with automated XML, security, functional, and Playwright headless-Chromium 3D/visual tests.

## Architecture
- **SSR-First + Progressive Enhancement**: Blogger `<b:widget type='Blog' id='Blog1'>` renders full semantic HTML (`<article>`, headings, metadata, links, post body, pagination, native threaded comments, and `.jsonEscaped` `BlogPosting` JSON-LD) so crawlers and no-JS visitors receive complete content. Client-side JS progressively enhances 3D interactions, search popover, hierarchical category filtering, Study Space flashcards, paginated feed indexing, TOC, code copy, lightbox, and theme switching.
- **Modular Source → Single Compiled Blogger XML**: Modular source files under `src/` are compiled by a zero-dependency Python 3.12 build script (`scripts/build.py`) into the single ready-to-paste Blogger XML theme at `/home/antigravity/pashkite/blogger/bloggerTheme`, validated for XML well-formedness and Blogger v3 rules, and rendered into static local preview HTML pages (`preview/`) for real-browser Playwright testing.
- **Design: 다꾸 노트 (scrapbook)** — supersedes the earlier editorial/3D-hero design:
  - Grid-paper canvas; posts are photos pasted with masking tape at small angles. Angles use the CSS `rotate` property because `transform` belongs to the pointer tilt in `motion3d.js`.
  - Handwriting (Gaegu + Yomogi for kana) for titles and labels; IBM Plex Sans KR/JP for post bodies.
  - Home: cover phrase (no blog name), label stickers, collage, one flashcard of the day. Other pages show only the menu row. The blog name stays in `<title>`, JSON-LD, the 블로그 소개 note and the footer.
  - Sidebar widgets are notes below the content, not a side column. A post without an image becomes a yellow memo.
  - Light is pale-blue paper, dark is a navy notebook. No neon glows. `prefers-reduced-motion` disables tilt and flips.
- **Two themes, one template** (`SKINS` in `scripts/build.py`): `bloggerTheme` is 다꾸 노트, `bloggerThemeSubway` is 전철 노선도 (`src/styles/subway.css`, `src/scripts/subway.js`, previews in `preview/subway/`). `<!-- skin:note -->` / `<!-- skin:subway -->` blocks in `src/template.xml` belong to one theme only.
- **전철 노선도**: `subway.js` groups the home posts into lines by the first label (second level if present: `공부-일본어-JLPT N5` → 일본어선). Without JS the posts stay on one line.
- **Head tags are printed once**: the theme does not include `all-head-content` (it repeats description/OG tags) and writes canonical, favicon and feed links itself. Blogger prints `·` as `&#183;` in text nodes, so fixed JSON-LD text uses `\u00b7` and `cleanStructuredData()` in `core.js` decodes the dynamic fields. Covered by `tests/e2e/test_seo_head.py`.
- **No RSS or subscription links** in either theme. `preview/rss.html` only checks how an existing static page renders.
- **Single source for shared markup**: `scripts/build.py` copies the `<!-- stickers -->` and `<!-- flashcards -->` blocks of `src/template.xml` into the previews.

> F5 (3D hero) and the two-column part of F6 in the inventory and contracts below are historical; the current behaviour is what the F5/F6 tests describe.

## Code Layout
```
/home/antigravity/pashkite/blogger/
├── bloggerTheme                  # Compiled, XML-valid Blogger Layouts v3 theme (final deliverable)
├── PROJECT.md                    # Global project index (this file)
├── TEST_INFRA.md                 # E2E test infrastructure & methodology (E2E Track)
├── TEST_READY.md                 # E2E completion signal & coverage summary (E2E Track)
├── scripts/
│   └── build.py                  # Zero-dep Python 3.12 compiler + XML/static validator + preview generator
├── src/
│   ├── template.xml              # Blogger v3/v2 XML skeleton, <head> SEO, widgets, SSR Blog1, comments
│   ├── styles/
│   │   ├── tokens.css            # Light/Dark non-neon design tokens, typography, unified button tokens
│   │   ├── layout.css            # Header, Hero 50/50, 2-col sidebar, Bento/Grid, Study, Post, RSS, responsive
│   │   └── motion3d.css          # CSS 3D Hero stage, card tilt/sheen, 3D flashcards, scroll reveal, reduced-motion
│   └── scripts/
│       ├── core.js               # Theme toggle, nav/active-link, search popover, DOMParser sanitizer, paginated feed API, label tree, fallbacks
│       ├── motion3d.js           # rAF 3D tilt, Hero parallax, Study flashcard flip, IntersectionObserver scroll reveal
│       └── post.js               # Reading progress, TOC, code copy, lightbox, cached-img fade, share modal, RSS copy, keyboard a11y
├── preview/                      # Generated local HTML preview pages for Playwright & browser testing
│   ├── home.html
│   ├── study.html
│   ├── post.html
│   └── rss.html
├── tests/
│   └── e2e/                      # Requirement-driven opaque-box E2E suite (Python 3.12 + Playwright)
│       ├── run_e2e.py            # Single command E2E runner (exit 0 on pass)
│       └── ...                   # Tier 1–4 test modules (+ Tier 5 adversarial tests in Final Milestone)
└── theme-guide/                  # Existing reference screenshots of pashkite.blogspot.com
```

## Feature Inventory
Every Survey feature is assigned a milestone (none unassigned).

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F1 | Valid Blogger XML v3/v2 & Build Pipeline | Well-formed XML, namespaces, `b:css='false'`, `b:js` enabled, single `<b:skin>`, `<b:template-skin>`, real sections/widgets (`Header1`, `PageList1`, `Blog1`, `Profile1`/About, `Label1`, `PopularPosts1`, `BlogArchive1`), `scripts/build.py` → `bloggerTheme`, `bloggerThemeSubway` + previews | M1 | survey_1, survey_3 |
| F2 | Scope-Correct SEO & SSR Architecture | `<head>` uses only `data:view.*`/`data:blog.*` + `all-head-content` (zero `data:post.*` in `<head>`); `Blog1` renders real SSR `<article>` HTML for home/label/search/post/static pages + `.jsonEscaped` `BlogPosting` JSON-LD & `WebSite` JSON-LD | M1 | survey_1, survey_3 |
| F3 | Non-Neon Editorial Light & Dark Theme | Alabaster Light & Obsidian Dark palettes with mineral accents, neutral multi-layer elevation shadows, strictly zero neon glows, `localStorage` persistence, `#metaThemeColor` sync | M2, M3 | ORIGINAL_REQUEST, survey_2, survey_3 |
| F4 | Sticky Header, Nav & Search Popover | Brand `PAshKite의 잡동사니`, dropdowns (`공부`, `전체 글`), language selector, `학습 공간` pill, theme toggle, accurate active-nav matching (fixes `홈` stuck active on `/p/...`), popover search (`/` & `⌘K`, `.title-hl` highlighting) | M1, M2, M3 | survey_1, survey_2 |
| F5 | Hero Banner with 3D Architectural Stage | 50/50 split hero filling empty right ~55% with layered CSS 3D floating architectural glass/paper stage (`perspective`, `preserve-3d`, distinct `translateZ` depths, pointer parallax + subtle idle drift, off-screen pause) | M1, M2, M3 | ORIGINAL_REQUEST, survey_2, survey_3 |
| F6 | 2-Column Layout & Sidebar Widgets (10 UI Fixes) | ~70/30 layout keeping filter bars inside main column; dynamic `주요 카테고리` multi-card grid (not 1 card); deduplicated `주목할 만한 글` bento + `최신 글`; `블로그 소개`, expandable `카테고리` tree, `인기 글` graceful fallback (never empty), clean `월별 글 목록` count badges | M1, M2, M3 | ORIGINAL_REQUEST, survey_2 |
| F7 | Study Space (`공부`) & 3D Flashcards | Sub-category filter bar inside main column, concise leaf tag pills (`JLPT N5`, `문법`) + `+N` overflow (no 2-line wrapping), dates & aspect-safe thumbnails, interactive 3D flip flashcards (`rotateY(180deg)`, `backface-visibility: hidden`, click + keyboard) | M1, M2, M3 | survey_2, survey_3 |
| F8 | 3D Card Tilt, Matte Sheen & Scroll Reveals | `rAF`-throttled pointer-tracked 3D card tilt (`±5–6deg`) + subtle matte specular sheen (desktop fine-pointer only) + `.motion-ready` `IntersectionObserver` 3D scroll reveals | M2, M3 | ORIGINAL_REQUEST, survey_2, survey_3 |
| F9 | Single Post View & Reader Utilities | Reading progress bar, auto `h2/h3` TOC, accurate code copy (`<code>` only + code-copied toast), working lightbox close (button + backdrop + `Escape`), cached-image safe fade-in (`img.complete`), single clean Share modal (no duplicate functions), unique related-posts IDs, keyboard `Enter`/`Space` cards | M1, M2, M3 | survey_1 |
| F10 | RSS / Subscribe & Static Pages (`/p/...`) | Working Blogger `static_page` rendering (no broken redirect), unified button styling on `새 글 구독` (fixes `이메일로 새 글 받기` styling), RSS URL copy + Feedly button | M1, M2, M3 | ORIGINAL_REQUEST, survey_1, survey_2 |
| F11 | Hardened DOMParser Allowlist Sanitizer | Replace regex `sanitizeCommentHtml` with `DOMParser` allowlist sanitizer blocking `<script>`, `<style>`, `<iframe>`, `<svg>`, `on*`, and `javascript:`/`data:` URIs | M3 | ORIGINAL_REQUEST, survey_1, survey_3 |
| F12 | Paginated Blogger Feed API Client | Loop `/feeds/posts/summary?alt=json&redirect=false&max-results=150&start-index=N` using `openSearch$totalResults` (fixes `max-results=500` ceiling), empty-feed safe, ID dedup, `sessionStorage` TTL cache | M3 | ORIGINAL_REQUEST, survey_1, survey_3 |
| F13 | Native Blogger Comments (No Cross-Origin Hack) | Native Blogger threaded comments styled via outer container CSS only; zero `contentDocument` / `applyCommentFrameStyles` cross-origin iframe hacks | M1, M2, M3 | ORIGINAL_REQUEST, survey_1, survey_3 |
| F14 | Responsive Layout & Motion Accessibility | Responsive across `1280px` / `768px` / `375px`, WCAG AA contrast, strict `@media (prefers-reduced-motion: reduce)` disabling all 3D tilts/parallax/flips while keeping content visible (`opacity: 1`) | M2, M3 | survey_2, survey_3 |

## Milestones

| # | Name | Scope | Dependencies | Status | Sub-Orchestrator Conv ID |
|---|------|-------|--------------|--------|--------------------------|
| M1 | Build Pipeline, Blogger XML Foundation & Preview Harness | `scripts/build.py`, `src/template.xml`, initial `src/styles/*.css` & `src/scripts/*.js`, compiled `bloggerTheme`, `preview/{home,study,post,rss}.html` | none | DONE (Iter 4 Gate PASS 5/5; 149/162 baseline E2E) | ae846384f74c900dc7490f72f90e44ac |
| M2 | Visual Design System, Layout & 3D Styles (+ Template/Preview Structural Fixes) | `src/styles/tokens.css`, `src/styles/layout.css`, `src/styles/motion3d.css`, template/preview structural alignment (`src/template.xml`, `scripts/build.py`) + rebuild `bloggerTheme` & `preview/` | M1 | DONE (Iter 2 Gate PASS 5/5; 158/162 E2E; 762/762 WCAG AA) | 4738de66e582a59a25a12e7eb9d75942 |
| M3 | Core JS, Security Sanitizer, Paginated Feed API, 3D Motion & Post Utilities | `src/scripts/core.js`, `src/scripts/motion3d.js`, `src/scripts/post.js` + rebuild `bloggerTheme` & `preview/` | M2 | DONE (Iter 2 Gate PASS 5/5; 162/162 E2E PASS) | 845152659cf1d8ea2064544f7fcda63b |
| E2E | E2E Testing Track (Opaque-Box Suite) | `TEST_INFRA.md`, `tests/e2e/run_e2e.py`, Tiers 1–4 test suite, `TEST_READY.md` | none (parallel with M1–M3) | DONE (162/162 self-test PASS, all 5 iter2 verifiers passed, `TEST_READY.md` published) | 5bcf32529d4c2e76ad36bf630316862f |
| M4 | Final Milestone: E2E Pass (Tiers 1–4) & Adversarial Hardening (Tier 5) | Phase 1: pass 100% E2E Tiers 1–4 sequentially; Phase 2: Tier 5 Challenger-initiated adversarial hardening + visual verification | M3, E2E (`TEST_READY.md`) | DONE (Phase 1 Iter 2 PASS 5/5, 162/162 E2E; Phase 2 Tier 5 Iter 1 PASS 5/5, 181/181 E2E, Whole-Project Auditor CLEAN, NO_GAPS_FOUND) | 38a0fdfad8ddb69f964d4efc4e47de49 |

## Interface Contracts

### `scripts/build.py` ↔ `src/*` ↔ `bloggerTheme` & `preview/*`
- **Command**: `python3 scripts/build.py` (exits 0 on success, non-zero on XML or static validation error).
- **Injection Markers in `src/template.xml`**:
  - `/*__INLINE_CSS__*/` inside `<b:skin><![CDATA[ ... ]]></b:skin>` → replaced by concatenated `src/styles/tokens.css` + `src/styles/layout.css` + `src/styles/motion3d.css`.
  - `/*__INLINE_JS__*/` inside `<script>//<![CDATA[ ... //]]></script>` → replaced by concatenated `src/scripts/core.js` + `src/scripts/motion3d.js` + `src/scripts/post.js`.
- **Static Checks Enforced by `scripts/build.py`**:
  1. `xml.etree.ElementTree.parse('bloggerTheme')` succeeds.
  2. No `]]>` inside injected CSS/JS blocks.
  3. Zero `data:post.` references inside `<head>...</head>`.
  4. Zero `contentDocument` / `applyCommentFrameStyles` cross-origin iframe hacks.
  5. Zero duplicate top-level `function <name>(` declarations in assembled JS.
  6. Zero duplicate static HTML `id='...'` attributes in `src/template.xml`.
- **Preview Output**: Generates standalone HTML files `preview/home.html`, `preview/study.html`, `preview/post.html`, `preview/rss.html` embedding the exact same CSS (`src/styles/*.css`) and JS (`src/scripts/*.js`) with realistic Korean mock data for `PAshKite의 잡동사니` (`pashkite.blogspot.com`), plus a mock `/feeds/posts/summary` fetch interceptor in preview mode so paginated feed & search/category features work offline in Playwright.

### `src/template.xml` ↔ `src/styles/*.css` ↔ `src/scripts/*.js` (DOM & Data Contract)
- **Root element**: `<html ... data-theme='light' data-page-type='home|study|post|page|search|archive'>`
- **Theme toggle**: `[data-theme-toggle]` button toggles `html[data-theme]` (`light` | `dark`), persists `localStorage['pk-theme']`, updates `<meta id='metaThemeColor' name='theme-color'/>`.
- **Header & Navigation**:
  - `.site-header` (sticky), `.nav-link[data-nav-key='home|study|all|rss']`, `.is-active` class matched strictly by route/pageType (never stuck on `home` for `/p/...`).
  - Search popover: `[data-search-toggle]`, `#searchPopover`, `#searchInput`, `#searchResults`, `.title-hl`.
- **Hero 3D Stage** (`preview/home.html` & Blogger homepage):
  - `.hero-section` (2-column grid: `.hero-copy` left, `.hero-stage` right).
  - `.hero-stage` (`perspective: 1200px`) → `.hero-scene` (`transform-style: preserve-3d`) → `.hero-layer[data-depth='...']` (3–4 architectural cards at distinct `translateZ`).
- **2-Column Layout**:
  - `.page-shell` (2-column grid: `main.main-column` + `aside.sidebar-column`).
  - Category/Study filter bar (`.study-filter-bar`) MUST live inside `main.main-column`, never spanning above `aside.sidebar-column`.
- **Cards, 3D Tilt & Scroll Reveal**:
  - `[data-tilt]` on interactive cards (`.post-card`, `.featured-card`, `.category-card`, `.study-card`) with `.card-sheen` overlay.
  - `[data-reveal]` elements transition only when `html.motion-ready` is set and `prefers-reduced-motion: no-preference`.
  - `.tag-list` renders concise leaf labels (splitting `공부-일본어-JLPT N5` → `JLPT N5`) with max visible chips + `.tag-overflow` (`+N`) so tags never wrap onto 2 lines.
- **Study Space 3D Flashcards**:
  - `.flashcard-grid` → `.flashcard-scene` (`perspective: 1000px`) → `button.flashcard-inner` (`transform-style: preserve-3d`, `aria-pressed="false|true"`, toggles `.is-flipped` on click/`Enter`/`Space`) → `.flashcard-face.flashcard-front` & `.flashcard-face.flashcard-back` (`backface-visibility: hidden`).
- **Single Post & Reader Utilities**:
  - `#readingProgress`, `#postToc`, `.post-body pre` (copy button `.code-copy-btn` copies `code.textContent` only), `#lightbox` (`.lightbox-close`, backdrop click, `Escape`), `#shareModal` (`[data-share-open]`, `[data-share-close]`), `#relatedPosts` (unique ID), `#comments` (native Blogger comment container).
- **Global JS Namespace (`window.PKTheme`)**:
  - Exposes pure testable helpers for E2E & unit verification:
    - `window.PKTheme.sanitizeHtml(html)` — DOMParser allowlist sanitizer
    - `window.PKTheme.parseHierarchicalLabel(label)` — returns `{ full, segments, leaf, parent }`
    - `window.PKTheme.fetchAllFeedPosts(options)` — paginated `/feeds/posts/summary` fetcher (`start-index`, `max-results=150`, `redirect=false`)
    - `window.PKTheme.setTheme(mode)` — switches `light`/`dark`
    - `window.PKTheme.version` — theme version string

### E2E Testing Track ↔ Implementation Track
- E2E tests are strictly opaque-box and requirement-driven (derived from `ORIGINAL_REQUEST.md` and `PROJECT.md § Feature Inventory` & `§ Interface Contracts`).
- Verification tools available locally (zero-install): Python 3.12 (`xml.etree.ElementTree`, `http.server`), `playwright.sync_api` 1.65.2 + `/opt/ms-playwright` headless Chromium (CSS 3D & WebGL verified), `PIL` (Pillow 13.0.0).
- Single E2E command: `python3 tests/e2e/run_e2e.py` (supports `--tier 1|2|3|4|all` for sequential Final Milestone execution).
