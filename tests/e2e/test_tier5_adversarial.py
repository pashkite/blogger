"""Tier 5: Adversarial Coverage Hardening Tests (19 tests).

Covers white-box security, prototype pollution, state/routing, feed/storage
resilience, UI edge cases, 3D motion visibilitychange, template/preview parity,
JSON-LD script breakout safety, exhaustive WCAG AA contrast, 24-matrix visual
geometry, rendered-pixel non-neon HSV scan, and No-JS/XML hygiene.
"""

from __future__ import annotations

import colorsys
import importlib.util
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image

from tests.e2e.harness import (
    B_NS,
    NS,
    REQUIRED_PREVIEW_PAGES,
    E2EHarness,
    assert_no_horizontal_overflow,
    contrast_ratio,
    parse_css_color,
    register_test,
    wait_raf,
)


def _extract_compiled_theme_js(h: E2EHarness) -> str:
    """Extract the compiled client-side theme runtime <script> block from bloggerTheme."""
    for script in h.theme_tree.findall(".//xhtml:script", NS):
        if script.attrib.get("src"):
            continue
        stype = (script.attrib.get("type") or "").strip().lower()
        if stype and stype not in ("text/javascript", "application/javascript"):
            continue
        text = "".join(script.itertext())
        if "PKTheme" in text:
            return text
    raise AssertionError("Compiled PKTheme runtime <script> block not found in bloggerTheme")


def _serve_shell_html(
    page: Any,
    h: E2EHarness,
    body_html: str,
    *,
    path: str = "/t5_shell.html",
    page_type: str = "home",
    head_extra: str = "",
) -> str:
    """Serve a clean HTML shell on the local preview origin embedding compiled bloggerTheme JS."""
    full_url = f"{h._server.base_url}{path}"
    safe_js = _extract_compiled_theme_js(h).replace("</script>", "<\\/script>")
    html_doc = (
        f"<!DOCTYPE html><html lang='ko' data-theme='light' data-page-type='{page_type}'>"
        f"<head><meta charset='UTF-8'/><title>T5 Shell</title>{head_extra}</head>"
        f"<body>{body_html}<script>{safe_js}</script></body></html>"
    )

    def _route_shell(route: Any) -> None:
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html_doc)

    page.route(f"**{path}", _route_shell)
    return full_url


def _blend_over(
    fg: tuple[int, int, int, float], bg: tuple[int, int, int]
) -> tuple[int, int, int]:
    a = max(0.0, min(1.0, fg[3]))
    return (
        int(round(fg[0] * a + bg[0] * (1.0 - a))),
        int(round(fg[1] * a + bg[1] * (1.0 - a))),
        int(round(fg[2] * a + bg[2] * (1.0 - a))),
    )


def _compute_effective_bg(page: Any, elem_handle: Any) -> tuple[int, int, int]:
    """Compute effective opaque RGB background by compositing ancestor backgrounds."""
    layers: list[str] = page.evaluate(
        """(el) => {
            const colors = [];
            let cur = el;
            while (cur && cur.nodeType === 1) {
                colors.push(getComputedStyle(cur).backgroundColor);
                cur = cur.parentElement;
            }
            return colors;
        }""",
        elem_handle,
    )
    bg = (255, 255, 255)
    for raw in reversed(layers):
        parsed = parse_css_color(raw)
        if parsed and parsed[3] > 0.0:
            bg = _blend_over(parsed, bg)
    return bg


# ===========================================================================
# Challenger 1 Specs (10 tests: T5_SEC_01 .. T5_POST_01)
# ===========================================================================


@register_test(
    5,
    "F4/F6/F11",
    "T5_SEC_01",
    "Feed javascript:/data: URLs blocked in Search Popover and Popular Fallback",
)
def t5_sec_01(h: E2EHarness) -> None:
    malicious_feed = {
        "version": "1.0",
        "encoding": "UTF-8",
        "feed": {
            "openSearch$totalResults": {"$t": "3"},
            "entry": [
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-xss1"},
                    "title": {"$t": "Evil JS Link"},
                    "summary": {"$t": "malicious entry"},
                    "published": {"$t": "2026-11-01T00:00:00Z"},
                    "link": [
                        {
                            "rel": "alternate",
                            "href": "javascript:window.__t5Xss=1",
                        }
                    ],
                    "category": [{"term": "보안"}],
                },
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-xss2"},
                    "title": {"$t": "Evil Data Link"},
                    "summary": {"$t": "malicious data entry"},
                    "published": {"$t": "2026-11-02T00:00:00Z"},
                    "link": [
                        {
                            "rel": "alternate",
                            "href": "data:text/html,<script>window.__t5Xss=2</script>",
                        }
                    ],
                    "category": [{"term": "보안"}],
                },
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-safe"},
                    "title": {"$t": "Safe Link Entry"},
                    "summary": {"$t": "safe entry"},
                    "published": {"$t": "2026-11-03T00:00:00Z"},
                    "link": [
                        {
                            "rel": "alternate",
                            "href": "https://pashkite.blogspot.com/safe.html",
                        }
                    ],
                    "category": [{"term": "보안"}],
                },
            ],
        },
    }

    body_html = """
    <button type="button" data-search-toggle="true">Search</button>
    <div id="searchPopover" hidden>
      <input id="searchInput" type="search" />
      <div id="searchResults"></div>
    </div>
    <div data-popular-fallback="true"><p>Loading</p></div>
    """

    with h.open_context() as (_, create_page):
        sess = create_page(None)
        page = sess.page
        shell_url = _serve_shell_html(page, h, body_html, path="/t5_sec_01.html")
        page.route(
            "**/feeds/posts/summary*",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(malicious_feed),
            ),
        )
        page.goto(shell_url, wait_until="load")
        page.wait_for_selector("[data-popular-fallback] a.popular-link", timeout=5000)

        # Open search popover and search for "Link"
        page.click("[data-search-toggle]")
        page.fill("#searchInput", "Link")
        page.wait_for_selector("#searchResults a.search-result-item", timeout=5000)

        res = page.evaluate(
            """() => {
                window.__t5Xss = 0;
                const searchLinks = Array.from(document.querySelectorAll('#searchResults a'));
                const popLinks = Array.from(document.querySelectorAll('[data-popular-fallback] a'));
                const allLinks = searchLinks.concat(popLinks);
                const hrefs = allLinks.map(a => ({
                    text: a.textContent.trim(),
                    rawHref: a.getAttribute('href') || '',
                    resolvedHref: a.href || '',
                }));
                for (const a of allLinks) {
                    const h = (a.getAttribute('href') || '').trim();
                    if (h === '#' || h.toLowerCase().startsWith('javascript:') || h.toLowerCase().startsWith('data:')) {
                        a.click();
                    }
                }
                return {
                    searchCount: searchLinks.length,
                    popCount: popLinks.length,
                    hrefs,
                    xss: window.__t5Xss,
                };
            }"""
        )
        assert res["searchCount"] >= 3, f"Expected search results, got {res}"
        assert res["popCount"] >= 3, f"Expected popular fallback links, got {res}"
        assert not res["xss"], f"XSS executed via feed URL! {res}"
        for item in res["hrefs"]:
            low = item["rawHref"].strip().lower()
            assert not low.startswith("javascript:") and not low.startswith("data:"), (
                f"Dangerous href rendered: {item}"
            )
        safe_links = [i for i in res["hrefs"] if "Safe Link Entry" in i["text"]]
        assert safe_links and all(
            i["rawHref"] == "https://pashkite.blogspot.com/safe.html" for i in safe_links
        ), f"Safe link altered or missing: {safe_links}"
        assert not sess.all_errors, f"Unexpected errors: {sess.all_errors}"


