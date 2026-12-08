"""Self-contained, contract-compliant mock fixtures for `run_e2e.py --self-test`.

Derived strictly from PROJECT.md § Feature Inventory & § Interface Contracts.
Never touches /home/antigravity/pashkite/blogger/bloggerTheme or preview/.
"""

from __future__ import annotations

from pathlib import Path

MOCK_CSS = r"""
:root,
html[data-theme="light"] {
  --bg-canvas: #F7F6FC;
  --bg-surface: #FFFFFF;
  --bg-recessed: #EFECE6;
  --text-primary: #18181B;
  --text-secondary: #52525B;
  --border-hairline: rgba(24, 24, 27, 0.10);
  --accent-primary: #3730A3;
  --accent-primary-hover: #4338CA;
  --accent-warm: #B45309;
  --shadow-sm: 0 2px 8px rgba(24, 24, 27, 0.06);
  --shadow-md: 0 12px 28px -10px rgba(24, 24, 27, 0.12);
  color-scheme: light;
}

html[data-theme="dark"] {
  --bg-canvas: #0F111A;
  --bg-surface: #171A26;
  --bg-recessed: #1E2231;
  --text-primary: #F4F4F5;
  --text-secondary: #A1A1AA;
  --border-hairline: rgba(255, 255, 255, 0.08);
  --accent-primary: #818CF8;
  --accent-primary-hover: #A5B4FC;
  --accent-warm: #C8A96B;
  --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.30);
  --shadow-md: 0 16px 36px -12px rgba(0, 0, 0, 0.45);
  color-scheme: dark;
}

*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg-canvas);
  color: var(--text-primary);
  font-family: -apple-system, BlinkMacSystemFont, "Pretendard", "Noto Sans KR", sans-serif;
  line-height: 1.65;
  overflow-x: clip;
}
a { color: var(--accent-primary); text-decoration: none; }
a:hover { text-decoration: underline; }
img { max-width: 100%; height: auto; display: block; opacity: 1; transition: opacity 0.25s ease; }

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 20px;
}

/* Sticky Header */
.site-header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-sm);
}
.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 60px;
  flex-wrap: nowrap;
}
.brand-link {
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--text-primary);
  white-space: nowrap;
}
.main-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.nav-link {
  padding: 6px 12px;
  border-radius: 999px;
  color: var(--text-secondary);
  font-weight: 500;
  font-size: 0.92rem;
  white-space: nowrap;
}
.nav-link.is-active {
  background: var(--accent-primary);
  color: #FFFFFF;
}
html[data-theme="dark"] .nav-link.is-active {
  color: #0F111A;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 8px 12px;
  border-radius: 999px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-recessed);
  color: var(--text-primary);
  cursor: pointer;
  font-size: 0.88rem;
}

/* Search Popover */
#searchPopover {
  position: fixed;
  top: 68px;
  right: 20px;
  width: min(440px, calc(100vw - 32px));
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 16px;
  box-shadow: var(--shadow-md);
  padding: 16px;
  z-index: 200;
}
#searchPopover[hidden] { display: none; }
#searchInput {
  width: 100%;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-recessed);
  color: var(--text-primary);
  font-size: 0.95rem;
}
#searchResults {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 280px;
  overflow-y: auto;
}
.search-result-item {
  display: block;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-recessed);
  color: var(--text-primary);
}
.title-hl {
  background: rgba(180, 83, 9, 0.20);
  color: var(--accent-warm);
  border-radius: 4px;
  padding: 0 3px;
}

/* Hero 50/50 3D Architectural Stage */
.hero-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 32px;
  align-items: center;
  padding: 40px 0 32px;
}
.hero-copy h1 {
  margin: 0 0 12px;
  font-size: 2rem;
  line-height: 1.25;
}
.hero-copy p {
  margin: 0 0 20px;
  color: var(--text-secondary);
}
.hero-ctas {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.btn-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 18px;
  border-radius: 999px;
  border: 1px solid var(--border-hairline);
  background: var(--accent-primary);
  color: #FFFFFF;
  font-weight: 600;
  font-size: 0.92rem;
  cursor: pointer;
  line-height: 1.2;
}
html[data-theme="dark"] .btn-pill {
  color: #0F111A;
}
.btn-pill.btn-secondary {
  background: var(--bg-recessed);
  color: var(--text-primary);
}
.hero-stage {
  perspective: 1200px;
  min-height: 260px;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}
.hero-scene {
  position: relative;
  width: 100%;
  max-width: 440px;
  height: 240px;
  transform-style: preserve-3d;
  transition: transform 0.18s ease-out;
}
.hero-layer {
  position: absolute;
  inset: 16px;
  border-radius: 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-md);
  padding: 18px;
}
.hero-layer[data-depth="1"] {
  transform: translate3d(-18px, -12px, 16px);
  background: var(--bg-recessed);
}
.hero-layer[data-depth="2"] {
  transform: translate3d(0px, 0px, 42px);
}
.hero-layer[data-depth="3"] {
  transform: translate3d(18px, 14px, 68px);
  width: 72%;
  height: 58%;
  inset: auto 12px 12px auto;
}

/* 2-Column Page Shell */
.page-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 28px;
  align-items: start;
  padding: 24px 0 48px;
}
.main-column, .sidebar-column {
  min-width: 0;
}
.sidebar-column {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.widget-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 16px;
  padding: 18px;
  box-shadow: var(--shadow-sm);
}
.widget-card h3 {
  margin: 0 0 12px;
  font-size: 1rem;
}

/* Category Grid, Bento, Post Cards & 3D Tilt */
.section-block { margin-bottom: 32px; }
.section-block h2 { margin: 0 0 16px; font-size: 1.3rem; }
.category-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.card-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.category-card, .featured-card, .post-card, .study-card {
  position: relative;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 16px;
  padding: 18px;
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  transition: transform 0.2s ease, opacity 0.35s ease;
}
.card-sheen {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(circle at var(--sheen-x, 50%) var(--sheen-y, 50%), rgba(255, 255, 255, 0.14), transparent 60%);
  opacity: 0;
  transition: opacity 0.2s ease;
}
[data-tilt]:hover .card-sheen { opacity: 1; }

.study-thumb {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  border-radius: 10px;
  margin-bottom: 12px;
}
.card-meta {
  font-size: 0.82rem;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

/* Single-line Tag List + Overflow */
.tag-list {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: nowrap;
  overflow: hidden;
  margin-top: 10px;
}
.tag-pill, .tag-overflow {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--bg-recessed);
  color: var(--text-primary);
  font-size: 0.78rem;
  line-height: 1.3;
  white-space: nowrap;
  flex-shrink: 0;
}

/* Study Filter Bar (strictly inside main-column) */
.study-filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 20px;
  padding: 12px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  border-radius: 14px;
}
.filter-pill {
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-recessed);
  color: var(--text-primary);
  cursor: pointer;
  font-size: 0.86rem;
}
.filter-pill.is-active {
  background: var(--accent-primary);
  color: #FFFFFF;
}
html[data-theme="dark"] .filter-pill.is-active {
  color: #0F111A;
}

/* 3D Flashcards */
.flashcard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 28px;
}
.flashcard-scene {
  perspective: 1000px;
  height: 170px;
}
.flashcard-inner {
  position: relative;
  width: 100%;
  height: 100%;
  padding: 0;
  border: none;
  background: transparent;
  cursor: pointer;
  transform-style: preserve-3d;
  transition: transform 0.35s ease;
  text-align: left;
  color: var(--text-primary);
}
.flashcard-inner.is-flipped {
  transform: rotateY(180deg);
}
.flashcard-face {
  position: absolute;
  inset: 0;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 18px;
  border-radius: 16px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
  box-shadow: var(--shadow-sm);
}
.flashcard-back {
  transform: rotateY(180deg);
  background: var(--bg-recessed);
}

/* Sidebar Tree & Archive Badges */
.cat-tree-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 6px 8px;
  border: 1px solid var(--border-hairline);
  border-radius: 8px;
  background: var(--bg-recessed);
  color: var(--text-primary);
  cursor: pointer;
}
.cat-tree-children { list-style: none; padding-left: 14px; margin: 6px 0 0; }
.cat-tree-children[hidden] { display: none; }
.archive-list, .popular-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
.archive-item { display: flex; align-items: center; justify-content: space-between; }
.archive-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 26px;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--bg-recessed);
  color: var(--text-secondary);
  font-size: 0.78rem;
}

/* Single Post Utilities */
#readingProgress {
  position: fixed;
  top: 0;
  left: 0;
  height: 3px;
  width: 0%;
  background: var(--accent-primary);
  z-index: 300;
}
#postToc {
  padding: 14px;
  border-radius: 12px;
  background: var(--bg-recessed);
  margin-bottom: 20px;
}
#postToc ul { margin: 8px 0 0; padding-left: 18px; }
.post-body pre {
  position: relative;
  padding: 16px;
  border-radius: 12px;
  background: var(--bg-recessed);
  overflow-x: auto;
}
.code-copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  padding: 4px 10px;
  border-radius: 8px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
  color: var(--text-primary);
  cursor: pointer;
  font-size: 0.78rem;
}
#lightbox, #shareModal {
  position: fixed;
  inset: 0;
  background: rgba(15, 17, 26, 0.72);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 400;
  padding: 24px;
}
#lightbox[hidden], #shareModal[hidden] { display: none; }
.modal-card {
  background: var(--bg-surface);
  color: var(--text-primary);
  border-radius: 16px;
  padding: 24px;
  max-width: 480px;
  width: 100%;
  position: relative;
}
.lightbox-close {
  position: absolute;
  top: 16px;
  right: 16px;
  padding: 8px 14px;
  border-radius: 999px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-surface);
  color: var(--text-primary);
  cursor: pointer;
}
#comments {
  margin-top: 32px;
  padding: 20px;
  border-radius: 16px;
  background: var(--bg-surface);
  border: 1px solid var(--border-hairline);
}
.rss-input-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
  margin-top: 12px;
}
.rss-url-input {
  flex: 1 1 220px;
  min-width: 0;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid var(--border-hairline);
  background: var(--bg-recessed);
  color: var(--text-primary);
}
.rss-cta-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 14px;
}
.toast-msg {
  position: fixed;
  bottom: 20px;
  right: 20px;
  padding: 10px 16px;
  border-radius: 10px;
  background: var(--text-primary);
  color: var(--bg-canvas);
  z-index: 500;
}
.toast-msg[hidden] { display: none; }

/* Scroll reveal (progressive enhancement) */
html.motion-ready [data-reveal] {
  opacity: 0;
  transform: translateY(14px);
}
html.motion-ready [data-reveal].is-revealed {
  opacity: 1;
  transform: none;
}

/* Responsive */
@media (max-width: 960px) {
  .hero-section { grid-template-columns: 1fr; }
  .page-shell { grid-template-columns: 1fr; }
  .category-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
  .header-inner { gap: 8px; }
  .main-nav { display: none; }
  .category-grid, .card-grid, .flashcard-grid { grid-template-columns: 1fr; }
}

/* Strict Reduced Motion */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
    scroll-behavior: auto !important;
  }
  html.motion-ready [data-reveal] {
    opacity: 1 !important;
    transform: none !important;
  }
  [data-tilt], .hero-scene {
    transform: none !important;
  }
}
"""

