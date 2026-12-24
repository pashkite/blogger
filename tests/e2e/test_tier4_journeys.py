"""Tier 4 — Real-World End-to-End User Journeys (8 journeys: T4_01–T4_08)."""

from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlparse

from .harness import (
    B_NS,
    NS,
    REQUIRED_PREVIEW_PAGES,
    SINGLETON_HTML_IDS,
    XHTML,
    E2EHarness,
    assert_no_horizontal_overflow,
    assert_xss_vectors_neutralized,
    find_data_post_refs_in_element,
    find_top_level_function_names,
    get_bbox,
    invoke_feed_fetch,
    make_feed_page,
    parse_transform_matrix,
    register_test,
    wait_raf,
)


@register_test(4, "T4", "T4_01", "Reader Journey: Home -> Search -> Post -> TOC/Progress/Copy/Lightbox/Share/Comments")
def t4_01(h: E2EHarness) -> None:
    with h.open_context(viewport=(1280, 800)) as (_, create_page):
        sess = create_page("home.html")
        # 1. Search via '/' shortcut
        sess.page.keyboard.press("/")
        assert sess.page.locator("#searchPopover").is_visible()
        sess.page.locator("#searchInput").fill("일본어")
        sess.page.locator("#searchResults .title-hl").first.wait_for(state="visible", timeout=3000)

        # 2. Navigate to post.html
        sess.page.goto(h.url_for("post.html"), wait_until="load")
        assert sess.page.locator("#postToc a[href^='#']").count() >= 2

        # 3. Scroll and verify reading progress
        sess.page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        sess.page.wait_for_timeout(120)
        assert sess.page.evaluate("document.getElementById('readingProgress').getBoundingClientRect().width") > 50

        # 4. Copy code cleanly
        expected_code = sess.page.locator(".post-body pre code").first.inner_text().strip()
        sess.page.locator(".post-body pre .code-copy-btn").first.click()
        sess.page.wait_for_timeout(100)
        copied = (sess.page.evaluate("window.__copiedText") or "").strip()
        assert copied == expected_code and "COPY" not in copied

        # 5. Lightbox open + close via backdrop + close via Escape
        img = sess.page.locator(".post-body img").first
        lb = sess.page.locator("#lightbox")
        img.click()
        assert lb.is_visible()
        lb_box = lb.bounding_box()
        assert lb_box is not None
        sess.page.mouse.click(lb_box["x"] + 8, lb_box["y"] + 8)
        assert not lb.is_visible()
        img.click()
        assert lb.is_visible()
        sess.page.keyboard.press("Escape")
        assert not lb.is_visible()

        # 6. Share modal + native comments
        sess.page.locator("[data-share-open]").first.click()
        assert sess.page.locator("#shareModal").is_visible()
        sess.page.locator("[data-share-close]").first.click()
        assert not sess.page.locator("#shareModal").is_visible()
        assert sess.page.locator("#comments").is_visible()
        assert not sess.all_errors, f"Reader journey errors: {sess.all_errors}"


@register_test(4, "T4", "T4_02", "Learner Journey: Home -> 공부 Label Sticker -> Filter -> 3D Flashcards -> Dark Mode Persistence")
def t4_02(h: E2EHarness) -> None:
    with h.open_context(viewport=(1280, 800)) as (_, create_page):
        sess = create_page("home.html")
        # 1. Click the 공부 label sticker
        cta = sess.page.locator("#categories a[href*='study']").first
        assert cta.count() >= 1
        cta.click()
        sess.page.wait_for_load_state("load")
        assert "study.html" in sess.page.url

        # 2. Filter 일본어
        sess.page.locator(".study-filter-bar button", has_text="일본어").first.click()
        assert sess.page.locator(".study-card:visible").count() >= 1
        assert "공부-일본어-" not in sess.page.locator(".study-card:visible .tag-list").first.inner_text()

        # 3. Flip flashcard #1 via click & #2 via keyboard
        btns = sess.page.locator(".flashcard-scene button.flashcard-inner")
        btns.nth(0).click()
        sess.page.wait_for_timeout(420)
        assert btns.nth(0).get_attribute("aria-pressed") == "true"
        assert parse_transform_matrix(btns.nth(0).evaluate("el => getComputedStyle(el).transform"))["m0"] < 0
        btns.nth(1).focus()
        sess.page.keyboard.press("Space")
        assert btns.nth(1).get_attribute("aria-pressed") == "true"

        # 4. Toggle dark mode & verify persistence across reload
        sess.page.locator("[data-theme-toggle]").first.click()
        sess.page.reload(wait_until="load")
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        assert sess.page.evaluate("localStorage.getItem('pk-theme')") == "dark"
        assert not sess.all_errors, f"Learner journey errors: {sess.all_errors}"


