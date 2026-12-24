"""전철 노선도 theme (bloggerThemeSubway, preview/subway/): lines, stations and shared behaviour."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from tests.e2e.harness import (
    REQUIRED_PREVIEW_PAGES,
    E2EHarness,
    assert_no_horizontal_overflow,
    get_bbox,
    register_test,
)

THEME = "bloggerThemeSubway"
PAGES = tuple(f"subway/{name}" for name in REQUIRED_PREVIEW_PAGES)


@register_test(5, "SUBWAY", "T5_SUB_01", "Both theme files are valid XML with no markup or font of the other", needs_browser=False)
def t5_sub_01(h: E2EHarness) -> None:
    root = h.theme_path.parent
    note, subway = h.theme_text, (root / THEME).read_text(encoding="utf-8")
    for name, text in (("note", note), ("subway", subway)):
        ET.fromstring(text)
        assert f"data-skin='{name}'" in text and "skin:" not in text, f"Skin markers left in {name}"
        for token in ("google-site-verification", "naver-site-verification", "G-NDTV5JMGWC", "BlogPosting"):
            assert token in text, f"{name}: missing {token}"
    assert "class='station-sign'" in subway and "class='station-sign'" not in note
    for note_only in ("class='memo-card'", "class='header-stickers'", "family=Gaegu", "Yomogi&amp;"):
        assert note_only not in subway, f"{note_only} leaked into {THEME}"


@register_test(5, "SUBWAY", "T5_SUB_02", "Neither theme links to RSS or subscription pages", needs_browser=False)
def t5_sub_02(h: E2EHarness) -> None:
    root = h.theme_path.parent
    for name in ("bloggerTheme", THEME):
        text = (root / name).read_text(encoding="utf-8")
        links = re.findall(r"<a\b[^>]*href='([^']*)'", text)
        assert links and not [u for u in links if "rss" in u.lower()], f"RSS link left in {name}"
        assert "새 글 구독" not in text, f"Subscription label left in {name}"


@register_test(5, "SUBWAY", "T5_SUB_03", "Home posts are split into lines by label, losing none")
def t5_sub_03(h: E2EHarness) -> None:
    with h.open_page("subway/home.html") as sess:
        lines = sess.page.evaluate(
            """() => [...document.querySelectorAll('.subway-line')].map(l => ({
                title: l.querySelector('.line-title').textContent,
                ids: [...l.querySelectorAll('.post-card')].map(c => c.dataset.postId) }))"""
        )
        ids = [i for line in lines for i in line["ids"]]
        assert lines[0]["title"] == "일본어선" and len(lines[0]["ids"]) >= 5, f"Unexpected first line: {lines[0]}"
        assert len(ids) == 12 and len(set(ids)) == 12, f"Posts lost or repeated: {ids}"
        assert len({line["title"] for line in lines}) == len(lines), f"Repeated line names: {lines}"
        assert not sess.all_errors, f"Errors: {sess.all_errors}"


@register_test(5, "SUBWAY", "T5_SUB_04", "Track is straight and turns back every three stations")
def t5_sub_04(h: E2EHarness) -> None:
    with h.open_page("subway/home.html", viewport=(1280, 800)) as sess:
        s = sess.page.evaluate(
            """() => [...document.querySelector('.subway-line .post-grid').children].slice(0, 6).map(c => {
                const r = c.getBoundingClientRect();
                return { x: Math.round(r.left), y: Math.round(r.top), b: Math.round(r.bottom), rot: getComputedStyle(c).rotate,
                         turn: getComputedStyle(c, '::after').content !== 'none' }; })"""
        )
        assert all(c["rot"] == "none" for c in s), f"Tilted station: {s}"
        assert s[0]["x"] < s[1]["x"] < s[2]["x"] and len({c["y"] for c in s[:3]}) == 1, f"Row 1 order: {s}"
        assert s[3]["x"] > s[4]["x"] > s[5]["x"] and len({c["y"] for c in s[3:]}) == 1, f"Row 2 order: {s}"
        assert s[2]["b"] == s[3]["y"], f"Gap in the turn: {s}"
        assert [c["turn"] for c in s] == [False, False, True, False, False, False], f"Turns: {s}"


@register_test(5, "SUBWAY", "T5_SUB_05", "Filtering study notes rebuilds the route without gaps")
def t5_sub_05(h: E2EHarness) -> None:
    with h.open_page("subway/study.html", viewport=(1280, 800)) as sess:
        sess.page.locator(".study-filter-bar button[data-filter='회화']").click()
        xs = sess.page.evaluate(
            "() => [...document.querySelectorAll('.study-card:not([hidden])')].map(c => Math.round(c.getBoundingClientRect().left))"
        )
        assert len(xs) == 3 and xs == sorted(set(xs)), f"Stations not in one row after filtering: {xs}"


@register_test(5, "SUBWAY", "T5_SUB_06", "Without JavaScript every post is still listed")
def t5_sub_06(h: E2EHarness) -> None:
    with h.open_page("subway/home.html", java_script_enabled=False) as sess:
        assert sess.page.locator("#latestPosts .post-card:visible").count() == 12
        assert sess.page.locator(".sign-title a").inner_text().strip()


@register_test(5, "SUBWAY", "T5_SUB_07", "No overflow or errors on 4 pages x 2 modes x 4 widths; menu fills the phone width")
def t5_sub_07(h: E2EHarness) -> None:
    for width in (1280, 1000, 768, 375):
        for page in PAGES:
            with h.open_page(page, viewport=(width, 800)) as sess:
                for mode in ("light", "dark"):
                    sess.page.evaluate("m => window.PKTheme.setTheme(m)", mode)
                    assert_no_horizontal_overflow(sess.page, f"{page}@{width}[{mode}]")
                assert not sess.all_errors, f"{page}@{width}: {sess.all_errors}"
    with h.open_page("subway/post.html", viewport=(375, 812)) as sess:
        assert sess.page.locator("a.cover-title").is_visible(), "No way home from a post"
        sess.page.locator("[data-mobile-nav-toggle]").click()
        assert get_bbox(sess.page, ".primary-nav")["width"] >= 370


@register_test(5, "SUBWAY", "T5_SUB_08", "Text contrast is WCAG AA in both modes")
def t5_sub_08(h: E2EHarness) -> None:
    for page in PAGES:
        with h.open_page(page) as sess:
            for mode in ("light", "dark"):
                sess.page.evaluate("m => window.PKTheme.setTheme(m)", mode)
                sess.page.wait_for_timeout(250)
                bad = sess.page.evaluate(
                    """() => {
                        const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number);
                        const lum = c => { const f = c.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
                            return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
                        const bg = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length === 3 || c[3] > .99) return c; } return [255, 255, 255]; };
                        const out = [];
                        for (const e of document.querySelectorAll('header *, main *, aside *, footer *')) {
                            if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || !e.checkVisibility()) continue;
                            const s = getComputedStyle(e), a = lum(rgb(s.color)), b = lum(bg(e));
                            const ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
                            const large = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && s.fontWeight >= 700);
                            if (ratio < (large ? 3 : 4.5)) out.push(`${e.className || e.tagName} ${ratio.toFixed(2)}`);
                        }
                        return [...new Set(out)];
                    }"""
                )
                assert not bad, f"Low contrast on {page}[{mode}]: {bad[:8]}"