MOCK_JS = r"""
(function () {
  'use strict';

  const THEME_KEY = 'pk-theme';
  const FEED_CACHE_KEY = 'pk-feed-cache-v1';
  const FEED_TTL_MS = 5 * 60 * 1000;
  const ALLOWED_TAGS = new Set([
    'p', 'br', 'strong', 'b', 'em', 'i', 'code', 'pre',
    'ul', 'ol', 'li', 'blockquote', 'a', 'span'
  ]);
  const DROP_WITH_CONTENT = new Set([
    'script', 'style', 'iframe', 'object', 'embed', 'svg', 'math',
    'form', 'input', 'button', 'textarea', 'select', 'base', 'meta', 'link', 'noscript', 'template'
  ]);

  const MOCK_FEED_ITEMS = [
    {
      id: 'tag:blogger.com,1999:blog-1.post-1',
      title: 'JLPT N5 일본어 기본 문법 정리',
      url: 'post.html',
      summary: '조사 와/가 차이와 기본 동사 활용을 정리한 학습 노트입니다.',
      labels: ['공부-일본어-JLPT N5', '공부-일본어-문법']
    },
    {
      id: 'tag:blogger.com,1999:blog-1.post-2',
      title: '네트워크 HTTP/3와 QUIC 핵심 요약',
      url: 'post.html',
      summary: '전송 계층 핸드셰이크와 HOL 블로킹 해소 원리를 살펴봅니다.',
      labels: ['공부-CS-네트워크']
    },
    {
      id: 'tag:blogger.com,1999:blog-1.post-3',
      title: '일본어 한자 읽기 패턴 입문',
      url: 'post.html',
      summary: '음독과 훈독을 구분하는 실전 암기 팁.',
      labels: ['공부-일본어-JLPT N5', '공부-일본어-한자']
    }
  ];

  function isReducedMotion() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  function isFineHoverPointer() {
    return window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  }

  function setTheme(mode) {
    const normalized = mode === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', normalized);
    try { localStorage.setItem(THEME_KEY, normalized); } catch (e) {}
    const meta = document.getElementById('metaThemeColor');
    if (meta) {
      meta.setAttribute('content', normalized === 'dark' ? '#0F111A' : '#F7F6FC');
    }
    return normalized;
  }

  function initTheme() {
    let saved = 'light';
    try {
      const raw = localStorage.getItem(THEME_KEY);
      if (raw === 'dark' || raw === 'light') saved = raw;
    } catch (e) {}
    setTheme(saved);
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const cur = document.documentElement.getAttribute('data-theme');
        setTheme(cur === 'dark' ? 'light' : 'dark');
      });
    });
  }

  function isSafeHref(rawHref) {
    if (!rawHref) return false;
    const cleaned = String(rawHref).replace(/[\u0000-\u0020]+/g, '');
    if (cleaned.startsWith('/') || cleaned.startsWith('#')) return true;
    try {
      const u = new URL(cleaned, 'https://pashkite.blogspot.com');
      return u.protocol === 'https:' || u.protocol === 'http:' || u.protocol === 'mailto:';
    } catch (e) {
      return false;
    }
  }

  function sanitizeNode(node, doc) {
    if (node.nodeType === Node.TEXT_NODE) {
      return doc.createTextNode(node.nodeValue || '');
    }
    if (node.nodeType !== Node.ELEMENT_NODE) {
      return null;
    }
    const tag = node.tagName.toLowerCase();
    if (DROP_WITH_CONTENT.has(tag)) {
      return null;
    }
    if (!ALLOWED_TAGS.has(tag)) {
      const frag = doc.createDocumentFragment();
      Array.from(node.childNodes).forEach(function (child) {
        const cleanChild = sanitizeNode(child, doc);
        if (cleanChild) frag.appendChild(cleanChild);
      });
      return frag;
    }
    const el = doc.createElement(tag);
    if (tag === 'a') {
      const href = node.getAttribute('href');
      if (isSafeHref(href)) {
        el.setAttribute('href', href.trim());
        if (/^https?:/i.test(href.trim())) {
          el.setAttribute('rel', 'noopener noreferrer nofollow');
        }
      }
      const title = node.getAttribute('title');
      if (title) el.setAttribute('title', title);
    }
    Array.from(node.childNodes).forEach(function (child) {
      const cleanChild = sanitizeNode(child, doc);
      if (cleanChild) el.appendChild(cleanChild);
    });
    return el;
  }

  function sanitizeHtml(html) {
    if (html === null || html === undefined) return '';
    const parser = new DOMParser();
    const parsed = parser.parseFromString(String(html), 'text/html');
    const outDoc = document.implementation.createHTMLDocument('');
    const root = outDoc.createElement('div');
    Array.from(parsed.body.childNodes).forEach(function (child) {
      const clean = sanitizeNode(child, outDoc);
      if (clean) root.appendChild(clean);
    });
    return root.innerHTML;
  }

  function parseHierarchicalLabel(label) {
    const raw = label === null || label === undefined ? '' : String(label).trim();
    if (!raw) {
      return { full: '', segments: [], leaf: '', parent: '' };
    }
    const segments = raw.split('-').map(function (s) { return s.trim(); }).filter(Boolean);
    if (!segments.length) {
      return { full: raw, segments: [], leaf: '', parent: '' };
    }
    const leaf = segments[segments.length - 1];
    const parent = segments.length > 1 ? segments[segments.length - 2] : '';
    return { full: raw, segments: segments, leaf: leaf, parent: parent };
  }

  async function fetchAllFeedPosts(options) {
    const opts = options || {};
    const bypass = Boolean(opts.forceRefresh || opts.bypassCache);
    if (!bypass) {
      try {
        const cachedRaw = sessionStorage.getItem(FEED_CACHE_KEY);
        if (cachedRaw) {
          const cached = JSON.parse(cachedRaw);
          if (cached && Array.isArray(cached.posts) && (Date.now() - cached.ts) < FEED_TTL_MS) {
            return cached.posts;
          }
        }
      } catch (e) {}
    }

    const pageSize = 150;
    let startIndex = 1;
    let total = null;
    const seen = new Set();
    const posts = [];

    while (true) {
      const url = '/feeds/posts/summary?alt=json&redirect=false&max-results=' + pageSize + '&start-index=' + startIndex;
      const resp = await window.fetch(url);
      if (!resp.ok) {
        throw new Error('Feed HTTP ' + resp.status);
      }
      const data = await resp.json();
      const feed = (data && data.feed) || {};
      const totalStr = feed['openSearch$totalResults'] && feed['openSearch$totalResults'].$t;
      total = totalStr ? parseInt(totalStr, 10) : 0;
      const entries = Array.isArray(feed.entry) ? feed.entry : [];
      if (!entries.length) break;

      for (let i = 0; i < entries.length; i++) {
        const entry = entries[i];
        const id = (entry.id && entry.id.$t) || ('post-' + (startIndex + i));
        if (seen.has(id)) continue;
        seen.add(id);
        const altLink = (entry.link || []).find(function (l) { return l.rel === 'alternate'; });
        posts.push({
          id: id,
          title: (entry.title && entry.title.$t) || '',
          summary: (entry.summary && entry.summary.$t) || '',
          url: altLink ? altLink.href : '#',
          labels: (entry.category || []).map(function (c) { return c.term; }).filter(Boolean)
        });
      }

      if (startIndex + pageSize - 1 >= total || entries.length < pageSize) {
        break;
      }
      startIndex += pageSize;
    }

    try {
      sessionStorage.setItem(FEED_CACHE_KEY, JSON.stringify({ ts: Date.now(), posts: posts }));
    } catch (e) {}
    return posts;
  }

  function showToast(msg) {
    let el = document.getElementById('pkToast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'pkToast';
      el.className = 'toast-msg';
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(el._timer);
    el._timer = setTimeout(function () { el.hidden = true; }, 1800);
  }

  function initNav() {
    const pageType = document.documentElement.getAttribute('data-page-type') || 'home';
    document.querySelectorAll('.nav-link[data-nav-key]').forEach(function (link) {
      const key = link.getAttribute('data-nav-key');
      link.classList.remove('is-active');
      if (pageType === 'home' && key === 'home') link.classList.add('is-active');
      if (pageType === 'study' && key === 'study') link.classList.add('is-active');
      if (pageType === 'page' && key === 'rss') link.classList.add('is-active');
    });
  }

  function initSearch() {
    const popover = document.getElementById('searchPopover');
    const input = document.getElementById('searchInput');
    const results = document.getElementById('searchResults');
    if (!popover || !input || !results) return;

    function openPopover() {
      popover.hidden = false;
      input.focus();
    }
    function closePopover() {
      popover.hidden = true;
    }

    document.querySelectorAll('[data-search-toggle]').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        if (popover.hidden) openPopover();
        else closePopover();
      });
    });

    function renderResults(query) {
      results.textContent = '';
      const q = query.trim();
      if (!q) return;
      const lower = q.toLowerCase();
      const matched = MOCK_FEED_ITEMS.filter(function (item) {
        return item.title.toLowerCase().includes(lower) || item.summary.toLowerCase().includes(lower);
      });
      if (!matched.length) {
        const empty = document.createElement('div');
        empty.className = 'search-empty';
        empty.textContent = '검색 결과가 없습니다.';
        results.appendChild(empty);
        return;
      }
      matched.forEach(function (item) {
        const a = document.createElement('a');
        a.className = 'search-result-item';
        a.href = item.url;
        const idx = item.title.toLowerCase().indexOf(lower);
        if (idx >= 0) {
          a.appendChild(document.createTextNode(item.title.slice(0, idx)));
          const hl = document.createElement('span');
          hl.className = 'title-hl';
          hl.textContent = item.title.slice(idx, idx + q.length);
          a.appendChild(hl);
          a.appendChild(document.createTextNode(item.title.slice(idx + q.length)));
        } else {
          a.textContent = item.title;
        }
        results.appendChild(a);
      });
    }

    input.addEventListener('input', function () { renderResults(input.value); });

    document.addEventListener('keydown', function (e) {
      const tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
      const inInput = tag === 'input' || tag === 'textarea' || (document.activeElement && document.activeElement.isContentEditable);
      if (e.key === '/' && !inInput) {
        e.preventDefault();
        openPopover();
      } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        openPopover();
      } else if (e.key === 'Escape' && !popover.hidden) {
        closePopover();
      }
    });

    document.addEventListener('click', function (e) {
      if (!popover.hidden && !popover.contains(e.target) && !e.target.closest('[data-search-toggle]')) {
        closePopover();
      }
    });
  }

  function init3DMotion() {
    if (!isReducedMotion()) {
      document.documentElement.classList.add('motion-ready');
    }

    // Scroll reveal
    const reveals = document.querySelectorAll('[data-reveal]');
    if (isReducedMotion() || !('IntersectionObserver' in window)) {
      reveals.forEach(function (el) { el.classList.add('is-revealed'); });
    } else {
      const io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-revealed');
            io.unobserve(entry.target);
          }
        });
      }, { threshold: 0.05 });
      reveals.forEach(function (el) { io.observe(el); });
    }

    // Hero parallax (desktop fine pointer & non-reduced-motion)
    const hero = document.querySelector('.hero-section');
    const scene = document.querySelector('.hero-scene');
    if (hero && scene && isFineHoverPointer() && !isReducedMotion()) {
      let rafHero = 0;
      hero.addEventListener('pointermove', function (e) {
        if (rafHero) return;
        rafHero = requestAnimationFrame(function () {
          rafHero = 0;
          const rect = hero.getBoundingClientRect();
          const nx = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 2;
          const ny = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 2;
          const rx = Math.max(-5, Math.min(5, -ny * 4.5));
          const ry = Math.max(-6, Math.min(6, nx * 5.5));
          scene.style.transform = 'rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
        });
      });
      hero.addEventListener('pointerleave', function () {
        scene.style.transform = '';
      });
    }

    // Card 3D tilt (desktop fine pointer & non-reduced-motion)
    if (isFineHoverPointer() && !isReducedMotion()) {
      document.querySelectorAll('[data-tilt]').forEach(function (card) {
        let rafId = 0;
        card.addEventListener('pointermove', function (e) {
          if (rafId) return;
          rafId = requestAnimationFrame(function () {
            rafId = 0;
            const rect = card.getBoundingClientRect();
            const px = (e.clientX - rect.left) / Math.max(1, rect.width);
            const py = (e.clientY - rect.top) / Math.max(1, rect.height);
            const rx = Math.max(-6, Math.min(6, (0.5 - py) * 10));
            const ry = Math.max(-6, Math.min(6, (px - 0.5) * 10));
            card.style.setProperty('--sheen-x', (px * 100).toFixed(1) + '%');
            card.style.setProperty('--sheen-y', (py * 100).toFixed(1) + '%');
            card.style.transform = 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
          });
        });
        card.addEventListener('pointerleave', function () {
          if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
          card.style.transform = '';
        });
      });
    }
  }

  function initStudyAndSidebar() {
    // Expandable category tree
    document.querySelectorAll('.cat-tree-toggle').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const expanded = btn.getAttribute('aria-expanded') === 'true';
        btn.setAttribute('aria-expanded', expanded ? 'false' : 'true');
        const list = btn.nextElementSibling;
        if (list) list.hidden = expanded;
      });
    });

    // Study filter bar
    const filterBtns = document.querySelectorAll('.study-filter-bar .filter-pill');
    const studyCards = document.querySelectorAll('.study-card');
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        const cat = btn.getAttribute('data-filter') || 'all';
        filterBtns.forEach(function (b) { b.classList.toggle('is-active', b === btn); });
        studyCards.forEach(function (card) {
          const cats = (card.getAttribute('data-categories') || '').split(',');
          card.hidden = cat !== 'all' && !cats.includes(cat);
        });
      });
    });

    // 3D Flashcards
    document.querySelectorAll('button.flashcard-inner').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const flipped = btn.classList.toggle('is-flipped');
        btn.setAttribute('aria-pressed', flipped ? 'true' : 'false');
      });
    });

    // Keyboard card activation
    document.querySelectorAll('[data-card-href]').forEach(function (card) {
      card.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          const href = card.getAttribute('data-card-href');
          if (href && href !== '#') {
            window.location.hash = '#card-activated';
          }
        }
      });
    });
  }

  function initPostUtilities() {
    // Reading progress
    const bar = document.getElementById('readingProgress');
    const body = document.querySelector('.post-body');
    if (bar && body) {
      const updateProgress = function () {
        const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const pct = Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100));
        bar.style.width = pct.toFixed(1) + '%';
        bar.setAttribute('aria-valuenow', String(Math.round(pct)));
      };
      window.addEventListener('scroll', updateProgress, { passive: true });
      updateProgress();
    }

    // Auto TOC
    const toc = document.getElementById('postToc');
    if (toc && body) {
      const headings = body.querySelectorAll('h2, h3');
      if (headings.length) {
        const ul = document.createElement('ul');
        headings.forEach(function (h, i) {
          if (!h.id) h.id = 'sec-' + (i + 1);
          const li = document.createElement('li');
          const a = document.createElement('a');
          a.href = '#' + h.id;
          a.textContent = h.textContent;
          li.appendChild(a);
          ul.appendChild(li);
        });
        toc.appendChild(ul);
      }
    }

    // Code copy (copies <code> only, never button label)
    document.querySelectorAll('.post-body pre .code-copy-btn').forEach(function (btn) {
      btn.addEventListener('click', async function () {
        const pre = btn.closest('pre');
        const code = pre ? pre.querySelector('code') : null;
        const text = code ? code.textContent.trim() : '';
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(text);
        }
        btn.textContent = '복사됨';
        showToast('코드가 복사되었습니다.');
        setTimeout(function () { btn.textContent = 'COPY'; }, 1200);
      });
    });

    // Cached images safe opacity
    document.querySelectorAll('img').forEach(function (img) {
      if (img.complete) {
        img.style.opacity = '1';
      } else {
        img.addEventListener('load', function () { img.style.opacity = '1'; });
      }
    });

    // Lightbox
    const lightbox = document.getElementById('lightbox');
    if (lightbox) {
      const lbImg = lightbox.querySelector('img');
      const closeBtn = lightbox.querySelector('.lightbox-close');
      const closeLb = function () {
        lightbox.hidden = true;
        lightbox.setAttribute('aria-hidden', 'true');
      };
      document.querySelectorAll('.post-body img').forEach(function (img) {
        img.style.cursor = 'zoom-in';
        img.addEventListener('click', function () {
          if (lbImg) lbImg.src = img.src;
          lightbox.hidden = false;
          lightbox.setAttribute('aria-hidden', 'false');
        });
      });
      if (closeBtn) closeBtn.addEventListener('click', closeLb);
      lightbox.addEventListener('click', function (e) {
        if (e.target === lightbox) closeLb();
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !lightbox.hidden) closeLb();
      });
    }

    // Share modal
    const shareModal = document.getElementById('shareModal');
    if (shareModal) {
      const closeShare = function () { shareModal.hidden = true; };
      document.querySelectorAll('[data-share-open]').forEach(function (btn) {
        btn.addEventListener('click', function () { shareModal.hidden = false; });
      });
      document.querySelectorAll('[data-share-close]').forEach(function (btn) {
        btn.addEventListener('click', closeShare);
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !shareModal.hidden) closeShare();
      });
    }

    // RSS URL copy
    const rssCopyBtn = document.querySelector('[data-rss-copy]');
    const rssInput = document.querySelector('.rss-url-input');
    if (rssCopyBtn && rssInput) {
      rssCopyBtn.addEventListener('click', async function () {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(rssInput.value);
        }
        rssCopyBtn.textContent = '복사 완료';
        showToast('RSS 주소가 복사되었습니다.');
        setTimeout(function () { rssCopyBtn.textContent = '주소 복사'; }, 1200);
      });
    }
  }

  window.PKTheme = {
    version: '2.0.0-mock',
    setTheme: setTheme,
    sanitizeHtml: sanitizeHtml,
    parseHierarchicalLabel: parseHierarchicalLabel,
    fetchAllFeedPosts: fetchAllFeedPosts
  };

  document.addEventListener('DOMContentLoaded', function () {
    initTheme();
    initNav();
    initSearch();
    init3DMotion();
    initStudyAndSidebar();
    initPostUtilities();
  });
})();
"""

