"""Technical SEO: one copy of every head tag, valid and clean JSON-LD, share image, lazy thumbnails."""

from __future__ import annotations

import itertools
import json
import xml.etree.ElementTree as ET
from collections import Counter
from typing import Any

from tests.e2e.harness import B_NS, DATA_NS, EXPR_NS, NS, XHTML, E2EHarness, register_test

THEMES = ("bloggerTheme", "bloggerThemeSubway")
BLOGGER_LOGO = "blogger-logotype"
SINGLE_TAGS = (
    "description", "og:title", "og:url", "og:description", "og:image", "og:image:alt", "og:type", "og:site_name",
    "twitter:card", "twitter:title", "twitter:description", "twitter:image",
)


def _themes(h: E2EHarness) -> list[tuple[str, ET.Element]]:
    root = h.theme_path.parent
    return [(name, ET.fromstring((root / name).read_text(encoding="utf-8"))) for name in THEMES]


def _branches(elem: ET.Element) -> list[list[ET.Element]]:
    """Split the children of a <b:if> at its <b:elseif>/<b:else> markers."""
    out: list[list[ET.Element]] = [[]]
    for child in elem:
        if child.tag in (f"{B_NS}elseif", f"{B_NS}else"):
            out.append([])
        else:
            out[-1].append(child)
    return out


def _tag_counts(children: Any) -> list[Counter[str]]:
    """Every possible multiset of meta names/links the given nodes can print."""
    results = [Counter()]
    for child in children:
        if child.tag == f"{B_NS}if":
            options = [c for branch in _branches(child) for c in _tag_counts(branch)]
            if not any(e.tag == f"{B_NS}else" for e in child):
                options.append(Counter())
            unique = {tuple(sorted(o.items())): o for o in options}.values()
            results = [a + b for a, b in itertools.product(results, unique)]
        elif child.tag == f"{XHTML}meta":
            key = child.attrib.get("property") or child.attrib.get("name")
            results = [r + Counter([key]) for r in results if key] or results
        elif child.tag == f"{XHTML}link" and child.attrib.get("rel") in ("canonical", "icon"):
            results = [r + Counter(["link:" + child.attrib["rel"]]) for r in results]
    return results


def _render(node: ET.Element, data: dict[str, Any]) -> str:
    """Print a JSON-LD <script> the way Blogger does, for the given data values."""

    def value(path: str) -> str:
        for suffix in (".jsonEscaped", ".escaped"):
            if path.endswith(suffix):
                return json.dumps(str(data[path[: -len(suffix)]]), ensure_ascii=False)[1:-1]
        return str(data[path])

    def truth(cond: str) -> bool:
        def one(term: str) -> bool:
            if "!=" in term:
                left, right = (t.strip() for t in term.split("!="))
                return data.get(left[5:]) != right.strip('"')
            return bool(data.get(term.strip()[5:]))

        return all(one(t) for t in cond.split(" and "))

    def walk(elem: ET.Element) -> str:
        out = elem.text or ""
        for child in elem:
            if child.tag == f"{B_NS}if":
                active, done = truth(child.attrib["cond"]), False
                part = (child.text or "") if active else ""
                done = active
                for sub in child:
                    if sub.tag == f"{B_NS}else":
                        active = not done
                        part += (sub.tail or "") if active else ""
                    elif active:
                        part += emit(sub) + (sub.tail or "")
                out += part
            else:
                out += emit(child)
            out += child.tail or ""
        return out

    def emit(child: ET.Element) -> str:
        assert child.tag.startswith(DATA_NS), f"Unexpected tag in JSON-LD: {child.tag}"
        return value(child.tag[len(DATA_NS):])

    return walk(node)


def _json_ld(root: ET.Element) -> list[ET.Element]:
    return [s for s in root.iter(f"{XHTML}script") if s.attrib.get("type") == "application/ld+json"]