@register_test(4, "T4", "T4_03", "Subscriber Journey: Home -> RSS Page -> Active Nav -> Unified Pill Buttons -> Copy RSS URL")
def t4_03(h: E2EHarness) -> None:
    with h.open_context(viewport=(1280, 800)) as (_, create_page):
        sess = create_page("home.html")
        sess.page.goto(h.url_for("rss.html"), wait_until="load")

        home_cls = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        assert "is-active" not in home_cls, "홈 must NOT be active on rss.html"

        # Unified pill styling check
        email_btn = sess.page.locator("main.main-column a, main.main-column button", has_text="이메일").first
        copy_btn = sess.page.locator("main.main-column button", has_text="복사").first
        feedly_btn = sess.page.locator("main.main-column a", has_text="Feedly").first
        heights = []
        for btn in (email_btn, copy_btn, feedly_btn):
            st = btn.evaluate(
                "el => ({ br: parseFloat(getComputedStyle(el).borderTopLeftRadius), h: el.getBoundingClientRect().height, pt: parseFloat(getComputedStyle(el).paddingTop) })"
            )
            assert st["br"] >= 8 and st["pt"] >= 6, f"Unstyled RSS CTA button: {st}"
            heights.append(st["h"])
        assert max(heights) - min(heights) <= 10

        # Copy RSS URL
        inp_val = sess.page.locator("main.main-column input[readonly], main.main-column .rss-url-input").first.input_value()
        copy_btn.click()
        sess.page.wait_for_timeout(100)
        assert sess.page.evaluate("window.__copiedText") == inp_val
        assert "feedly.com" in (feedly_btn.get_attribute("href") or "")
        assert not sess.all_errors, f"Subscriber journey errors: {sess.all_errors}"


@register_test(4, "T4", "T4_04", "Mobile Reader Journey (375x812): All 4 Pages, Zero Overflow, Touch-Safe Cards & Flashcards")
def t4_04(h: E2EHarness) -> None:
    with h.open_context(viewport=(375, 812), has_touch=True, is_mobile=True) as (_, create_page):
        sess = create_page("home.html")
        for fname in REQUIRED_PREVIEW_PAGES:
            sess.page.goto(h.url_for(fname), wait_until="load")
            assert_no_horizontal_overflow(sess.page, f"mobile-journey-{fname}")
            # Header controls inside viewport
            for sel in ("[data-search-toggle]", "[data-theme-toggle]"):
                b = get_bbox(sess.page, sel)
                assert b["right"] <= 376
            if fname == "home.html":
                card = sess.page.locator("[data-tilt]").first
                card.scroll_into_view_if_needed()
                box = card.bounding_box()
                assert box is not None
                # Tap the paper margin: a tap on the photo or title rightly opens the post.
                sess.page.touchscreen.tap(box["x"] + box["width"] * 0.5, box["y"] + box["height"] - 8)
                wait_raf(sess.page, 2)
                assert parse_transform_matrix(card.evaluate("el => getComputedStyle(el).transform"))["is_identity"]
            if fname == "study.html":
                fc = sess.page.locator(".flashcard-scene button.flashcard-inner").first
                fc.tap()
                assert fc.get_attribute("aria-pressed") == "true"
        assert not sess.all_errors, f"Mobile journey errors: {sess.all_errors}"


@register_test(4, "T4", "T4_05", "Accessibility & Reduced-Motion Journey: Keyboard-Only Across Home, Study, Post")
def t4_05(h: E2EHarness) -> None:
    with h.open_context(viewport=(1280, 800), reduced_motion="reduce") as (_, create_page):
        sess = create_page("home.html")
        ops = sess.page.evaluate(
            "() => Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity))"
        )
        assert ops and all(op >= 0.99 for op in ops)

        # Keyboard search open & Escape close
        sess.page.keyboard.press("/")
        assert sess.page.locator("#searchPopover").is_visible()
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#searchPopover").is_visible()

        # Keyboard theme toggle
        sess.page.locator("[data-theme-toggle]").first.focus()
        sess.page.keyboard.press("Enter")
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"

        # Study flashcard via keyboard
        sess.page.goto(h.url_for("study.html"), wait_until="load")
        fc = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        fc.focus()
        sess.page.keyboard.press("Enter")
        assert fc.get_attribute("aria-pressed") == "true"

        # Post lightbox via Escape
        sess.page.goto(h.url_for("post.html"), wait_until="load")
        sess.page.locator(".post-body img").first.click()
        assert sess.page.locator("#lightbox").is_visible()
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#lightbox").is_visible()
        assert not sess.all_errors, f"A11y journey errors: {sess.all_errors}"


