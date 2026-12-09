"""Tier 5 regression tests for fix3: preserved 6a3203f fixes, <head> verification/GA4, and footer policy links."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any

from tests.e2e.harness import (
    B_NS,
    DATA_NS,
    E2EHarness,
    NS,
    XHTML,
    assert_no_horizontal_overflow,
    contrast_ratio,
    parse_css_color,
    register_test,
    strip_js_comments_and_strings,
    wait_raf,
)

STUDY_GUIDE_URL = "/2026/11/japanese-beginner-jlpt-n5-study-guide.html"
STANDALONE_STUDY_LABEL_RE = re.compile(
    r"""href\s*=\s*(['"])/search/label/%EA%B3%B5%EB%B6%80/?\1""",
    re.IGNORECASE,
)
V1_SNIPPET_RE = re.compile(r"\bdata:post\.snippet\b")

EXPECTED_WEBSITE_DESC = "PAshKite의 일본어 N5 공부 노트와 AI·앱 실사용 기록입니다."

EXPECTED_FOOTER_POLICY_LINKS = (
    ("블로그 소개", "https://pashkite.blogspot.com/p/blog-page_03.html"),
    ("개인정보처리방침", "https://pashkite.blogspot.com/p/blog-page.html"),
    ("연락처", "https://pashkite.blogspot.com/p/blog-page_513.html"),
)

EXPECTED_SECTION_IDS = frozenset(
    {"header-section", "nav-section", "main-section", "sidebar-section", "footer-section"}
)
EXPECTED_WIDGET_IDS = frozenset(
    {"Header1", "PageList1", "Blog1", "Profile1", "Label1", "PopularPosts1", "BlogArchive1"}
)


def _xml_targets(h: E2EHarness) -> list[tuple[str, str, ET.Element]]:
    src_path = h.target_dir / "src" / "template.xml"
    assert src_path.exists(), f"Missing {src_path}"
    src_text = src_path.read_text(encoding="utf-8")
    src_root = ET.fromstring(src_text)
    return [
        ("src/template.xml", src_text, src_root),
        ("bloggerTheme", h.theme_text, h.theme_tree),
    ]


def _css_targets(h: E2EHarness) -> list[tuple[str, str]]:
    layout_path = h.target_dir / "src" / "styles" / "layout.css"
    assert layout_path.exists(), f"Missing {layout_path}"
    return [
        ("src/styles/layout.css", layout_path.read_text(encoding="utf-8")),
        ("bloggerTheme <b:skin>", h.skin_css),
    ]


def _blend_over(fg_rgba: tuple[int, int, int, float], bg_rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    r, g, b, a = fg_rgba
    return (
        int(round(r * a + bg_rgb[0] * (1.0 - a))),
        int(round(g * a + bg_rgb[1] * (1.0 - a))),
        int(round(b * a + bg_rgb[2] * (1.0 - a))),
    )


def _compute_effective_bg(page: Any, handle: Any) -> tuple[int, int, int]:
    chain: list[str] = page.evaluate(
        """(el) => {
            const colors = [];
            let cur = el;
            while (cur && cur.nodeType === 1) {
                const bg = getComputedStyle(cur).backgroundColor;
                if (bg && bg !== 'transparent' && bg !== 'rgba(0, 0, 0, 0)') {
                    colors.push(bg);
                }
                cur = cur.parentElement;
            }
            return colors;
        }""",
        handle,
    )
    bg: tuple[int, int, int] = (255, 255, 255)
    for c in reversed(chain):
        parsed = parse_css_color(c)
        if parsed and parsed[3] > 0:
            bg = _blend_over(parsed, bg)
    return bg


# ---------------------------------------------------------------------------
# T5_FIX3_01 — Fix 1: 4 study links & zero standalone 공부 label link
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_01",
    "Fix 1 preserved: 4 study links point to study guide and zero standalone 공부 label link",
    needs_browser=False,
)
def t5_fix3_01(h: E2EHarness) -> None:
    for label, raw_text, root in _xml_targets(h):
        assert not STANDALONE_STUDY_LABEL_RE.search(raw_text), (
            f"{label}: found forbidden standalone 공부 label link href='/search/label/%EA%B3%B5%EB%B6%80'"
        )
        matched = {
            "nav_trigger": False,
            "dropdown_all": False,
            "header_cta": False,
            "hero_cta": False,
        }
        study_guide_anchors = 0
        for a in root.findall(".//xhtml:a", NS):
            href = (a.attrib.get("href") or "").strip()
            cls = set((a.attrib.get("class") or "").split())
            text = "".join(a.itertext()).strip()
            if href == STUDY_GUIDE_URL:
                study_guide_anchors += 1
            if "nav-dropdown-trigger" in cls and a.attrib.get("data-nav-key") == "study":
                assert href == STUDY_GUIDE_URL, f"{label}: nav study trigger href={href!r}"
                matched["nav_trigger"] = True
            if "dropdown-item" in cls and "학습 공간 전체" in text:
                assert href == STUDY_GUIDE_URL, f"{label}: dropdown 학습 공간 전체 href={href!r}"
                matched["dropdown_all"] = True
            if "header-study-cta" in cls:
                assert href == STUDY_GUIDE_URL, f"{label}: header-study-cta href={href!r}"
                matched["header_cta"] = True
            if "btn-primary" in cls and "학습 공간 들어가기" in text:
                assert href == STUDY_GUIDE_URL, f"{label}: hero CTA href={href!r}"
                matched["hero_cta"] = True

        missing = [k for k, v in matched.items() if not v]
        assert not missing, f"{label}: missing expected study guide links: {missing}"
        assert study_guide_anchors == 4, (
            f"{label}: expected exactly 4 study guide links, found {study_guide_anchors}"
        )


# ---------------------------------------------------------------------------
# T5_FIX3_02 — Fix 2: BlogPosting JSON-LD description uses view.description.jsonEscaped
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_02",
    "Fix 2 preserved: BlogPosting JSON-LD uses data:view.description.jsonEscaped (zero post.snippet.jsonEscaped)",
    needs_browser=False,
)
def t5_fix3_02(h: E2EHarness) -> None:
    for label, raw_text, root in _xml_targets(h):
        assert "data:post.snippet.jsonEscaped" not in raw_text, (
            f"{label}: forbidden data:post.snippet.jsonEscaped found"
        )
        blog_widget = next(
            (w for w in root.findall(".//b:widget", NS) if w.attrib.get("id") == "Blog1"),
            None,
        )
        assert blog_widget is not None, f"{label}: Blog1 widget not found"

        found_blog_posting = False
        for script in blog_widget.findall(".//xhtml:script", NS):
            if (script.attrib.get("type") or "").strip().lower() != "application/ld+json":
                continue
            body = ET.tostring(script, encoding="unicode")
            if "BlogPosting" not in body:
                continue
            found_blog_posting = True
            has_tag = any(
                el.tag == f"{DATA_NS}view.description.jsonEscaped"
                for el in script.iter()
            )
            assert has_tag, f"{label}: BlogPosting JSON-LD missing <data:view.description.jsonEscaped/>"
            assert re.search(
                r'"description"\s*:\s*"<data:view\.description\.jsonEscaped\s*/>"',
                raw_text,
            ), f"{label}: BlogPosting JSON-LD description not bound to <data:view.description.jsonEscaped/>"
        assert found_blog_posting, f"{label}: BlogPosting JSON-LD script not found inside Blog1"