def _sample(**over: Any) -> dict[str, Any]:
    data = {
        "blog.title": "PAshKite의 잡동사니",
        "blog.homepageUrl.canonical": "https://pashkite.blogspot.com/",
        "view.description": '따옴표 " 와 역슬래시 \\ 와 줄\n바꿈 &#12316;',
        "post.title": '[JLPT N5] 「は」&#183;"が" \\ 비교',
        "post.url.canonical": "https://pashkite.blogspot.com/2026/12/a.html",
        "post.date.iso8601": "2026-12-26T13:16:00+09:00",
        "post.lastUpdated.iso8601": "2026-12-26T13:22:09+09:00",
        "post.author.name": "ashktie",
        "post.featuredImage": "https://example.com/a.jpg",
        "post.labels.first": True,
        "post.labels.first.name": "공부-일본어-JLPT N5",
        "post.labels.first.url": "https://pashkite.blogspot.com/search/label/x",
    }
    return {**data, **over}


@register_test(5, "SEO", "T5_SEO_01", "Every head path prints each description/OG/Twitter/canonical tag exactly once", needs_browser=False)
def t5_seo_01(h: E2EHarness) -> None:
    for name, root in _themes(h):
        head = root.find("xhtml:head", NS)
        assert head is not None
        assert not [i for i in head.iter(f"{B_NS}include") if i.attrib.get("name") == "all-head-content"], (
            f"{name}: all-head-content prints a second copy of the meta tags"
        )
        paths = _tag_counts(list(head))
        for counts in paths:
            wrong = {t: counts[t] for t in (*SINGLE_TAGS, "link:canonical", "link:icon", "theme-color") if counts[t] != 1}
            assert not wrong, f"{name}: tags not printed exactly once: {wrong}"
        canonical = next(lk for lk in head.iter(f"{XHTML}link") if lk.attrib.get("rel") == "canonical")
        og_url = next(m for m in head.iter(f"{XHTML}meta") if m.attrib.get("property") == "og:url")
        assert canonical.attrib[f"{EXPR_NS}href"] == og_url.attrib[f"{EXPR_NS}content"] == "data:view.url.canonical"


@register_test(5, "SEO", "T5_SEO_02", "Default share image is a blog image, never the Blogger logo", needs_browser=False)
def t5_seo_02(h: E2EHarness) -> None:
    for name, root in _themes(h):
        assert BLOGGER_LOGO not in ET.tostring(root, encoding="unicode"), f"{name}: Blogger logo still used"
        fixed = [
            m.attrib["content"]
            for m in root.iter(f"{XHTML}meta")
            if (m.attrib.get("property") or m.attrib.get("name")) in ("og:image", "twitter:image") and "content" in m.attrib
        ]
        assert len(fixed) == 2 and len(set(fixed)) == 1, f"{name}: og and twitter fallbacks differ: {fixed}"
        assert fixed[0].startswith("https://blogger.googleusercontent.com/") and "w1200-h630" in fixed[0]


@register_test(5, "SEO", "T5_SEO_03", "JSON-LD parses for posts and pages with every combination of missing data", needs_browser=False)
def t5_seo_03(h: E2EHarness) -> None:
    for name, root in _themes(h):
        scripts = _json_ld(root)
        assert len(scripts) == 4, f"{name}: expected WebSite, BlogPosting and 2 BreadcrumbList, found {len(scripts)}"
        for label, image, author in itertools.product((True, False), ("https://e.com/a.jpg", ""), ("ashktie", "", "다른 필자")):
            data = _sample(**{"post.labels.first": label, "post.featuredImage": image, "post.author.name": author})
            blocks = [json.loads(_render(s, data)) for s in scripts]
            by_type: dict[str, list[dict[str, Any]]] = {}
            for block in blocks:
                by_type.setdefault(block["@type"], []).append(block)

            post = by_type["BlogPosting"][0]
            assert post["author"]["name"] == ("다른 필자" if author == "다른 필자" else "PAshKite"), f"{name}: {post['author']}"
            assert post["inLanguage"] == "ko-KR"
            logo = post["publisher"]["logo"]
            assert logo["@type"] == "ImageObject" and logo["url"].startswith("https://blogger.googleusercontent.com/")
            assert ("image" in post) == bool(image)

            crumbs = sorted(by_type["BreadcrumbList"], key=lambda c: len(c["itemListElement"]))
            assert [len(c["itemListElement"]) for c in crumbs] == ([2, 3] if label else [2, 2]), f"{name}: {crumbs}"
            for crumb in crumbs:
                items = crumb["itemListElement"]
                assert [i["position"] for i in items] == list(range(1, len(items) + 1)), f"{name}: {items}"
                assert all(i["@type"] == "ListItem" and i["name"] and i["item"].startswith("https://") for i in items)
                assert items[-1]["item"] == data["post.url.canonical"]


