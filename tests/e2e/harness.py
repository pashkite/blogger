"""Shared E2E test harness: registry, XML/CSS/color/3D helpers, HTTP server, and Playwright manager."""

from __future__ import annotations

import colorsys
import contextlib
import functools
import http.server
import json
import math
import re
import socketserver
import threading
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import parse_qs, urlparse

# ---------------------------------------------------------------------------
# Blogger XML Namespaces
# ---------------------------------------------------------------------------

NS = {
    "xhtml": "http://www.w3.org/1999/xhtml",
    "b": "http://www.google.com/2005/gml/b",
    "data": "http://www.google.com/2005/gml/data",
    "expr": "http://www.google.com/2005/gml/expr",
}
XHTML = f"{{{NS['xhtml']}}}"
B_NS = f"{{{NS['b']}}}"
DATA_NS = f"{{{NS['data']}}}"
EXPR_NS = f"{{{NS['expr']}}}"

REQUIRED_PREVIEW_PAGES = ("home.html", "study.html", "post.html", "rss.html")

SINGLETON_HTML_IDS = (
    "metaThemeColor",
    "searchPopover",
    "searchInput",
    "searchResults",
    "readingProgress",
    "postToc",
    "lightbox",
    "shareModal",
    "relatedPosts",
    "comments",
)

# ---------------------------------------------------------------------------
# Test Registry
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TestCase:
    id: str
    tier: int
    feature: str
    name: str
    fn: Callable[["E2EHarness"], None]
    needs_browser: bool = True


REGISTRY: list[TestCase] = []
_REGISTERED_IDS: set[str] = set()


def register_test(
    tier: int,
    feature: str,
    test_id: str,
    name: str,
    *,
    needs_browser: bool = True,
) -> Callable[[Callable[["E2EHarness"], None]], Callable[["E2EHarness"], None]]:
    def decorator(fn: Callable[["E2EHarness"], None]) -> Callable[["E2EHarness"], None]:
        if test_id in _REGISTERED_IDS:
            raise ValueError(f"Duplicate test ID registered: {test_id}")
        _REGISTERED_IDS.add(test_id)
        REGISTRY.append(
            TestCase(
                id=test_id,
                tier=tier,
                feature=feature,
                name=name,
                fn=fn,
                needs_browser=needs_browser,
            )
        )
        return fn

    return decorator


# ---------------------------------------------------------------------------
# XML & Static Analysis Helpers
# ---------------------------------------------------------------------------


def find_data_post_refs_in_element(container: ET.Element) -> list[str]:
    """Return any data:post.* references found in tags, attributes, or text/tail."""
    hits: list[str] = []
    for el in container.iter():
        if el.tag.startswith(DATA_NS):
            local = el.tag[len(DATA_NS) :]
            if local == "post" or local.startswith("post."):
                hits.append(f"tag:<data:{local}/>")
        for k, v in el.attrib.items():
            if re.search(r"\bdata:post(?:\.|\b)", v):
                hits.append(f"attr:{k}={v!r}")
        for chunk in (el.text, el.tail):
            if chunk and re.search(r"\bdata:post(?:\.|\b)", chunk):
                hits.append(f"text:{chunk.strip()[:80]!r}")
    return hits


def extract_inline_js(root: ET.Element) -> str:
    """Concatenate all executable inline <script> bodies (excluding ld+json)."""
    chunks: list[str] = []
    for script in root.findall(".//xhtml:script", NS):
        stype = (script.attrib.get("type") or "").strip().lower()
        if stype and stype not in ("text/javascript", "application/javascript", "module"):
            continue
        if script.attrib.get("src"):
            continue
        text = "".join(script.itertext())
        if text.strip():
            chunks.append(text)
    return "\n\n".join(chunks)