# ---------------------------------------------------------------------------
# T5_FIX3_03 — Fix 3: Post card excerpt uses data:post.snippets.short & zero v1 snippet
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_03",
    "Fix 3 preserved: card-excerpt uses data:post.snippets.short and zero v1 data:post.snippet",
    needs_browser=False,
)
def t5_fix3_03(h: E2EHarness) -> None:
    for label, raw_text, root in _xml_targets(h):
        m = V1_SNIPPET_RE.search(raw_text)
        assert m is None, f"{label}: forbidden Blogger v1 key 'data:post.snippet' found"

        excerpts = [
            p
            for p in root.findall(".//xhtml:p", NS)
            if "card-excerpt" in (p.attrib.get("class") or "").split()
        ]
        assert excerpts, f"{label}: no <p class='card-excerpt'> found"
        has_short = any(
            el.tag == f"{DATA_NS}post.snippets.short"
            for p in excerpts
            for el in p.iter()
        )
        assert has_short, f"{label}: card-excerpt missing <data:post.snippets.short/>"


# ---------------------------------------------------------------------------
# T5_FIX3_04 — Fix 4: WebSite JSON-LD fixed description (no data:blog.metaDescription)
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_04",
    "Fix 4 preserved: WebSite JSON-LD uses fixed Korean site description",
    needs_browser=False,
)
def t5_fix3_04(h: E2EHarness) -> None:
    for label, _raw_text, root in _xml_targets(h):
        head = root.find("xhtml:head", NS)
        assert head is not None, f"{label}: missing <head>"
        found_website = False
        for script in head.findall(".//xhtml:script", NS):
            if (script.attrib.get("type") or "").strip().lower() != "application/ld+json":
                continue
            serialized = ET.tostring(script, encoding="unicode")
            if "WebSite" not in serialized:
                continue
            found_website = True
            assert EXPECTED_WEBSITE_DESC in serialized, (
                f"{label}: WebSite JSON-LD missing fixed description {EXPECTED_WEBSITE_DESC!r}"
            )
            assert "blog.metaDescription" not in serialized, (
                f"{label}: WebSite JSON-LD must not reference data:blog.metaDescription"
            )
        assert found_website, f"{label}: WebSite JSON-LD script not found in <head>"