SAMPLE_SVG_DATA_URI = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='640' height='360' viewBox='0 0 640 360'>"
    "<rect width='640' height='360' fill='%23EFECE6'/>"
    "<rect x='40' y='40' width='560' height='280' rx='18' fill='%23FFFFFF' stroke='%233730A3' stroke-width='2'/>"
    "<text x='320' y='190' text-anchor='middle' font-size='28' fill='%2318181B' font-family='sans-serif'>PAshKite Study Visual</text>"
    "</svg>"
)


def _header_html() -> str:
    return """
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand-link" href="home.html">PAshKite의 잡동사니</a>
      <nav class="main-nav" aria-label="주요 메뉴">
        <a class="nav-link" data-nav-key="home" href="home.html">홈</a>
        <a class="nav-link" data-nav-key="study" href="study.html">학습 공간</a>
        <a class="nav-link" data-nav-key="all" href="home.html#recent">전체 글</a>
        <a class="nav-link" data-nav-key="rss" href="rss.html">새 글 구독</a>
      </nav>
      <div class="header-actions">
        <button type="button" class="icon-btn" data-search-toggle="true" aria-label="검색">검색</button>
        <button type="button" class="icon-btn" data-theme-toggle="true" aria-label="테마 전환">테마</button>
      </div>
    </div>
  </header>
  <div id="searchPopover" hidden>
    <input id="searchInput" type="search" placeholder="검색어를 입력하세요 (예: 일본어, JLPT)" aria-label="블로그 검색"/>
    <div id="searchResults"></div>
  </div>
"""