@register_test(
    5,
    "F11",
    "T5_SEC_02",
    "Advanced mXSS, SVG/MathML, protocol obfuscation, and DOM clobbering matrix",
)
def t5_sec_02(h: E2EHarness) -> None:
    vectors = [
        ("svg_xlink", '<svg><a xlink:href="javascript:window.__t5Xss=1"><text>x</text></a></svg>'),
        ("svg_foreign", '<svg><foreignObject><script>window.__t5Xss=1</script></foreignObject></svg>'),
        ("math_mxss", '<math><mtext><table><mglyph><style><!--</style><img src=x onerror="window.__t5Xss=1">'),
        ("tab_js", '<a href="java&#x09;script:window.__t5Xss=1">tab</a>'),
        ("nl_js", '<a href="java&#x0a;script:window.__t5Xss=1">nl</a>'),
        ("entity_js", '<a href="javascript&colon;window.__t5Xss=1">colon</a>'),
        ("ctrl_js", '<a href="&#x01;javascript:window.__t5Xss=1">ctrl</a>'),
        ("blob_uri", '<a href="blob:https://example.com/1">blob</a>'),
        ("backslash_uri", '<a href="/\\evil.com/phish">bs</a>'),
        ("proto_rel", '<a href="//evil.com/phish">rel</a>'),
        ("btn_formaction", '<button formaction="javascript:window.__t5Xss=1">go</button>'),
        ("marquee_onstart", '<marquee onstart="window.__t5Xss=1">hi</marquee>'),
        ("dom_clobber", '<a id="PKTheme" name="location" href="https://example.com">x</a><form id="document"><input name="cookie"></form>'),
        ("plaintext_script", '<plaintext><script>window.__t5Xss=1</script>'),
    ]
    with h.open_page("home.html") as sess:
        for vid, payload in vectors:
            res = sess.page.evaluate(
                """async (p) => {
                    window.__t5Xss = 0;
                    const out = window.PKTheme.sanitizeHtml(p);
                    const box = document.createElement('div');
                    box.innerHTML = out;
                    document.body.appendChild(box);
                    await new Promise(r => setTimeout(r, 25));
                    const badTags = [];
                    const badAttrs = [];
                    const badHrefs = [];
                    const forbidden = new Set(['script', 'svg', 'math', 'iframe', 'form', 'button', 'marquee', 'style']);
                    for (const el of box.querySelectorAll('*')) {
                        const t = el.tagName.toLowerCase();
                        if (forbidden.has(t)) badTags.push(t);
                        for (const attr of Array.from(el.attributes)) {
                            const n = attr.name.toLowerCase();
                            const v = (attr.value || '').replace(/[\\u0000-\\u0020]+/g, '').toLowerCase();
                            if (n.startsWith('on') || ['id', 'name', 'style', 'formaction'].includes(n)) {
                                badAttrs.push(n);
                            }
                            if (n === 'href' && (
                                v.startsWith('javascript:') || v.startsWith('data:') ||
                                v.startsWith('vbscript:') || v.startsWith('blob:') ||
                                v.startsWith('//') || v.startsWith('/\\\\')
                            )) {
                                badHrefs.push(v);
                            }
                        }
                    }
                    const xss = window.__t5Xss;
                    box.remove();
                    return { out, xss, badTags, badAttrs, badHrefs };
                }""",
                payload,
            )
            assert not res["xss"], f"{vid}: XSS executed! {res}"
            assert not res["badTags"], f"{vid}: forbidden tags survived: {res}"
            assert not res["badAttrs"], f"{vid}: forbidden attrs survived: {res}"
            assert not res["badHrefs"], f"{vid}: dangerous href survived: {res}"
        assert not sess.all_errors