def strip_js_comments_and_strings(js_text: str) -> str:
    """Strip JS comments and string literals while preserving braces and newlines."""
    out: list[str] = []
    i = 0
    n = len(js_text)
    while i < n:
        ch = js_text[i]
        nxt = js_text[i + 1] if i + 1 < n else ""
        # Single-line comment
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and js_text[i] != "\n":
                i += 1
            continue
        # Block comment
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (js_text[i] == "*" and js_text[i + 1] == "/"):
                if js_text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue
        # String literals (single, double, template)
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(" ")
            i += 1
            while i < n:
                c = js_text[i]
                if c == "\\":
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                if c == "\n":
                    out.append("\n")
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def find_top_level_function_names(js_text: str) -> list[str]:
    """Return top-level (brace-depth 0) `function <name>(` declarations."""
    cleaned = strip_js_comments_and_strings(js_text)
    names: list[str] = []
    depth = 0
    i = 0
    n = len(cleaned)
    fn_re = re.compile(r"\bfunction\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")
    while i < n:
        ch = cleaned[i]
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0 and ch == "f" and cleaned[i : i + 8] == "function":
            prev = cleaned[i - 1] if i > 0 else " "
            if not (prev.isalnum() or prev in ("_", "$", ".")):
                m = fn_re.match(cleaned, i)
                if m:
                    names.append(m.group(1))
                    i = m.end()
                    continue
        i += 1
    return names


# ---------------------------------------------------------------------------
# Non-Neon Color & Shadow Detection (Calibrated per Explorer 2)
# ---------------------------------------------------------------------------

CANONICAL_NEON_HEXES = frozenset(
    {
        "#00ffff",
        "#0ff",
        "#ff00ff",
        "#f0f",
        "#00ff00",
        "#0f0",
        "#00cec9",
        "#ff00aa",
        "#39ff14",
        "#00e5ff",
        "#00f0ff",
        "#bc13fe",
        "#bf00ff",
        "#ff1493",
        "#ff073a",
        "#ffff00",
    }
)


def hex_to_rgb(hex_str: str) -> tuple[int, int, int] | None:
    s = hex_str.strip().lower()
    if not s.startswith("#"):
        return None
    h = s[1:]
    if len(h) == 3:
        return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
    if len(h) == 6:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    if len(h) == 8:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return None


def parse_css_color(color_str: str) -> tuple[int, int, int, float] | None:
    """Parse #hex, rgb(), or rgba() into (r, g, b, alpha)."""
    if not color_str:
        return None
    s = color_str.strip().lower()
    if s in ("transparent", "none", "inherit", "initial", "currentcolor"):
        return (0, 0, 0, 0.0)
    if s.startswith("#"):
        rgb = hex_to_rgb(s)
        if rgb is None:
            return None
        alpha = 1.0
        if len(s) == 9:
            alpha = int(s[7:9], 16) / 255.0
        return (rgb[0], rgb[1], rgb[2], alpha)
    m = re.match(
        r"rgba?\(\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)"
        r"(?:\s*[,/]\s*([0-9.]+%?))?\s*\)",
        s,
    )
    if m:
        r = int(round(float(m.group(1))))
        g = int(round(float(m.group(2))))
        b = int(round(float(m.group(3))))
        a = 1.0
        if m.group(4):
            a_raw = m.group(4)
            a = float(a_raw[:-1]) / 100.0 if a_raw.endswith("%") else float(a_raw)
        return (r, g, b, a)
    return None


def is_neon_color(r: int, g: int, b: int, raw_hex: str | None = None) -> bool:
    """Calibrated non-neon classifier (blocks electric/cyberpunk neon, allows editorial mineral tones)."""
    if raw_hex and raw_hex.strip().lower() in CANONICAL_NEON_HEXES:
        return True
    hex_full = f"#{r:02x}{g:02x}{b:02x}"
    if hex_full in CANONICAL_NEON_HEXES:
        return True

    rn, gn, bn = r / 255.0, g / 255.0, b / 255.0
    h_norm, l_val, _ = colorsys.rgb_to_hls(rn, gn, bn)
    _, s_hsv, v_val = colorsys.rgb_to_hsv(rn, gn, bn)
    h_deg = h_norm * 360.0
    chroma = max(rn, gn, bn) - min(rn, gn, bn)

    # Universal Electric Neon Rule
    if s_hsv >= 0.85 and v_val >= 0.88 and chroma >= 0.85 and 0.45 <= l_val <= 0.65:
        return True

    # Cyberpunk Hue-Band Neon Rule (acid lime-cyan or neon violet-magenta)
    if (
        (85.0 <= h_deg <= 195.0 or 280.0 <= h_deg <= 335.0)
        and s_hsv >= 0.85
        and v_val >= 0.78
        and chroma >= 0.78
        and l_val >= 0.38
    ):
        return True

    return False


