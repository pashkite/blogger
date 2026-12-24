"""Tier 2 — Boundary, Security & Corner-Case E2E Tests (>= 5 tests per feature across F1–F14, 72 tests total)."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

from .harness import (
    DATA_NS,
    NS,
    REQUIRED_PREVIEW_PAGES,
    SINGLETON_HTML_IDS,
    XHTML,
    E2EHarness,
    assert_no_horizontal_overflow,
    assert_xss_vectors_neutralized,
    contrast_ratio,
    find_top_level_function_names,
    get_bbox,
    invoke_feed_fetch,
    make_feed_page,
    parse_css_color,
    parse_transform_matrix,
    register_test,
    scan_css_for_neon,
    scan_page_computed_neon,
    wait_raf,
)


# ===========================================================================
# F1: Valid Blogger XML v3/v2 Boundaries (6 tests)
# ===========================================================================


@register_test(2, "F1", "T2_F1_01", "No CDATA breakage or literal ']]>' inside extracted skin/script bodies", needs_browser=False)
def t2_f1_01(h: E2EHarness) -> None:
    raw = h.theme_text
    assert re.search(r"<b:skin[^>]*>\s*<!\[CDATA\[", raw), "<b:skin> must wrap CSS in <![CDATA[...]]>"
    assert re.search(r"<b:template-skin[^>]*>\s*<!\[CDATA\[", raw), "<b:template-skin> must wrap CSS in <![CDATA[...]]>"
    for tag in ("b:skin", "b:template-skin", "xhtml:script"):
        for el in h.theme_tree.findall(f".//{tag}", NS):
            txt = el.text or ""
            assert "]]>" not in txt, f"Found literal ']]>' inside <{tag}> text"


@register_test(2, "F1", "T2_F1_02", "Zero duplicate top-level JS function declarations (including share handlers)", needs_browser=False)
def t2_f1_02(h: E2EHarness) -> None:
    js = h.inline_js
    names = find_top_level_function_names(js)
    dups = sorted({n for n in names if names.count(n) > 1})
    assert not dups, f"Duplicate top-level JS functions found: {dups}"
    for legacy in ("openShareOptions", "handleShare"):
        matches = re.findall(rf"\bfunction\s+{legacy}\s*\(", js)
        assert len(matches) <= 1, f"Duplicate {legacy}() definitions found ({len(matches)})"


@register_test(2, "F1", "T2_F1_03", "Zero duplicate singleton HTML IDs in bloggerTheme", needs_browser=False)
def t2_f1_03(h: E2EHarness) -> None:
    counts: dict[str, int] = {sid: 0 for sid in SINGLETON_HTML_IDS}
    for el in h.theme_tree.iter():
        if el.tag.startswith(XHTML):
            eid = el.attrib.get("id")
            if eid in counts:
                counts[eid] += 1
    dups = {k: v for k, v in counts.items() if v > 1}
    assert not dups, f"Duplicate singleton HTML IDs in bloggerTheme: {dups}"


@register_test(2, "F1", "T2_F1_04", "No unexpanded build injection markers in bloggerTheme or preview/*", needs_browser=False)
def t2_f1_04(h: E2EHarness) -> None:
    for marker in ("/*__INLINE_CSS__*/", "/*__INLINE_JS__*/"):
        assert marker not in h.theme_text, f"Unexpanded marker {marker} in bloggerTheme"
        for fname in REQUIRED_PREVIEW_PAGES:
            assert marker not in h.preview_text(fname), f"Unexpanded marker {marker} in {fname}"


@register_test(2, "F1", "T2_F1_05", "No hiddenBloggerSection / display:none wrapper anti-pattern around Blog1", needs_browser=False)
def t2_f1_05(h: E2EHarness) -> None:
    parent_map = {child: parent for parent in h.theme_tree.iter() for child in parent}
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    sec = parent_map.get(blog1)
    assert sec is not None
    sec_id = (sec.attrib.get("id") or "").lower()
    sec_cls = (sec.attrib.get("class") or "").lower()
    sec_style = (sec.attrib.get("style") or "").replace(" ", "").lower()
    assert "hiddenbloggersection" not in sec_id, f"Legacy hidden section id: {sec_id}"
    assert "hidden-blogger-section" not in sec_cls, f"Legacy hidden section class: {sec_cls}"
    assert "display:none" not in sec_style, f"Blog1 section has display:none: {sec_style}"


@register_test(2, "F1", "T2_F1_06", "All 4 preview pages load with zero console/page errors and expose PKTheme.version")
def t2_f1_06(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname) as sess:
            assert not sess.all_errors, f"Errors loading {fname}: {sess.all_errors}"
            ver = sess.page.evaluate("window.PKTheme && window.PKTheme.version")
            assert isinstance(ver, str) and ver.strip(), f"{fname} missing window.PKTheme.version"


# ===========================================================================
# F2: SEO & SSR Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F2", "T2_F2_01", "Zero unescaped <data:*/> tags inside any application/ld+json script", needs_browser=False)
def t2_f2_01(h: E2EHarness) -> None:
    ld_scripts = [
        s for s in h.theme_tree.findall(".//xhtml:script", NS)
        if (s.attrib.get("type") or "").strip().lower() == "application/ld+json"
    ]
    assert ld_scripts, "No application/ld+json scripts found in bloggerTheme"
    bad: list[str] = []
    for s in ld_scripts:
        for el in s.iter():
            if el.tag.startswith(DATA_NS):
                local = el.tag[len(DATA_NS):]
                if not local.endswith((".jsonEscaped", ".iso8601", ".escaped")):
                    bad.append(f"<data:{local}/>")
    assert not bad, f"Unescaped data tags inside JSON-LD: {bad}"


@register_test(2, "F2", "T2_F2_02", "og:image referencing data:view.featuredImage is guarded by <b:if>", needs_browser=False)
def t2_f2_02(h: E2EHarness) -> None:
    head = h.theme_tree.find("xhtml:head", NS)
    assert head is not None
    parent_map = {child: parent for parent in head.iter() for child in parent}
    for meta in head.findall(".//xhtml:meta", NS):
        if meta.attrib.get("property") == "og:image":
            expr_val = " ".join(meta.attrib.values())
            if "featuredImage" in expr_val:
                cur = parent_map.get(meta)
                guarded = False
                while cur is not None:
                    if cur.tag.endswith("}if") and "featuredImage" in (cur.attrib.get("cond") or ""):
                        guarded = True
                        break
                    cur = parent_map.get(cur)
                assert guarded, "og:image with data:view.featuredImage must be wrapped in <b:if cond='...featuredImage...'>"


@register_test(2, "F2", "T2_F2_03", "Blog1 handles static pages (data:view.isPage / isSingleItem) SSR", needs_browser=False)
def t2_f2_03(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    conds = [el.attrib.get("cond") or "" for el in blog1.findall(".//b:if", NS)]
    assert any("data:view.isPage" in c or "data:view.isSingleItem" in c for c in conds), (
        f"Blog1 missing static page / single-item SSR branch; conds={conds}"
    )


@register_test(2, "F2", "T2_F2_04", "Blog1 provides SSR pagination links (postPagination or older/newerPageUrl)", needs_browser=False)
def t2_f2_04(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    serialized = ET.tostring(blog1, encoding="unicode")
    has_inc = any(i.attrib.get("name") == "postPagination" for i in blog1.findall(".//b:include", NS))
    has_urls = "olderPageUrl" in serialized or "newerPageUrl" in serialized
    assert has_inc or has_urls, "Blog1 missing SSR pagination links"


@register_test(2, "F2", "T2_F2_05", "No-JS SSR content remains visible on home.html and post.html")
def t2_f2_05(h: E2EHarness) -> None:
    for fname in ("home.html", "post.html"):
        with h.open_page(fname, java_script_enabled=False) as sess:
            articles = sess.page.locator("article")
            assert articles.count() >= 1, f"{fname} rendered 0 <article> elements with JS disabled"
            first = articles.first
            box = first.bounding_box()
            assert box is not None and box["height"] > 20, f"{fname} <article> invisible with JS disabled"
            op = first.evaluate("el => parseFloat(getComputedStyle(el).opacity)")
            assert op > 0.5, f"{fname} <article> opacity={op} with JS disabled"
            assert first.inner_text().strip(), f"{fname} <article> text empty with JS disabled"


# ===========================================================================
# F3: Non-Neon Editorial Light & Dark Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F3", "T2_F3_01", "Static <b:skin> CSS has strictly zero neon colors", needs_browser=False)
def t2_f3_01(h: E2EHarness) -> None:
    color_hits, _ = scan_css_for_neon(h.skin_css)
    assert not color_hits, f"Neon colors detected in <b:skin>: {color_hits[:10]}"


@register_test(2, "F3", "T2_F3_02", "Static <b:skin> CSS has strictly zero neon glow shadows", needs_browser=False)
def t2_f3_02(h: E2EHarness) -> None:
    _, shadow_hits = scan_css_for_neon(h.skin_css)
    assert not shadow_hits, f"Neon glow shadows detected in <b:skin>: {shadow_hits[:10]}"


@register_test(2, "F3", "T2_F3_03", "Live computed Light mode styles have zero neon colors or glow shadows")
def t2_f3_03(h: E2EHarness) -> None:
    for fname in ("home.html", "study.html"):
        with h.open_page(fname) as sess:
            c_hits, s_hits = scan_page_computed_neon(sess.page)
            assert not c_hits, f"Neon computed colors in Light {fname}: {c_hits[:5]}"
            assert not s_hits, f"Neon computed shadows in Light {fname}: {s_hits[:5]}"


@register_test(2, "F3", "T2_F3_04", "Live computed Dark mode styles have zero neon colors or glow shadows")
def t2_f3_04(h: E2EHarness) -> None:
    for fname in ("home.html", "study.html"):
        with h.open_page(fname) as sess:
            sess.page.evaluate("window.PKTheme.setTheme('dark')")
            sess.page.wait_for_timeout(80)
            c_hits, s_hits = scan_page_computed_neon(sess.page)
            assert not c_hits, f"Neon computed colors in Dark {fname}: {c_hits[:5]}"
            assert not s_hits, f"Neon computed shadows in Dark {fname}: {s_hits[:5]}"


@register_test(2, "F3", "T2_F3_05", "Invalid localStorage / setTheme values fall back safely to light or dark")
def t2_f3_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.evaluate("localStorage.setItem('pk-theme', 'cyberpunk-neon')")
        sess.page.reload(wait_until="load")
        t1 = sess.page.evaluate("document.documentElement.getAttribute('data-theme')")
        assert t1 in ("light", "dark"), f"Corrupted data-theme after bad localStorage: {t1!r}"
        sess.page.evaluate("window.PKTheme.setTheme('invalid-mode')")
        t2 = sess.page.evaluate("document.documentElement.getAttribute('data-theme')")
        assert t2 in ("light", "dark"), f"Corrupted data-theme after invalid setTheme: {t2!r}"


# ===========================================================================
# F4: Header, Nav & Search Popover Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F4", "T2_F4_01", "Active nav matches study.html and never highlights home on study/rss")
def t2_f4_01(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        study_cls = sess.page.locator(".nav-link[data-nav-key='study']").first.get_attribute("class") or ""
        home_cls = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        assert "is-active" in study_cls, "study nav should be .is-active on study.html"
        assert "is-active" not in home_cls, "home nav must NOT be .is-active on study.html"
    with h.open_page("rss.html") as sess:
        home_cls = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        assert "is-active" not in home_cls, "home nav must NOT be .is-active on rss.html"


@register_test(2, "F4", "T2_F4_02", "Search with non-matching query shows clean empty state without errors")
def t2_f4_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-search-toggle]").first.click()
        sess.page.locator("#searchInput").fill("zzzz_없는검색어_9999")
        sess.page.wait_for_timeout(120)
        assert sess.page.locator("#searchResults .title-hl").count() == 0
        assert sess.page.locator("#searchResults").inner_text().strip(), "Empty search should render a message"
        assert not sess.all_errors


@register_test(2, "F4", "T2_F4_03", "XSS payload typed into #searchInput is escaped (no injected img/onerror)")
def t2_f4_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        dialogs: list[str] = []
        sess.page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
        sess.page.locator("[data-search-toggle]").first.click()
        sess.page.locator("#searchInput").fill("<img src=x onerror=alert(1)>")
        sess.page.wait_for_timeout(150)
        assert not dialogs, f"XSS alert dialog fired from search input: {dialogs}"
        bad_imgs = sess.page.evaluate("document.querySelectorAll('#searchResults img[onerror], #searchResults script').length")
        assert bad_imgs == 0, "Unsafe element injected into #searchResults"


@register_test(2, "F4", "T2_F4_04", "Search popover closes via Escape and via outside click")
def t2_f4_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-search-toggle]").first.click()
        assert sess.page.locator("#searchPopover").is_visible()
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#searchPopover").is_visible()
        sess.page.locator("[data-search-toggle]").first.click()
        assert sess.page.locator("#searchPopover").is_visible()
        sess.page.locator("main.main-column").click(position={"x": 10, "y": 10})
        assert not sess.page.locator("#searchPopover").is_visible()


@register_test(2, "F4", "T2_F4_05", "Pressing '/' while focused in #searchInput types '/' without closing popover")
def t2_f4_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-search-toggle]").first.click()
        inp = sess.page.locator("#searchInput")
        inp.focus()
        sess.page.keyboard.type("a/b")
        assert sess.page.locator("#searchPopover").is_visible()
        assert inp.input_value() == "a/b", f"Expected 'a/b', got {inp.input_value()!r}"


# ===========================================================================
# F5: Scrapbook Cover & Collage Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F5", "T2_F5_01", "Other pages show only the menu row: no cover phrase or stickers")
def t2_f5_01(h: E2EHarness) -> None:
    for fname in ("study.html", "post.html", "rss.html"):
        with h.open_page(fname, viewport=(1280, 800)) as sess:
            assert sess.page.locator(".site-header h1").count() == 0, f"Cover phrase shown on {fname}"
            assert not sess.page.locator(".sticker-star").is_visible(), f"Stickers shown on {fname}"
            assert get_bbox(sess.page, ".site-header")["height"] <= 80, f"Header too tall on {fname}"


@register_test(2, "F5", "T2_F5_02", "Card of the day changes on consecutive dates")
def t2_f5_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        seen = []
        for day in ("2026-12-24T09:00:00", "2026-12-25T09:00:00", "2027-01-01T09:00:00"):
            sess.page.clock.set_fixed_time(day)
            sess.page.reload(wait_until="load")
            cards = sess.page.locator(".memo-card .flashcard-term:visible")
            assert cards.count() == 1, f"Expected one card on {day}, found {cards.count()}"
            seen.append(cards.first.inner_text())
        assert seen[0] != seen[1], f"Card did not change overnight: {seen}"
        assert not sess.all_errors


@register_test(2, "F5", "T2_F5_03", "Without JavaScript the memo still shows a single flashcard")
def t2_f5_03(h: E2EHarness) -> None:
    with h.open_page("home.html", java_script_enabled=False) as sess:
        assert sess.page.locator(".memo-card .flashcard-scene:visible").count() == 1


@register_test(2, "F5", "T2_F5_04", "Cover and tilted collage cause zero horizontal overflow at 375x812")
def t2_f5_04(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
        assert_no_horizontal_overflow(sess.page, "collage@375x812")


@register_test(2, "F5", "T2_F5_05", "A post without a photo becomes a coloured memo instead of an empty frame")
def t2_f5_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        photo_bg, memo_bg, title = sess.page.evaluate(
            """() => {
                const card = document.querySelector('.post-card');
                const before = getComputedStyle(card).backgroundColor;
                card.querySelector('.card-thumb').remove();
                return [before, getComputedStyle(card).backgroundColor, card.querySelector('.card-title').textContent.trim()];
            }"""
        )
        assert title and photo_bg != memo_bg, f"Photo-less card is unstyled: {photo_bg} / {memo_bg}"


# ===========================================================================
# F6: Collage Layout & Blog Note Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F6", "T2_F6_01", "Pasted cards never cover a neighbour's title at 1280, 768 and 375px")
def t2_f6_01(h: E2EHarness) -> None:
    for vp in ((1280, 800), (768, 1024), (375, 812)):
        with h.open_page("home.html", viewport=vp) as sess:
            hits = sess.page.evaluate(
                """() => {
                    const cards = [...document.querySelectorAll('.featured-card, .post-card, .memo-card')];
                    const bad = [];
                    for (const c of cards) {
                        const t = c.querySelector('.card-title');
                        if (!t) continue;
                        const a = t.getBoundingClientRect();
                        for (const o of cards) {
                            if (o === c) continue;
                            const b = o.getBoundingClientRect();
                            const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                            const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                            if (ox > 4 && oy > 4) bad.push(t.textContent.trim().slice(0, 24));
                        }
                    }
                    return bad;
                }"""
            )
            assert not hits, f"Covered titles at {vp}: {hits}"


@register_test(2, "F6", "T2_F6_02", "Sidebar category tree toggle responds to keyboard Enter and Space")
def t2_f6_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        toggle = sess.page.locator("aside.sidebar-column button[aria-expanded]").first
        toggle.focus()
        v0 = toggle.get_attribute("aria-expanded")
        sess.page.keyboard.press("Enter")
        v1 = toggle.get_attribute("aria-expanded")
        assert v1 != v0, f"Enter did not toggle aria-expanded: {v0} -> {v1}"
        sess.page.keyboard.press("Space")
        v2 = toggle.get_attribute("aria-expanded")
        assert v2 == v0, f"Space did not toggle aria-expanded back: {v1} -> {v2}"


@register_test(2, "F6", "T2_F6_03", "Monthly archive count badges are distinct styled elements")
def t2_f6_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        badge = sess.page.locator("aside.sidebar-column .archive-count, aside.sidebar-column .archive-badge").first
        assert badge.count() >= 1, "Missing archive count badge element"
        box = badge.bounding_box()
        assert box is not None and box["width"] >= 16 and box["height"] >= 16, f"Archive badge collapsed: {box}"


@register_test(2, "F6", "T2_F6_04", "Mobile 375x812 stacks sidebar cleanly below main column with zero overlap")
def t2_f6_04(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
        main_b = get_bbox(sess.page, "main.main-column")
        aside_b = get_bbox(sess.page, "aside.sidebar-column")
        assert aside_b["y"] >= main_b["bottom"] - 20, (
            f"Sidebar overlaps main on mobile: main.bottom={main_b['bottom']}, aside.y={aside_b['y']}"
        )


@register_test(2, "F6", "T2_F6_05", "Popular posts widget is non-empty across home, study, post, and rss")
def t2_f6_05(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname) as sess:
            count = sess.page.evaluate(
                r"""() => {
                    const aside = document.querySelector('aside.sidebar-column');
                    if (!aside) return 0;
                    const blocks = Array.from(aside.querySelectorAll('section, .widget, .widget-card, div'));
                    const pop = blocks.find(b => /인기\s*글/.test(b.textContent || '') && b.querySelector('a, li'));
                    return pop ? pop.querySelectorAll('li, a').length : 0;
                }"""
            )
            assert count >= 1, f"인기 글 widget empty on {fname}"


# ===========================================================================
# F7: Study Space & 3D Flashcards Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F7", "T2_F7_01", "Flashcard keyboard Enter and Space toggle flip cleanly")
def t2_f7_01(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        btn = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        btn.focus()
        sess.page.keyboard.press("Enter")
        assert btn.get_attribute("aria-pressed") == "true"
        assert "is-flipped" in (btn.get_attribute("class") or "")
        sess.page.keyboard.press("Space")
        assert btn.get_attribute("aria-pressed") == "false"
        assert "is-flipped" not in (btn.get_attribute("class") or "")


@register_test(2, "F7", "T2_F7_02", ".tag-overflow shows +N badge while keeping .tag-list single-line height <= 44px")
def t2_f7_02(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        ov = sess.page.locator(".study-card .tag-overflow").first
        assert ov.count() >= 1, "Expected .tag-overflow badge on study card"
        assert re.match(r"^\+\d+$", ov.inner_text().strip()), f"Invalid .tag-overflow text: {ov.inner_text()!r}"
        tl_box = sess.page.locator(".study-card .tag-list").first.bounding_box()
        assert tl_box is not None and tl_box["height"] <= 44, f".tag-list height exceeded single line: {tl_box}"


@register_test(2, "F7", "T2_F7_03", "window.PKTheme.parseHierarchicalLabel edge cases (deep, single, empty, special)")
def t2_f7_03(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        cases = sess.page.evaluate(
            """() => ({
                std: window.PKTheme.parseHierarchicalLabel('공부-일본어-JLPT N5'),
                deep: window.PKTheme.parseHierarchicalLabel('a-b-c-d'),
                single: window.PKTheme.parseHierarchicalLabel('블로그'),
                empty: window.PKTheme.parseHierarchicalLabel(''),
                dashes: window.PKTheme.parseHierarchicalLabel('  -  '),
                special: window.PKTheme.parseHierarchicalLabel('개발-C++ / Python')
            })"""
        )
        assert cases["std"]["leaf"] == "JLPT N5" and cases["std"]["parent"] == "일본어" and len(cases["std"]["segments"]) == 3
        assert cases["deep"]["leaf"] == "d" and cases["deep"]["parent"] == "c" and len(cases["deep"]["segments"]) == 4
        assert cases["single"]["leaf"] == "블로그" and not cases["single"]["parent"]
        assert cases["empty"]["leaf"] == ""
        assert cases["dashes"]["leaf"] == ""
        assert cases["special"]["leaf"] == "C++ / Python"


@register_test(2, "F7", "T2_F7_04", "Study card thumbnails are aspect-safe (object-fit cover/contain, naturalWidth > 0)")
def t2_f7_04(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        imgs = sess.page.evaluate(
            """() => Array.from(document.querySelectorAll('.study-card img')).map(img => ({
                fit: getComputedStyle(img).objectFit,
                nw: img.naturalWidth,
                w: img.getBoundingClientRect().width,
                h: img.getBoundingClientRect().height
            }))"""
        )
        assert imgs, "No .study-card img elements found"
        for item in imgs:
            assert item["fit"] in ("cover", "contain"), f"Unsafe object-fit: {item['fit']}"
            assert item["nw"] > 0 and item["w"] > 0 and item["h"] > 0, f"Broken thumbnail: {item}"


@register_test(2, "F7", "T2_F7_05", "Multiple 3D flashcards flip independently")
def t2_f7_05(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        btns = sess.page.locator(".flashcard-scene button.flashcard-inner")
        assert btns.count() >= 2, "Expected >=2 flashcards"
        btns.nth(0).click()
        assert btns.nth(0).get_attribute("aria-pressed") == "true"
        assert btns.nth(1).get_attribute("aria-pressed") == "false"


# ===========================================================================
# F8: 3D Card Tilt & Scroll Reveal Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F8", "T2_F8_01", "[data-tilt] rotation angle stays subtly clamped (|m8|, |m9| <= 0.25)")
def t2_f8_01(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.90, box["y"] + box["height"] * 0.10, steps=4)
        wait_raf(sess.page, 2)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        mat = parse_transform_matrix(tf)
        assert mat["is_3d"], f"Expected matrix3d, got {tf!r}"
        assert abs(mat["m8"]) <= 0.25 and abs(mat["m9"]) <= 0.25, f"Tilt angle excessive: {tf}"


@register_test(2, "F8", "T2_F8_02", "Touch/coarse-pointer (375x812, has_touch=True) leaves zero stuck 3D tilt")
def t2_f8_02(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        # Tap the paper margin: a tap on the photo or title rightly opens the post.
        sess.page.touchscreen.tap(box["x"] + box["width"] * 0.5, box["y"] + box["height"] - 8)
        wait_raf(sess.page, 2)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        assert parse_transform_matrix(tf)["is_identity"], f"Card stuck tilted on touch device: {tf!r}"


@register_test(2, "F8", "T2_F8_03", "Rapid pointer sweep across >=4 [data-tilt] cards causes zero errors and resets")
def t2_f8_03(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        cards = sess.page.locator("[data-tilt]")
        n = min(cards.count(), 4)
        assert n >= 3
        for i in range(n):
            c = cards.nth(i)
            c.scroll_into_view_if_needed()
            box = c.bounding_box()
            if box:
                sess.page.mouse.move(box["x"] + box["width"] * 0.75, box["y"] + box["height"] * 0.25, steps=2)
                wait_raf(sess.page, 1)
        sess.page.mouse.move(0, 0)
        sess.page.wait_for_timeout(350)
        assert not sess.all_errors, f"Errors during rapid tilt sweep: {sess.all_errors}"


@register_test(2, "F8", "T2_F8_04", "Reduced-motion disables 3D tilt on pointermove")
def t2_f8_04(h: E2EHarness) -> None:
    with h.open_page("home.html", reduced_motion="reduce") as sess:
        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=3)
        wait_raf(sess.page, 2)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        assert parse_transform_matrix(tf)["is_identity"], f"Tilt active under reduced-motion: {tf!r}"


@register_test(2, "F8", "T2_F8_05", "No-JS progressive enhancement keeps [data-reveal] elements at opacity 1")
def t2_f8_05(h: E2EHarness) -> None:
    with h.open_page("home.html", java_script_enabled=False) as sess:
        ops = sess.page.evaluate(
            "() => Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity))"
        )
        assert ops and all(op >= 0.99 for op in ops), f"[data-reveal] hidden with JS disabled: {ops}"


# ===========================================================================
# F9: Single Post & Reader Utilities Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F9", "T2_F9_01", "Code copy strictly excludes 'COPY'/'복사' button label text")
def t2_f9_01(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        expected = sess.page.locator(".post-body pre code").first.inner_text().strip()
        sess.page.locator(".post-body pre .code-copy-btn").first.click()
        sess.page.wait_for_timeout(100)
        copied = (sess.page.evaluate("window.__copiedText") or "").strip()
        assert copied == expected, f"Copied code mismatch: {copied!r} != {expected!r}"
        for forbidden in ("COPY", "복사됨"):
            assert forbidden not in copied, f"Button label {forbidden!r} leaked into copied code: {copied!r}"


@register_test(2, "F9", "T2_F9_02", "Lightbox closes via backdrop click AND via Escape key")
def t2_f9_02(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        img = sess.page.locator(".post-body img").first
        lb = sess.page.locator("#lightbox")
        # Backdrop click
        img.click()
        assert lb.is_visible()
        lb_box = lb.bounding_box()
        assert lb_box is not None
        sess.page.mouse.click(lb_box["x"] + 8, lb_box["y"] + 8)
        assert not lb.is_visible(), "Lightbox did not close on backdrop click"
        # Escape key
        img.click()
        assert lb.is_visible()
        sess.page.keyboard.press("Escape")
        assert not lb.is_visible(), "Lightbox did not close on Escape"


@register_test(2, "F9", "T2_F9_03", "Cached images (img.complete === true) have opacity >= 0.99 on load and reload")
def t2_f9_03(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        for phase in ("initial", "reload"):
            if phase == "reload":
                sess.page.reload(wait_until="load")
            bad = sess.page.evaluate(
                """() => Array.from(document.querySelectorAll('.post-body img'))
                    .filter(img => img.complete && img.naturalWidth > 0)
                    .map(img => parseFloat(getComputedStyle(img).opacity))
                    .filter(op => op < 0.99)"""
            )
            assert not bad, f"Cached images stuck invisible ({phase}): {bad}"


@register_test(2, "F9", "T2_F9_04", "Keyboard Enter/Space activates focusable cards without console errors")
def t2_f9_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        card = sess.page.locator("[tabindex='0'][role='link'], .category-card[tabindex='0']").first
        if card.count() >= 1:
            card.focus()
            sess.page.keyboard.press("Enter")
            sess.page.wait_for_timeout(80)
        assert not sess.all_errors, f"Errors on keyboard card activation: {sess.all_errors}"


@register_test(2, "F9", "T2_F9_05", "Share modal closes on Escape and bloggerTheme has zero duplicate share functions")
def t2_f9_05(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        sess.page.locator("[data-share-open]").first.click()
        assert sess.page.locator("#shareModal").is_visible()
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#shareModal").is_visible()
    js = h.inline_js
    assert len(re.findall(r"\bfunction\s+openShareOptions\s*\(", js)) <= 1
    assert len(re.findall(r"\bfunction\s+handleShare\s*\(", js)) <= 1


# ===========================================================================
# F10: RSS / Subscribe & Static Pages Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F10", "T2_F10_01", "RSS copy button provides user-visible feedback and works on repeat click")
def t2_f10_01(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        btn = sess.page.locator("main.main-column button", has_text="복사").first
        before_text = btn.inner_text().strip()
        btn.click()
        sess.page.wait_for_timeout(120)
        after_text = btn.inner_text().strip()
        toast_visible = sess.page.locator(".toast-msg:visible, [role='status']:visible").count() > 0
        assert after_text != before_text or toast_visible, "No visual feedback after clicking RSS copy"
        assert not sess.all_errors


@register_test(2, "F10", "T2_F10_02", "RSS CTA buttons stay visible and non-neon in Dark mode")
def t2_f10_02(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        sess.page.evaluate("window.PKTheme.setTheme('dark')")
        sess.page.wait_for_timeout(80)
        c_hits, s_hits = scan_page_computed_neon(sess.page)
        assert not c_hits and not s_hits, f"Neon styles on Dark rss.html: {c_hits} {s_hits}"


@register_test(2, "F10", "T2_F10_03", "RSS page sidebar 인기 글 is non-empty")
def t2_f10_03(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        pop_count = sess.page.evaluate(
            r"""() => {
                const aside = document.querySelector('aside.sidebar-column');
                const blocks = Array.from(aside.querySelectorAll('section, .widget, .widget-card, div'));
                const pop = blocks.find(b => /인기\s*글/.test(b.textContent || '') && b.querySelector('a, li'));
                return pop ? pop.querySelectorAll('li, a').length : 0;
            }"""
        )
        assert pop_count >= 1, "인기 글 sidebar widget empty on rss.html"


@register_test(2, "F10", "T2_F10_04", "RSS page at 375x812 has zero horizontal overflow and contained input")
def t2_f10_04(h: E2EHarness) -> None:
    with h.open_page("rss.html", viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
        assert_no_horizontal_overflow(sess.page, "rss@375x812")
        inp = sess.page.locator("main.main-column input[readonly], main.main-column .rss-url-input").first
        box = inp.bounding_box()
        assert box is not None and box["x"] + box["width"] <= 376, f"RSS input overflows mobile viewport: {box}"


@register_test(2, "F10", "T2_F10_05", "bloggerTheme handles data:view.isPage static pages without redirecting away", needs_browser=False)
def t2_f10_05(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    serialized = ET.tostring(blog1, encoding="unicode")
    assert "data:view.isPage" in serialized or "data:view.isSingleItem" in serialized
    assert "location.replace" not in h.inline_js or "/p/" not in h.inline_js


# ===========================================================================
# F11: Hardened DOMParser Sanitizer — Full 14-Vector XSS Matrix (6 tests)
# ===========================================================================


@register_test(2, "F11", "T2_F11_01", "XSS V1–V4: Event handlers (img onerror, svg onload, p onclick, details ontoggle)")
def t2_f11_01(h: E2EHarness) -> None:
    vectors = [
        ("V1", '<img src=x onerror="window.__xssTriggered=\'v1\'">'),
        ("V2", '<svg/onload="window.__xssTriggered=\'v2\'"></svg>'),
        ("V3", '<p onclick="window.__xssTriggered=\'v3\'" onmouseover="window.__xssTriggered=\'v3b\'">Hello</p>'),
        ("V4", '<details open ontoggle="window.__xssTriggered=\'v4\'">x</details>'),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)


@register_test(2, "F11", "T2_F11_02", "XSS V5–V9: Dangerous URI schemes (javascript:, mixed-case, HTML entities, data:, vbscript:)")
def t2_f11_02(h: E2EHarness) -> None:
    vectors = [
        ("V5", '<a href="javascript:window.__xssTriggered=\'v5\'">Click</a>'),
        ("V6", '<a href="  \t\nJaVaScRiPt:window.__xssTriggered=\'v6\'">Click</a>'),
        ("V7", '<a href="&#106;&#97;&#118;&#97;&#115;&#99;&#114;&#105;&#112;&#116;:window.__xssTriggered=\'v7\'">Click</a>'),
        ("V8", '<a href="data:text/html;base64,PHNjcmlwdD53aW5kb3cuX194c3NUcmlnZ2VyZWQ9J3Y4Jzwvc2NyaXB0Pg==">Data</a>'),
        ("V9", '<a href="vbscript:msgbox(1)">VB</a>'),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)


@register_test(2, "F11", "T2_F11_03", "XSS V10–V12: Active containers (iframe srcdoc, object, embed, form/formaction)")
def t2_f11_03(h: E2EHarness) -> None:
    vectors = [
        ("V10", '<iframe src="javascript:alert(1)" srcdoc="<script>window.__xssTriggered=\'v10\'</script>"></iframe>'),
        ("V11", '<object data="javascript:alert(1)"></object><embed src="data:text/html,<script>alert(1)</script>">'),
        ("V12", '<form action="https://evil.test"><input name="pw"/><button formaction="javascript:window.__xssTriggered=\'v12\'">Go</button></form>'),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)


@register_test(2, "F11", "T2_F11_04", "XSS V13: CSS style attribute injection stripped while preserving safe text")
def t2_f11_04(h: E2EHarness) -> None:
    vectors = [
        ("V13", '<span style="background:url(javascript:alert(1))">Alpha</span><p style="width:expression(alert(1))">Beta</p>'),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)
        out = sess.page.evaluate("(p) => window.PKTheme.sanitizeHtml(p)", vectors[0][1])
        assert "Alpha" in out and "Beta" in out


@register_test(2, "F11", "T2_F11_05", "XSS V14: Nested/malformed script tags and noscript payload blocked")
def t2_f11_05(h: E2EHarness) -> None:
    vectors = [
        ("V14a", "<scr<script>ipt>window.__xssTriggered='v14'</scr</script>ipt>"),
        ("V14b", "<<script>script>window.__xssTriggered='v14b'<</script>/script>"),
        ("V14c", "<noscript><img src=x onerror=\"window.__xssTriggered='v14c'\"></noscript>"),
    ]
    with h.open_page("home.html") as sess:
        assert_xss_vectors_neutralized(sess.page, vectors)


@register_test(2, "F11", "T2_F11_06", "Sanitizer handles empty, null, undefined, numeric, HTML entities, and UTF-8 Korean")
def t2_f11_06(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        res = sess.page.evaluate(
            """() => ({
                empty: window.PKTheme.sanitizeHtml(''),
                nil: window.PKTheme.sanitizeHtml(null),
                undef: window.PKTheme.sanitizeHtml(undefined),
                num: window.PKTheme.sanitizeHtml(12345),
                cmp: window.PKTheme.sanitizeHtml('1 < 2 & 3 > 2'),
                ko: window.PKTheme.sanitizeHtml('<p>한글 <strong>테스트</strong></p>')
            })"""
        )
        assert res["empty"] == ""
        assert res["nil"] == ""
        assert res["undef"] == ""
        assert "12345" in res["num"]
        assert "1" in res["cmp"] and "2" in res["cmp"]
        assert "한글" in res["ko"] and "<strong>테스트</strong>" in res["ko"]


# ===========================================================================
# F12: Paginated Feed API Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F12", "T2_F12_01", "Feed edge case: 0 posts with feed.entry omitted resolves to [] in 1 call")
def t2_f12_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        calls = 0

        def handle(route):
            nonlocal calls
            calls += 1
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(0, 1, 150)))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        assert posts == [], f"Expected [], got {posts!r}"
        assert calls == 1, f"Expected 1 request, got {calls}"
        assert not sess.all_errors


@register_test(2, "F12", "T2_F12_02", "Feed edge case: exact 150 posts stops after 1 page (no redundant 2nd call)")
def t2_f12_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        calls = 0

        def handle(route):
            nonlocal calls
            calls += 1
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(150, 1, 150)))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        assert calls == 1, f"Expected exactly 1 request for 150 posts, got {calls}"
        assert len(posts) == 150


@register_test(2, "F12", "T2_F12_03", "Feed edge case: 320 posts across 3 pages preserves first (#1) and last (#320)")
def t2_f12_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        starts: list[int] = []

        def handle(route):
            qs = parse_qs(urlparse(route.request.url).query)
            si = int(qs.get("start-index", ["1"])[0])
            mr = int(qs.get("max-results", ["150"])[0])
            starts.append(si)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(320, si, mr)))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        assert starts == [1, 151, 301], f"Unexpected start-index sequence: {starts}"
        assert len(posts) == 320
        titles = [p.get("title", "") for p in posts]
        assert "테스트 포스트 1" in titles and "테스트 포스트 320" in titles


@register_test(2, "F12", "T2_F12_04", "Feed edge case: duplicate post IDs across page boundary are deduplicated")
def t2_f12_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        def handle(route):
            qs = parse_qs(urlparse(route.request.url).query)
            si = int(qs.get("start-index", ["1"])[0])
            if si == 1:
                payload = make_feed_page(155, 1, 150)
            else:
                overlap = [
                    {
                        "id": {"$t": f"tag:blogger.com,1999:blog-1.post-{i}"},
                        "title": {"$t": f"테스트 포스트 {i}"},
                        "summary": {"$t": f"요약 {i}"},
                        "link": [{"rel": "alternate", "href": f"https://pashkite.blogspot.com/p-{i}.html"}],
                        "category": [{"term": "공부-일본어-JLPT N5"}],
                    }
                    for i in range(148, 156)
                ]
                payload = make_feed_page(155, 151, 150, custom_entries=overlap)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        ids = [p.get("id") for p in posts]
        assert len(posts) == 155, f"Expected 155 deduplicated posts, got {len(posts)}"
        assert len(ids) == len(set(ids)), "Duplicate post IDs remained after pagination"


@register_test(2, "F12", "T2_F12_05", "Feed edge case: HTTP 500 handled gracefully without corrupting sessionStorage")
def t2_f12_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.route(
            "**/feeds/posts/summary*",
            lambda route: route.fulfill(status=500, content_type="text/plain", body="Internal Server Error"),
        )
        outcome = sess.page.evaluate(
            """async () => {
                sessionStorage.clear();
                if (window.__pkNativeFetch) window.fetch = window.__pkNativeFetch;
                try {
                    const res = await window.PKTheme.fetchAllFeedPosts({ forceRefresh: true, bypassCache: true });
                    return { ok: true, isArray: Array.isArray(res), len: Array.isArray(res) ? res.length : -1 };
                } catch (e) {
                    return { ok: false, err: String(e) };
                }
            }"""
        )
        # Either rejects cleanly OR resolves to empty list []
        assert (outcome["ok"] is False) or (outcome["isArray"] and outcome["len"] == 0), (
            f"Unexpected HTTP 500 behavior: {outcome}"
        )
        assert not sess.page_errors, f"Uncaught pageerror on HTTP 500: {sess.page_errors}"


# ===========================================================================
# F13: Native Blogger Comments Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F13", "T2_F13_01", "Zero contentWindow.document hacks or restrictive iframe sandbox on comments", needs_browser=False)
def t2_f13_01(h: E2EHarness) -> None:
    assert "contentWindow.document" not in h.theme_text
    assert "contentDocument" not in h.theme_text
    assert not re.search(r"<iframe[^>]*comment[^>]*sandbox=", h.theme_text, flags=re.IGNORECASE)


@register_test(2, "F13", "T2_F13_02", "#comments container has non-zero bounds and zero overflow at desktop & mobile")
def t2_f13_02(h: E2EHarness) -> None:
    for vp in ((1280, 800), (375, 812)):
        with h.open_page("post.html", viewport=vp, has_touch=(vp[0] < 500)) as sess:
            box = get_bbox(sess.page, "#comments")
            assert box["width"] > 100 and box["height"] > 20, f"#comments collapsed at {vp}: {box}"
            assert_no_horizontal_overflow(sess.page, f"post-comments@{vp}")


@register_test(2, "F13", "T2_F13_03", "Scrolling to #comments and toggling theme produces zero SecurityError/DOMException")
def t2_f13_03(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        sess.page.locator("#comments").scroll_into_view_if_needed()
        sess.page.locator("[data-theme-toggle]").first.click()
        sess.page.wait_for_timeout(80)
        sess.page.locator("[data-theme-toggle]").first.click()
        assert not sess.all_errors, f"Errors interacting with #comments: {sess.all_errors}"


@register_test(2, "F13", "T2_F13_04", "#comments inside Blog1 is gated by single-item / allowComments condition", needs_browser=False)
def t2_f13_04(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    parent_map = {child: parent for parent in blog1.iter() for child in parent}
    comments_el = next((el for el in blog1.iter() if el.attrib.get("id") == "comments"), None)
    assert comments_el is not None
    cur = parent_map.get(comments_el)
    gated = False
    while cur is not None:
        if cur.tag.endswith("}if"):
            cond = cur.attrib.get("cond") or ""
            if any(tok in cond for tok in ("isSingleItem", "isPost", "allowComments")):
                gated = True
                break
        cur = parent_map.get(cur)
    assert gated, "#comments in Blog1 should be gated by isSingleItem/isPost/allowComments"


@register_test(2, "F13", "T2_F13_05", "#comments DOM in preview/post.html contains zero <script> or on* attributes")
def t2_f13_05(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        bad = sess.page.evaluate(
            """() => {
                const c = document.getElementById('comments');
                if (!c) return ['missing'];
                const hits = [];
                if (c.querySelector('script')) hits.push('script');
                for (const el of c.querySelectorAll('*')) {
                    for (const a of Array.from(el.attributes)) {
                        if (a.name.toLowerCase().startsWith('on')) hits.push(a.name);
                    }
                }
                return hits;
            }"""
        )
        assert not bad, f"Unsafe markup inside #comments: {bad}"


# ===========================================================================
# F14: Responsive & Motion Accessibility Boundaries (5 tests)
# ===========================================================================


@register_test(2, "F14", "T2_F14_01", "WCAG AA body text contrast >= 4.5 in Light mode")
def t2_f14_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        fg_str, bg_str = sess.page.evaluate(
            "() => [getComputedStyle(document.body).color, getComputedStyle(document.body).backgroundColor]"
        )
        fg = parse_css_color(fg_str)
        bg = parse_css_color(bg_str)
        assert fg and bg
        ratio = contrast_ratio(fg[:3], bg[:3])
        assert ratio >= 4.5, f"Light mode WCAG contrast too low: {ratio:.2f} (fg={fg_str}, bg={bg_str})"


@register_test(2, "F14", "T2_F14_02", "WCAG AA body text contrast >= 4.5 in Dark mode")
def t2_f14_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.evaluate("window.PKTheme.setTheme('dark')")
        fg_str, bg_str = sess.page.evaluate(
            "() => [getComputedStyle(document.body).color, getComputedStyle(document.body).backgroundColor]"
        )
        fg = parse_css_color(fg_str)
        bg = parse_css_color(bg_str)
        assert fg and bg
        ratio = contrast_ratio(fg[:3], bg[:3])
        assert ratio >= 4.5, f"Dark mode WCAG contrast too low: {ratio:.2f} (fg={fg_str}, bg={bg_str})"


@register_test(2, "F14", "T2_F14_03", "Mobile 375x812 header keeps search and theme toggles clickable inside viewport")
def t2_f14_03(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
        for sel in ("[data-search-toggle]", "[data-theme-toggle]"):
            box = get_bbox(sess.page, sel)
            assert box["x"] >= 0 and box["right"] <= 376, f"{sel} clipped on mobile: {box}"


@register_test(2, "F14", "T2_F14_04", "Keyboard Tab moves focus off body to interactive controls")
def t2_f14_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.keyboard.press("Tab")
        sess.page.keyboard.press("Tab")
        active_tag = sess.page.evaluate("document.activeElement ? document.activeElement.tagName.toLowerCase() : ''")
        assert active_tag not in ("", "body", "html"), f"Focus did not move to interactive element: {active_tag!r}"


@register_test(2, "F14", "T2_F14_05", "Reduced-motion flashcard still flips functionally with transitionDuration <= 0.01s")
def t2_f14_05(h: E2EHarness) -> None:
    with h.open_page("study.html", reduced_motion="reduce") as sess:
        btn = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        dur_str = btn.evaluate("el => getComputedStyle(el).transitionDuration")
        dur_sec = float(dur_str.replace("ms", "")) / 1000.0 if dur_str.endswith("ms") else float(dur_str.replace("s", "") or 0)
        assert dur_sec <= 0.01, f"Flashcard transitionDuration not reduced: {dur_str!r}"
        btn.click()
        assert btn.get_attribute("aria-pressed") == "true"
        assert "is-flipped" in (btn.get_attribute("class") or "")