@register_test(
    5,
    "F6/F12",
    "T5_PROTO_01",
    "Object.prototype key collisions handled in Category Tree and Feed dedup",
)
def t5_proto_01(h: E2EHarness) -> None:
    body_html = """
    <section id="categories"><div class="category-grid"></div></section>
    <ul id="categoryTree" class="category-tree">
      <li class="tree-node" data-label-name="constructor-js" data-label-count="3">
        <a class="tree-link" href="/search/label/constructor-js">constructor-js</a>
      </li>
      <li class="tree-node" data-label-name="toString-notes" data-label-count="2">
        <a class="tree-link" href="/search/label/toString-notes">toString-notes</a>
      </li>
    </ul>
    """
    proto_feed = {
        "version": "1.0",
        "encoding": "UTF-8",
        "feed": {
            "openSearch$totalResults": {"$t": "4"},
            "entry": [
                {"id": {"$t": "constructor"}, "title": {"$t": "C"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/c.html"}]},
                {"id": {"$t": "toString"}, "title": {"$t": "T"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/t.html"}]},
                {"id": {"$t": "valueOf"}, "title": {"$t": "V"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/v.html"}]},
                {"id": {"$t": "normal-1"}, "title": {"$t": "N"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/n.html"}]},
            ],
        },
    }

    with h.open_context() as (_, create_page):
        sess = create_page(None)
        page = sess.page
        shell_url = _serve_shell_html(page, h, body_html, path="/t5_proto_01.html")
        page.route(
            "**/feeds/posts/summary*",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(proto_feed),
            ),
        )
        page.goto(shell_url, wait_until="load")

        cards = page.evaluate(
            """() => Array.from(document.querySelectorAll('.category-card .category-name')).map(el => el.textContent.trim())"""
        )
        assert len(cards) >= 2, f"Expected >=2 category cards, got {cards}"
        assert "constructor" in cards and "toString" in cards, f"Prototype-named groups missing: {cards}"

        posts = page.evaluate("() => window.PKTheme.fetchAllFeedPosts({ bypassCache: true })")
        ids = [p["id"] for p in posts]
        assert len(posts) == 4, f"Expected all 4 posts, got {ids}"
        assert set(ids) == {"constructor", "toString", "valueOf", "normal-1"}, f"Missing IDs: {ids}"
        assert not sess.all_errors, f"Unexpected errors: {sess.all_errors}"


@register_test(
    5,
    "F9",
    "T5_PROTO_02",
    "Object.prototype and document-ID collisions in Auto-TOC and Related Posts",
)
def t5_proto_02(h: E2EHarness) -> None:
    body_html = """
    <article class="post-article" data-post-id="123">
      <div class="tag-list"><span class="tag-pill" data-full-label="일상">일상</span></div>
      <nav id="postToc" class="post-toc"></nav>
      <div class="post-body">
        <h2 id="constructor">Constructor Section</h2>
        <h2 id="toString">ToString Section</h2>
        <h2 id="comments">Comments Heading</h2>
      </div>
    </article>
    <section id="relatedPosts" class="related-posts"></section>
    <section id="comments" class="comments"></section>
    """
    rel_feed = {
        "version": "1.0",
        "encoding": "UTF-8",
        "feed": {
            "openSearch$totalResults": {"$t": "3"},
            "entry": [
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-123"},
                    "title": {"$t": "Current Post 123"},
                    "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/123.html"}],
                    "category": [{"term": "일상"}],
                },
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-99123"},
                    "title": {"$t": "Different Post 99123"},
                    "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/99123.html"}],
                    "category": [{"term": "개발"}],
                },
                {
                    "id": {"$t": "tag:blogger.com,1999:blog-1.post-456"},
                    "title": {"$t": "Proto Label Post 456"},
                    "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/456.html"}],
                    "category": [{"term": "constructor-js"}],
                },
            ],
        },
    }

    with h.open_context() as (_, create_page):
        sess = create_page(None)
        page = sess.page
        shell_url = _serve_shell_html(
            page, h, body_html, path="/t5_proto_02.html", page_type="post"
        )
        page.route(
            "**/feeds/posts/summary*",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(rel_feed),
            ),
        )
        page.goto(shell_url, wait_until="load")
        page.wait_for_selector("#relatedPosts .post-card", timeout=5000)

        res = page.evaluate(
            """() => {
                const headings = Array.from(document.querySelectorAll('.post-body h2')).map(h => ({
                    text: h.textContent.trim(),
                    id: h.id,
                }));
                const commentsIdCount = document.querySelectorAll('[id="comments"]').length;
                const relatedTitles = Array.from(document.querySelectorAll('#relatedPosts .card-title')).map(el => el.textContent.trim());
                return { headings, commentsIdCount, relatedTitles };
            }"""
        )
        by_text = {h_item["text"]: h_item["id"] for h_item in res["headings"]}
        assert by_text["Constructor Section"] == "constructor", f"constructor ID overwritten: {res}"
        assert by_text["ToString Section"] == "toString", f"toString ID overwritten: {res}"
        assert by_text["Comments Heading"].startswith("sec-"), f"Colliding #comments heading not deduplicated: {res}"
        assert res["commentsIdCount"] == 1, f"Duplicate id='comments' in DOM: {res}"

        titles = res["relatedTitles"]
        assert "Current Post 123" not in titles, f"Current post not excluded: {titles}"
        assert "Different Post 99123" in titles, f"post-99123 falsely excluded by suffix '123': {titles}"
        assert titles.index("Different Post 99123") < titles.index("Proto Label Post 456"), (
            f"Proto-key label received spurious boost over earlier post: {titles}"
        )
        assert not sess.all_errors, f"Unexpected errors: {sess.all_errors}"


@register_test(
    5,
    "F7",
    "T5_STATE_01",
    "Study Space hash routing, empty-hash hashchange reset, and malformed/XSS hashes",
)
def t5_state_01(h: E2EHarness) -> None:
    with h.open_context() as (_, create_page):
        sess = create_page(None)
        page = sess.page
        dialogs: list[str] = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

        page.goto(f"{h.url_for('study.html')}#jlpt-n5", wait_until="load")
        initial = page.evaluate(
            """() => ({
                active: (document.querySelector('.study-filter-bar .is-active') || {}).textContent?.trim(),
                visible: Array.from(document.querySelectorAll('.study-card')).filter(c => !c.hidden).length,
                total: document.querySelectorAll('.study-card').length,
            })"""
        )
        assert initial["active"] == "JLPT N5", f"Expected JLPT N5 active on #jlpt-n5, got {initial}"
        assert initial["visible"] < initial["total"], f"Expected filtered subset, got {initial}"

        # Clear hash -> must reset to 전체 (all)
        page.evaluate("() => { window.location.hash = ''; }")
        wait_raf(page, 2)
        after_clear = page.evaluate(
            """() => ({
                active: (document.querySelector('.study-filter-bar .is-active') || {}).textContent?.trim(),
                visible: Array.from(document.querySelectorAll('.study-card')).filter(c => !c.hidden).length,
                total: document.querySelectorAll('.study-card').length,
            })"""
        )
        assert after_clear["active"] == "전체", f"Filter stuck after clearing hash: {after_clear}"
        assert after_clear["visible"] == after_clear["total"], (
            f"Expected all cards visible after empty hash: {after_clear}"
        )

        # Malformed percent-encoding & XSS hash
        page.evaluate("() => { window.location.hash = '#%E0%A4%A'; }")
        wait_raf(page, 2)
        page.evaluate("() => { window.location.hash = '#%3Cscript%3Ealert(1)%3C/script%3E'; }")
        wait_raf(page, 2)

        assert not dialogs, f"Unexpected dialog triggered by hash: {dialogs}"
        assert not sess.all_errors, f"Unexpected errors on hash navigation: {sess.all_errors}"