def _sidebar_html() -> str:
    return """
    <aside class="sidebar-column">
      <section class="widget-card" aria-label="블로그 소개">
        <h3>블로그 소개</h3>
        <p>일본어, 개발, 컴퓨터 과학 학습 노트를 정리하는 PAshKite의 개인 기록 공간입니다.</p>
      </section>
      <section class="widget-card" aria-label="카테고리">
        <h3>카테고리</h3>
        <button type="button" class="cat-tree-toggle" aria-expanded="false">공부 (12)</button>
        <ul class="cat-tree-children" hidden>
          <li><a href="study.html">일본어 (8)</a></li>
          <li><a href="study.html">CS (4)</a></li>
        </ul>
      </section>
      <section class="widget-card" aria-label="인기 글">
        <h3>인기 글</h3>
        <ul class="popular-list">
          <li><a href="post.html">JLPT N5 일본어 기본 문법 정리</a></li>
          <li><a href="post.html">네트워크 HTTP/3와 QUIC 핵심 요약</a></li>
          <li><a href="post.html">일본어 한자 읽기 패턴 입문</a></li>
        </ul>
      </section>
      <section class="widget-card" aria-label="월별 글 목록">
        <h3>월별 글 목록</h3>
        <ul class="archive-list">
          <li class="archive-item"><a href="home.html">2026년 11월</a><span class="archive-count">9</span></li>
          <li class="archive-item"><a href="home.html">2026년 10월</a><span class="archive-count">6</span></li>
        </ul>
      </section>
    </aside>
"""