@register_test(5, "SEO", "T5_SEO_04", "Fixed JSON-LD text has no character that Blogger prints as an entity", needs_browser=False)
def t5_seo_04(h: E2EHarness) -> None:
    for name, root in _themes(h):
        for script in _json_ld(root):
            text = "".join(script.itertext())
            bad = {c for c in text if ord(c) > 126 and not c.isalpha()}
            assert not bad and "&#" not in text, f"{name}: write as \\u escapes in JSON-LD: {bad}"


@register_test(5, "SEO", "T5_SEO_05", "Entities in JSON-LD become plain characters; quotes, tags and broken JSON stay safe")
def t5_seo_05(h: E2EHarness) -> None:
    with h.open_page("post.html") as sess:
        assert "&#183;" in h.preview_text("post.html"), "Preview no longer reproduces Blogger's entities"
        texts = sess.page.evaluate(
            "() => [...document.querySelectorAll('script[type=\"application/ld+json\"]')].map(s => s.textContent)"
        )
        blocks = {b["@type"]: b for b in map(json.loads, texts)}
        assert "&#" not in "".join(texts), f"Entities left in JSON-LD: {texts}"
        assert "これ·それ·あれ" in blocks["BlogPosting"]["headline"]
        assert "これ·それ·あれ" in blocks["BreadcrumbList"]["itemListElement"][-1]["name"]

    def add_blocks(route: Any) -> None:
        tricky = json.dumps({"@type": "Thing", "name": "a&#12316;b &quot;c&quot; &lt;/script&gt; Q&A &amp;lt;"})
        extra = f'<script type="application/ld+json" id="t1">{tricky}</script><script type="application/ld+json" id="t2">{{&#183;</script>'
        route.fulfill(body=h.preview_text("post.html").replace("</head>", extra + "</head>"), content_type="text/html; charset=utf-8")

    with h.open_page("home.html") as sess:
        sess.page.route("**/post.html", add_blocks)
        sess.page.goto(h.url_for("post.html"), wait_until="load")
        raw = sess.page.evaluate("() => document.getElementById('t1').textContent")
        assert json.loads(raw)["name"] == 'a〜b "c" </script> Q&A &lt;', raw
        assert "<" not in raw, "Unescaped < inside a script element"
        assert sess.page.evaluate("() => document.getElementById('t2').textContent") == "{&#183;"
        assert not sess.all_errors, sess.all_errors


@register_test(5, "SEO", "T5_SEO_06", "Every thumbnail the theme prints or builds is lazy-loaded")
def t5_seo_06(h: E2EHarness) -> None:
    for name, root in _themes(h):
        thumbs = [i for a in root.iter(f"{XHTML}a") if a.attrib.get("class") == "card-thumb" for i in a.iter(f"{XHTML}img")]
        assert thumbs and all(i.attrib.get("loading") == "lazy" for i in thumbs), f"{name}: thumbnail not lazy"
    for page in ("home.html", "study.html", "post.html"):
        with h.open_page(page) as sess:
            eager = sess.page.evaluate("() => [...document.querySelectorAll('.card-thumb img')].filter(i => i.loading !== 'lazy').length")
            assert eager == 0, f"{eager} thumbnails on {page} are not lazy"