@register_test(
    5,
    "F12",
    "T5_FEED_01",
    "Negative openSearch$totalResults, stalled duplicate pages, malformed JSON, and partial-page abort",
)
def t5_feed_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        page = sess.page
        page.evaluate("() => { if (window.__pkNativeFetch) window.fetch = window.__pkNativeFetch; }")

        # (a) Negative totalResults -> stops in 1 call
        calls_a = 0

        def route_a(route: Any) -> None:
            nonlocal calls_a
            calls_a += 1
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "feed": {
                        "openSearch$totalResults": {"$t": "-5"},
                        "entry": [
                            {
                                "id": {"$t": "neg-1"},
                                "title": {"$t": "Neg 1"},
                                "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/neg1.html"}],
                            }
                        ],
                    }
                }),
            )

        page.route("**/feeds/posts/summary*", route_a)
        posts_a = page.evaluate(
            "() => { sessionStorage.clear(); return window.PKTheme.fetchAllFeedPosts({ maxPages: 5, bypassCache: true }); }"
        )
        assert calls_a == 1, f"Negative totalResults should stop in 1 call, made {calls_a}"
        assert len(posts_a) == 1
        page.unroute("**/feeds/posts/summary*", route_a)

        # (b) Stalled duplicate pages -> stops in <= 2 calls with 2 unique posts
        calls_b = 0

        def route_b(route: Any) -> None:
            nonlocal calls_b
            calls_b += 1
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "feed": {
                        "openSearch$totalResults": {"$t": "999999"},
                        "entry": [
                            {"id": {"$t": "dup-1"}, "title": {"$t": "D1"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/d1.html"}]},
                            {"id": {"$t": "dup-2"}, "title": {"$t": "D2"}, "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/d2.html"}]},
                        ],
                    }
                }),
            )

        page.route("**/feeds/posts/summary*", route_b)
        posts_b = page.evaluate(
            "() => { sessionStorage.clear(); return window.PKTheme.fetchAllFeedPosts({ maxPages: 5, bypassCache: true }); }"
        )
        assert calls_b <= 2, f"Stalled duplicate pages should stop in <=2 calls, made {calls_b}"
        assert len(posts_b) == 2
        page.unroute("**/feeds/posts/summary*", route_b)

        # (c) Malformed JSON -> rejects cleanly, no cache written
        def route_c(route: Any) -> None:
            route.fulfill(status=200, content_type="application/json", body="{bad json")

        page.route("**/feeds/posts/summary*", route_c)
        res_c = page.evaluate(
            """async () => {
                sessionStorage.clear();
                try {
                    await window.PKTheme.fetchAllFeedPosts({ useCache: true });
                    return { rejected: false, cached: sessionStorage.getItem('pk-feed-cache:__all__') };
                } catch (e) {
                    return { rejected: true, cached: sessionStorage.getItem('pk-feed-cache:__all__') };
                }
            }"""
        )
        assert res_c["rejected"] is True and res_c["cached"] is None, f"Malformed JSON handling failed: {res_c}"
        page.unroute("**/feeds/posts/summary*", route_c)

        # (d) Partial-page abort (Page 1 = 150/300, Page 2 = abort) -> rejects cleanly, no partial cache written
        calls_d = 0

        def route_d(route: Any) -> None:
            nonlocal calls_d
            calls_d += 1
            if calls_d == 1:
                entries = [
                    {"id": {"$t": f"p-{i}"}, "title": {"$t": f"P {i}"}, "link": [{"rel": "alternate", "href": f"https://pashkite.blogspot.com/p{i}.html"}]}
                    for i in range(1, 151)
                ]
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"feed": {"openSearch$totalResults": {"$t": "300"}, "entry": entries}}),
                )
            else:
                route.abort("failed")

        page.route("**/feeds/posts/summary*", route_d)
        res_d = page.evaluate(
            """async () => {
                sessionStorage.clear();
                try {
                    await window.PKTheme.fetchAllFeedPosts({ useCache: true });
                    return { rejected: false, cached: sessionStorage.getItem('pk-feed-cache:__all__') };
                } catch (e) {
                    return { rejected: true, cached: sessionStorage.getItem('pk-feed-cache:__all__') };
                }
            }"""
        )
        assert res_d["rejected"] is True and res_d["cached"] is None, f"Partial-page abort handling failed: {res_d}"
        assert not sess.page_errors, f"Unexpected page errors: {sess.page_errors}"


@register_test(
    5,
    "F3/F4/F12",
    "T5_STOR_01",
    "Corrupt sessionStorage cache (labels: null) and private-mode SecurityError resilience",
)
def t5_stor_01(h: E2EHarness) -> None:
    # (a) Corrupt sessionStorage cache: invalid JSON, then valid JSON with labels: null
    with h.open_page("home.html") as sess:
        page = sess.page
        page.evaluate("() => sessionStorage.setItem('pk-feed-cache:__all__', '{bad')")
        page.click("[data-search-toggle]")
        page.fill("#searchInput", "JLPT")
        page.wait_for_selector("#searchResults a.search-result-item", timeout=5000)
        page.keyboard.press("Escape")
        assert not sess.all_errors, f"Errors on invalid JSON cache: {sess.all_errors}"

    with h.open_page("home.html") as sess:
        page = sess.page
        page.evaluate(
            """() => {
                sessionStorage.setItem('pk-feed-cache:__all__', JSON.stringify({
                    ts: Date.now(),
                    complete: true,
                    posts: [{
                        id: '1',
                        title: 'Corrupt Entry',
                        summary: 'x',
                        labels: null,
                        url: 'https://pashkite.blogspot.com/1.html',
                    }],
                }));
            }"""
        )
        page.click("[data-search-toggle]")
        page.fill("#searchInput", "Corrupt")
        page.wait_for_selector("#searchResults a.search-result-item", timeout=5000)
        text = page.locator("#searchResults").inner_text()
        assert "Corrupt Entry" in text, f"Expected Corrupt Entry rendered cleanly, got: {text!r}"
        assert not sess.all_errors, f"Errors on labels:null cache: {sess.all_errors}"

    # (b) Private-mode SecurityError on both localStorage and sessionStorage
    with h.open_context() as (ctx, create_page):
        ctx.add_init_script(
            """() => {
                const throwSec = () => { throw new DOMException('Blocked', 'SecurityError'); };
                Object.defineProperty(window, 'localStorage', { get: throwSec, configurable: true });
                Object.defineProperty(window, 'sessionStorage', { get: throwSec, configurable: true });
            }"""
        )
        sess = create_page("home.html")
        page = sess.page
        page.click("[data-theme-toggle]")
        theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
        assert theme == "dark", f"Theme toggle failed under SecurityError: {theme}"
        page.click("[data-search-toggle]")
        page.fill("#searchInput", "JLPT")
        page.wait_for_selector("#searchResults a.search-result-item", timeout=5000)
        assert not sess.all_errors, f"Errors under storage SecurityError: {sess.all_errors}"


