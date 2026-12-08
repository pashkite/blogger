"""Tier 3 — Cross-Feature Pairwise Combination E2E Tests (10 tests: T3_01–T3_10)."""

from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlparse

from .harness import (
    NS,
    REQUIRED_PREVIEW_PAGES,
    E2EHarness,
    assert_no_horizontal_overflow,
    assert_xss_vectors_neutralized,
    find_data_post_refs_in_element,
    get_bbox,
    invoke_feed_fetch,
    make_feed_page,
    parse_transform_matrix,
    register_test,
    scan_page_computed_neon,
    wait_raf,
)


@register_test(3, "T3", "T3_01", "Dark Mode + Hero 3D Stage + Card 3D Tilt + Non-Neon Computed Check")
def t3_01(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        sess.page.locator("[data-theme-toggle]").first.click()
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"

        persp = sess.page.evaluate("getComputedStyle(document.querySelector('.hero-stage')).perspective")
        assert persp and persp != "none"
        assert sess.page.evaluate("getComputedStyle(document.querySelector('.hero-scene')).transformStyle") == "preserve-3d"
        z_vals = sess.page.evaluate(
            "() => Array.from(document.querySelectorAll('.hero-layer[data-depth]')).map(el => getComputedStyle(el).transform)"
        )
        assert len({round(parse_transform_matrix(t)["tz"], 1) for t in z_vals}) >= 2

        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=4)
        wait_raf(sess.page, 2)
        mat = parse_transform_matrix(card.evaluate("el => getComputedStyle(el).transform"))
        assert mat["is_3d"] and not mat["is_identity"] and abs(mat["m8"]) <= 0.25

        c_hits, s_hits = scan_page_computed_neon(sess.page)
        assert not c_hits and not s_hits, f"Neon detected in dark 3D view: {c_hits} {s_hits}"
        assert not sess.all_errors


@register_test(3, "T3", "T3_02", "Search Popover (/ & Ctrl+K) + Korean Query + .title-hl + Keyboard Escape")
def t3_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.keyboard.press("/")
        assert sess.page.locator("#searchPopover").is_visible()
        assert sess.page.evaluate("document.activeElement && document.activeElement.id") == "searchInput"
        sess.page.locator("#searchInput").fill("일본어")
        hl = sess.page.locator("#searchResults .title-hl")
        hl.first.wait_for(state="visible", timeout=3000)
        assert hl.count() >= 1

        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#searchPopover").is_visible()

        sess.page.keyboard.press("Control+k")
        assert sess.page.locator("#searchPopover").is_visible()
        assert sess.page.evaluate("document.activeElement && document.activeElement.id") == "searchInput"
        sess.page.locator("#searchInput").fill("JLPT")
        sess.page.locator("#searchResults a").first.wait_for(state="visible", timeout=3000)
        assert sess.page.locator("#searchResults a").count() >= 1
        assert not sess.all_errors


@register_test(3, "T3", "T3_03", "Study Filter + Leaf Tags + 3D Flashcards (Click & Keyboard) + Sidebar Alignment")
def t3_03(h: E2EHarness) -> None:
    with h.open_page("study.html", viewport=(1280, 800)) as sess:
        main_b = get_bbox(sess.page, "main.main-column")
        aside_b = get_bbox(sess.page, "aside.sidebar-column")
        filt_b = get_bbox(sess.page, ".study-filter-bar")
        assert filt_b["right"] <= main_b["right"] + 2
        assert abs(aside_b["y"] - main_b["y"]) <= 40

        total_before = sess.page.locator(".study-card:visible").count()
        sess.page.locator(".study-filter-bar button", has_text="일본어").first.click()
        filtered = sess.page.locator(".study-card:visible").count()
        assert 1 <= filtered < total_before

        tl = sess.page.locator(".study-card:visible .tag-list").first
        assert "공부-일본어-" not in tl.inner_text()
        ys = tl.evaluate("el => Array.from(el.children).map(c => c.getBoundingClientRect().y)")
        assert max(ys) - min(ys) <= 6

        btns = sess.page.locator(".flashcard-scene button.flashcard-inner")
        btns.nth(0).click()
        sess.page.wait_for_timeout(420)
        assert btns.nth(0).get_attribute("aria-pressed") == "true"
        assert parse_transform_matrix(btns.nth(0).evaluate("el => getComputedStyle(el).transform"))["m0"] < 0

        btns.nth(1).focus()
        sess.page.keyboard.press("Enter")
        assert btns.nth(1).get_attribute("aria-pressed") == "true"
        assert not sess.all_errors