def _wrap_preview_page(title: str, page_type: str, body_html: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ko" data-theme="light" data-page-type="{page_type}">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta id="metaThemeColor" name="theme-color" content="#F7F6FC"/>
  <title>{title}</title>
  {extra_head}
  <style>{MOCK_CSS}</style>
</head>
<body>
{_header_html()}
{body_html}
  <script>{MOCK_JS}</script>
</body>
</html>
"""


def _build_home_html() -> str:
    jsonld = """<script type="application/ld+json">
  {"@context":"https://schema.org","@type":"WebSite","name":"PAshKite의 잡동사니","url":"https://pashkite.blogspot.com/"}
  </script>"""
    body = """
  <div class="container">
    <section class="hero-section">
      <div class="hero-copy">
        <h1>PAshKite의 잡동사니</h1>
        <p>일본어 학습, CS 노트, 그리고 일상의 기술 탐구를 깔끔하게 정리하는 에디토리얼 아카이브.</p>
        <div class="hero-ctas">
          <a class="btn-pill" href="study.html">학습 공간 바로가기</a>
          <a class="btn-pill btn-secondary" href="#recent">최신 글 보기</a>
        </div>
      </div>
      <div class="hero-stage" aria-hidden="true">
        <div class="hero-scene">
          <div class="hero-layer" data-depth="1"><strong>아카이브</strong><p>체계적 기록</p></div>
          <div class="hero-layer" data-depth="2"><strong>JLPT N5 학습</strong><p>문법과 플래시카드</p></div>
          <div class="hero-layer" data-depth="3"><strong>CS &amp; Web</strong><p>깊이 있는 노트</p></div>
        </div>
      </div>
    </section>

    <div class="page-shell">
      <main class="main-column">
        <section class="section-block" data-reveal="true">
          <h2>주요 카테고리</h2>
          <div class="category-grid">
            <article class="category-card" data-tilt="true" tabindex="0" role="link" data-card-href="study.html">
              <div class="card-sheen"></div>
              <h3>일본어</h3>
              <p>JLPT N5 문법 및 단어장</p>
            </article>
            <article class="category-card" data-tilt="true" tabindex="0" role="link" data-card-href="study.html">
              <div class="card-sheen"></div>
              <h3>컴퓨터 과학</h3>
              <p>네트워크, OS, 자료구조</p>
            </article>
            <article class="category-card" data-tilt="true" tabindex="0" role="link" data-card-href="post.html">
              <div class="card-sheen"></div>
              <h3>개발 노트</h3>
              <p>웹 표준과 아키텍처</p>
            </article>
          </div>
        </section>

        <section class="section-block" id="featured" data-reveal="true">
          <h2>주목할 만한 글</h2>
          <div class="card-grid">
            <article class="featured-card" data-tilt="true">
              <div class="card-sheen"></div>
              <div class="card-meta">2026.11.15</div>
              <h3><a href="post.html">JLPT N5 일본어 기본 문법 정리</a></h3>
              <p>조사 와/가 차이와 기본 동사 활용 핵심 노트.</p>
              <div class="tag-list">
                <span class="tag-pill">JLPT N5</span>
                <span class="tag-pill">문법</span>
              </div>
            </article>
            <article class="featured-card" data-tilt="true">
              <div class="card-sheen"></div>
              <div class="card-meta">2026.11.12</div>
              <h3><a href="post.html#quic">네트워크 HTTP/3와 QUIC 핵심 요약</a></h3>
              <p>UDP 기반 전송 계층의 빠른 연결 수립 구조.</p>
              <div class="tag-list">
                <span class="tag-pill">네트워크</span>
              </div>
            </article>
          </div>
        </section>

        <section class="section-block" id="recent" data-reveal="true">
          <h2>최신 글</h2>
          <div class="card-grid">
            <article class="post-card" data-tilt="true">
              <div class="card-sheen"></div>
              <div class="card-meta">2026.11.10</div>
              <h3><a href="post.html#kanji">일본어 한자 읽기 패턴 입문</a></h3>
              <p>음독과 훈독을 구분하는 실전 학습법.</p>
              <div class="tag-list">
                <span class="tag-pill">JLPT N5</span>
                <span class="tag-pill">한자</span>
              </div>
            </article>
            <article class="post-card" data-tilt="true">
              <div class="card-sheen"></div>
              <div class="card-meta">2026.11.08</div>
              <h3><a href="post.html#css3d">CSS 3D Transform GPU 최적화</a></h3>
              <p>transform과 opacity만으로 부드러운 모션 구현하기.</p>
              <div class="tag-list">
                <span class="tag-pill">CSS</span>
                <span class="tag-pill">성능</span>
              </div>
            </article>
          </div>
        </section>
      </main>
""" + _sidebar_html() + """
    </div>
  </div>
"""
    return _wrap_preview_page("PAshKite의 잡동사니", "home", body, jsonld)


def _build_study_html() -> str:
    body = f"""
  <div class="container">
    <div class="page-shell">
      <main class="main-column">
        <div class="study-filter-bar" role="toolbar" aria-label="학습 카테고리 필터">
          <button type="button" class="filter-pill is-active" data-filter="all">전체</button>
          <button type="button" class="filter-pill" data-filter="일본어">일본어</button>
          <button type="button" class="filter-pill" data-filter="JLPT N5">JLPT N5</button>
          <button type="button" class="filter-pill" data-filter="CS">CS</button>
        </div>

        <section class="section-block" data-reveal="true">
          <h2>3D 암기 플래시카드</h2>
          <div class="flashcard-grid">
            <div class="flashcard-scene">
              <button type="button" class="flashcard-inner" aria-pressed="false">
                <span class="flashcard-face flashcard-front">
                  <strong>食べる (たべる)</strong>
                  <span>클릭하거나 Enter/Space로 뜻 확인</span>
                </span>
                <span class="flashcard-face flashcard-back">
                  <strong>먹다</strong>
                  <span>2그룹(일단) 동사 · JLPT N5</span>
                </span>
              </button>
            </div>
            <div class="flashcard-scene">
              <button type="button" class="flashcard-inner" aria-pressed="false">
                <span class="flashcard-face flashcard-front">
                  <strong>行く (いく)</strong>
                  <span>클릭하거나 Enter/Space로 뜻 확인</span>
                </span>
                <span class="flashcard-face flashcard-back">
                  <strong>가다</strong>
                  <span>1그룹(오단) 동사 · JLPT N5</span>
                </span>
              </button>
            </div>
          </div>
        </section>

        <section class="section-block" data-reveal="true">
          <h2>학습 노트</h2>
          <div class="card-grid">
            <article class="study-card" data-tilt="true" data-categories="일본어,JLPT N5">
              <div class="card-sheen"></div>
              <img class="study-thumb" src="{SAMPLE_SVG_DATA_URI}" alt="일본어 문법 썸네일"/>
              <div class="card-meta">2026.11.15</div>
              <h3><a href="post.html">JLPT N5 일본어 기본 문법 정리</a></h3>
              <div class="tag-list">
                <span class="tag-pill">JLPT N5</span>
                <span class="tag-pill">문법</span>
                <span class="tag-overflow">+2</span>
              </div>
            </article>
            <article class="study-card" data-tilt="true" data-categories="CS">
              <div class="card-sheen"></div>
              <img class="study-thumb" src="{SAMPLE_SVG_DATA_URI}" alt="네트워크 썸네일"/>
              <div class="card-meta">2026.11.12</div>
              <h3><a href="post.html">네트워크 HTTP/3와 QUIC 핵심 요약</a></h3>
              <div class="tag-list">
                <span class="tag-pill">네트워크</span>
                <span class="tag-pill">HTTP/3</span>
              </div>
            </article>
          </div>
        </section>
      </main>
""" + _sidebar_html() + """
    </div>
  </div>
"""
    return _wrap_preview_page("학습 공간 - PAshKite의 잡동사니", "study", body)


def _build_post_html() -> str:
    jsonld = """<script type="application/ld+json">
  {"@context":"https://schema.org","@type":"BlogPosting","headline":"JLPT N5 일본어 기본 문법 정리","datePublished":"2026-11-15T09:00:00Z","author":{"@type":"Person","name":"PAshKite"}}
  </script>"""
    body = f"""
  <div id="readingProgress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"></div>
  <div class="container">
    <div class="page-shell">
      <main class="main-column">
        <article class="post-article">
          <header>
            <h1>JLPT N5 일본어 기본 문법 정리</h1>
            <div class="card-meta">2026.11.15 · 일본어 · JLPT N5</div>
            <button type="button" class="btn-pill btn-secondary" data-share-open="true">공유하기</button>
          </header>

          <nav id="postToc" aria-label="목차"><strong>목차</strong></nav>

          <div class="post-body">
            <h2>1. 조사 와(は)와 가(が)의 차이</h2>
            <p>일본어 기초 문법에서 가장 자주 헷갈리는 주격 조사와 주제 표지 조사의 용법을 비교합니다.</p>
            <img src="{SAMPLE_SVG_DATA_URI}" alt="일본어 문법 다이어그램"/>
            <h3>1.1 주제 제시: は</h3>
            <p>이미 대화에 등장했거나 화자가 주제로 삼고 싶은 대상을 강조할 때 사용합니다.</p>
            <pre><button type="button" class="code-copy-btn">COPY</button><code>const greeting = "おはようございます";
console.log(greeting);</code></pre>
            <h2>2. 기본 동사 활용 규칙</h2>
            <p>1그룹, 2그룹, 3그룹 동사의 마스형과 테형 변환 규칙을 정리했습니다.</p>
            <div style="height: 600px;" aria-hidden="true"></div>
          </div>

          <section id="relatedPosts" class="section-block">
            <h2>관련 글</h2>
            <div class="card-grid">
              <article class="post-card" data-tilt="true">
                <div class="card-sheen"></div>
                <h3><a href="post.html">일본어 한자 읽기 패턴 입문</a></h3>
              </article>
            </div>
          </section>

          <section id="comments" aria-label="댓글">
            <h2>댓글</h2>
            <div class="comment-thread">
              <p>네이티브 Blogger 댓글 영역이 이 컨테이너 안에 렌더링됩니다.</p>
            </div>
          </section>
        </article>
      </main>
""" + _sidebar_html() + """
    </div>
  </div>

  <div id="lightbox" hidden aria-hidden="true" role="dialog" aria-label="이미지 확대 보기">
    <button type="button" class="lightbox-close" aria-label="닫기">닫기</button>
    <img src="" alt="확대 이미지"/>
  </div>

  <div id="shareModal" hidden role="dialog" aria-label="글 공유">
    <div class="modal-card">
      <h3>글 공유하기</h3>
      <p>링크를 복사하여 공유할 수 있습니다.</p>
      <button type="button" class="btn-pill" data-share-close="true">닫기</button>
    </div>
  </div>
"""
    return _wrap_preview_page("JLPT N5 일본어 기본 문법 정리 - PAshKite의 잡동사니", "post", body, jsonld)


def _build_rss_html() -> str:
    body = """
  <div class="container">
    <div class="page-shell">
      <main class="main-column">
        <article class="widget-card">
          <h1>새 글 구독</h1>
          <p>RSS 리더나 이메일을 통해 PAshKite의 잡동사니 새 글을 받아보실 수 있습니다.</p>
          <div class="rss-input-row">
            <input type="text" class="rss-url-input" readonly value="https://pashkite.blogspot.com/feeds/posts/default?alt=rss" aria-label="RSS 주소"/>
          </div>
          <div class="rss-cta-row">
            <a class="btn-pill" href="https://follow.it/pashkite" rel="noopener noreferrer" target="_blank">이메일로 새 글 받기</a>
            <button type="button" class="btn-pill btn-secondary" data-rss-copy="true">주소 복사</button>
            <a class="btn-pill btn-secondary" href="https://feedly.com/i/subscription/feed/https://pashkite.blogspot.com/feeds/posts/default?alt=rss" rel="noopener noreferrer" target="_blank">Feedly</a>
          </div>
        </article>
      </main>
""" + _sidebar_html() + """
    </div>
  </div>
"""
    return _wrap_preview_page("새 글 구독 - PAshKite의 잡동사니", "page", body)


def _build_blogger_theme_xml() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" ?>
<!DOCTYPE html>
<html b:css='false' b:defaultwidgetversion='2' b:layoutsVersion='3' b:responsive='true' expr:dir='data:blog.languageDirection' xmlns='http://www.w3.org/1999/xhtml' xmlns:b='http://www.google.com/2005/gml/b' xmlns:data='http://www.google.com/2005/gml/data' xmlns:expr='http://www.google.com/2005/gml/expr' data-theme='light'>
<head>
  <meta charset='utf-8'/>
  <meta name='viewport' content='width=device-width, initial-scale=1'/>
  <b:include data='blog' name='all-head-content'/>
  <title><data:view.title.escaped/></title>
  <meta expr:content='data:view.description.escaped' name='description'/>
  <meta expr:content='data:view.title.escaped' property='og:title'/>
  <meta expr:content='data:view.isSingleItem ? &quot;article&quot; : &quot;website&quot;' property='og:type'/>
  <meta expr:content='data:view.url.canonical' property='og:url'/>
  <b:if cond='data:view.featuredImage'>
    <meta expr:content='data:view.featuredImage' property='og:image'/>
  </b:if>
  <meta id='metaThemeColor' name='theme-color' content='#F7F6FC'/>
  <b:skin><![CDATA[
{MOCK_CSS}
  ]]></b:skin>
  <b:template-skin><![CDATA[
body#layout .page-shell {{ display: block; }}
  ]]></b:template-skin>
</head>
<body>
  <script type='application/ld+json'>
  {{
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": <data:blog.title.jsonEscaped/>,
    "url": <data:blog.homepageUrl.jsonEscaped/>
  }}
  </script>

  <header class='site-header'>
    <b:section id='headerSection' maxwidgets='2' showaddelement='no'>
      <b:widget id='Header1' locked='true' title='PAshKite의 잡동사니' type='Header' version='2'>
        <b:includable id='main'>
          <a class='brand-link' expr:href='data:blog.homepageUrl'><data:title/></a>
        </b:includable>
      </b:widget>
      <b:widget id='PageList1' locked='false' title='Pages' type='PageList' version='2'>
        <b:includable id='main'>
          <nav class='main-nav'>
            <a class='nav-link' data-nav-key='home' expr:href='data:blog.homepageUrl'>홈</a>
          </nav>
        </b:includable>
      </b:widget>
    </b:section>
    <div id='searchPopover' hidden='hidden'>
      <input id='searchInput' type='search'/>
      <div id='searchResults'/>
    </div>
  </header>

  <div id='readingProgress'/>

  <div class='page-shell'>
    <main class='main-column'>
      <b:section id='mainSection' showaddelement='no'>
        <b:widget id='Blog1' locked='true' title='Blog Posts' type='Blog' version='2'>
          <b:includable id='main'>
            <b:if cond='data:view.isPage'>
              <b:loop values='data:posts' var='post'>
                <article class='static-page'>
                  <h1><data:post.title/></h1>
                  <div class='post-body'><data:post.body/></div>
                </article>
              </b:loop>
            <b:else/>
              <b:loop values='data:posts' var='post'>
                <article class='post-article'>
                  <h2><a expr:href='data:post.url'><data:post.title/></a></h2>
                  <div class='post-body'><data:post.body/></div>
                  <script type='application/ld+json'>
                  {{
                    "@context": "https://schema.org",
                    "@type": "BlogPosting",
                    "headline": <data:post.title.jsonEscaped/>,
                    "url": <data:post.url.canonical.jsonEscaped/>,
                    "datePublished": <data:post.date.iso8601.jsonEscaped/>
                  }}
                  </script>
                  <b:if cond='data:view.isSingleItem and data:post.allowComments'>
                    <section id='comments'>
                      <b:include data='post' name='commentPicker'/>
                    </section>
                  </b:if>
                </article>
              </b:loop>
              <b:include name='postPagination'/>
            </b:if>
            <nav id='postToc'/>
            <section id='relatedPosts'/>
          </b:includable>
          <b:includable id='commentPicker' var='post'>
            <div class='threaded-comments'>Native Blogger Threaded Comments</div>
          </b:includable>
          <b:includable id='postPagination'>
            <nav class='blog-pager'>
              <b:if cond='data:newerPageUrl'><a expr:href='data:newerPageUrl'>Newer</a></b:if>
              <b:if cond='data:olderPageUrl'><a expr:href='data:olderPageUrl'>Older</a></b:if>
            </nav>
          </b:includable>
        </b:widget>
      </b:section>
    </main>

    <aside class='sidebar-column'>
      <b:section id='sidebarSection' showaddelement='yes'>
        <b:widget id='Profile1' locked='false' title='블로그 소개' type='Profile' version='2'>
          <b:includable id='main'><div>About</div></b:includable>
        </b:widget>
        <b:widget id='Label1' locked='false' title='카테고리' type='Label' version='2'>
          <b:includable id='main'><div>Labels</div></b:includable>
        </b:widget>
        <b:widget id='PopularPosts1' locked='false' title='인기 글' type='PopularPosts' version='2'>
          <b:includable id='main'><div>Popular</div></b:includable>
        </b:widget>
        <b:widget id='BlogArchive1' locked='false' title='월별 글 목록' type='BlogArchive' version='2'>
          <b:includable id='main'><div>Archive</div></b:includable>
        </b:widget>
      </b:section>
    </aside>
  </div>

  <div id='lightbox' hidden='hidden'><button class='lightbox-close' type='button'>닫기</button></div>
  <div id='shareModal' hidden='hidden'><button data-share-close='true' type='button'>닫기</button></div>

  <script>//<![CDATA[
{MOCK_JS}
  //]]></script>
</body>
</html>
"""


def create_mock_target(root_dir: Path) -> Path:
    """Write compliant mock bloggerTheme + preview/{home,study,post,rss}.html into root_dir."""
    root_dir.mkdir(parents=True, exist_ok=True)
    preview_dir = root_dir / "preview"
    preview_dir.mkdir(parents=True, exist_ok=True)

    (root_dir / "bloggerTheme").write_text(_build_blogger_theme_xml(), encoding="utf-8")
    (preview_dir / "home.html").write_text(_build_home_html(), encoding="utf-8")
    (preview_dir / "study.html").write_text(_build_study_html(), encoding="utf-8")
    (preview_dir / "post.html").write_text(_build_post_html(), encoding="utf-8")
    (preview_dir / "rss.html").write_text(_build_rss_html(), encoding="utf-8")
    return root_dir