@register_test(
    5,
    "F4",
    "T5_UI_01",
    "Search keyboard shortcuts in inputs, regex metacharacters, and transient error retry",
)
def t5_ui_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        page = sess.page
        page.evaluate(
            """() => {
                const ta = document.createElement('textarea');
                ta.id = 't5Textarea';
                document.body.appendChild(ta);
                const ce = document.createElement('div');
                ce.id = 't5Editable';
                ce.contentEditable = 'true';
                ce.tabIndex = 0;
                document.body.appendChild(ce);
            }"""
        )
        # `/` in textarea should NOT open popover
        page.focus("#t5Textarea")
        page.keyboard.press("/")
        assert page.evaluate("() => document.getElementById('searchPopover').hidden") is True

        # `/` in contenteditable should NOT open popover
        page.focus("#t5Editable")
        page.keyboard.press("/")
        assert page.evaluate("() => document.getElementById('searchPopover').hidden") is True

        # Ctrl+K opens popover
        page.keyboard.press("Control+k")
        assert page.evaluate("() => document.getElementById('searchPopover').hidden") is False

        # Regex metacharacters cause 0 errors
        page.fill("#searchInput", r"[a-z]+.*?(foo)|^$\\")
        wait_raf(page, 2)
        page.keyboard.press("Escape")
        assert not sess.all_errors, f"Errors on shortcuts/regex input: {sess.all_errors}"

    # Transient 500 error -> close -> recover to 200 OK -> reopen retries cleanly
    with h.open_page("home.html") as sess:
        page = sess.page
        page.evaluate(
            """() => {
                sessionStorage.clear();
                if (window.__pkNativeFetch) window.fetch = window.__pkNativeFetch;
            }"""
        )
        fail_first = True

        def handle(route: Any) -> None:
            if fail_first:
                route.fulfill(status=500, content_type="text/plain", body="Server Error")
            else:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({
                        "feed": {
                            "openSearch$totalResults": {"$t": "1"},
                            "entry": [
                                {
                                    "id": {"$t": "rec-1"},
                                    "title": {"$t": "Recovered Post"},
                                    "summary": {"$t": "recovered summary"},
                                    "link": [{"rel": "alternate", "href": "https://pashkite.blogspot.com/rec.html"}],
                                }
                            ],
                        }
                    }),
                )

        page.route("**/feeds/posts/summary*", handle)
        page.click("[data-search-toggle]")
        page.wait_for_timeout(150)
        page.keyboard.press("Escape")

        fail_first = False
        page.click("[data-search-toggle]")
        page.fill("#searchInput", "Recovered")
        page.wait_for_selector("#searchResults a.search-result-item", timeout=5000)
        res_text = page.locator("#searchResults").inner_text()
        assert "Recovered Post" in res_text, f"Search did not retry after transient 500: {res_text!r}"
        assert not sess.page_errors, f"Unexpected page errors: {sess.page_errors}"


@register_test(
    5,
    "F7",
    "T5_UI_02",
    "Study Space rapid flashcard flips (click + Enter/Space) and empty filter state",
)
def t5_ui_02(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        page = sess.page
        card = page.locator("button.flashcard-inner").first

        # Rapid 9x clicks
        for _ in range(9):
            card.click()
        state = page.evaluate(
            """() => {
                const b = document.querySelector('button.flashcard-inner');
                return { flipped: b.classList.contains('is-flipped'), pressed: b.getAttribute('aria-pressed') };
            }"""
        )
        assert state["flipped"] is True and state["pressed"] == "true", f"Desync after 9 clicks: {state}"

        # Enter then Space
        card.focus()
        page.keyboard.press("Enter")
        state_enter = page.evaluate(
            """() => {
                const b = document.querySelector('button.flashcard-inner');
                return { flipped: b.classList.contains('is-flipped'), pressed: b.getAttribute('aria-pressed') };
            }"""
        )
        assert state_enter["flipped"] is False and state_enter["pressed"] == "false", (
            f"Desync after Enter: {state_enter}"
        )

        page.keyboard.press("Space")
        state_space = page.evaluate(
            """() => {
                const b = document.querySelector('button.flashcard-inner');
                return { flipped: b.classList.contains('is-flipped'), pressed: b.getAttribute('aria-pressed') };
            }"""
        )
        assert state_space["flipped"] is True and state_space["pressed"] == "true", (
            f"Desync after Space: {state_space}"
        )

        # Trigger empty filter state (0 matching cards)
        page.evaluate(
            """() => {
                const btn = document.querySelector('.study-filter-bar [data-study-filter]:not([data-study-filter="all"])');
                btn.setAttribute('data-study-filter', '__nonexistent_filter__');
                btn.click();
            }"""
        )
        empty_state = page.evaluate(
            """() => ({
                countText: (document.getElementById('studyResultCount') || {}).textContent?.trim(),
                visibleCards: Array.from(document.querySelectorAll('.study-card')).filter(c => !c.hidden).length,
            })"""
        )
        assert empty_state["countText"] == "총 0편의 학습 노트", f"Unexpected count text: {empty_state}"
        assert empty_state["visibleCards"] == 0, f"Expected 0 visible cards: {empty_state}"
        assert not sess.all_errors, f"Unexpected errors: {sess.all_errors}"


@register_test(
    5,
    "F9",
    "T5_POST_01",
    "Post utilities edge cases: no-<code> <pre>, lightbox empty src/focus, clipboard cleanup, short-doc progress",
)
def t5_post_01(h: E2EHarness) -> None:
    body_html = """
    <div id="readingProgress" role="progressbar" aria-valuenow="0"></div>
    <div id="toastContainer"></div>
    <article class="post-article">
      <div class="post-body">
        <pre id="plainPre">raw text</pre>
        <img id="imgEmptySrc" src="" width="40" height="40" />
        <img id="imgNoSrc" width="40" height="40" />
        <img id="imgNoAlt" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" width="40" height="40" />
      </div>
      <button type="button" data-share-open="true">Share</button>
    </article>
    <div id="lightbox" hidden>
      <div class="lightbox-backdrop"></div>
      <button type="button" class="lightbox-close">Close</button>
      <img class="lightbox-img" alt="" />
      <p class="lightbox-caption"></p>
    </div>
    <div id="shareModal" hidden>
      <input id="shareUrlInput" type="text" value="https://pashkite.blogspot.com/post.html" />
      <button type="button" data-copy-share="true">Copy</button>
      <button type="button" data-share-close="true">Close</button>
    </div>
    """
    head_extra = "<style>html,body{margin:0;padding:0;height:100px;overflow:hidden;}</style>"

    with h.open_context() as (_, create_page):
        sess = create_page(None)
        page = sess.page
        shell_url = _serve_shell_html(
            page,
            h,
            body_html,
            path="/t5_post_01.html",
            page_type="post",
            head_extra=head_extra,
        )
        page.goto(shell_url, wait_until="load")

        # (d) Short-doc reading progress
        prog = page.evaluate(
            """() => {
                const el = document.getElementById('readingProgress');
                return { tf: el.style.transform, val: el.getAttribute('aria-valuenow') };
            }"""
        )
        assert "NaN" not in prog["tf"] and prog["val"] == "0", f"Short-doc reading progress invalid: {prog}"

        # (a) <pre> without <code> copies "raw text" excluding "복사"
        page.click("#plainPre .code-copy-btn")
        copied = page.evaluate("() => window.__copiedText")
        assert copied == "raw text", f"Expected 'raw text', got {copied!r}"

        # (b) Lightbox empty src / no src / no alt + Escape focus return
        page.click("#imgEmptySrc")
        assert page.evaluate("() => document.getElementById('lightbox').hidden") is True, (
            "Lightbox opened on <img src=''>"
        )
        page.click("#imgNoSrc")
        assert page.evaluate("() => document.getElementById('lightbox').hidden") is True, (
            "Lightbox opened on <img> without src"
        )
        page.click("#imgNoAlt")
        lb_open = page.evaluate(
            """() => ({
                hidden: document.getElementById('lightbox').hidden,
                caption: document.querySelector('.lightbox-caption').textContent,
            })"""
        )
        assert lb_open["hidden"] is False and lb_open["caption"] == "", f"Valid no-alt lightbox failed: {lb_open}"
        page.keyboard.press("Escape")
        lb_closed = page.evaluate(
            """() => ({
                hidden: document.getElementById('lightbox').hidden,
                activeId: document.activeElement ? document.activeElement.id : '',
            })"""
        )
        assert lb_closed["hidden"] is True and lb_closed["activeId"] == "imgNoAlt", (
            f"Lightbox Escape focus return failed: {lb_closed}"
        )

        # (c) Share modal clipboard fallback when clipboard undefined/rejected + throwing execCommand -> 0 leaked textareas
        page.click("[data-share-open]")
        leak_res = page.evaluate(
            """async () => {
                Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true });
                document.execCommand = () => { throw new Error('boom'); };
                document.querySelector('[data-copy-share]').click();
                await new Promise(r => setTimeout(r, 30));
                const leaked1 = document.querySelectorAll('textarea').length;
                const toast1 = document.getElementById('toastContainer').textContent;

                Object.defineProperty(navigator, 'clipboard', {
                    value: { writeText: () => Promise.reject(new Error('denied')) },
                    configurable: true,
                });
                document.querySelector('[data-copy-share]').click();
                await new Promise(r => setTimeout(r, 30));
                const leaked2 = document.querySelectorAll('textarea').length;
                const toast2 = document.getElementById('toastContainer').textContent;
                return { leaked1, leaked2, toast1, toast2 };
            }"""
        )
        assert leak_res["leaked1"] == 0 and leak_res["leaked2"] == 0, f"Leaked textarea on fallback error: {leak_res}"
        assert "실패" in leak_res["toast1"] and "실패" in leak_res["toast2"], f"Failure toast missing: {leak_res}"
        assert not sess.all_errors, f"Unexpected errors: {sess.all_errors}"


# ===========================================================================
# Challenger 2 Specs (9 tests: T5_C2_01 .. T5_C2_09)
# ===========================================================================


@register_test(
    5,
    "F5/F14",
    "T5_C2_01",
    "Hero idle animation pauses off-screen AND on visibilitychange (tab hidden)",
)
def t5_c2_01(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800), reduced_motion="no-preference") as sess:
        page = sess.page

        def read_state() -> dict[str, Any]:
            return page.evaluate(
                """() => {
                    const stage = document.querySelector('.hero-stage');
                    const layer = document.querySelector('.hero-layer[data-depth="3"]');
                    return {
                        pausedCls: stage.classList.contains('is-paused'),
                        playState: getComputedStyle(layer).animationPlayState,
                    };
                }"""
            )

        s0 = read_state()
        assert s0["pausedCls"] is False and s0["playState"] == "running", f"Initial state not running: {s0}"

        page.evaluate("() => window.scrollTo(0, 1500)")
        page.wait_for_timeout(120)
        s1 = read_state()
        assert s1["pausedCls"] is True and s1["playState"] == "paused", f"Off-screen did not pause: {s1}"

        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(120)
        s2 = read_state()
        assert s2["pausedCls"] is False and s2["playState"] == "running", f"Back on-screen did not resume: {s2}"

        page.evaluate(
            """() => {
                Object.defineProperty(document, 'hidden', { value: true, configurable: true });
                document.dispatchEvent(new Event('visibilitychange'));
            }"""
        )
        s3 = read_state()
        assert s3["pausedCls"] is True and s3["playState"] == "paused", f"visibilitychange hidden did not pause: {s3}"

        page.evaluate(
            """() => {
                Object.defineProperty(document, 'hidden', { value: false, configurable: true });
                document.dispatchEvent(new Event('visibilitychange'));
            }"""
        )
        s4 = read_state()
        assert s4["pausedCls"] is False and s4["playState"] == "running", f"visibilitychange visible did not resume: {s4}"
        assert not sess.all_errors