@register_test(4, "T4", "T4_06", "Blogger Deployment Readiness Journey: XML, Static Hygiene, JSON-LD, Zero Preview Errors")
def t4_06(h: E2EHarness) -> None:
    # 1. XML & Blogger v3/v2 checks
    root = h.theme_tree
    assert h.ns_decls.get("b") == NS["b"] and h.ns_decls.get("data") == NS["data"] and h.ns_decls.get("expr") == NS["expr"]
    assert root.attrib.get(f"{B_NS}css") == "false" and root.attrib.get(f"{B_NS}js") != "false"
    assert len(root.findall(".//b:skin", NS)) == 1 and len(root.findall(".//b:template-skin", NS)) >= 1
    widgets = {w.attrib.get("id"): w for w in root.findall(".//b:widget", NS)}
    for wid in ("Header1", "Blog1", "Label1", "PopularPosts1", "BlogArchive1"):
        assert wid in widgets, f"Missing widget {wid}"
    assert widgets["Blog1"].attrib.get("locked") == "true"

    # 2. Static hygiene
    head = root.find("xhtml:head", NS)
    assert head is not None and not find_data_post_refs_in_element(head)
    assert "contentDocument" not in h.theme_text and "applyCommentFrameStyles" not in h.theme_text
    assert "max-results=500" not in h.inline_js
    top_fns = find_top_level_function_names(h.inline_js)
    assert len(top_fns) == len(set(top_fns)), f"Duplicate top-level functions: {top_fns}"
    for sid in SINGLETON_HTML_IDS:
        cnt = sum(1 for el in root.iter() if el.tag.startswith(XHTML) and el.attrib.get("id") == sid)
        assert cnt <= 1, f"Duplicate singleton id #{sid}: {cnt}"

    # 3. Preview JSON-LD & HTTP 200 zero-error load
    ld_re = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
    for fname in ("home.html", "post.html"):
        blocks = ld_re.findall(h.preview_text(fname))
        assert blocks and all(isinstance(json.loads(b.strip()), dict) for b in blocks)

    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname) as sess:
            assert not sess.all_errors, f"Deployment readiness error on {fname}: {sess.all_errors}"


@register_test(4, "T4", "T4_07", "Visual Regression & Layout Geometry Journey: Collage Lead Photo, Study Filter Inside Main, Single-Line Tags")
def t4_07(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        first = get_bbox(sess.page, ".featured-primary")
        second = get_bbox(sess.page, ".featured-compact")
        assert first["width"] > second["width"] >= 300, f"Newest post should be the largest photo: {first} / {second}"
        assert sess.page.locator(".category-card").count() >= 2
        pop_count = sess.page.evaluate(
            r"""() => {
                const aside = document.querySelector('aside.sidebar-column');
                const blocks = Array.from(aside.querySelectorAll('section, .widget, .widget-card, div'));
                const pop = blocks.find(b => /인기\s*글/.test(b.textContent || '') && b.querySelector('a, li'));
                return pop ? pop.querySelectorAll('li, a').length : 0;
            }"""
        )
        assert pop_count >= 1

    with h.open_page("study.html", viewport=(1280, 800)) as sess:
        main_b = get_bbox(sess.page, "main.main-column")
        aside_b = get_bbox(sess.page, "aside.sidebar-column")
        filt_b = get_bbox(sess.page, ".study-filter-bar")
        assert filt_b["right"] <= main_b["right"] + 2
        assert aside_b["y"] >= main_b["bottom"] - 2
        tl_box = get_bbox(sess.page, ".study-card .tag-list")
        assert tl_box["height"] <= 44


@register_test(4, "T4", "T4_08", "Security & Feed Scale Integrity Journey: 10-Vector XSS + 320-Post Dedup Pagination + Label Parser")
def t4_08(h: E2EHarness) -> None:
    vectors = [
        ("J1", '<img src=x onerror="window.__xssTriggered=\'j1\'">'),
        ("J2", '<svg/onload="window.__xssTriggered=\'j2\'"></svg>'),
        ("J3", '<a href="javascript:window.__xssTriggered=\'j3\'">x</a>'),
        ("J4", '<a href="data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==">d</a>'),
        ("J5", '<iframe srcdoc="<script>window.__xssTriggered=\'j5\'</script>"></iframe>'),
        ("J6", '<object data="javascript:alert(1)"></object>'),
        ("J7", '<embed src="javascript:alert(1)">'),
        ("J8", '<form><button formaction="javascript:alert(1)">x</button></form>'),
        ("J9", '<span style="background:url(javascript:alert(1))">ok</span>'),
        ("J10", '<scr<script>ipt>window.__xssTriggered=\'j10\'</scr</script>ipt>'),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)

        starts: list[int] = []

        def handle(route):
            qs = parse_qs(urlparse(route.request.url).query)
            si = int(qs.get("start-index", ["1"])[0])
            mr = int(qs.get("max-results", ["150"])[0])
            starts.append(si)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(320, si, mr)))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts1 = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=False)
        assert starts == [1, 151, 301] and len(posts1) == 320
        posts2 = invoke_feed_fetch(sess.page, clear_storage=False, force_refresh=False)
        assert len(starts) == 3 and len(posts2) == 320

        lbl = sess.page.evaluate(
            """() => ({
                a: window.PKTheme.parseHierarchicalLabel('공부-일본어-JLPT N5'),
                b: window.PKTheme.parseHierarchicalLabel('단일'),
                c: window.PKTheme.parseHierarchicalLabel('')
            })"""
        )
        assert lbl["a"]["leaf"] == "JLPT N5" and lbl["b"]["leaf"] == "단일" and lbl["c"]["leaf"] == ""
        assert not sess.all_errors