# ---------------------------------------------------------------------------
# T5_FIX3_05 — Fix 5: Dark-mode #666/#666666 caption contrast rule
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_05",
    "Fix 5 preserved: dark-mode #666 image caption contrast rule with !important",
    needs_browser=False,
)
def t5_fix3_05(h: E2EHarness) -> None:
    pattern = re.compile(
        r'html\[data-theme="dark"\]\s*\.post-body\s*\[style\*="color:#666"\]\s*,\s*'
        r'html\[data-theme="dark"\]\s*\.post-body\s*\[style\*="color:\s*#666"\]\s*\{[^}]*'
        r'color\s*:\s*var\(--text-secondary\)\s*!important',
        re.DOTALL,
    )
    for label, css_text in _css_targets(h):
        assert pattern.search(css_text), (
            f"{label}: missing dark-mode #666 caption contrast rule with var(--text-secondary) !important"
        )


# ---------------------------------------------------------------------------
# T5_FIX3_06 — Fix 6: Desktop/mobile .primary-nav > .nav-section flex rule
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_06",
    "Fix 6 preserved: .primary-nav > .nav-section flex desktop & 768px column mobile rules",
    needs_browser=False,
)
def t5_fix3_06(h: E2EHarness) -> None:
    desktop_re = re.compile(
        r"\.primary-nav\s*>\s*\.nav-section\s*,\s*\.primary-nav\s*>\s*\.nav-section\s*>\s*\.widget\s*\{[^}]*"
        r"display\s*:\s*flex",
        re.DOTALL,
    )
    mobile_re = re.compile(
        r"@media\s*\(\s*max-width\s*:\s*768px\s*\)\s*\{[^@]*?"
        r"\.primary-nav\s*>\s*\.nav-section\s*,\s*\.primary-nav\s*>\s*\.nav-section\s*>\s*\.widget\s*\{[^}]*"
        r"flex-direction\s*:\s*column",
        re.DOTALL,
    )
    for label, css_text in _css_targets(h):
        assert desktop_re.search(css_text), f"{label}: missing desktop .primary-nav > .nav-section flex rule"
        assert mobile_re.search(css_text), f"{label}: missing @media (max-width: 768px) flex-direction: column rule"


# ---------------------------------------------------------------------------
# T5_FIX3_07 — Req 1: <head> Google/Naver verification meta tags & GA4
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_07",
    "Req 1: <head> has Google & Naver verification meta tags and executable GA4 G-NDTV5JMGWC",
    needs_browser=False,
)
def t5_fix3_07(h: E2EHarness) -> None:
    for label, _raw_text, root in _xml_targets(h):
        head = root.find("xhtml:head", NS)
        assert head is not None, f"{label}: missing <head>"

        metas = {
            (m.attrib.get("name") or "").strip(): (m.attrib.get("content") or "").strip()
            for m in head.findall(".//xhtml:meta", NS)
            if m.attrib.get("name")
        }
        assert metas.get("google-site-verification") == "m9nd8H_z7kpmaNJwtAXgfVI0_m_JCnc2wyoKvfsoovo", (
            f"{label}: missing or wrong google-site-verification meta tag"
        )
        assert metas.get("naver-site-verification") == "31947c16d2363bc7c56b4b9387b61734a0423e77", (
            f"{label}: missing or wrong naver-site-verification meta tag"
        )

        ext_ga = False
        inline_ga_code = ""
        for script in head.findall(".//xhtml:script", NS):
            src = (script.attrib.get("src") or "").strip()
            if src == "https://www.googletagmanager.com/gtag/js?id=G-NDTV5JMGWC":
                assert script.attrib.get("async") == "async", f"{label}: GA4 external script missing async='async'"
                ext_ga = True
            elif not src and not script.attrib.get("type"):
                body = "".join(script.itertext())
                if "G-NDTV5JMGWC" in body:
                    inline_ga_code = body

        assert ext_ga, f"{label}: missing external GA4 script for G-NDTV5JMGWC in <head>"
        assert inline_ga_code, f"{label}: missing inline GA4 script for G-NDTV5JMGWC in <head>"
        # Verify JS is not accidentally commented out by single-line //<![CDATA[
        executable = strip_js_comments_and_strings(inline_ga_code)
        assert "window.dataLayer" in executable, f"{label}: inline GA4 window.dataLayer commented out or missing"
        assert "function gtag()" in executable, f"{label}: inline GA4 function gtag() commented out or missing"
        assert "gtag(" in executable, f"{label}: inline GA4 gtag() calls commented out or missing"
        assert "gtag('config','G-NDTV5JMGWC')" in inline_ga_code, (
            f"{label}: inline GA4 missing gtag('config','G-NDTV5JMGWC')"
        )