@register_test(
    5,
    "F7",
    "T5_C2_02",
    "bloggerTheme postCard preserves all labels for Study filter (>=3 labels parity)",
)
def t5_c2_02(h: E2EHarness) -> None:
    # Static XML check on bloggerTheme postCard / postCardBody
    root = h.theme_tree
    post_card_body = None
    for inc in root.findall(f".//{B_NS}includable"):
        if inc.attrib.get("id") == "postCardBody":
            post_card_body = inc
            break
    assert post_card_body is not None, "postCardBody includable not found in bloggerTheme"
    xml_str = ET.tostring(post_card_body, encoding="unicode")
    assert "data-all-labels" in xml_str or "data-labels" in xml_str, (
        "postCardBody lacks full-label carrier (data-all-labels / data-labels) for >=3 labels"
    )

    # Playwright parity check on study.html
    with h.open_page("study.html") as sess:
        page = sess.page
        hidden_after_vocab = page.evaluate(
            """() => {
                const card = document.querySelector('.study-card');
                card.removeAttribute('data-labels');
                card.removeAttribute('data-category');
                const tagList = card.querySelector('.tag-list');
                tagList.innerHTML = '<span class="tag-pill" data-full-label="공부-일본어-JLPT N5">JLPT N5</span>' +
                    '<span class="tag-pill" data-full-label="공부-일본어-문법">문법</span>' +
                    '<span class="tag-overflow">+1</span>';
                const carrier = document.createElement('span');
                carrier.className = 'sr-only';
                carrier.setAttribute('data-all-labels', 'true');
                carrier.textContent = '공부-일본어-JLPT N5,공부-일본어-문법,공부-일본어-어휘,';
                card.querySelector('.card-body').insertBefore(carrier, tagList);
                document.getElementById('vocab').click();
                return card.hidden;
            }"""
        )
        assert hidden_after_vocab is False, "3-label card with data-all-labels was hidden when #vocab clicked"
        assert not sess.all_errors


@register_test(
    5,
    "F1/F2",
    "T5_C2_03",
    "Build pipeline JSON-LD </script> breakout safety",
    needs_browser=False,
)
def t5_c2_03(h: E2EHarness) -> None:
    build_py = h.target_dir / "scripts" / "build.py"
    assert build_py.is_file(), f"scripts/build.py not found at {build_py}"
    spec = importlib.util.spec_from_file_location("pk_build_t5", str(build_py))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert hasattr(mod, "safe_json_for_script"), "scripts/build.py missing safe_json_for_script helper"

    payload = {"headline": "Test </script><script>alert(1)</script> & </SCRIPT>"}
    serialized = mod.safe_json_for_script(payload)
    assert "</script>" not in serialized.lower(), f"Unescaped </script> in serialized JSON: {serialized!r}"
    assert json.loads(serialized) == payload, "safe_json_for_script round-trip mismatch"