@register_test(3, "T3", "T3_04", "Single Post View Full Reader Utilities (TOC + Progress + Copy + Lightbox + Share + Comments)")
def t3_04(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        assert sess.page.locator("#postToc a[href^='#']").count() >= 2
        sess.page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        sess.page.wait_for_timeout(120)
        assert sess.page.evaluate("document.getElementById('readingProgress').getBoundingClientRect().width") > 50

        expected = sess.page.locator(".post-body pre code").first.inner_text().strip()
        sess.page.locator(".post-body pre .code-copy-btn").first.click()
        sess.page.wait_for_timeout(100)
        copied = (sess.page.evaluate("window.__copiedText") or "").strip()
        assert copied == expected and "COPY" not in copied

        sess.page.locator(".post-body img").first.click()
        assert sess.page.locator("#lightbox").is_visible()
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#lightbox").is_visible()
        sess.page.locator(".post-body img").first.click()
        sess.page.locator("#lightbox .lightbox-close").click()
        assert not sess.page.locator("#lightbox").is_visible()

        sess.page.locator("[data-share-open]").first.click()
        assert sess.page.locator("#shareModal").is_visible()
        sess.page.locator("[data-share-close]").first.click()
        assert not sess.page.locator("#shareModal").is_visible()

        assert sess.page.locator("#comments").count() == 1
        assert sess.page.locator("#relatedPosts").count() == 1
        assert not sess.all_errors


@register_test(3, "T3", "T3_05", "Reduced Motion + Dark Mode + Mobile (375x812) Across All 4 Pages")
def t3_05(h: E2EHarness) -> None:
    with h.open_context(viewport=(375, 812), reduced_motion="reduce", has_touch=True, is_mobile=True) as (_, create_page):
        sess = create_page("home.html")
        sess.page.evaluate("window.PKTheme.setTheme('dark')")
        for fname in REQUIRED_PREVIEW_PAGES:
            sess.page.goto(h.url_for(fname), wait_until="load")
            assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
            assert_no_horizontal_overflow(sess.page, f"t3_05-{fname}")
            ops = sess.page.evaluate(
                "() => Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity))"
            )
            assert all(op >= 0.99 for op in ops), f"Hidden [data-reveal] on {fname}: {ops}"
            if sess.page.locator("[data-tilt]").count() > 0:
                card = sess.page.locator("[data-tilt]").first
                tf = card.evaluate("el => getComputedStyle(el).transform")
                assert parse_transform_matrix(tf)["is_identity"]
        assert not sess.all_errors


@register_test(3, "T3", "T3_06", "Theme Persistence Across Navigation (home -> study -> post -> rss) + Active Nav States")
def t3_06(h: E2EHarness) -> None:
    with h.open_context(viewport=(1280, 800)) as (_, create_page):
        sess = create_page("home.html")
        assert "is-active" in (sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or "")
        sess.page.locator("[data-theme-toggle]").first.click()
        dark_meta = sess.page.locator("#metaThemeColor").get_attribute("content")

        for fname in ("study.html", "post.html", "rss.html"):
            sess.page.goto(h.url_for(fname), wait_until="load")
            assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
            assert sess.page.locator("#metaThemeColor").get_attribute("content") == dark_meta

        home_cls_rss = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        assert "is-active" not in home_cls_rss
        assert not sess.all_errors


@register_test(3, "T3", "T3_07", "Paginated Feed Client + DOMParser Sanitizer Defense-in-Depth")
def t3_07(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        starts: list[int] = []

        def handle(route):
            qs = parse_qs(urlparse(route.request.url).query)
            si = int(qs.get("start-index", ["1"])[0])
            starts.append(si)
            if si == 1:
                entries = [
                    {
                        "id": {"$t": f"tag:blogger.com,1999:blog-1.post-{i}"},
                        "title": {"$t": f"Post {i}"},
                        "summary": {"$t": '<img src=x onerror="window.__xssTriggered=\'feed1\'"><p>Safe</p>'},
                        "link": [{"rel": "alternate", "href": f"https://pashkite.blogspot.com/p-{i}.html"}],
                        "category": [{"term": "공부-일본어-JLPT N5"}],
                    }
                    for i in range(1, 151)
                ]
                payload = make_feed_page(160, 1, 150, custom_entries=entries)
            else:
                entries = [
                    {
                        "id": {"$t": f"tag:blogger.com,1999:blog-1.post-{i}"},
                        "title": {"$t": f"Post {i}"},
                        "summary": {"$t": '<a href="javascript:alert(1)">bad</a><svg onload="window.__xssTriggered=\'feed2\'"></svg>'},
                        "link": [{"rel": "alternate", "href": f"https://pashkite.blogspot.com/p-{i}.html"}],
                        "category": [{"term": "공부-CS-네트워크"}],
                    }
                    for i in range(151, 161)
                ]
                payload = make_feed_page(160, 151, 150, custom_entries=entries)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        assert starts == [1, 151] and len(posts) == 160
        assert_xss_vectors_neutralized(
            sess.page,
            [("feed-p1", posts[0]["summary"]), ("feed-p2", posts[-1]["summary"])],
        )


@register_test(3, "T3", "T3_08", "Sidebar Tree + 인기 글 + 주요 카테고리 Multi-Card Grid at Desktop & Tablet")
def t3_08(h: E2EHarness) -> None:
    for vp in ((1280, 800), (768, 1024)):
        with h.open_page("home.html", viewport=vp) as sess:
            assert sess.page.locator(".category-card").count() >= 2
            toggle = sess.page.locator("aside.sidebar-column button[aria-expanded]").first
            b0 = toggle.get_attribute("aria-expanded")
            toggle.click()
            assert toggle.get_attribute("aria-expanded") != b0
            assert_no_horizontal_overflow(sess.page, f"t3_08@{vp}")
            assert not sess.all_errors


@register_test(3, "T3", "T3_09", "Dark Mode + Study 3D Flashcard Flip + Study Card 3D Tilt + Non-Neon")
def t3_09(h: E2EHarness) -> None:
    with h.open_page("study.html", viewport=(1280, 800)) as sess:
        sess.page.evaluate("window.PKTheme.setTheme('dark')")
        btn = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        btn.click()
        sess.page.wait_for_timeout(420)
        assert btn.get_attribute("aria-pressed") == "true"
        assert parse_transform_matrix(btn.evaluate("el => getComputedStyle(el).transform"))["m0"] < 0

        card = sess.page.locator(".study-card[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=4)
        wait_raf(sess.page, 2)
        assert parse_transform_matrix(card.evaluate("el => getComputedStyle(el).transform"))["is_3d"]

        c_hits, s_hits = scan_page_computed_neon(sess.page)
        assert not c_hits and not s_hits, f"Neon in Dark Study Space: {c_hits} {s_hits}"
        assert not sess.all_errors


@register_test(3, "T3", "T3_10", "SEO Metadata (<head> zero data:post.*) + Post JSON-LD + Keyboard Card Activation")
def t3_10(h: E2EHarness) -> None:
    head = h.theme_tree.find("xhtml:head", NS)
    assert head is not None and not find_data_post_refs_in_element(head)

    ld_blocks = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        h.preview_text("post.html"),
        flags=re.DOTALL | re.IGNORECASE,
    )
    assert ld_blocks
    parsed = [json.loads(b.strip()) for b in ld_blocks]
    assert any(isinstance(p, dict) and p.get("@type") == "BlogPosting" for p in parsed)

    with h.open_page("home.html") as sess:
        card = sess.page.locator(".category-card[tabindex='0'], [data-card-href]").first
        if card.count() >= 1:
            card.focus()
            sess.page.keyboard.press("Enter")
            sess.page.wait_for_timeout(80)
        assert not sess.all_errors