def is_neon_shadow(
    ox: float, oy: float, blur: float, r: int, g: int, b: int, a: float
) -> bool:
    """Calibrated neon glow shadow detector."""
    if a < 0.25 or blur < 8.0:
        return False
    if is_neon_color(r, g, b):
        return True

    rn, gn, bn = r / 255.0, g / 255.0, b / 255.0
    _, s_hsv, v_val = colorsys.rgb_to_hsv(rn, gn, bn)
    chroma = max(rn, gn, bn) - min(rn, gn, bn)

    # Centered saturated halo
    if (
        abs(ox) <= 2.0
        and abs(oy) <= 2.0
        and blur >= 10.0
        and a >= 0.30
        and s_hsv >= 0.55
        and chroma >= 0.45
        and v_val >= 0.65
    ):
        return True

    # Directional saturated glow
    if (
        blur >= 14.0
        and a >= 0.35
        and s_hsv >= 0.75
        and chroma >= 0.65
        and v_val >= 0.75
    ):
        return True

    return False


def _split_top_level_commas(text: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())
    return [p for p in parts if p]


def parse_shadow_layers(shadow_value: str) -> list[tuple[float, float, float, int, int, int, float]]:
    """Parse CSS box-shadow/text-shadow value into (ox, oy, blur, r, g, b, a) tuples."""
    if not shadow_value or shadow_value.strip().lower() in ("none", "inherit", "initial"):
        return []
    layers: list[tuple[float, float, float, int, int, int, float]] = []
    color_pat = re.compile(r"rgba?\([^)]+\)|#[0-9a-fA-F]{3,8}\b")
    for layer in _split_top_level_commas(shadow_value):
        cm = color_pat.search(layer)
        if not cm:
            continue
        parsed_c = parse_css_color(cm.group(0))
        if not parsed_c:
            continue
        rest = layer[: cm.start()] + " " + layer[cm.end() :]
        rest = re.sub(r"\binset\b", "", rest, flags=re.IGNORECASE)
        nums = [float(x) for x in re.findall(r"(-?[0-9]+(?:\.[0-9]+)?)(?:px)?", rest)]
        if len(nums) < 2:
            continue
        ox = nums[0]
        oy = nums[1]
        blur = nums[2] if len(nums) >= 3 else 0.0
        layers.append((ox, oy, blur, parsed_c[0], parsed_c[1], parsed_c[2], parsed_c[3]))
    return layers


def scan_css_for_neon(css_text: str) -> tuple[list[str], list[str]]:
    """Static scan of CSS text returning (neon_color_hits, neon_shadow_hits)."""
    clean = re.sub(r"/\*.*?\*/", "", css_text, flags=re.DOTALL)
    color_hits: list[str] = []
    shadow_hits: list[str] = []

    for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", clean):
        raw = m.group(0)
        if len(raw) in (4, 7, 9):
            rgb = hex_to_rgb(raw)
            if rgb and is_neon_color(*rgb, raw_hex=raw):
                color_hits.append(raw)

    for m in re.finditer(r"rgba?\([^)]+\)", clean, flags=re.IGNORECASE):
        raw = m.group(0)
        parsed = parse_css_color(raw)
        if parsed and parsed[3] >= 0.25 and is_neon_color(parsed[0], parsed[1], parsed[2]):
            color_hits.append(raw)

    for m in re.finditer(r"(?:box-shadow|text-shadow)\s*:\s*([^;}{]+)", clean, flags=re.IGNORECASE):
        val = m.group(1).strip()
        for ox, oy, blur, r, g, b, a in parse_shadow_layers(val):
            if is_neon_shadow(ox, oy, blur, r, g, b, a):
                shadow_hits.append(val[:120])
                break

    return color_hits, shadow_hits


