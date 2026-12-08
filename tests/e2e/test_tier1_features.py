"""Tier 1 — Feature Coverage E2E Tests (>= 5 tests per feature across F1–F14, 72 tests total)."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

from .harness import (
    B_NS,
    DATA_NS,
    EXPR_NS,
    NS,
    REQUIRED_PREVIEW_PAGES,
    XHTML,
    E2EHarness,
    assert_no_horizontal_overflow,
    find_data_post_refs_in_element,
    get_bbox,
    invoke_feed_fetch,
    make_feed_page,
    parse_css_color,
    parse_transform_matrix,
    register_test,
    relative_luminance,
    wait_raf,
)


# ===========================================================================
# F1: Valid Blogger XML v3/v2 & Build Pipeline (6 tests)
# ===========================================================================


@register_test(1, "F1", "T1_F1_01", "XML well-formedness, declaration, DOCTYPE, and html root", needs_browser=False)
def t1_f1_01(h: E2EHarness) -> None:
    raw = h.theme_text.lstrip("\ufeff")
    assert raw.startswith("<?xml version="), "bloggerTheme must start with <?xml version=...?>"
    assert "<!DOCTYPE html>" in raw[:400], "bloggerTheme must declare <!DOCTYPE html>"
    root = h.theme_tree
    assert root.tag == f"{XHTML}html", f"Expected XHTML <html> root, got {root.tag}"


@register_test(1, "F1", "T1_F1_02", "Required Blogger XML namespaces declared (xhtml, b, data, expr)", needs_browser=False)
def t1_f1_02(h: E2EHarness) -> None:
    decls = h.ns_decls
    assert decls.get("") == NS["xhtml"], f"Default xmlns mismatch: {decls.get('')!r}"
    assert decls.get("b") == NS["b"], f"xmlns:b mismatch: {decls.get('b')!r}"
    assert decls.get("data") == NS["data"], f"xmlns:data mismatch: {decls.get('data')!r}"
    assert decls.get("expr") == NS["expr"], f"xmlns:expr mismatch: {decls.get('expr')!r}"


@register_test(1, "F1", "T1_F1_03", "Blogger Layouts v3 / Widget v2 root attributes and b:js enabled", needs_browser=False)
def t1_f1_03(h: E2EHarness) -> None:
    attrib = h.theme_tree.attrib
    assert attrib.get(f"{B_NS}layoutsVersion") == "3", f"b:layoutsVersion={attrib.get(f'{B_NS}layoutsVersion')!r}"
    assert attrib.get(f"{B_NS}defaultwidgetversion") == "2", f"b:defaultwidgetversion={attrib.get(f'{B_NS}defaultwidgetversion')!r}"
    assert attrib.get(f"{B_NS}responsive") == "true", f"b:responsive={attrib.get(f'{B_NS}responsive')!r}"
    assert attrib.get(f"{B_NS}css") == "false", f"b:css={attrib.get(f'{B_NS}css')!r}"
    assert attrib.get(f"{B_NS}js") != "false", "b:js='false' breaks Blogger native threaded comments"


@register_test(1, "F1", "T1_F1_04", "Single <b:skin> inside <head> and <b:template-skin> present", needs_browser=False)
def t1_f1_04(h: E2EHarness) -> None:
    root = h.theme_tree
    skins = root.findall(".//b:skin", NS)
    assert len(skins) == 1, f"Expected exactly 1 <b:skin>, found {len(skins)}"
    head = root.find("xhtml:head", NS)
    assert head is not None, "<head> missing"
    assert head.find("b:skin", NS) is not None, "<b:skin> must be inside <head>"
    assert (skins[0].text or "").strip(), "<b:skin> CSS body is empty"
    tskins = root.findall(".//b:template-skin", NS)
    assert len(tskins) >= 1, "Expected at least 1 <b:template-skin>"


@register_test(1, "F1", "T1_F1_05", "Unique <b:section>/<b:widget> IDs and valid parent nesting", needs_browser=False)
def t1_f1_05(h: E2EHarness) -> None:
    root = h.theme_tree
    parent_map = {child: parent for parent in root.iter() for child in parent}

    sections = root.findall(".//b:section", NS)
    assert len(sections) >= 2, f"Expected >=2 <b:section>, found {len(sections)}"
    sec_ids = [s.attrib.get("id", "") for s in sections]
    assert all(sec_ids), "Found <b:section> with empty id"
    assert len(sec_ids) == len(set(sec_ids)), f"Duplicate <b:section> IDs: {sec_ids}"

    widgets = root.findall(".//b:widget", NS)
    assert len(widgets) >= 5, f"Expected >=5 <b:widget>, found {len(widgets)}"
    wid_ids = [w.attrib.get("id", "") for w in widgets]
    assert all(wid_ids), "Found <b:widget> with empty id"
    assert len(wid_ids) == len(set(wid_ids)), f"Duplicate <b:widget> IDs: {wid_ids}"

    for w in widgets:
        parent = parent_map.get(w)
        assert parent is not None and parent.tag == f"{B_NS}section", (
            f"Widget {w.attrib.get('id')} is not a direct child of <b:section>"
        )


@register_test(1, "F1", "T1_F1_06", "Required core Blogger v2 widgets present (Header1, Blog1 locked, etc.)", needs_browser=False)
def t1_f1_06(h: E2EHarness) -> None:
    widgets = {w.attrib.get("id"): w for w in h.theme_tree.findall(".//b:widget", NS)}
    required = {
        "Header1": "Header",
        "Blog1": "Blog",
        "PopularPosts1": "PopularPosts",
        "Label1": "Label",
        "BlogArchive1": "BlogArchive",
    }
    for wid, wtype in required.items():
        assert wid in widgets, f"Missing required widget {wid}"
        w = widgets[wid]
        assert w.attrib.get("type") == wtype, f"{wid} type={w.attrib.get('type')!r}, expected {wtype!r}"
        assert w.attrib.get("version") == "2", f"{wid} must be version='2'"
    assert widgets["Blog1"].attrib.get("locked") == "true", "Blog1 must have locked='true'"
    assert "PageList1" in widgets or "LinkList1" in widgets, "Missing PageList1 or LinkList1 nav widget"


# ===========================================================================
# F2: Scope-Correct SEO & SSR Architecture (6 tests)
# ===========================================================================


@register_test(1, "F2", "T1_F2_01", "Zero data:post.* references inside <head>", needs_browser=False)
def t1_f2_01(h: E2EHarness) -> None:
    head = h.theme_tree.find("xhtml:head", NS)
    assert head is not None, "<head> missing"
    hits = find_data_post_refs_in_element(head)
    assert not hits, f"Found forbidden data:post.* references in <head>: {hits}"


@register_test(1, "F2", "T1_F2_02", "<head> uses all-head-content and data:view.*/data:blog.* SEO meta", needs_browser=False)
def t1_f2_02(h: E2EHarness) -> None:
    head = h.theme_tree.find("xhtml:head", NS)
    assert head is not None
    includes = head.findall(".//b:include", NS)
    has_all_head = any(inc.attrib.get("name") == "all-head-content" for inc in includes)
    has_canonical = any(lk.attrib.get("rel") == "canonical" for lk in head.findall(".//xhtml:link", NS))
    assert has_all_head or has_canonical, "<head> must include all-head-content or canonical link"

    head_serialized = ET.tostring(head, encoding="unicode")
    assert "data:view." in head_serialized or "data:blog." in head_serialized, (
        "<head> must use data:view.* or data:blog.* expressions"
    )
    og_props = {m.attrib.get("property") for m in head.findall(".//xhtml:meta", NS)}
    assert {"og:title", "og:type", "og:url"}.issubset(og_props), (
        f"Missing OpenGraph tags in <head>; found {og_props}"
    )


@register_test(1, "F2", "T1_F2_03", "Blog1 renders SSR <article>, post link, heading, and <data:post.body/>", needs_browser=False)
def t1_f2_03(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None, "Blog1 missing"
    loops = [lp for lp in blog1.findall(".//b:loop", NS) if "data:posts" in (lp.attrib.get("values") or "")]
    assert loops, "Blog1 must have a <b:loop values='data:posts' ...>"
    assert blog1.findall(".//xhtml:article", NS), "Blog1 must render semantic <article> elements"
    has_post_link = any(
        "data:post.url" in (a.attrib.get(f"{EXPR_NS}href") or "")
        for a in blog1.findall(".//xhtml:a", NS)
    )
    assert has_post_link, "Blog1 must render post <a expr:href='data:post.url'>"
    has_heading = any(blog1.findall(f".//xhtml:{tag}", NS) for tag in ("h1", "h2", "h3"))
    assert has_heading, "Blog1 must render post headings (h1/h2/h3)"
    has_body = any(el.tag == f"{DATA_NS}post.body" for el in blog1.iter())
    assert has_body, "Blog1 must render <data:post.body/>"


@register_test(1, "F2", "T1_F2_04", "Blog1 includes escaped BlogPosting JSON-LD (or postMetadataJSON)", needs_browser=False)
def t1_f2_04(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    has_meta_inc = any(
        inc.attrib.get("name") == "postMetadataJSON" for inc in blog1.findall(".//b:include", NS)
    )
    if has_meta_inc:
        return
    ld_scripts = [
        s for s in blog1.findall(".//xhtml:script", NS)
        if (s.attrib.get("type") or "").strip().lower() == "application/ld+json"
    ]
    assert ld_scripts, "Blog1 must contain BlogPosting application/ld+json or postMetadataJSON"
    blog_posting = [s for s in ld_scripts if "BlogPosting" in "".join(s.itertext())]
    assert blog_posting, "Blog1 JSON-LD must declare @type BlogPosting"
    data_tags = [el.tag[len(DATA_NS):] for el in blog_posting[0].iter() if el.tag.startswith(DATA_NS)]
    assert any(t.endswith(".jsonEscaped") for t in data_tags), (
        f"BlogPosting JSON-LD must use .jsonEscaped tags; found {data_tags}"
    )


@register_test(1, "F2", "T1_F2_05", "WebSite JSON-LD present and uses .jsonEscaped", needs_browser=False)
def t1_f2_05(h: E2EHarness) -> None:
    ld_scripts = [
        s for s in h.theme_tree.findall(".//xhtml:script", NS)
        if (s.attrib.get("type") or "").strip().lower() == "application/ld+json"
    ]
    website = [s for s in ld_scripts if "WebSite" in "".join(s.itertext())]
    assert website, "Missing WebSite application/ld+json script in bloggerTheme"
    data_tags = [el.tag[len(DATA_NS):] for el in website[0].iter() if el.tag.startswith(DATA_NS)]
    assert data_tags and all(t.endswith((".jsonEscaped", ".escaped")) for t in data_tags), (
        f"WebSite JSON-LD must use .jsonEscaped; found {data_tags}"
    )


@register_test(1, "F2", "T1_F2_06", "Preview home.html & post.html have SSR <article> and valid JSON-LD", needs_browser=False)
def t1_f2_06(h: E2EHarness) -> None:
    ld_re = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
    for fname, expected_type in (("home.html", "WebSite"), ("post.html", "BlogPosting")):
        html = h.preview_text(fname)
        assert "<article" in html, f"{fname} missing SSR <article>"
        blocks = ld_re.findall(html)
        assert blocks, f"{fname} missing application/ld+json script"
        parsed = [json.loads(b.strip()) for b in blocks]
        types = [p.get("@type") for p in parsed if isinstance(p, dict)]
        assert expected_type in types, f"{fname} JSON-LD missing @type={expected_type!r}; found {types}"
        assert any("schema.org" in str(p.get("@context", "")) for p in parsed if isinstance(p, dict)), (
            f"{fname} JSON-LD missing schema.org @context"
        )


# ===========================================================================
# F3: Non-Neon Editorial Light & Dark Theme (5 tests)
# ===========================================================================


@register_test(1, "F3", "T1_F3_01", "Default light theme with alabaster canvas luminance > 0.85")
def t1_f3_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        theme = sess.page.evaluate("document.documentElement.getAttribute('data-theme')")
        assert theme == "light", f"Expected default data-theme='light', got {theme!r}"
        bg = sess.page.evaluate("getComputedStyle(document.body).backgroundColor")
        parsed = parse_css_color(bg)
        assert parsed is not None, f"Could not parse body bg {bg!r}"
        lum = relative_luminance(parsed[0], parsed[1], parsed[2])
        assert lum > 0.85, f"Light theme canvas luminance {lum:.3f} should be > 0.85 (bg={bg})"


@register_test(1, "F3", "T1_F3_02", "Clicking [data-theme-toggle] switches light <-> dark obsidian")
def t1_f3_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        btn = sess.page.locator("[data-theme-toggle]").first
        btn.click()
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        bg = sess.page.evaluate("getComputedStyle(document.body).backgroundColor")
        parsed = parse_css_color(bg)
        assert parsed is not None
        lum = relative_luminance(parsed[0], parsed[1], parsed[2])
        assert lum < 0.08, f"Dark theme canvas luminance {lum:.3f} should be < 0.08 (bg={bg})"
        btn.click()
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"


@register_test(1, "F3", "T1_F3_03", "Theme choice persists in localStorage['pk-theme'] across reload")
def t1_f3_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-theme-toggle]").first.click()
        assert sess.page.evaluate("localStorage.getItem('pk-theme')") == "dark"
        sess.page.reload(wait_until="load")
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"


@register_test(1, "F3", "T1_F3_04", "#metaThemeColor syncs distinct valid hex colors across light/dark")
def t1_f3_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        light_meta = sess.page.locator("#metaThemeColor").get_attribute("content") or ""
        assert re.match(r"^#[0-9a-fA-F]{6}$", light_meta), f"Invalid light metaThemeColor: {light_meta!r}"
        sess.page.locator("[data-theme-toggle]").first.click()
        dark_meta = sess.page.locator("#metaThemeColor").get_attribute("content") or ""
        assert re.match(r"^#[0-9a-fA-F]{6}$", dark_meta), f"Invalid dark metaThemeColor: {dark_meta!r}"
        assert light_meta.lower() != dark_meta.lower(), "metaThemeColor did not change between light and dark"


@register_test(1, "F3", "T1_F3_05", "window.PKTheme.setTheme switches theme, localStorage, and metaThemeColor")
def t1_f3_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.evaluate("window.PKTheme.setTheme('dark')")
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        assert sess.page.evaluate("localStorage.getItem('pk-theme')") == "dark"
        dark_meta = sess.page.locator("#metaThemeColor").get_attribute("content")
        sess.page.evaluate("window.PKTheme.setTheme('light')")
        assert sess.page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
        assert sess.page.locator("#metaThemeColor").get_attribute("content") != dark_meta


# ===========================================================================
# F4: Sticky Header, Nav & Search Popover (5 tests)
# ===========================================================================


@register_test(1, "F4", "T1_F4_01", "Sticky .site-header stays pinned on scroll and shows brand name")
def t1_f4_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        pos = sess.page.evaluate("getComputedStyle(document.querySelector('.site-header')).position")
        assert pos in ("sticky", "fixed"), f"Expected sticky/fixed header, got {pos!r}"
        header_text = sess.page.locator(".site-header").inner_text()
        assert "PAshKite의 잡동사니" in header_text, f"Brand missing from header: {header_text!r}"
        sess.page.evaluate("window.scrollTo(0, 600)")
        box = get_bbox(sess.page, ".site-header")
        assert box["y"] <= 2, f"Header did not stay pinned on scroll: y={box['y']}"


@register_test(1, "F4", "T1_F4_02", "Nav links present and only home is .is-active on home.html")
def t1_f4_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        for key in ("home", "study", "all"):
            assert sess.page.locator(f".nav-link[data-nav-key='{key}']").count() >= 1, (
                f"Missing .nav-link[data-nav-key='{key}']"
            )
        home_cls = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        study_cls = sess.page.locator(".nav-link[data-nav-key='study']").first.get_attribute("class") or ""
        assert "is-active" in home_cls, "home nav link should be .is-active on home.html"
        assert "is-active" not in study_cls, "study nav link should not be .is-active on home.html"


@register_test(1, "F4", "T1_F4_03", "Clicking [data-search-toggle] opens #searchPopover and focuses #searchInput")
def t1_f4_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-search-toggle]").first.click()
        assert sess.page.locator("#searchPopover").is_visible(), "#searchPopover should be visible"
        focused = sess.page.evaluate("document.activeElement && document.activeElement.id")
        assert focused == "searchInput", f"Expected focus on #searchInput, got {focused!r}"


@register_test(1, "F4", "T1_F4_04", "Keyboard shortcuts / and Ctrl/Meta+K open #searchPopover")
def t1_f4_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.keyboard.press("/")
        assert sess.page.locator("#searchPopover").is_visible(), "Pressing / should open #searchPopover"
        sess.page.keyboard.press("Escape")
        assert not sess.page.locator("#searchPopover").is_visible(), "Pressing Escape should close #searchPopover"
        sess.page.keyboard.press("Control+k")
        assert sess.page.locator("#searchPopover").is_visible(), "Pressing Control+k should open #searchPopover"


@register_test(1, "F4", "T1_F4_05", "Live Korean search populates #searchResults with .title-hl highlight")
def t1_f4_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.locator("[data-search-toggle]").first.click()
        sess.page.locator("#searchInput").fill("일본어")
        hl = sess.page.locator("#searchResults .title-hl")
        hl.first.wait_for(state="visible", timeout=3000)
        assert hl.count() >= 1, "Expected >=1 .title-hl match"
        assert "일본어" in hl.first.inner_text(), f"Unexpected highlight text: {hl.first.inner_text()!r}"


# ===========================================================================
# F5: Hero Banner with 3D Architectural Stage (5 tests)
# ===========================================================================


@register_test(1, "F5", "T1_F5_01", "Hero 50/50 split geometry with populated right .hero-stage")
def t1_f5_01(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        hero = get_bbox(sess.page, ".hero-section")
        copy = get_bbox(sess.page, ".hero-copy")
        stage = get_bbox(sess.page, ".hero-stage")
        assert stage["width"] >= hero["width"] * 0.35, f"Hero stage too narrow: {stage['width']} vs hero {hero['width']}"
        assert stage["height"] >= 180, f"Hero stage too short: {stage['height']}"
        assert stage["x"] >= copy["right"] - 16, f"Hero stage not on right side: stage.x={stage['x']}, copy.right={copy['right']}"


@register_test(1, "F5", "T1_F5_02", "Hero stage has perspective and .hero-scene has preserve-3d")
def t1_f5_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        persp = sess.page.evaluate("getComputedStyle(document.querySelector('.hero-stage')).perspective")
        assert persp and persp != "none", f"Expected positive perspective, got {persp!r}"
        px = float(persp.replace("px", ""))
        assert px >= 600, f"Expected perspective >= 600px, got {px}"
        ts = sess.page.evaluate("getComputedStyle(document.querySelector('.hero-scene')).transformStyle")
        assert ts == "preserve-3d", f"Expected transform-style: preserve-3d, got {ts!r}"


@register_test(1, "F5", "T1_F5_03", "Hero stage has >=3 .hero-layer[data-depth] with distinct translateZ")
def t1_f5_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        layers = sess.page.evaluate(
            """() => Array.from(document.querySelectorAll('.hero-stage .hero-layer[data-depth]')).map(el => ({
                depth: el.getAttribute('data-depth'),
                tf: getComputedStyle(el).transform
            }))"""
        )
        assert len(layers) >= 3, f"Expected >=3 .hero-layer[data-depth], found {len(layers)}"
        depths = {item["depth"] for item in layers}
        assert len(depths) >= 2, f"Expected >=2 distinct data-depth values, found {depths}"
        z_vals = [round(parse_transform_matrix(item["tf"])["tz"], 1) for item in layers]
        assert len(set(z_vals)) >= 2, f"Expected >=2 distinct translateZ planes, got {z_vals}"


@register_test(1, "F5", "T1_F5_04", "Hero copy displays headline and >=2 valid CTA links")
def t1_f5_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        copy = sess.page.locator(".hero-copy")
        assert copy.inner_text().strip(), ".hero-copy is empty"
        links = copy.locator("a[href]")
        assert links.count() >= 2, f"Expected >=2 CTA links in .hero-copy, found {links.count()}"
        for i in range(links.count()):
            href = (links.nth(i).get_attribute("href") or "").strip()
            assert href, f"Hero CTA #{i} has empty href"


@register_test(1, "F5", "T1_F5_05", "Hero pointer parallax responds cleanly without NaN or JS errors")
def t1_f5_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        hero = get_bbox(sess.page, ".hero-section")
        sess.page.mouse.move(hero["x"] + hero["width"] * 0.2, hero["y"] + hero["height"] * 0.2, steps=3)
        wait_raf(sess.page, 2)
        tf1 = sess.page.evaluate("getComputedStyle(document.querySelector('.hero-scene')).transform")
        sess.page.mouse.move(hero["x"] + hero["width"] * 0.85, hero["y"] + hero["height"] * 0.8, steps=5)
        wait_raf(sess.page, 2)
        tf2 = sess.page.evaluate("getComputedStyle(document.querySelector('.hero-scene')).transform")
        assert "NaN" not in tf2, f"NaN in hero transform: {tf2}"
        assert tf1 != tf2 or parse_transform_matrix(tf2)["is_3d"], f"Hero parallax did not respond: {tf1} -> {tf2}"
        assert not sess.all_errors, f"Console/page errors during hero parallax: {sess.all_errors}"


# ===========================================================================
# F6: 2-Column Layout & Sidebar Widgets — 10 UI Fixes (5 tests)
# ===========================================================================


@register_test(1, "F6", "T1_F6_01", ".page-shell 2-column layout (main.main-column + aside.sidebar-column)")
def t1_f6_01(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        main_b = get_bbox(sess.page, "main.main-column")
        aside_b = get_bbox(sess.page, "aside.sidebar-column")
        assert aside_b["x"] >= main_b["right"] - 16, (
            f"Sidebar should sit to right of main: main.right={main_b['right']}, aside.x={aside_b['x']}"
        )
        total_w = main_b["width"] + aside_b["width"]
        ratio = main_b["width"] / total_w
        assert 0.58 <= ratio <= 0.80, f"Unexpected main/total width ratio: {ratio:.2f}"


@register_test(1, "F6", "T1_F6_02", "주요 카테고리 section renders >=2 .category-card items")
def t1_f6_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        count = sess.page.locator(".category-card").count()
        assert count >= 2, f"Expected >=2 .category-card items, found {count}"


@register_test(1, "F6", "T1_F6_03", "주목할 만한 글 and 최신 글 are deduplicated (not identical sets)")
def t1_f6_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        feat_titles = [
            t.strip() for t in sess.page.locator(".featured-card h3, .featured-card a").all_inner_texts() if t.strip()
        ]
        recent_titles = [
            t.strip() for t in sess.page.locator(".post-card h3, .post-card a").all_inner_texts() if t.strip()
        ]
        assert feat_titles, "No featured post titles found"
        assert recent_titles, "No recent post titles found"
        assert set(feat_titles) != set(recent_titles), (
            f"Featured and recent post titles are identical duplicates: {feat_titles}"
        )


@register_test(1, "F6", "T1_F6_04", "Sidebar 인기 글 widget is non-empty (>=1 item/link)")
def t1_f6_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        aside_text = sess.page.locator("aside.sidebar-column").inner_text()
        assert "인기 글" in aside_text, "Sidebar missing 인기 글 widget"
        popular_items = sess.page.evaluate(
            r"""() => {
                const aside = document.querySelector('aside.sidebar-column');
                const sections = Array.from(aside.querySelectorAll('section, .widget, .widget-card, div'));
                const pop = sections.find(s => /인기\s*글/.test(s.textContent || '') && s.querySelector('a, li'));
                return pop ? pop.querySelectorAll('li, a').length : 0;
            }"""
        )
        assert popular_items >= 1, "인기 글 widget is empty (no items/links)"


@register_test(1, "F6", "T1_F6_05", "Sidebar contains 블로그 소개, expandable 카테고리 tree, and 월별 글 목록")
def t1_f6_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        aside_text = sess.page.locator("aside.sidebar-column").inner_text()
        for label in ("블로그 소개", "카테고리", "월별 글 목록"):
            assert label in aside_text, f"Sidebar missing {label!r}"
        toggle = sess.page.locator("aside.sidebar-column button[aria-expanded]").first
        assert toggle.count() == 1, "Expected expandable category toggle button with aria-expanded"
        before = toggle.get_attribute("aria-expanded")
        toggle.click()
        after = toggle.get_attribute("aria-expanded")
        assert before != after, f"Category toggle aria-expanded did not change: {before} -> {after}"


# ===========================================================================
# F7: Study Space (공부) & 3D Flashcards (5 tests)
# ===========================================================================


@register_test(1, "F7", "T1_F7_01", ".study-filter-bar stays inside main.main-column with sidebar top-aligned")
def t1_f7_01(h: E2EHarness) -> None:
    with h.open_page("study.html", viewport=(1280, 800)) as sess:
        assert sess.page.locator("main.main-column .study-filter-bar").count() >= 1, (
            ".study-filter-bar must be a DOM descendant of main.main-column"
        )
        main_b = get_bbox(sess.page, "main.main-column")
        aside_b = get_bbox(sess.page, "aside.sidebar-column")
        filt_b = get_bbox(sess.page, ".study-filter-bar")
        assert filt_b["x"] >= main_b["x"] - 2 and filt_b["right"] <= main_b["right"] + 2, (
            f".study-filter-bar escapes main-column: {filt_b} vs {main_b}"
        )
        assert abs(aside_b["y"] - main_b["y"]) <= 24, (
            f"Sidebar pushed down: aside.y={aside_b['y']}, main.y={main_b['y']}"
        )


@register_test(1, "F7", "T1_F7_02", "Study category filter updates visible .study-card items and restores on 전체")
def t1_f7_02(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        total_cards = sess.page.locator(".study-card:visible").count()
        assert total_cards >= 2, f"Expected >=2 study cards, got {total_cards}"
        jp_btn = sess.page.locator(".study-filter-bar button", has_text="일본어").first
        jp_btn.click()
        filtered = sess.page.locator(".study-card:visible").count()
        assert 1 <= filtered < total_cards, f"Expected filtered count between 1 and {total_cards - 1}, got {filtered}"
        all_btn = sess.page.locator(".study-filter-bar button", has_text="전체").first
        all_btn.click()
        assert sess.page.locator(".study-card:visible").count() == total_cards


@register_test(1, "F7", "T1_F7_03", "Study cards render concise leaf tag pills on a single line with dates")
def t1_f7_03(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        tag_lists = sess.page.locator(".study-card .tag-list")
        assert tag_lists.count() >= 1, "No .tag-list found inside .study-card"
        for i in range(tag_lists.count()):
            tl = tag_lists.nth(i)
            text = tl.inner_text()
            assert "공부-일본어-" not in text, f"Raw unparsed hierarchical label rendered: {text!r}"
            ys = tl.evaluate(
                "el => Array.from(el.children).map(c => c.getBoundingClientRect().y)"
            )
            assert ys and (max(ys) - min(ys) <= 6), f"Tag pills wrapped onto multiple lines: y={ys}"
        assert re.search(r"20\d{2}", sess.page.locator(".study-card").first.inner_text()), (
            "Study card missing publication date"
        )


@register_test(1, "F7", "T1_F7_04", "3D flashcard structure (perspective, preserve-3d, backface-visibility)")
def t1_f7_04(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        assert sess.page.locator(".flashcard-grid .flashcard-scene").count() >= 1
        persp = sess.page.evaluate("getComputedStyle(document.querySelector('.flashcard-scene')).perspective")
        assert persp and persp != "none" and float(persp.replace("px", "")) >= 600, f"Invalid perspective: {persp}"
        btn = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        assert btn.get_attribute("aria-pressed") == "false"
        ts = btn.evaluate("el => getComputedStyle(el).transformStyle")
        assert ts == "preserve-3d", f"Expected preserve-3d, got {ts!r}"
        for face in (".flashcard-face.flashcard-front", ".flashcard-face.flashcard-back"):
            bv = sess.page.locator(face).first.evaluate("el => getComputedStyle(el).backfaceVisibility")
            assert bv == "hidden", f"{face} backface-visibility={bv!r}, expected 'hidden'"


@register_test(1, "F7", "T1_F7_05", "Clicking button.flashcard-inner flips card with 3D rotateY(180deg)")
def t1_f7_05(h: E2EHarness) -> None:
    with h.open_page("study.html") as sess:
        btn = sess.page.locator(".flashcard-scene button.flashcard-inner").first
        btn.click()
        sess.page.wait_for_timeout(420)
        assert btn.get_attribute("aria-pressed") == "true"
        assert "is-flipped" in (btn.get_attribute("class") or "")
        tf = btn.evaluate("el => getComputedStyle(el).transform")
        mat = parse_transform_matrix(tf)
        assert mat["is_3d"] and not mat["is_identity"], f"Expected 3D flipped transform, got {tf!r}"
        assert mat["m0"] < 0, f"Expected rotateY(180deg) with m[0] < 0, got m[0]={mat['m0']}"


# ===========================================================================
# F8: 3D Card Tilt, Matte Sheen & Scroll Reveals (5 tests)
# ===========================================================================


@register_test(1, "F8", "T1_F8_01", "[data-tilt] cards (>=3) and .card-sheen present on home.html")
def t1_f8_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        cards = sess.page.locator("[data-tilt]")
        assert cards.count() >= 3, f"Expected >=3 [data-tilt] cards, found {cards.count()}"
        assert sess.page.locator("[data-tilt] .card-sheen").count() >= 3, "Missing .card-sheen inside [data-tilt]"


@register_test(1, "F8", "T1_F8_02", "Desktop pointermove on [data-tilt] produces non-identity matrix3d tilt")
def t1_f8_02(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=4)
        wait_raf(sess.page, 2)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        mat = parse_transform_matrix(tf)
        assert mat["is_3d"] and not mat["is_identity"], f"Expected non-identity matrix3d tilt, got {tf!r}"


@register_test(1, "F8", "T1_F8_03", "pointerleave resets [data-tilt] transform back to neutral")
def t1_f8_03(h: E2EHarness) -> None:
    with h.open_page("home.html", viewport=(1280, 800)) as sess:
        card = sess.page.locator("[data-tilt]").first
        card.scroll_into_view_if_needed()
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=4)
        wait_raf(sess.page, 2)
        sess.page.mouse.move(0, 0)
        sess.page.wait_for_timeout(350)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        mat = parse_transform_matrix(tf)
        assert mat["is_identity"], f"Expected identity/none transform after pointerleave, got {tf!r}"


@register_test(1, "F8", "T1_F8_04", "html.motion-ready is set when prefers-reduced-motion is no-preference")
def t1_f8_04(h: E2EHarness) -> None:
    with h.open_page("home.html", reduced_motion="no-preference") as sess:
        has_cls = sess.page.evaluate("document.documentElement.classList.contains('motion-ready')")
        assert has_cls is True, "Expected html.motion-ready class on default desktop motion mode"


@register_test(1, "F8", "T1_F8_05", "Scrolling down reveals [data-reveal] elements to opacity 1")
def t1_f8_05(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sess.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        sess.page.wait_for_timeout(450)
        opacities = sess.page.evaluate(
            "() => Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity))"
        )
        assert opacities, "No [data-reveal] elements found"
        assert all(op >= 0.99 for op in opacities), f"Some [data-reveal] stayed hidden: {opacities}"


# ===========================================================================
# F9: Single Post View & Reader Utilities (5 tests)
# ===========================================================================


@register_test(1, "F9", "T1_F9_01", "#readingProgress updates on scroll")
def t1_f9_01(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        sess.page.evaluate("window.scrollTo(0, 0)")
        sess.page.wait_for_timeout(80)
        w0 = sess.page.evaluate("document.getElementById('readingProgress').getBoundingClientRect().width")
        sess.page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        sess.page.wait_for_timeout(120)
        w1 = sess.page.evaluate("document.getElementById('readingProgress').getBoundingClientRect().width")
        assert w1 > w0 and w1 > 50, f"#readingProgress did not advance on scroll: {w0} -> {w1}"


@register_test(1, "F9", "T1_F9_02", "#postToc auto-generates links resolving to .post-body h2/h3 headings")
def t1_f9_02(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        toc_links = sess.page.locator("#postToc a[href^='#']")
        assert toc_links.count() >= 2, f"Expected >=2 TOC links, found {toc_links.count()}"
        for i in range(toc_links.count()):
            href = toc_links.nth(i).get_attribute("href") or ""
            target_id = href.lstrip("#")
            exists = sess.page.evaluate("(id) => Boolean(document.getElementById(id))", target_id)
            assert exists, f"TOC link {href!r} points to non-existent heading ID"


@register_test(1, "F9", "T1_F9_03", ".code-copy-btn copies <code> text cleanly")
def t1_f9_03(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        expected = sess.page.locator(".post-body pre code").first.inner_text().strip()
        sess.page.locator(".post-body pre .code-copy-btn").first.click()
        sess.page.wait_for_timeout(100)
        copied = sess.page.evaluate("window.__copiedText")
        assert copied and copied.strip() == expected, f"Copied text mismatch: {copied!r} vs {expected!r}"


@register_test(1, "F9", "T1_F9_04", "#lightbox opens on .post-body img click and closes via .lightbox-close")
def t1_f9_04(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        sess.page.locator(".post-body img").first.click()
        assert sess.page.locator("#lightbox").is_visible(), "#lightbox did not open on image click"
        sess.page.locator("#lightbox .lightbox-close").click()
        assert not sess.page.locator("#lightbox").is_visible(), "#lightbox did not close on .lightbox-close click"


@register_test(1, "F9", "T1_F9_05", "#shareModal opens/closes cleanly and #relatedPosts ID is unique")
def t1_f9_05(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        sess.page.locator("[data-share-open]").first.click()
        assert sess.page.locator("#shareModal").is_visible(), "#shareModal did not open"
        sess.page.locator("[data-share-close]").first.click()
        assert not sess.page.locator("#shareModal").is_visible(), "#shareModal did not close"
        rel_count = sess.page.evaluate("document.querySelectorAll('#relatedPosts').length")
        assert rel_count == 1, f"Expected exactly 1 #relatedPosts element, found {rel_count}"


# ===========================================================================
# F10: RSS / Subscribe & Static Pages (5 tests)
# ===========================================================================


@register_test(1, "F10", "T1_F10_01", "preview/rss.html renders static page content without redirecting")
def t1_f10_01(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        assert sess.page.url.endswith("/rss.html"), f"Unexpected redirect to {sess.page.url}"
        ptype = sess.page.evaluate("document.documentElement.getAttribute('data-page-type')")
        assert ptype == "page", f"Expected data-page-type='page', got {ptype!r}"
        assert "새 글 구독" in sess.page.locator("main.main-column").inner_text()


@register_test(1, "F10", "T1_F10_02", "On rss.html, home nav link is NOT .is-active")
def t1_f10_02(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        home_cls = sess.page.locator(".nav-link[data-nav-key='home']").first.get_attribute("class") or ""
        assert "is-active" not in home_cls, "home nav link must NOT be .is-active on rss.html"


@register_test(1, "F10", "T1_F10_03", "Unified pill button styling across email CTA and RSS action buttons")
def t1_f10_03(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        email_btn = sess.page.locator("main.main-column a, main.main-column button", has_text="이메일").first
        copy_btn = sess.page.locator("main.main-column button, main.main-column a", has_text="복사").first
        feedly_btn = sess.page.locator("main.main-column a", has_text="Feedly").first
        heights = []
        for label, loc in (("email", email_btn), ("copy", copy_btn), ("feedly", feedly_btn)):
            st = loc.evaluate(
                """el => {
                    const cs = getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    return {
                        pt: parseFloat(cs.paddingTop),
                        pl: parseFloat(cs.paddingLeft),
                        br: parseFloat(cs.borderTopLeftRadius),
                        display: cs.display,
                        height: r.height
                    };
                }"""
            )
            assert st["pt"] >= 6, f"{label} button paddingTop too small: {st}"
            assert st["pl"] >= 12, f"{label} button paddingLeft too small: {st}"
            assert st["br"] >= 8, f"{label} button borderRadius too small: {st}"
            assert st["display"] != "inline", f"{label} button must not be bare inline"
            heights.append(st["height"])
        assert max(heights) - min(heights) <= 10, f"RSS CTA button heights inconsistent: {heights}"


@register_test(1, "F10", "T1_F10_04", "RSS URL input has feed URL and copy button copies it to clipboard")
def t1_f10_04(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        inp = sess.page.locator("main.main-column input[readonly], main.main-column .rss-url-input").first
        val = inp.input_value()
        assert "/feeds/posts/default" in val, f"Unexpected RSS URL value: {val!r}"
        copy_btn = sess.page.locator("main.main-column button", has_text="복사").first
        copy_btn.click()
        sess.page.wait_for_timeout(100)
        copied = sess.page.evaluate("window.__copiedText")
        assert copied == val, f"Copied RSS URL {copied!r} != input value {val!r}"


@register_test(1, "F10", "T1_F10_05", "Feedly link points to feedly.com with rel='noopener'")
def t1_f10_05(h: E2EHarness) -> None:
    with h.open_page("rss.html") as sess:
        feedly = sess.page.locator("main.main-column a", has_text="Feedly").first
        href = feedly.get_attribute("href") or ""
        rel = feedly.get_attribute("rel") or ""
        assert "feedly.com" in href, f"Invalid Feedly href: {href!r}"
        assert "noopener" in rel, f"Feedly link missing rel=noopener: {rel!r}"


# ===========================================================================
# F11: Hardened DOMParser Allowlist Sanitizer (5 tests)
# ===========================================================================


@register_test(1, "F11", "T1_F11_01", "window.PKTheme.sanitizeHtml function is exposed")
def t1_f11_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        t = sess.page.evaluate("typeof (window.PKTheme && window.PKTheme.sanitizeHtml)")
        assert t == "function", f"Expected function, got {t!r}"


@register_test(1, "F11", "T1_F11_02", "sanitizeHtml preserves safe formatting tags and text")
def t1_f11_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        sample = "<p>Hello <strong>bold</strong> <em>italic</em> <code>x=1</code></p><ul><li>item</li></ul><blockquote>q</blockquote>"
        out = sess.page.evaluate("(s) => window.PKTheme.sanitizeHtml(s)", sample)
        for token in ("<p>", "<strong>bold</strong>", "<em>italic</em>", "<code>x=1</code>", "<ul>", "<li>item</li>", "<blockquote>q</blockquote>"):
            assert token in out, f"Safe markup {token!r} stripped from: {out!r}"


@register_test(1, "F11", "T1_F11_03", "sanitizeHtml preserves https/mailto links and enforces rel hardening")
def t1_f11_03(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        out = sess.page.evaluate(
            """() => window.PKTheme.sanitizeHtml('<a href="https://example.com/a" title="Ex">Link</a> <a href="mailto:a@b.com">Mail</a>')"""
        )
        assert "https://example.com/a" in out, f"Safe https href stripped: {out!r}"
        assert "mailto:a@b.com" in out, f"Safe mailto href stripped: {out!r}"
        for rel_tok in ("noopener", "noreferrer", "nofollow"):
            assert rel_tok in out, f"Missing {rel_tok!r} on external link: {out!r}"


@register_test(1, "F11", "T1_F11_04", "sanitizeHtml strips <script> and <style> tags and bodies")
def t1_f11_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        out = sess.page.evaluate(
            """() => window.PKTheme.sanitizeHtml('<p>Hi</p><script>window.__xssTriggered=1</script><style>body{display:none}</style>')"""
        )
        assert "Hi" in out
        assert "<script" not in out.lower() and "__xssTriggered" not in out
        assert "<style" not in out.lower() and "display:none" not in out


@register_test(1, "F11", "T1_F11_05", "Static JS uses DOMParser and has zero regex-only sanitizeCommentHtml", needs_browser=False)
def t1_f11_05(h: E2EHarness) -> None:
    js = h.inline_js
    assert "DOMParser" in js, "Inline JS in bloggerTheme must use DOMParser for sanitization"
    assert "function sanitizeCommentHtml" not in js, "Legacy regex sanitizeCommentHtml must be removed"
    assert not re.search(r"\.replace\(\s*/<script", js, flags=re.IGNORECASE), (
        "Regex-based <script> stripping anti-pattern detected"
    )


# ===========================================================================
# F12: Paginated Blogger Feed API Client (5 tests)
# ===========================================================================


@register_test(1, "F12", "T1_F12_01", "window.PKTheme.fetchAllFeedPosts function is exposed")
def t1_f12_01(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        t = sess.page.evaluate("typeof (window.PKTheme && window.PKTheme.fetchAllFeedPosts)")
        assert t == "function", f"Expected function, got {t!r}"


@register_test(1, "F12", "T1_F12_02", "Feed request uses alt=json, redirect=false, max-results=150, start-index=1")
def t1_f12_02(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        seen_qs: list[dict[str, list[str]]] = []

        def handle(route):
            qs = parse_qs(urlparse(route.request.url).query)
            seen_qs.append(qs)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(5, 1, 150)))

        sess.page.route("**/feeds/posts/summary*", handle)
        posts = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=True)
        assert len(posts) == 5
        assert len(seen_qs) == 1
        q = seen_qs[0]
        assert q.get("alt") == ["json"], f"alt={q.get('alt')}"
        assert q.get("redirect") == ["false"], f"redirect={q.get('redirect')}"
        assert q.get("max-results") == ["150"], f"max-results={q.get('max-results')}"
        assert q.get("start-index") == ["1"], f"start-index={q.get('start-index')}"


@register_test(1, "F12", "T1_F12_03", "Multi-page pagination fetches 320 posts across start-index 1, 151, 301")
def t1_f12_03(h: E2EHarness) -> None:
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
        assert len(posts) == 320, f"Expected 320 posts, got {len(posts)}"


@register_test(1, "F12", "T1_F12_04", "Feed results cached in sessionStorage (0 network calls on 2nd invocation)")
def t1_f12_04(h: E2EHarness) -> None:
    with h.open_page("home.html") as sess:
        calls = 0

        def handle(route):
            nonlocal calls
            calls += 1
            route.fulfill(status=200, content_type="application/json", body=json.dumps(make_feed_page(12, 1, 150)))

        sess.page.route("**/feeds/posts/summary*", handle)
        p1 = invoke_feed_fetch(sess.page, clear_storage=True, force_refresh=False)
        assert calls == 1 and len(p1) == 12
        p2 = invoke_feed_fetch(sess.page, clear_storage=False, force_refresh=False)
        assert calls == 1, f"Expected cache hit (calls=1), got calls={calls}"
        assert len(p2) == 12


@register_test(1, "F12", "T1_F12_05", "Static JS has zero max-results=500 and implements paginated feed tokens", needs_browser=False)
def t1_f12_05(h: E2EHarness) -> None:
    js = h.inline_js
    assert "max-results=500" not in js, "Legacy max-results=500 ceiling found in bloggerTheme JS"
    assert "start-index" in js, "Missing start-index pagination parameter"
    assert "redirect=false" in js, "Missing redirect=false feed parameter"
    assert "openSearch$totalResults" in js, "Missing openSearch$totalResults pagination check"


# ===========================================================================
# F13: Native Blogger Comments (No Cross-Origin Hack) (5 tests)
# ===========================================================================


@register_test(1, "F13", "T1_F13_01", "#comments container present in Blog1 and preview/post.html", needs_browser=False)
def t1_f13_01(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    assert any(el.attrib.get("id") == "comments" for el in blog1.iter()), "#comments missing from Blog1"
    assert 'id="comments"' in h.preview_text("post.html") or "id='comments'" in h.preview_text("post.html")


@register_test(1, "F13", "T1_F13_02", "Blog1 contains native Blogger comment includable/include references", needs_browser=False)
def t1_f13_02(h: E2EHarness) -> None:
    blog1 = next((w for w in h.theme_tree.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"), None)
    assert blog1 is not None
    names = {
        el.attrib.get("name") or el.attrib.get("id")
        for el in blog1.findall(".//b:include", NS) + blog1.findall(".//b:includable", NS)
    }
    expected_any = {"commentPicker", "threadedComments", "comments", "commentForm", "iframeComments"}
    assert names & expected_any, f"No native Blogger comment includables/includes found in Blog1: {names}"


@register_test(1, "F13", "T1_F13_03", "Zero contentDocument cross-origin hacks in bloggerTheme and preview/*", needs_browser=False)
def t1_f13_03(h: E2EHarness) -> None:
    assert "contentDocument" not in h.theme_text, "Forbidden contentDocument found in bloggerTheme"
    for fname in REQUIRED_PREVIEW_PAGES:
        assert "contentDocument" not in h.preview_text(fname), f"Forbidden contentDocument found in {fname}"


@register_test(1, "F13", "T1_F13_04", "Zero applyCommentFrameStyles hacks in bloggerTheme and preview/*", needs_browser=False)
def t1_f13_04(h: E2EHarness) -> None:
    assert "applyCommentFrameStyles" not in h.theme_text, "Forbidden applyCommentFrameStyles found in bloggerTheme"
    for fname in REQUIRED_PREVIEW_PAGES:
        assert "applyCommentFrameStyles" not in h.preview_text(fname), f"Forbidden applyCommentFrameStyles in {fname}"


@register_test(1, "F13", "T1_F13_05", "Blogger native JS enabled (b:js != 'false') for threaded comments", needs_browser=False)
def t1_f13_05(h: E2EHarness) -> None:
    assert h.theme_tree.attrib.get(f"{B_NS}js") != "false", "b:js='false' disables Blogger native comments"


# ===========================================================================
# F14: Responsive Layout & Motion Accessibility (5 tests)
# ===========================================================================


@register_test(1, "F14", "T1_F14_01", "Desktop 1280x800 zero horizontal overflow & zero page errors across 4 pages")
def t1_f14_01(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname, viewport=(1280, 800)) as sess:
            assert_no_horizontal_overflow(sess.page, f"{fname}@1280x800")
            assert not sess.all_errors, f"Errors on {fname}@1280x800: {sess.all_errors}"


@register_test(1, "F14", "T1_F14_02", "Tablet 768x1024 zero horizontal overflow across 4 pages")
def t1_f14_02(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname, viewport=(768, 1024)) as sess:
            assert_no_horizontal_overflow(sess.page, f"{fname}@768x1024")


@register_test(1, "F14", "T1_F14_03", "Mobile 375x812 zero horizontal overflow across 4 pages")
def t1_f14_03(h: E2EHarness) -> None:
    for fname in REQUIRED_PREVIEW_PAGES:
        with h.open_page(fname, viewport=(375, 812), has_touch=True, is_mobile=True) as sess:
            assert_no_horizontal_overflow(sess.page, f"{fname}@375x812")


@register_test(1, "F14", "T1_F14_04", "<b:skin> contains @media (prefers-reduced-motion: reduce) rules", needs_browser=False)
def t1_f14_04(h: E2EHarness) -> None:
    assert re.search(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)", h.skin_css), (
        "<b:skin> missing @media (prefers-reduced-motion: reduce)"
    )


@register_test(1, "F14", "T1_F14_05", "Reduced-motion keeps [data-reveal] visible (opacity 1) and disables 3D tilt")
def t1_f14_05(h: E2EHarness) -> None:
    with h.open_page("home.html", reduced_motion="reduce") as sess:
        assert sess.page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches") is True
        opacities = sess.page.evaluate(
            "() => Array.from(document.querySelectorAll('[data-reveal]')).map(el => parseFloat(getComputedStyle(el).opacity))"
        )
        assert opacities and all(op >= 0.99 for op in opacities), f"Hidden [data-reveal] under reduced-motion: {opacities}"
        card = sess.page.locator("[data-tilt]").first
        box = card.bounding_box()
        assert box is not None
        sess.page.mouse.move(box["x"] + box["width"] * 0.85, box["y"] + box["height"] * 0.15, steps=3)
        wait_raf(sess.page, 2)
        tf = card.evaluate("el => getComputedStyle(el).transform")
        assert parse_transform_matrix(tf)["is_identity"], f"3D tilt should be disabled under reduced-motion: {tf!r}"