# ---------------------------------------------------------------------------
# T5_FIX3_08 — Req 2: Footer policy links, copyright, RSS, footer-section, CSS
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_08",
    "Req 2: footer contains 3 policy links, copyright, RSS feed, footer-section, and responsive CSS",
    needs_browser=False,
)
def t5_fix3_08(h: E2EHarness) -> None:
    for label, _raw_text, root in _xml_targets(h):
        footer = next(
            (
                f
                for f in root.findall(".//xhtml:footer", NS)
                if "site-footer" in (f.attrib.get("class") or "").split()
            ),
            None,
        )
        assert footer is not None, f"{label}: missing <footer class='site-footer'>"

        footer_text = "".join(footer.itertext())
        assert "All rights reserved." in footer_text, f"{label}: footer missing copyright text"

        anchors = [
            ("".join(a.itertext()).strip(), (a.attrib.get("href") or "").strip())
            for a in footer.findall(".//xhtml:a", NS)
        ]
        for expected_text, expected_href in EXPECTED_FOOTER_POLICY_LINKS:
            assert (expected_text, expected_href) in anchors, (
                f"{label}: footer missing policy link ({expected_text!r}, {expected_href!r}); got {anchors}"
            )
        assert ("RSS 피드", "/feeds/posts/default?alt=rss&redirect=false") in anchors, (
            f"{label}: footer missing RSS 피드 link; got {anchors}"
        )

        footer_sec = next(
            (s for s in footer.findall(".//b:section", NS) if s.attrib.get("id") == "footer-section"),
            None,
        )
        assert footer_sec is not None, f"{label}: missing <b:section id='footer-section'> inside footer"
        assert "footer-section" in (footer_sec.attrib.get("class") or "").split(), (
            f"{label}: footer-section missing class='footer-section'"
        )

    for label, css_text in _css_targets(h):
        assert ".site-footer" in css_text, f"{label}: missing .site-footer CSS"
        assert ".footer-inner" in css_text, f"{label}: missing .footer-inner CSS"
        assert ".footer-links" in css_text, f"{label}: missing .footer-links CSS"
        assert re.search(r"\.footer-inner\s*\{[^}]*flex-wrap\s*:\s*wrap", css_text, re.DOTALL), (
            f"{label}: .footer-inner missing flex-wrap: wrap"
        )


# ---------------------------------------------------------------------------
# T5_FIX3_09 — Widget IDs, Section IDs, and Blogger v3/v2 version preservation
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_09",
    "Preserved Blogger v3/v2 attributes, 5 section IDs, and 7 widget IDs",
    needs_browser=False,
)
def t5_fix3_09(h: E2EHarness) -> None:
    for label, _raw_text, root in _xml_targets(h):
        assert root.tag == f"{XHTML}html", f"{label}: root tag is {root.tag}, expected html"
        assert root.attrib.get(f"{B_NS}layoutsVersion") == "3", f"{label}: b:layoutsVersion != '3'"
        assert root.attrib.get(f"{B_NS}defaultwidgetversion") == "2", f"{label}: b:defaultwidgetversion != '2'"

        section_ids = {s.attrib.get("id") for s in root.findall(".//b:section", NS)}
        assert section_ids == EXPECTED_SECTION_IDS, (
            f"{label}: section IDs mismatch: got {section_ids}, expected {EXPECTED_SECTION_IDS}"
        )

        widgets = {w.attrib.get("id"): w for w in root.findall(".//b:widget", NS)}
        assert set(widgets.keys()) == EXPECTED_WIDGET_IDS, (
            f"{label}: widget IDs mismatch: got {set(widgets.keys())}, expected {EXPECTED_WIDGET_IDS}"
        )

        blog1 = widgets["Blog1"]
        assert blog1.attrib.get("version") == "2", f"{label}: Blog1 version != '2'"
        assert blog1.attrib.get("locked") == "true", f"{label}: Blog1 locked != 'true'"