def scan_page_computed_neon(page: Any) -> tuple[list[str], list[str]]:
    """Live Chromium computed-style scan for neon colors and neon glow shadows."""
    samples = page.evaluate(
        """() => {
            const sel = 'body, header, nav, main, aside, footer, section, article, button, a, input, [class*="card"], [class*="hero"], [class*="badge"], [class*="tag"], [class*="btn"], [class*="flashcard"]';
            const els = Array.from(document.querySelectorAll(sel));
            const out = [];
            for (const el of els) {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
                out.push({
                    tag: el.tagName.toLowerCase(),
                    cls: typeof el.className === 'string' ? el.className.slice(0, 40) : '',
                    colors: [cs.color, cs.backgroundColor, cs.borderTopColor, cs.borderBottomColor, cs.outlineColor],
                    boxShadow: cs.boxShadow,
                    textShadow: cs.textShadow,
                });
            }
            return out;
        }"""
    )
    color_hits: list[str] = []
    shadow_hits: list[str] = []
    for item in samples:
        ident = f"{item['tag']}.{item['cls']}".strip(".")
        for c_str in item["colors"]:
            parsed = parse_css_color(c_str)
            if parsed and parsed[3] >= 0.25 and is_neon_color(parsed[0], parsed[1], parsed[2]):
                color_hits.append(f"{ident}: {c_str}")
        for sh_key in ("boxShadow", "textShadow"):
            sh_val = item[sh_key]
            if sh_val and sh_val != "none":
                for ox, oy, blur, r, g, b, a in parse_shadow_layers(sh_val):
                    if is_neon_shadow(ox, oy, blur, r, g, b, a):
                        shadow_hits.append(f"{ident} {sh_key}: {sh_val[:100]}")
                        break
    return color_hits, shadow_hits


# ---------------------------------------------------------------------------
# WCAG 2.1 Luminance & Contrast Helpers
# ---------------------------------------------------------------------------