@register_test(
    5,
    "F3/F14",
    "T5_C2_04",
    "Exhaustive WCAG AA contrast audit (Light & Dark, all 4 pages + search .title-hl)",
)
def t5_c2_04(h: E2EHarness) -> None:
    selectors = [
        ".card-meta",
        ".count-badge",
        ".tag-pill",
        ".title-hl",
        ".flashcard-cue",
        ".stage-stat-label",
        ".btn-primary",
        ".btn-secondary",
    ]
    failures: list[str] = []

    for theme in ("light", "dark"):
        for fname in REQUIRED_PREVIEW_PAGES:
            with h.open_page(fname, viewport=(1280, 800)) as sess:
                page = sess.page
                page.evaluate("(m) => window.PKTheme.setTheme(m)", theme)
                page.wait_for_timeout(260)
                if fname == "home.html":
                    page.click("[data-search-toggle]")
                    page.fill("#searchInput", "일본어")
                    page.wait_for_selector("#searchResults .title-hl", timeout=5000)

                for sel in selectors:
                    handles = page.locator(sel).element_handles()
                    for handle in handles[:8]:
                        info = page.evaluate(
                            """(el) => {
                                const r = el.getBoundingClientRect();
                                const cs = getComputedStyle(el);
                                if (r.width < 1 || r.height < 1 || cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) {
                                    return null;
                                }
                                return {
                                    color: cs.color,
                                    fontSize: parseFloat(cs.fontSize) || 14,
                                    fontWeight: parseInt(cs.fontWeight, 10) || 400,
                                    text: (el.textContent || '').trim().slice(0, 24),
                                };
                            }""",
                            handle,
                        )
                        if not info or not info["text"]:
                            continue
                        fg_rgba = parse_css_color(info["color"])
                        if not fg_rgba:
                            continue
                        bg_rgb = _compute_effective_bg(page, handle)
                        fg_rgb = _blend_over(fg_rgba, bg_rgb)
                        ratio = contrast_ratio(fg_rgb, bg_rgb)
                        is_large = info["fontSize"] >= 24.0 or (
                            info["fontSize"] >= 18.66 and info["fontWeight"] >= 700
                        )
                        threshold = 3.0 if is_large else 4.5
                        if ratio < threshold:
                            failures.append(
                                f"{fname}[{theme}] {sel} ({info['text']!r}): ratio={ratio:.2f} < {threshold} (fg={fg_rgb}, bg={bg_rgb})"
                            )

    assert not failures, "WCAG AA contrast failures:\n  " + "\n  ".join(failures[:12])


@register_test(
    5,
    "F5/F7/F14",
    "T5_C2_05",
    "24-matrix visual geometry and mobile 375px Hero non-overlap (4 pages x 2 themes x 3 viewports)",
)
def t5_c2_05(h: E2EHarness) -> None:
    viewports = ((1280, 800), (768, 1024), (375, 812))
    for vp in viewports:
        for fname in REQUIRED_PREVIEW_PAGES:
            with h.open_page(fname, viewport=vp) as sess:
                page = sess.page
                for theme in ("light", "dark"):
                    page.evaluate("(m) => window.PKTheme.setTheme(m)", theme)
                    wait_raf(page, 2)
                    label = f"{fname}@{vp[0]}x{vp[1]}[{theme}]"
                    assert_no_horizontal_overflow(page, label=label)

                    # Single-line .tag-list check across all visible cards
                    tag_issues = page.evaluate(
                        """() => {
                            const bad = [];
                            for (const tl of document.querySelectorAll('.tag-list')) {
                                const r = tl.getBoundingClientRect();
                                if (r.width < 1 || r.height < 1) continue;
                                const kids = Array.from(tl.children).filter(c => c.getBoundingClientRect().height > 0);
                                if (kids.length === 0) continue;
                                const tops = kids.map(c => c.getBoundingClientRect().top);
                                const spread = Math.max(...tops) - Math.min(...tops);
                                if (r.height > 44 || spread > 6) {
                                    bad.push({ height: Math.round(r.height), spread: Math.round(spread) });
                                }
                            }
                            return bad;
                        }"""
                    )
                    assert not tag_issues, f"Multi-line .tag-list on {label}: {tag_issues}"

                    if fname == "study.html":
                        study_geom = page.evaluate(
                            """() => {
                                const bar = document.querySelector('.study-filter-bar');
                                const main = document.querySelector('main.main-column');
                                const inside = Boolean(bar && main && main.contains(bar));
                                const br = bar ? bar.getBoundingClientRect() : null;
                                const mr = main ? main.getBoundingClientRect() : null;
                                const withinBounds = Boolean(br && mr && br.left >= mr.left - 2 && br.right <= mr.right + 2);
                                const clippedFaces = [];
                                for (const f of document.querySelectorAll('.flashcard-face')) {
                                    if (f.scrollHeight > f.clientHeight + 2) {
                                        clippedFaces.push({ sh: f.scrollHeight, ch: f.clientHeight });
                                    }
                                }
                                return { inside, withinBounds, clippedFaces };
                            }"""
                        )
                        assert study_geom["inside"] and study_geom["withinBounds"], (
                            f".study-filter-bar outside main.main-column on {label}: {study_geom}"
                        )
                        assert not study_geom["clippedFaces"], (
                            f".flashcard-face overflow on {label}: {study_geom['clippedFaces']}"
                        )

                    if fname == "home.html" and vp == (375, 812):
                        overlap = page.evaluate(
                            """() => {
                                const d4 = document.querySelector('.hero-layer[data-depth="4"]').getBoundingClientRect();
                                const h2 = document.querySelector('.hero-layer[data-depth="2"] .stage-heading').getBoundingClientRect();
                                const ox = Math.max(0, Math.min(d4.right, h2.right) - Math.max(d4.left, h2.left));
                                const oy = Math.max(0, Math.min(d4.bottom, h2.bottom) - Math.max(d4.top, h2.top));
                                return {
                                    area: Math.round(ox * oy),
                                    d4: { t: Math.round(d4.top), b: Math.round(d4.bottom), l: Math.round(d4.left), r: Math.round(d4.right) },
                                    h2: { t: Math.round(h2.top), b: Math.round(h2.bottom), l: Math.round(h2.left), r: Math.round(h2.right) },
                                };
                            }"""
                        )
                        assert overlap["area"] == 0, (
                            f"Mobile Hero depth=4 overlaps depth=2 .stage-heading on {label}: {overlap}"
                        )