# ---------------------------------------------------------------------------
# T5_FIX3_10 — Live Playwright verification of footer policy links (contrast & 375px)
# ---------------------------------------------------------------------------


@register_test(
    5,
    "FIX3",
    "T5_FIX3_10",
    "Req 2 live browser audit: footer policy links WCAG AA contrast (>=4.5) & 375px wrapping",
    needs_browser=True,
)
def t5_fix3_10(h: E2EHarness) -> None:
    viewports = ((1280, 800), (375, 812))
    failures: list[str] = []

    for vp in viewports:
        with h.open_page("home.html", viewport=vp) as sess:
            page = sess.page
            for theme in ("light", "dark"):
                page.evaluate("(m) => window.PKTheme.setTheme(m)", theme)
                wait_raf(page, 2)
                page.wait_for_timeout(120)
                ctx = f"home.html@{vp[0]}x{vp[1]}[{theme}]"

                assert_no_horizontal_overflow(page, label=ctx)

                # Verify all 3 policy links + RSS link are present and visible within viewport
                links = page.locator(".site-footer a").element_handles()
                assert len(links) >= 4, f"{ctx}: expected >= 4 footer links, found {len(links)}"

                found_pairs: list[tuple[str, str]] = []
                for handle in links:
                    info = page.evaluate(
                        """(el) => {
                            const r = el.getBoundingClientRect();
                            const cs = getComputedStyle(el);
                            return {
                                text: (el.textContent || '').trim(),
                                href: el.getAttribute('href') || '',
                                color: cs.color,
                                width: r.width,
                                height: r.height,
                                left: r.left,
                                right: r.right,
                            };
                        }""",
                        handle,
                    )
                    found_pairs.append((info["text"], info["href"]))
                    assert info["width"] > 0 and info["height"] > 0, f"{ctx}: hidden footer link {info['text']!r}"
                    assert info["left"] >= -1 and info["right"] <= vp[0] + 1, (
                        f"{ctx}: footer link {info['text']!r} overflows viewport (left={info['left']:.1f}, right={info['right']:.1f}, vp={vp[0]})"
                    )

                    fg_rgba = parse_css_color(info["color"])
                    assert fg_rgba is not None, f"{ctx}: could not parse footer link color {info['color']!r}"
                    bg_rgb = _compute_effective_bg(page, handle)
                    fg_rgb = _blend_over(fg_rgba, bg_rgb)
                    ratio = contrast_ratio(fg_rgb, bg_rgb)
                    if ratio < 4.5:
                        failures.append(
                            f"{ctx} link {info['text']!r}: contrast {ratio:.2f} < 4.5 (fg={fg_rgb}, bg={bg_rgb})"
                        )

                for expected_text, expected_href in EXPECTED_FOOTER_POLICY_LINKS:
                    assert (expected_text, expected_href) in found_pairs, (
                        f"{ctx}: missing policy link ({expected_text!r}, {expected_href!r}) in {found_pairs}"
                    )

                # Also verify copyright text contrast in .footer-inner
                copy_handle = page.locator(".footer-inner > span").first.element_handle()
                assert copy_handle is not None, f"{ctx}: missing copyright <span> in .footer-inner"
                copy_color = page.evaluate("(el) => getComputedStyle(el).color", copy_handle)
                fg_rgba = parse_css_color(copy_color)
                assert fg_rgba is not None
                bg_rgb = _compute_effective_bg(page, copy_handle)
                ratio = contrast_ratio(_blend_over(fg_rgba, bg_rgb), bg_rgb)
                if ratio < 4.5:
                    failures.append(f"{ctx} copyright: contrast {ratio:.2f} < 4.5 (fg={fg_rgba}, bg={bg_rgb})")

    assert not failures, "Footer WCAG AA contrast failures:\n  " + "\n  ".join(failures)