def relative_luminance(r: int, g: int, b: int) -> float:
    def _lin(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    l1 = relative_luminance(*rgb1)
    l2 = relative_luminance(*rgb2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


# ---------------------------------------------------------------------------
# 3D Transform Matrix Parser
# ---------------------------------------------------------------------------


def parse_transform_matrix(tf_str: str) -> dict[str, Any]:
    """Parse CSS computed transform (`none`, `matrix(...)`, `matrix3d(...)`)."""
    raw = (tf_str or "").strip()
    if not raw or raw == "none":
        return {"is_3d": False, "is_identity": True, "m": [], "tz": 0.0, "m0": 1.0, "m8": 0.0, "m9": 0.0, "raw": raw}

    m3d = re.match(r"matrix3d\(([^)]+)\)", raw)
    if m3d:
        vals = [float(x.strip()) for x in m3d.group(1).split(",")]
        identity = [
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0,
        ]
        is_id = len(vals) == 16 and all(abs(a - b) < 1e-3 for a, b in zip(vals, identity))
        return {
            "is_3d": True,
            "is_identity": is_id,
            "m": vals,
            "tz": vals[14] if len(vals) == 16 else 0.0,
            "m0": vals[0] if len(vals) == 16 else 1.0,
            "m8": vals[8] if len(vals) == 16 else 0.0,
            "m9": vals[9] if len(vals) == 16 else 0.0,
            "raw": raw,
        }

    m2d = re.match(r"matrix\(([^)]+)\)", raw)
    if m2d:
        vals = [float(x.strip()) for x in m2d.group(1).split(",")]
        identity = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
        is_id = len(vals) == 6 and all(abs(a - b) < 1e-3 for a, b in zip(vals, identity))
        return {
            "is_3d": False,
            "is_identity": is_id,
            "m": vals,
            "tz": 0.0,
            "m0": vals[0] if len(vals) == 6 else 1.0,
            "m8": 0.0,
            "m9": 0.0,
            "raw": raw,
        }

    return {"is_3d": False, "is_identity": False, "m": [], "tz": 0.0, "m0": 1.0, "m8": 0.0, "m9": 0.0, "raw": raw}


# ---------------------------------------------------------------------------
# Feed Mock Payload & XSS Dual-Layer Assertion Helpers
# ---------------------------------------------------------------------------


def make_feed_page(
    total: int,
    start_index: int,
    max_results: int,
    custom_entries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate realistic Blogger GData JSON feed page."""
    feed: dict[str, Any] = {
        "openSearch$totalResults": {"$t": str(total)},
        "openSearch$startIndex": {"$t": str(start_index)},
        "openSearch$itemsPerPage": {"$t": str(max_results)},
    }
    if total > 0:
        if custom_entries is not None:
            feed["entry"] = custom_entries
        else:
            end = min(total, start_index + max_results - 1)
            feed["entry"] = [
                {
                    "id": {"$t": f"tag:blogger.com,1999:blog-1.post-{i}"},
                    "title": {"$t": f"테스트 포스트 {i}"},
                    "published": {"$t": "2026-11-01T00:00:00.000Z"},
                    "updated": {"$t": "2026-11-01T00:00:00.000Z"},
                    "summary": {"$t": f"요약 {i}"},
                    "link": [
                        {
                            "rel": "alternate",
                            "type": "text/html",
                            "href": f"https://pashkite.blogspot.com/2026/11/post-{i}.html",
                        }
                    ],
                    "category": [{"term": "공부-일본어-JLPT N5"}],
                }
                for i in range(start_index, end + 1)
            ]
    return {"version": "1.0", "encoding": "UTF-8", "feed": feed}


def invoke_feed_fetch(
    page: Any,
    *,
    clear_storage: bool = True,
    force_refresh: bool = True,
) -> Any:
    """Restore native fetch (so page.route intercepts) and invoke PKTheme.fetchAllFeedPosts."""
    return page.evaluate(
        """async ({ clearStorage, forceRefresh }) => {
            if (clearStorage) {
                try { sessionStorage.clear(); } catch (e) {}
            }
            if (window.__pkNativeFetch && window.fetch !== window.__pkNativeFetch) {
                window.fetch = window.__pkNativeFetch;
            }
            const opts = forceRefresh ? { forceRefresh: true, bypassCache: true } : {};
            return await window.PKTheme.fetchAllFeedPosts(opts);
        }""",
        {"clearStorage": clear_storage, "forceRefresh": force_refresh},
    )


def assert_xss_vectors_neutralized(page: Any, vectors: list[tuple[str, str]]) -> None:
    """Dual-layer XSS assertion: serialized regex audit + live attached DOM execution audit."""
    for vid, payload in vectors:
        result = page.evaluate(
            """async (payload) => {
                window.__xssTriggered = false;
                const out = window.PKTheme.sanitizeHtml(payload);
                const container = document.createElement('div');
                container.id = '__xss_sandbox';
                container.style.cssText = 'display:block;position:fixed;left:-9999px;top:-9999px;';
                container.innerHTML = typeof out === 'string' ? out : '';
                document.body.appendChild(container);
                await new Promise(r => setTimeout(r, 50));
                const violations = [];
                const forbiddenTags = new Set([
                    'script','style','iframe','object','embed','svg','math',
                    'form','input','button','textarea','select','base','meta','link','noscript','template'
                ]);
                for (const el of container.querySelectorAll('*')) {
                    const tag = el.tagName.toLowerCase();
                    if (forbiddenTags.has(tag)) {
                        violations.push('forbidden-tag:' + tag);
                    }
                    for (const attr of Array.from(el.attributes)) {
                        const name = attr.name.toLowerCase();
                        const val = (attr.value || '').replace(/[\\u0000-\\u0020]+/g, '').toLowerCase();
                        if (name.startsWith('on')) {
                            violations.push('event-attr:' + name);
                        }
                        if (name === 'srcdoc') {
                            violations.push('srcdoc-attr');
                        }
                        if (name === 'style') {
                            violations.push('style-attr:' + attr.value.slice(0, 40));
                        }
                        if (['href','src','action','formaction','xlink:href'].includes(name)) {
                            if (val.startsWith('javascript:') || val.startsWith('vbscript:') || val.startsWith('data:')) {
                                violations.push('dangerous-uri:' + name + '=' + val.slice(0, 40));
                            }
                        }
                    }
                }
                const triggered = window.__xssTriggered;
                container.remove();
                return { out, triggered, violations };
            }""",
            payload,
        )
        out = result["out"]
        assert isinstance(out, str), f"{vid}: sanitizeHtml did not return string: {type(out)}"
        assert not re.search(
            r"<(script|style|iframe|object|embed|svg|form|base|meta)\b", out, flags=re.IGNORECASE
        ), f"{vid}: forbidden tag found in serialized output: {out!r}"
        assert not re.search(r"\bon[a-z]+\s*=", out, flags=re.IGNORECASE), (
            f"{vid}: inline event handler found in serialized output: {out!r}"
        )
        assert not re.search(r"javascript\s*:|vbscript\s*:|data\s*:\s*text/html", out, flags=re.IGNORECASE), (
            f"{vid}: dangerous URI found in serialized output: {out!r}"
        )
        assert result["triggered"] is False, f"{vid}: XSS executed in live DOM! triggered={result['triggered']!r}"
        assert not result["violations"], f"{vid}: live DOM violations: {result['violations']} (out={out!r})"


# ---------------------------------------------------------------------------
# Layout & Viewport Helpers
# ---------------------------------------------------------------------------


def assert_no_horizontal_overflow(page: Any, label: str = "") -> None:
    vp = getattr(page, "viewport_size", None)
    vp_width = vp["width"] if isinstance(vp, dict) and vp.get("width") else None

    metrics = page.evaluate(
        """(vpWidth) => {
            const de = document.documentElement;
            const sw = de.scrollWidth;
            const cw = de.clientWidth;
            const iw = window.innerWidth;
            const expectedW = (typeof vpWidth === 'number' && vpWidth > 0) ? vpWidth : cw;
            const offenders = [];

            const skipTags = new Set([
                'SCRIPT', 'STYLE', 'LINK', 'META', 'NOSCRIPT', 'TEMPLATE',
                'TITLE', 'HEAD', 'OPTION', 'BR', 'WBR', 'SOURCE', 'TRACK'
            ]);

            const isHiddenSelf = (el, cs) => {
                if (!el || el.nodeType !== 1) return true;
                if (el.hasAttribute('hidden') || el.getAttribute('aria-hidden') === 'true') return true;
                if (cs.display === 'none' || cs.visibility === 'hidden' || cs.visibility === 'collapse') return true;
                if (parseFloat(cs.opacity) === 0) return true;
                return false;
            };

            const els = document.body ? document.body.querySelectorAll('*') : [];
            for (const el of els) {
                if (skipTags.has(el.tagName)) continue;
                const cs = getComputedStyle(el);
                if (isHiddenSelf(el, cs)) continue;

                const rect = el.getBoundingClientRect();
                if (rect.width <= 0.5 || rect.height <= 0.5) continue;
                if (rect.width <= 1 && rect.height <= 1) continue;
                if (rect.right <= expectedW + 2) continue;

                let skip = false;
                const isDecorative = cs.pointerEvents === 'none';
                let anc = el.parentElement;
                while (anc && anc !== document.body && anc !== de) {
                    const acs = getComputedStyle(anc);
                    if (isHiddenSelf(anc, acs)) {
                        skip = true;
                        break;
                    }
                    const aox = acs.overflowX;
                    if (aox === 'auto' || aox === 'scroll') {
                        const arect = anc.getBoundingClientRect();
                        if (arect.right <= expectedW + 2) {
                            skip = true;
                            break;
                        }
                    }
                    if (isDecorative && (aox === 'hidden' || aox === 'clip')) {
                        const arect = anc.getBoundingClientRect();
                        if (arect.right <= expectedW + 2) {
                            skip = true;
                            break;
                        }
                    }
                    anc = anc.parentElement;
                }
                if (skip) continue;

                const tag = el.tagName.toLowerCase();
                const id = el.id ? '#' + el.id : '';
                const cls = typeof el.className === 'string' && el.className.trim()
                    ? '.' + el.className.trim().split(/\\s+/).slice(0, 3).join('.')
                    : '';
                offenders.push({
                    selector: `${tag}${id}${cls}`,
                    right: Math.round(rect.right * 10) / 10,
                    width: Math.round(rect.width * 10) / 10,
                    left: Math.round(rect.left * 10) / 10,
                });
                if (offenders.length >= 10) break;
            }

            return { sw, cw, iw, expected_w: expectedW, offenders };
        }""",
        vp_width,
    )

    sw = metrics["sw"]
    cw = metrics["cw"]
    iw = metrics["iw"]
    expected_w = metrics["expected_w"]
    diag = f"sw={sw}, cw={cw}, iw={iw}, expected_w={expected_w}"

    assert sw <= expected_w + 1, f"Horizontal overflow {label} (scrollWidth > expected_w): {diag}"
    assert sw <= cw + 1, f"Horizontal overflow {label} (scrollWidth > clientWidth): {diag}"
    assert iw <= expected_w + 1, f"Horizontal overflow {label} (mobile zoom-out innerWidth > expected_w): {diag}"
    assert not metrics["offenders"], (
        f"Horizontal overflow {label} (visible elements exceed expected_w={expected_w}, {diag}): "
        f"{metrics['offenders']}"
    )


def get_bbox(page: Any, selector: str) -> dict[str, float]:
    box = page.locator(selector).first.bounding_box()
    assert box is not None, f"Element not visible / no bounding box for selector: {selector}"
    return {
        "x": box["x"],
        "y": box["y"],
        "width": box["width"],
        "height": box["height"],
        "right": box["x"] + box["width"],
        "bottom": box["y"] + box["height"],
    }


def wait_raf(page: Any, count: int = 2) -> None:
    page.evaluate(
        """(n) => new Promise(resolve => {
            let left = n;
            function step() {
                if (--left <= 0) resolve();
                else requestAnimationFrame(step);
            }
            requestAnimationFrame(step);
        })""",
        count,
    )


# ---------------------------------------------------------------------------
# Local Threaded HTTP Preview Server
# ---------------------------------------------------------------------------


class _QuietPreviewHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class _ThreadedHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class LocalPreviewServer:
    def __init__(self, preview_dir: Path) -> None:
        self.preview_dir = preview_dir
        handler = functools.partial(_QuietPreviewHandler, directory=str(preview_dir))
        self._httpd = _ThreadedHTTPServer(("127.0.0.1", 0), handler)
        self.port = self._httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


# ---------------------------------------------------------------------------
# Playwright Session & Harness
# ---------------------------------------------------------------------------

_INIT_SCRIPT = """
(() => {
  if (typeof window.fetch === 'function') {
    window.__pkNativeFetch = window.fetch.bind(window);
  }
  window.__copiedText = null;
  const origExec = document.execCommand ? document.execCommand.bind(document) : null;
  if (origExec) {
    document.execCommand = function(cmd, ...args) {
      if (String(cmd).toLowerCase() === 'copy') {
        const sel = window.getSelection ? String(window.getSelection()) : '';
        if (sel) window.__copiedText = sel;
        else if (document.activeElement && typeof document.activeElement.value === 'string') {
          window.__copiedText = document.activeElement.value;
        }
      }
      return origExec(cmd, ...args);
    };
  }
  if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
    const origWrite = navigator.clipboard.writeText.bind(navigator.clipboard);
    navigator.clipboard.writeText = async function(text) {
      window.__copiedText = String(text);
      try { return await origWrite(text); } catch (e) { return undefined; }
    };
  }
})();
"""


@dataclass
class PageSession:
    page: Any
    context: Any
    page_errors: list[str] = field(default_factory=list)
    console_errors: list[str] = field(default_factory=list)

    @property
    def all_errors(self) -> list[str]:
        return self.page_errors + self.console_errors


class E2EHarness:
    """Shared per-run E2E harness owning cached static target data, HTTP server, and Playwright browser."""

    def __init__(self, target_dir: Path, *, use_browser: bool = True) -> None:
        self.target_dir = target_dir.resolve()
        self.theme_path = self.target_dir / "bloggerTheme"
        self.preview_dir = self.target_dir / "preview"
        self._use_browser = use_browser

        self._theme_text: str | None = None
        self._theme_tree: ET.Element | None = None
        self._ns_decls: dict[str, str] | None = None
        self._skin_css: str | None = None
        self._inline_js: str | None = None

        self._server: LocalPreviewServer | None = None
        self._playwright: Any = None
        self._browser: Any = None

    def validate_artifacts_exist(self) -> list[str]:
        missing: list[str] = []
        if not self.theme_path.is_file():
            missing.append(str(self.theme_path))
        for fname in REQUIRED_PREVIEW_PAGES:
            p = self.preview_dir / fname
            if not p.is_file():
                missing.append(str(p))
        return missing

    def __enter__(self) -> "E2EHarness":
        if self._use_browser and self.preview_dir.is_dir():
            self._server = LocalPreviewServer(self.preview_dir)
            from playwright.sync_api import sync_playwright

            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._browser is not None:
            try:
                self._browser.close()
            finally:
                self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            finally:
                self._playwright = None
        if self._server is not None:
            try:
                self._server.stop()
            finally:
                self._server = None

    # ---- Cached Static Accessors ----

    @property
    def theme_text(self) -> str:
        if self._theme_text is None:
            self._theme_text = self.theme_path.read_text(encoding="utf-8")
        return self._theme_text

    @property
    def theme_tree(self) -> ET.Element:
        if self._theme_tree is None:
            self._theme_tree = ET.parse(self.theme_path).getroot()
        return self._theme_tree

    @property
    def ns_decls(self) -> dict[str, str]:
        if self._ns_decls is None:
            self._ns_decls = dict(
                pair for _, pair in ET.iterparse(self.theme_path, events=("start-ns",))
            )
        return self._ns_decls

    @property
    def skin_css(self) -> str:
        if self._skin_css is None:
            skin = self.theme_tree.find(".//b:skin", NS)
            self._skin_css = (skin.text or "") if skin is not None else ""
        return self._skin_css

    @property
    def inline_js(self) -> str:
        if self._inline_js is None:
            self._inline_js = extract_inline_js(self.theme_tree)
        return self._inline_js

    def preview_text(self, filename: str) -> str:
        return (self.preview_dir / filename).read_text(encoding="utf-8")

    def url_for(self, filename: str) -> str:
        assert self._server is not None, "LocalPreviewServer not started"
        return f"{self._server.base_url}/{filename}"

    # ---- Browser Context / Page Managers ----

    @contextlib.contextmanager
    def open_context(
        self,
        *,
        viewport: tuple[int, int] = (1280, 800),
        reduced_motion: str = "no-preference",
        has_touch: bool = False,
        is_mobile: bool = False,
        java_script_enabled: bool = True,
    ) -> Iterator[tuple[Any, Callable[[str], PageSession]]]:
        assert self._browser is not None, "Playwright browser not started"
        ctx = self._browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            reduced_motion=reduced_motion,
            has_touch=has_touch,
            is_mobile=is_mobile,
            java_script_enabled=java_script_enabled,
        )
        if java_script_enabled:
            ctx.grant_permissions(["clipboard-read", "clipboard-write"])
            ctx.add_init_script(_INIT_SCRIPT)

        def create_page(filename: str | None = None) -> PageSession:
            page = ctx.new_page()
            sess = PageSession(page=page, context=ctx)
            page.on("pageerror", lambda err: sess.page_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: sess.console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            if filename:
                page.goto(self.url_for(filename), wait_until="load")
            return sess

        try:
            yield ctx, create_page
        finally:
            ctx.close()

    @contextlib.contextmanager
    def open_page(
        self,
        filename: str,
        *,
        viewport: tuple[int, int] = (1280, 800),
        reduced_motion: str = "no-preference",
        has_touch: bool = False,
        is_mobile: bool = False,
        java_script_enabled: bool = True,
    ) -> Iterator[PageSession]:
        with self.open_context(
            viewport=viewport,
            reduced_motion=reduced_motion,
            has_touch=has_touch,
            is_mobile=is_mobile,
            java_script_enabled=java_script_enabled,
        ) as (_, create_page):
            yield create_page(filename)