@register_test(
    5,
    "F3",
    "T5_C2_06",
    "Rendered-pixel non-neon verification via Pillow HSV scan (all 4 pages, Light & Dark)",
)
def t5_c2_06(h: E2EHarness) -> None:
    neon_hits: list[str] = []
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname, viewport=(1280, 800)) as sess:
            page = sess.page
            for theme in ("light", "dark"):
                page.evaluate("(m) => window.PKTheme.setTheme(m)", theme)
                wait_raf(page, 2)
                png_bytes = page.screenshot(full_page=True)
                img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
                # Sample pixels efficiently while covering every unique color in the rendered PNG
                colors = img.getcolors(maxcolors=2_000_000)
                if colors is None:
                    img_small = img.resize((img.width // 2, img.height // 2))
                    colors = img_small.getcolors(maxcolors=2_000_000) or []
                for count, (r, g, b) in colors:
                    h_norm, s_hsv, v_val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                    h_deg = h_norm * 360.0
                    in_neon_band = (80.0 <= h_deg <= 210.0) or (260.0 <= h_deg <= 345.0)
                    if in_neon_band and s_hsv >= 0.85 and v_val >= 0.85:
                        neon_hits.append(
                            f"{fname}[{theme}] rgb({r},{g},{b}) hue={h_deg:.1f} S={s_hsv:.2f} V={v_val:.2f} px={count}"
                        )
                        break

    assert not neon_hits, f"Rendered neon pixels detected: {neon_hits}"


@register_test(
    5,
    "F7/F8/F14",
    "T5_C2_07",
    "Reduced-motion flashcard face swap and hybrid desktop touch pointer guard",
)
def t5_c2_07(h: E2EHarness) -> None:
    # Context A: reduced_motion="reduce" on study.html
    with h.open_page("study.html", reduced_motion="reduce") as sess:
        page = sess.page
        btn = page.locator("button.flashcard-inner").first
        btn.click()
        state = page.evaluate(
            """() => {
                const b = document.querySelector('button.flashcard-inner');
                const front = b.querySelector('.flashcard-front');
                const back = b.querySelector('.flashcard-back');
                return {
                    transform: getComputedStyle(b).transform,
                    frontDisplay: getComputedStyle(front).display,
                    backDisplay: getComputedStyle(back).display,
                    pressed: b.getAttribute('aria-pressed'),
                };
            }"""
        )
        assert state["transform"] == "none", f"Expected transform:none under reduced-motion: {state}"
        assert state["frontDisplay"] == "none", f"Expected front display:none: {state}"
        assert state["backDisplay"] == "flex", f"Expected back display:flex: {state}"
        assert state["pressed"] == "true"
        assert not sess.all_errors

    # Context B: desktop fine-pointer viewport receiving touch PointerEvent on [data-tilt]
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        page = sess.page
        res = page.evaluate(
            """async () => {
                const card = document.querySelector('[data-tilt]');
                const rect = card.getBoundingClientRect();
                card.dispatchEvent(new PointerEvent('pointermove', {
                    pointerType: 'touch',
                    clientX: rect.left + rect.width * 0.25,
                    clientY: rect.top + rect.height * 0.25,
                    bubbles: true,
                }));
                await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                return {
                    tilting: card.classList.contains('is-tilting'),
                    inlineTf: card.style.transform,
                };
            }"""
        )
        assert res["tilting"] is False and res["inlineTf"] == "", f"Touch pointermove tilted card: {res}"
        assert not sess.all_errors


@register_test(
    5,
    "F2/F8/F9",
    "T5_C2_08",
    "All-page No-JS graceful degradation and empty .post-toc:empty hygiene",
)
def t5_c2_08(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname, java_script_enabled=False) as sess:
            page = sess.page
            vis = page.evaluate(
                """() => {
                    const revealOps = Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity));
                    const articleOps = Array.from(document.querySelectorAll('article')).map(el => parseFloat(getComputedStyle(el).opacity));
                    const imgOps = Array.from(document.querySelectorAll('img[src]')).filter(i => i.getAttribute('src')).map(el => parseFloat(getComputedStyle(el).opacity));
                    return {
                        minReveal: revealOps.length ? Math.min(...revealOps) : 1,
                        minArticle: articleOps.length ? Math.min(...articleOps) : 1,
                        minImg: imgOps.length ? Math.min(...imgOps) : 1,
                    };
                }"""
            )
            assert vis["minReveal"] >= 0.99, f"Hidden [data-reveal] in No-JS on {fname}: {vis}"
            assert vis["minArticle"] >= 0.99, f"Hidden <article> in No-JS on {fname}: {vis}"
            assert vis["minImg"] >= 0.99, f"Hidden <img> in No-JS on {fname}: {vis}"

    # Empty #postToc must collapse to display:none (height 0)
    with h.open_page("post.html", java_script_enabled=False) as sess:
        page = sess.page
        toc_state = page.evaluate(
            """() => {
                const toc = document.getElementById('postToc');
                toc.innerHTML = '';
                const cs = getComputedStyle(toc);
                const r = toc.getBoundingClientRect();
                return { display: cs.display, height: r.height };
            }"""
        )
        assert toc_state["display"] == "none" and toc_state["height"] == 0, (
            f"Empty #postToc rendered visible box: {toc_state}"
        )


@register_test(
    5,
    "F1/F6/F7",
    "T5_C2_09",
    "bloggerTheme XML a11y (flashcard aria-label) and PopularPosts1 rank 10 formatting",
    needs_browser=False,
)
def t5_c2_09(h: E2EHarness) -> None:
    root = h.theme_tree
    # 1. Every button.flashcard-inner inside Blog1 has non-empty aria-label
    blog_widget = None
    pop_widget = None
    for w in root.findall(f".//{B_NS}widget"):
        wid = w.attrib.get("id")
        if wid == "Blog1":
            blog_widget = w
        elif wid == "PopularPosts1":
            pop_widget = w

    assert blog_widget is not None, "Blog1 widget not found"
    assert pop_widget is not None, "PopularPosts1 widget not found"

    flashcard_btns = [
        el
        for el in blog_widget.iter()
        if el.tag.endswith("button") and "flashcard-inner" in (el.attrib.get("class") or "")
    ]
    assert len(flashcard_btns) >= 1, "No button.flashcard-inner found inside Blog1"
    for btn in flashcard_btns:
        label = (btn.attrib.get("aria-label") or "").strip()
        assert label, f"button.flashcard-inner missing aria-label: {ET.tostring(btn, encoding='unicode')[:200]}"

    # 2. PopularPosts1 guards leading '0' with data:idx lt 9 (no unconditional 010)
    pop_xml = ET.tostring(pop_widget, encoding="unicode")
    assert not re.search(r"class=['\"]popular-rank['\"]\s*>\s*0\s*<", pop_xml), (
        "PopularPosts1 unconditionally prepends '0' before rank expression (produces 010 for rank 10)"
    )
    assert "data:idx lt 9" in pop_xml or "data:idx &lt; 9" in pop_xml, (
        "PopularPosts1 missing 'data:idx lt 9' guard for leading zero"
    )
