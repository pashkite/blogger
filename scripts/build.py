#!/usr/bin/env python3
"""Zero-dependency Python 3.12 build, validation, and preview generator for pashkite/blogger."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

CSS_FILES = [
    "src/styles/tokens.css",
    "src/styles/layout.css",
    "src/styles/motion3d.css",
]

JS_FILES = [
    "src/scripts/core.js",
    "src/scripts/motion3d.js",
    "src/scripts/post.js",
]

TEMPLATE_FILE = "src/template.xml"

# One template, two themes. "note" is 다꾸 노트, "subway" is 전철 노선도.
SKINS: dict[str, dict[str, Any]] = {
    "note": {"output": "bloggerTheme", "preview": "preview", "css": [], "js": []},
    "subway": {
        "output": "bloggerThemeSubway",
        "preview": "preview/subway",
        "css": ["src/styles/subway.css"],
        "js": ["src/scripts/subway.js"],
    },
}
CSS_MARKER = "/*__INLINE_CSS__*/"
JS_MARKER = "/*__INLINE_JS__*/"

B_NS = "{http://www.google.com/2005/gml/b}"

# ---------------------------------------------------------------------------
# Consistent 12-Post Korean Mock Dataset for PAshKite의 잡동사니
# ---------------------------------------------------------------------------

MOCK_POSTS: list[dict[str, Any]] = [
    {
        "id": "p-01",
        "date": "2026-11-09",
        "published": "2026-11-09T09:00:00+09:00",
        "title": "[일본어 입문] これ·それ·あれ·どれ: 이것·그것·저것 가리키는 말 처음 배우기",
        "summary": "가게에서 진열대를 가리키거나 책상 위 물건을 말할 때 바로 쓰는 일본어 지시어 4가지를 화자와 청자의 거리감으로 정리했습니다.",
        "url": "post.html",
        "read_time": "5분 읽기",
        "labels": ["공부-일본어-JLPT N5", "공부-일본어-문법", "공부-일본어-입문"],
        "accent": "#1F5C45",
        "motif": "これ · それ",
    },
    {
        "id": "p-02",
        "date": "2026-11-08",
        "published": "2026-11-08T14:20:00+09:00",
        "title": "[블로그 운영] 구글 블로거·네이버·티스토리·워드프레스 비교, 제가 블로거를 고른 이유",
        "summary": "오래 기록을 쌓아둘 공간을 고르면서 유지 비용, 커스터마이징 자유도, SEO 구조를 직접 비교한 경험을 정리합니다.",
        "url": "post.html",
        "read_time": "6분 읽기",
        "labels": ["블로그 운영", "블로그"],
        "accent": "#A23B45",
        "motif": "Blogger v3",
    },
    {
        "id": "p-03",
        "date": "2026-11-07",
        "published": "2026-11-07T11:10:00+09:00",
        "title": "[일본어 회화] 처음 만난 사람과 자기소개, 정중하게 말하는 법",
        "summary": "はじめまして부터 よろしく お願いします까지 초급자가 자연스럽게 첫인사를 건네는 핵심 패턴 5가지를 익힙니다.",
        "url": "post.html",
        "read_time": "4분 읽기",
        "labels": ["공부-일본어-JLPT N5", "공부-일본어-회화"],
        "accent": "#2F5DA8",
        "motif": "はじめまして",
    },
    {
        "id": "p-04",
        "date": "2026-11-06",
        "published": "2026-11-06T18:00:00+09:00",
        "title": "[웹 CSS] 네온 없이 만드는 CSS 3D 카드 틸트와 깊이감 있는 라이트·다크 테마",
        "summary": "과한 네온 글로우 대신 중립적 다중 그림자와 preserve-3d, rAF 포인터 틸트로 차분한 입체감을 구현하는 방법을 다룹니다.",
        "url": "post.html",
        "read_time": "7분 읽기",
        "labels": ["개발-웹-CSS", "개발-웹-디자인"],
        "accent": "#1F5C45",
        "motif": "preserve-3d",
    },
    {
        "id": "p-05",
        "date": "2026-11-05",
        "published": "2026-11-05T08:30:00+09:00",
        "title": "[일본어 입문] 기본 인사말 10가지: おはよう·こんにちは·ありがとう 바로 쓰기",
        "summary": "아침, 낮, 저녁 시간대별 인사와 감사를 표현할 때 존댓말을 붙이는 기준을 예문과 함께 정리했습니다.",
        "url": "post.html",
        "read_time": "4분 읽기",
        "labels": ["공부-일본어-JLPT N5", "공부-일본어-회화"],
        "accent": "#2F5DA8",
        "motif": "おはよう",
    },
    {
        "id": "p-06",
        "date": "2026-11-04",
        "published": "2026-11-04T20:15:00+09:00",
        "title": "[파이썬 자동화] Blogger XML 템플릿 빌드와 정적 검증을 표준 라이브러리로 자동화하기",
        "summary": "외부 패키지 없이 Python ElementTree와 정규식 검사기로 Blogger 테마 XML 오류를 사전에 차단하는 파이프라인 구축기입니다.",
        "url": "post.html",
        "read_time": "6분 읽기",
        "labels": ["개발-파이썬-자동화", "블로그 운영"],
        "accent": "#A23B45",
        "motif": "build.py",
    },
    {
        "id": "p-07",
        "date": "2026-11-02",
        "published": "2026-11-02T10:00:00+09:00",
        "title": "[일본어 입문] 히라가나·가타카나 처음 외우기: 50음도 읽는 법과 외우는 요령",
        "summary": "비슷하게 생겨서 헷갈리기 쉬운 글자 쌍을 묶어 3일 만에 50음도를 읽는 실전 암기 순서를 소개합니다.",
        "url": "post.html",
        "read_time": "5분 읽기",
        "labels": ["공부-일본어-문자", "공부-일본어-입문"],
        "accent": "#1F5C45",
        "motif": "あいうえお",
    },
    {
        "id": "p-08",
        "date": "2026-10-29",
        "published": "2026-10-29T16:40:00+09:00",
        "title": "[일본어 회화] 편의점에서 바로 쓰는 일본어 표현 12가지",
        "summary": "봉투 필요 여부, 전자레인지 데우기, 교통카드 결제까지 일본 여행 편의점에서 꼭 듣는 질문과 대답을 모았습니다.",
        "url": "post.html",
        "read_time": "5분 읽기",
        "labels": ["공부-일본어-JLPT N5", "공부-일본어-회화"],
        "accent": "#2F5DA8",
        "motif": "コンビニ",
    },
    {
        "id": "p-09",
        "date": "2026-10-25",
        "published": "2026-10-25T13:10:00+09:00",
        "title": "[JLPT N5 어휘] 날짜 읽기 완전 정리: ついたち부터 はつか까지",
        "summary": "불규칙 읽기가 많아 시험에 자주 출제되는 1일~10일, 14일, 20일, 24일 발음을 리듬표로 정리했습니다.",
        "url": "post.html",
        "read_time": "4분 읽기",
        "labels": ["공부-일본어-JLPT N5", "공부-일본어-어휘"],
        "accent": "#1F5C45",
        "motif": "ついたち",
    },
    {
        "id": "p-10",
        "date": "2026-10-21",
        "published": "2026-10-21T19:30:00+09:00",
        "title": "[웹 접근성] prefers-reduced-motion과 키보드 내비게이션으로 3D UI 안전하게 설계하기",
        "summary": "모션 민감 사용자를 위한 reduced-motion 폴백과 Enter/Space 키보드 카드 탐색 구현 체크리스트입니다.",
        "url": "post.html",
        "read_time": "5분 읽기",
        "labels": ["공부-CS-접근성", "개발-웹-CSS", "개발-웹-접근성"],
        "accent": "#1F5C45",
        "motif": "A11y · 3D",
    },
    {
        "id": "p-11",
        "date": "2026-10-16",
        "published": "2026-10-16T09:50:00+09:00",
        "title": "[공지] PAshKite의 잡동사니 2026 테마 개편 및 학습 공간 오픈 안내",
        "summary": "더 깔끔한 2단 편집 레이아웃과 일본어 암기 카드가 포함된 학습 공간을 새롭게 열었습니다.",
        "url": "post.html",
        "read_time": "3분 읽기",
        "labels": ["공지", "블로그 운영"],
        "accent": "#A23B45",
        "motif": "Notice 2026",
    },
    {
        "id": "p-12",
        "date": "2026-10-10",
        "published": "2026-10-10T21:00:00+09:00",
        "title": "[독서·기록] 매일 20분 기록이 쌓일 때 달라지는 것들 — 학습 노트 정리 회고",
        "summary": "완벽한 글보다 짧은 학습 노트를 꾸준히 남겼을 때 복습 효율이 어떻게 달라졌는지 6개월 기록을 돌아봅니다.",
        "url": "post.html",
        "read_time": "5분 읽기",
        "labels": ["독서-기록", "회고"],
        "accent": "#A23B45",
        "motif": "Daily Note",
    },
]

def make_svg_thumb(motif: str, accent: str, subtitle: str) -> str:
    """Create a crisp 16:10 offline inline SVG data URI thumbnail."""
    safe_motif = html.escape(motif)
    safe_sub = html.escape(subtitle)
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 640 400' width='640' height='400'>"
        f"<rect width='640' height='400' fill='#EDF3EF'/>"
        f"<rect x='36' y='36' width='568' height='328' rx='20' fill='#FFFFFF' stroke='#D5DFD9' stroke-width='2'/>"
        f"<rect x='68' y='72' width='120' height='10' rx='5' fill='{accent}' opacity='0.85'/>"
        f"<text x='68' y='198' font-family='sans-serif' font-size='46' font-weight='800' fill='#16231D'>{safe_motif}</text>"
        f"<text x='68' y='252' font-family='sans-serif' font-size='22' font-weight='600' fill='#44534B'>{safe_sub}</text>"
        f"<circle cx='530' cy='112' r='34' fill='{accent}' opacity='0.12'/>"
        f"<circle cx='530' cy='112' r='16' fill='{accent}' opacity='0.28'/>"
        f"</svg>"
    )
    return "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg)


def parse_leaf_label(label: str) -> str:
    parts = [p.strip() for p in label.split("-") if p.strip()]
    return parts[-1] if parts else label


def template_block(root: Path, name: str) -> str:
    """Return the static markup between `<!-- name:start -->` and `<!-- name:end -->`
    in src/template.xml, so previews show exactly what the theme ships."""
    src = read_text(root / TEMPLATE_FILE)
    m = re.search(rf"<!-- {re.escape(name)}:start.*?-->(.*?)<!-- {re.escape(name)}:end -->", src, re.S)
    if m is None:
        raise ValueError(f"Template block '{name}' not found in {TEMPLATE_FILE}")
    return m.group(1).strip()


def render_tag_list(labels: list[str], max_visible: int = 2) -> str:
    chips: list[str] = []
    for lbl in labels[:max_visible]:
        leaf = html.escape(parse_leaf_label(lbl))
        full = html.escape(lbl)
        chips.append(f'<span class="tag-pill" data-full-label="{full}">{leaf}</span>')
    if len(labels) > max_visible:
        extra = labels[max_visible:]
        title_attr = html.escape(", ".join(parse_leaf_label(x) for x in extra))
        chips.append(f'<span class="tag-overflow" title="{title_attr}">+{len(extra)}</span>')
    return '<div class="tag-list" aria-label="태그">' + "".join(chips) + "</div>"


# ---------------------------------------------------------------------------
# Build & 11 Mandatory Static Validation Checks
# ---------------------------------------------------------------------------

def read_text(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Missing required source file: {path}")
    return path.read_text(encoding="utf-8")


def skin_template(src: str, skin: str) -> str:
    """Keep the `<!-- skin:NAME -->` blocks of one skin and drop the others."""

    def pick(m: re.Match[str]) -> str:
        return m.group(2) if m.group(1) == skin else ""

    out = re.sub(r"<!-- skin:(\w+) -->\n(.*?)<!-- /skin:\1 -->\n", pick, src, flags=re.S)
    if "skin:" in out:
        raise ValueError("Unbalanced skin markers in " + TEMPLATE_FILE)
    out = out.replace("data-skin='note'", f"data-skin='{skin}'")
    if skin == "subway":
        # The note home pulls two posts into a lead section; the subway home keeps all on the lines.
        lead = "data:view.isHomepage and data:posts.size gte 3"
        if out.count(lead) != 1:
            raise ValueError("Lead-post condition not found in " + TEMPLATE_FILE)
        out = out.replace(lead, "false")
        out = out.replace("content='#EAF0FB'", "content='#FFFFFF'").replace("'#1E2136'", "'#1B2130'")
        out = re.sub(r"family=Gaegu[^&]*&amp;", "", out).replace("&amp;family=Yomogi", "")
    return out


def assemble_bundle(root: Path, rel_paths: list[str]) -> tuple[str, list[tuple[str, str]]]:
    parts: list[str] = []
    files: list[tuple[str, str]] = []
    for rel in rel_paths:
        content = read_text(root / rel)
        files.append((rel, content))
        parts.append(f"/* === {rel} === */\n{content.rstrip()}\n")
    return "\n".join(parts), files


def validate_and_compile(root: Path, check_only: bool = False, skin: str = "note") -> tuple[str, str, str, list[str]]:
    errors: list[str] = []

    template_path = root / TEMPLATE_FILE
    template_src = skin_template(read_text(template_path), skin)
    output_theme = SKINS[skin]["output"]
    css_bundle, css_sources = assemble_bundle(root, CSS_FILES + SKINS[skin]["css"])
    js_bundle, js_sources = assemble_bundle(root, JS_FILES + SKINS[skin]["js"])
    if skin == "subway":
        js_bundle = js_bundle.replace("'#EAF0FB'", "'#FFFFFF'").replace("'#1E2136'", "'#1B2130'")

    # Check 1: Marker presence in src/template.xml
    css_count = template_src.count(CSS_MARKER)
    js_count = template_src.count(JS_MARKER)
    if css_count != 1:
        errors.append(f"[Check 1] Expected exactly 1 '{CSS_MARKER}' in {TEMPLATE_FILE}, found {css_count}.")
    if js_count != 1:
        errors.append(f"[Check 1] Expected exactly 1 '{JS_MARKER}' in {TEMPLATE_FILE}, found {js_count}.")

    # Check 3: CDATA integrity (no ']]>' in CSS/JS sources)
    for rel, content in css_sources + js_sources:
        if "]]>" in content:
            errors.append(f"[Check 3] Forbidden CDATA terminator ']]>' found in {rel}.")
    skin_blocks = re.findall(r"<b:skin\b[^>]*>", template_src)
    if len(skin_blocks) != 1:
        errors.append(f"[Check 3] Expected exactly 1 <b:skin> element in {TEMPLATE_FILE}, found {len(skin_blocks)}.")

    # Assemble theme
    compiled = template_src.replace(CSS_MARKER, css_bundle, 1).replace(JS_MARKER, js_bundle, 1)

    if CSS_MARKER in compiled:
        errors.append(f"[Check 1] Leftover '{CSS_MARKER}' found in compiled {output_theme}.")
    if JS_MARKER in compiled:
        errors.append(f"[Check 1] Leftover '{JS_MARKER}' found in compiled {output_theme}.")

    # Check 4: Zero data:post. inside <head>...</head>
    for label, text in [(TEMPLATE_FILE, template_src), (output_theme, compiled)]:
        head_match = re.search(r"<head\b[^>]*>([\s\S]*?)</head>", text, flags=re.IGNORECASE)
        if not head_match:
            errors.append(f"[Check 4] Missing <head>...</head> block in {label}.")
        else:
            head_body = head_match.group(1)
            dp_match = re.search(r"\bdata:post\.", head_body)
            if dp_match:
                errors.append(f"[Check 4] Forbidden 'data:post.' reference inside <head> of {label}.")

    # Check 5: Zero contentDocument / applyCommentFrameStyles anywhere in src/ or compiled output
    forbidden_patterns = ["contentDocument", "applyCommentFrameStyles"]
    for rel, content in [(TEMPLATE_FILE, template_src)] + css_sources + js_sources + [(output_theme, compiled)]:
        for pat in forbidden_patterns:
            if pat in content:
                errors.append(f"[Check 5] Forbidden cross-origin comment hack '{pat}' found in {rel}.")

    # Check 6: Zero duplicate top-level JS function declarations (across files & within each file)
    global_fn_re = re.compile(r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", re.MULTILINE)
    scope_fn_re = re.compile(r"^\s{0,2}(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", re.MULTILINE)

    global_seen: dict[str, str] = {}
    for rel, content in js_sources:
        file_seen: dict[str, int] = {}
        for m in global_fn_re.finditer(content):
            name = m.group(1)
            line_no = content.count("\n", 0, m.start()) + 1
            loc = f"{rel}:{line_no}"
            if name in global_seen:
                errors.append(f"[Check 6] Duplicate top-level JS function '{name}' at {loc} (first at {global_seen[name]}).")
            else:
                global_seen[name] = loc
        for m in scope_fn_re.finditer(content):
            name = m.group(1)
            line_no = content.count("\n", 0, m.start()) + 1
            if name in file_seen:
                errors.append(f"[Check 6] Duplicate JS function '{name}' within {rel} at lines {file_seen[name]} and {line_no}.")
            else:
                file_seen[name] = line_no

    # Check 7: Zero duplicate static HTML id attributes in src/template.xml (includables scoped per widget)
    try:
        tpl_root = ET.fromstring(template_src)
        global_ids: dict[str, str] = {}

        def walk_ids(elem: ET.Element, current_widget: str | None) -> None:
            tag = elem.tag
            widget_id = current_widget
            if tag == f"{B_NS}widget":
                widget_id = elem.attrib.get("id", "<unnamed-widget>")
                if "id" in elem.attrib:
                    wid = elem.attrib["id"]
                    if wid in global_ids:
                        errors.append(f"[Check 7] Duplicate static id='{wid}' on {tag} (first on {global_ids[wid]}).")
                    else:
                        global_ids[wid] = tag
                includable_ids: set[str] = set()
                for child in elem:
                    if child.tag == f"{B_NS}includable":
                        inc_id = child.attrib.get("id")
                        if inc_id:
                            if inc_id in includable_ids:
                                errors.append(f"[Check 7] Duplicate b:includable id='{inc_id}' inside widget '{widget_id}'.")
                            else:
                                includable_ids.add(inc_id)
                        for grandchild in child:
                            walk_ids(grandchild, widget_id)
                    else:
                        walk_ids(child, widget_id)
                return

            if "id" in elem.attrib and tag != f"{B_NS}includable":
                static_id = elem.attrib["id"]
                if static_id in global_ids:
                    errors.append(f"[Check 7] Duplicate static HTML id='{static_id}' on {tag} (first on {global_ids[static_id]}).")
                else:
                    global_ids[static_id] = tag

            for child in elem:
                walk_ids(child, widget_id)

        walk_ids(tpl_root, None)
    except ET.ParseError as exc:
        errors.append(f"[Check 7] Failed to parse {TEMPLATE_FILE} as XML: {exc}")

    # Check 8: b:js='false' / b:js="false" absent
    bjs_re = re.compile(r"""\bb:js\s*=\s*(['"])false\1""", re.IGNORECASE)
    for label, text in [(TEMPLATE_FILE, template_src), (output_theme, compiled)]:
        if bjs_re.search(text):
            errors.append(f"[Check 8] Forbidden b:js='false' found in {label}.")

    # Check 9: Forbidden Blogger v1 key data:post.snippet (without trailing 's') absent
    # Allows v2 data:post.snippets.short while rejecting data:post.snippet / data:post.snippet.jsonEscaped
    snippet_v1_re = re.compile(r"\bdata:post\.snippet\b")
    for label, text in [(TEMPLATE_FILE, template_src), (output_theme, compiled)]:
        if snippet_v1_re.search(text):
            errors.append(
                f"[Check 9] Forbidden v1 key 'data:post.snippet' found in {label} "
                "(use v2 'data:post.snippets.short' or 'data:view.description.jsonEscaped')."
            )

    # Check 10: Standalone '공부' label link absent (hierarchical 공부-* labels remain allowed)
    study_label_re = re.compile(
        r"""href\s*=\s*(['"])/search/label/%EA%B3%B5%EB%B6%80/?\1""",
        re.IGNORECASE,
    )
    for label, text in [(TEMPLATE_FILE, template_src), (output_theme, compiled)]:
        if study_label_re.search(text):
            errors.append(
                f"[Check 10] Forbidden standalone study label link "
                f"href='/search/label/%EA%B3%B5%EB%B6%80' found in {label}."
            )

    # Check 11: Required site verification meta tags and GA4 tracking ID present
    required_head_tokens = (
        "google-site-verification",
        "naver-site-verification",
        "G-NDTV5JMGWC",
    )
    for label, text in [(TEMPLATE_FILE, template_src), (output_theme, compiled)]:
        for token in required_head_tokens:
            if token not in text:
                errors.append(
                    f"[Check 11] Missing required verification/analytics token '{token}' in {label}."
                )

    # Check 2: XML well-formedness via temp file + atomic replace
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(root),
            prefix=".bloggerTheme.tmp.",
            delete=False,
        ) as tf:
            tf.write(compiled)
            tmp_path = Path(tf.name)

        try:
            ET.parse(tmp_path)
        except ET.ParseError as exc:
            errors.append(f"[Check 2] Compiled XML parse error at line/col {exc.position}: {exc}")

        if not errors and not check_only:
            out_path = root / output_theme
            os.chmod(tmp_path, 0o644)
            os.replace(tmp_path, out_path)
            tmp_path = None
            ET.parse(out_path)
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return compiled, css_bundle, js_bundle, errors


# ---------------------------------------------------------------------------
# Standalone Preview HTML Generator (preview/{home,study,post,rss}.html)
# ---------------------------------------------------------------------------

def safe_json_for_script(obj: Any) -> str:
    """Serialize JSON safely for embedding inside HTML <script> tags."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def build_mock_feed_script() -> str:
    entries = []
    for post in MOCK_POSTS:
        thumb = make_svg_thumb(post["motif"], post["accent"], parse_leaf_label(post["labels"][0]))
        entries.append(
            {
                "id": {"$t": f"tag:blogger.com,1999:blog-pashkite.post-{post['id']}"},
                "published": {"$t": post["published"]},
                "updated": {"$t": post["published"]},
                "title": {"$t": post["title"]},
                "summary": {"$t": post["summary"]},
                "link": [{"rel": "alternate", "type": "text/html", "href": post["url"]}],
                "category": [{"term": lbl} for lbl in post["labels"]],
                "media$thumbnail": {"url": thumb},
            }
        )
    entries_json = safe_json_for_script(entries)
    return f"""(function () {{
  'use strict';
  var MOCK_ENTRIES = {entries_json};
  var origFetch = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function (input, init) {{
    var rawUrl = typeof input === 'string' ? input : (input && input.url ? input.url : '');
    var match = rawUrl.match(/\\/feeds\\/posts\\/(?:summary|default)(?:\\/-\\/([^?]+))?/);
    if (!match) {{
      return origFetch ? origFetch(input, init) : Promise.reject(new Error('Fetch unavailable'));
    }}
    var parsed;
    try {{
      parsed = new URL(rawUrl, window.location.origin === 'null' ? 'https://pashkite.blogspot.com' : window.location.origin);
    }} catch (e) {{
      parsed = {{ searchParams: new URLSearchParams() }};
    }}
    var labelFilter = match[1] ? decodeURIComponent(match[1]) : '';
    var q = (parsed.searchParams.get('q') || '').trim().toLowerCase();
    var startIndex = Math.max(parseInt(parsed.searchParams.get('start-index') || '1', 10) || 1, 1);
    var maxResults = Math.min(Math.max(parseInt(parsed.searchParams.get('max-results') || '25', 10) || 25, 1), 150);

    var filtered = MOCK_ENTRIES.filter(function (entry) {{
      if (labelFilter) {{
        var hasLabel = (entry.category || []).some(function (c) {{
          return c.term === labelFilter || c.term.indexOf(labelFilter) === 0;
        }});
        if (!hasLabel) return false;
      }}
      if (q) {{
        var hay = (entry.title.$t + ' ' + entry.summary.$t + ' ' + (entry.category || []).map(function (c) {{ return c.term; }}).join(' ')).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }}
      return true;
    }});

    var slice = filtered.slice(startIndex - 1, startIndex - 1 + maxResults);
    var feedObj = {{
      title: {{ $t: 'PAshKite의 잡동사니' }},
      openSearch$totalResults: {{ $t: String(filtered.length) }},
      openSearch$startIndex: {{ $t: String(startIndex) }},
      openSearch$itemsPerPage: {{ $t: String(maxResults) }}
    }};
    if (slice.length > 0) {{
      feedObj.entry = slice;
    }}
    var body = JSON.stringify({{ version: '1.0', encoding: 'UTF-8', feed: feedObj }});
    return Promise.resolve(new Response(body, {{
      status: 200,
      headers: {{ 'Content-Type': 'application/json; charset=utf-8' }}
    }}));
  }};
}})();"""


def render_header(active_key: str, stickers: str, skin: str) -> str:
    cover_html = ""
    if active_key == "home" and skin == "subway":
        cover_html = '<h1 class="cover-title">기록이 쌓이고, 배움이 이어지는 공간</h1>'
    elif skin == "subway":
        cover_html = '<a class="cover-title" href="home.html">기록이 쌓이고, 배움이 이어지는 공간</a>'
    elif active_key == "home":
        cover_html = '<h1 class="cover-title"><span>기록이 쌓이고,</span> <span>배움이 이어지는 공간</span></h1>'

    def nav_cls(key: str) -> str:
        return "nav-link is-active" if key == active_key else "nav-link"

    def aria_cur(key: str) -> str:
        return ' aria-current="page"' if key == active_key else ""

    return f"""<header class="site-header" id="siteHeader">
  <div class="header-inner">
    <div class="header-brand">
      {cover_html}
      {stickers}
    </div>

    <nav class="primary-nav" id="primaryNav" aria-label="주 메뉴">
      <a class="{nav_cls('home')}" data-nav-key="home" href="home.html"{aria_cur('home')}>홈</a>
      <div class="nav-dropdown" data-dropdown="study">
        <a class="{nav_cls('study')} nav-dropdown-trigger" data-nav-key="study" href="study.html" aria-haspopup="true" aria-expanded="false"{aria_cur('study')}>
          <span>공부</span>
          <svg class="nav-caret" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </a>
        <div class="nav-dropdown-menu" role="menu">
          <a class="dropdown-item" role="menuitem" href="study.html">일본어 학습 공간</a>
          <a class="dropdown-item" role="menuitem" href="study.html#jlpt-n5">JLPT N5</a>
          <a class="dropdown-item" role="menuitem" href="study.html#grammar">문법 · 입문</a>
          <a class="dropdown-item" role="menuitem" href="study.html#vocab">어휘 · 회화</a>
        </div>
      </div>
      <div class="nav-dropdown" data-dropdown="all">
        <a class="{nav_cls('all')} nav-dropdown-trigger" data-nav-key="all" href="home.html#recentPosts" aria-haspopup="true" aria-expanded="false"{aria_cur('all')}>
          <span>전체 글</span>
          <svg class="nav-caret" width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </a>
        <div class="nav-dropdown-menu" role="menu">
          <a class="dropdown-item" role="menuitem" href="home.html#recentPosts">최신 글 전체</a>
          <a class="dropdown-item" role="menuitem" href="post.html">개발 · 웹 CSS</a>
          <a class="dropdown-item" role="menuitem" href="home.html#categories">카테고리별 보기</a>
        </div>
      </div>
    </nav>

    <div class="header-actions">
      <button class="icon-btn" type="button" id="themeToggleBtn" data-theme-toggle="true" aria-label="다크 모드 전환" aria-pressed="false">
        <svg class="icon-sun" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
        <svg class="icon-moon" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </button>
      <button class="icon-btn" type="button" data-search-toggle="true" aria-label="검색 열기" aria-expanded="false" aria-controls="searchPopover">
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8" fill="none" stroke="currentColor" stroke-width="2"/><path d="m21 21-4.35-4.35" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
      </button>
      <button class="icon-btn mobile-nav-toggle" type="button" data-mobile-nav-toggle="true" aria-label="메뉴 열기" aria-expanded="false" aria-controls="primaryNav">
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
      </button>
    </div>
  </div>

  <div class="search-popover" id="searchPopover" role="dialog" aria-label="블로그 글 검색" hidden="hidden">
    <form class="search-form" id="searchForm" action="/search" method="get">
      <div class="search-input-wrap">
        <input class="search-input" id="searchInput" name="q" type="search" placeholder="어떤 기록을 찾으세요? (/ 또는 ⌘K)" autocomplete="off" aria-label="검색어 입력" />
        <kbd class="search-kbd">/</kbd>
      </div>
      <button class="btn btn-primary btn-sm" type="submit">검색</button>
    </form>
    <div class="search-quick-tags" aria-label="추천 검색어">
      <button class="quick-tag" type="button" data-search-term="JLPT N5">JLPT N5</button>
      <button class="quick-tag" type="button" data-search-term="문법">문법</button>
      <button class="quick-tag" type="button" data-search-term="CSS">CSS</button>
      <button class="quick-tag" type="button" data-search-term="파이썬">파이썬</button>
    </div>
    <div class="search-results" id="searchResults" role="listbox" aria-live="polite"></div>
  </div>
</header>"""


def render_sidebar() -> str:
    popular_items = []
    for idx, post in enumerate(MOCK_POSTS[:4], start=1):
        leaf = html.escape(parse_leaf_label(post["labels"][0]))
        popular_items.append(
            f"""<li class="popular-item">
          <span class="popular-rank">0{idx}</span>
          <div class="popular-body">
            <a class="popular-link" href="{post['url']}">{html.escape(post['title'])}</a>
            <div class="popular-meta"><span class="tag-pill">{leaf}</span><time datetime="{post['date']}">{post['date']}</time></div>
          </div>
        </li>"""
        )

    return f"""<aside class="sidebar-column" aria-label="블로그 정보"><div class="sidebar-section section">
  <section class="widget widget-profile" id="Profile1">
    <h2 class="widget-title">블로그 소개</h2>
    <div class="profile-head">
      <div class="profile-avatar" aria-hidden="true">PK</div>
      <div class="profile-identity">
        <strong class="profile-name">PAshKite의 잡동사니</strong>
        <span class="profile-url">pashkite.blogspot.com</span>
      </div>
    </div>
    <p class="profile-bio">개발과 프로젝트, 게임, 기록과 리뷰 등 좋아하는 것을 기록하는 개인 블로그입니다. 작은 기록들이 모여, 조금 더 나은 하루가 되기를 바랍니다.</p>
  </section>

  <section class="widget widget-categories" id="Label1">
    <h2 class="widget-title">카테고리</h2>
    <ul class="category-tree" id="categoryTree">
      <li class="tree-node is-expanded" data-tree-group="공부">
        <div class="tree-row">
          <button class="tree-toggle" type="button" aria-expanded="true" aria-label="공부 하위 카테고리 펼치기">▾</button>
          <a class="tree-link" href="study.html">공부</a>
          <span class="count-badge">7</span>
        </div>
        <ul class="tree-children">
          <li class="tree-node"><div class="tree-row"><a class="tree-link" href="study.html#jlpt-n5">일본어 · JLPT N5</a><span class="count-badge">5</span></div></li>
          <li class="tree-node"><div class="tree-row"><a class="tree-link" href="study.html#grammar">일본어 · 문법</a><span class="count-badge">2</span></div></li>
          <li class="tree-node"><div class="tree-row"><a class="tree-link" href="study.html#vocab">일본어 · 어휘/회화</a><span class="count-badge">3</span></div></li>
        </ul>
      </li>
      <li class="tree-node" data-tree-group="개발">
        <div class="tree-row">
          <button class="tree-toggle" type="button" aria-expanded="false" aria-label="개발 하위 카테고리 펼치기">▸</button>
          <a class="tree-link" href="post.html">개발</a>
          <span class="count-badge">3</span>
        </div>
        <ul class="tree-children" hidden="hidden">
          <li class="tree-node"><div class="tree-row"><a class="tree-link" href="post.html">웹 · CSS</a><span class="count-badge">2</span></div></li>
          <li class="tree-node"><div class="tree-row"><a class="tree-link" href="post.html">파이썬 · 자동화</a><span class="count-badge">1</span></div></li>
        </ul>
      </li>
      <li class="tree-node"><div class="tree-row"><a class="tree-link" href="home.html#recentPosts">블로그 운영</a><span class="count-badge">2</span></div></li>
      <li class="tree-node"><div class="tree-row"><a class="tree-link" href="home.html#recentPosts">독서·기록</a><span class="count-badge">1</span></div></li>
    </ul>
    <a class="sidebar-link" href="home.html#recentPosts">전체 글 보기</a>
  </section>

  <section class="widget widget-popular" id="PopularPosts1">
    <h2 class="widget-title">인기 글</h2>
    <ol class="popular-list" data-popular-list="true">
      {"".join(popular_items)}
    </ol>
  </section>

  <section class="widget widget-archive" id="BlogArchive1">
    <h2 class="widget-title">월별 글 목록</h2>
    <ul class="archive-tree">
      <li class="archive-year">
        <div class="archive-row"><span class="archive-label">2026년</span><span class="count-badge archive-count">12</span></div>
        <ul class="archive-months">
          <li class="archive-month"><div class="archive-row"><a class="archive-link" href="home.html#recentPosts">11월</a><span class="count-badge archive-count">7</span></div></li>
          <li class="archive-month"><div class="archive-row"><a class="archive-link" href="home.html#recentPosts">10월</a><span class="count-badge archive-count">5</span></div></li>
        </ul>
      </li>
    </ul>
  </section>
</div></aside>"""


def render_overlays_and_footer() -> str:
    return """<footer class="site-footer">
  <div class="footer-inner">
    <span>© 2026 PAshKite의 잡동사니. All rights reserved.</span>
    <nav aria-label="블로그 안내 및 정책" class="footer-links">
      <a href="https://pashkite.blogspot.com/p/blog-page_03.html">블로그 소개</a>
      <span aria-hidden="true" class="footer-sep">·</span>
      <a href="https://pashkite.blogspot.com/p/blog-page.html">개인정보처리방침</a>
      <span aria-hidden="true" class="footer-sep">·</span>
      <a href="https://pashkite.blogspot.com/p/blog-page_513.html">연락처</a>
    </nav>
  </div>
</footer>

<div class="lightbox" id="lightbox" role="dialog" aria-label="이미지 크게 보기" hidden="hidden">
  <div class="lightbox-backdrop"></div>
  <div class="lightbox-content">
    <button class="lightbox-close" type="button" aria-label="이미지 닫기">×</button>
    <img class="lightbox-img" id="lightboxImg" src="" alt="" />
    <p class="lightbox-caption" id="lightboxCaption"></p>
  </div>
</div>

<div class="modal" id="shareModal" role="dialog" aria-labelledby="shareModalTitle" hidden="hidden">
  <div class="modal-backdrop" data-share-backdrop="true"></div>
  <div class="modal-dialog">
    <div class="modal-head">
      <h2 class="modal-title" id="shareModalTitle">이 글 공유하기</h2>
      <button class="icon-btn" type="button" data-share-close="true" aria-label="닫기">×</button>
    </div>
    <div class="share-url-row">
      <label class="sr-only" for="shareUrlInput">글 주소</label>
      <input class="rss-url-input" id="shareUrlInput" type="text" readonly="readonly" value="" />
      <button class="btn btn-primary btn-sm" type="button" data-copy-share="true">링크 복사</button>
    </div>
  </div>
</div>

<div class="toast" id="toastContainer" role="status" aria-live="polite"></div>"""


def render_post_card(post: dict[str, Any], card_class: str = "post-card") -> str:
    thumb = make_svg_thumb(post["motif"], post["accent"], parse_leaf_label(post["labels"][0]))
    labels_attr = html.escape(",".join(post["labels"]))
    return f"""<article class="{card_class}" data-tilt="true" data-reveal="true" data-post-id="{post['id']}" data-labels="{labels_attr}" data-category="{labels_attr}" tabindex="0">
  <div class="card-sheen" aria-hidden="true"></div>
  <a class="card-thumb" href="{post['url']}">
    <img src="{thumb}" alt="{html.escape(post['title'])}" loading="lazy" />
  </a>
  <div class="card-body">
    {render_tag_list(post['labels'])}
    <h3 class="card-title"><a href="{post['url']}">{html.escape(post['title'])}</a></h3>
    <p class="card-excerpt">{html.escape(post['summary'])}</p>
    <div class="card-meta">
      <time datetime="{post['date']}">{post['date']}</time>
      <span>{post['read_time']}</span>
    </div>
  </div>
</article>"""


def wrap_preview_page(
    *,
    title: str,
    page_type: str,
    active_key: str,
    css_bundle: str,
    js_bundle: str,
    mock_script: str,
    main_html: str,
    stickers: str = "",
    skin: str = "note",
    top_bar_html: str = "",
    extra_jsonld: str = "",
) -> str:
    website_ld = safe_json_for_script(
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "PAshKite의 잡동사니",
            "url": "https://pashkite.blogspot.com/",
            "inLanguage": "ko",
        }
    )
    return f"""<!DOCTYPE html>
<html lang="ko" data-skin="{skin}" data-theme="light" data-page-type="{page_type}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5" />
  <meta id="metaThemeColor" name="theme-color" content="#EAF0FB" />
  <title>{html.escape(title)}</title>
  <script type="application/ld+json">{website_ld}</script>
  {extra_jsonld}
  <script>
  (function(){{try{{var t=localStorage.getItem('pk-theme');if(t==='dark'){{document.documentElement.setAttribute('data-theme','dark');var m=document.getElementById('metaThemeColor');if(m)m.setAttribute('content','#1E2136');}}}}catch(e){{}}}})();
  </script>
  <script>
  /* Web fonts only when a person opens the file directly; the E2E server stays offline. */
  if(location.protocol==='file:'){{var l=document.createElement('link');l.rel='stylesheet';l.href='https://fonts.googleapis.com/css2?family=Gaegu:wght@400;700&family=IBM+Plex+Sans+JP:wght@400;600;700&family=IBM+Plex+Sans+KR:wght@400;600;700&family=Yomogi&display=swap';document.head.appendChild(l);}}
  </script>
  <style id="pk-theme-styles">
{css_bundle}
  </style>
</head>
<body>
  {top_bar_html}
  {render_header(active_key, stickers, skin)}
  <div class="page-shell">
    <main class="main-column" id="mainContent">
      {main_html}
    </main>
    {render_sidebar()}
  </div>
  {render_overlays_and_footer()}
  <script id="pk-preview-mock">
{mock_script}
  </script>
  <script id="pk-theme-scripts">
{js_bundle}
  </script>
</body>
</html>
"""


def generate_previews(root: Path, css_bundle: str, js_bundle: str, skin: str = "note") -> list[Path]:
    preview_dir = root / SKINS[skin]["preview"]
    preview_dir.mkdir(parents=True, exist_ok=True)
    mock_script = build_mock_feed_script()
    generated: list[Path] = []

    # 1. preview/home.html
    categories_html = """<section class="section-block categories-section" id="categories" data-reveal="true">
  <div class="section-head">
    <h2 class="section-title">주요 카테고리</h2>
  </div>
  <div class="category-grid">
    <article class="category-card" tabindex="0" role="link" data-card-href="study.html">
      <h3 class="category-name"><a href="study.html">공부</a></h3>
      <p class="category-desc">JLPT N5 일본어 문법·회화·어휘 노트</p>
      <span class="category-count">7편</span>
    </article>
    <article class="category-card" tabindex="0" role="link" data-card-href="post.html">
      <h3 class="category-name"><a href="post.html">개발</a></h3>
      <p class="category-desc">웹 CSS 3D, 접근성, 파이썬 자동화</p>
      <span class="category-count">3편</span>
    </article>
    <article class="category-card" tabindex="0" role="link" data-card-href="home.html#recentPosts">
      <h3 class="category-name"><a href="home.html#recentPosts">블로그 운영</a></h3>
      <p class="category-desc">Blogger 테마 설계와 운영 기록</p>
      <span class="category-count">2편</span>
    </article>
    <article class="category-card" tabindex="0" role="link" data-card-href="home.html#recentPosts">
      <h3 class="category-name"><a href="home.html#recentPosts">독서·기록</a></h3>
      <p class="category-desc">매일의 학습 회고와 정리 습관</p>
      <span class="category-count">1편</span>
    </article>
  </div>
</section>"""

    featured_primary = render_post_card(MOCK_POSTS[0], "featured-card featured-primary")
    featured_second = render_post_card(MOCK_POSTS[1], "featured-card featured-compact")
    recent_cards = "".join(render_post_card(p, "post-card") for p in MOCK_POSTS[2:])
    memo_card = f'''<div class="memo-card"><h3 class="memo-title">오늘 외울 말</h3>{template_block(root, "flashcards")}</div>'''

    home_main = f"""{categories_html}
<section class="section-block featured-section" id="featuredPosts" data-reveal="true">
  <div class="section-head">
    <h2 class="sr-only">새로 붙인 글</h2>
  </div>
  <div class="featured-bento">
    {featured_primary}
    {featured_second}
  </div>
</section>
<section class="section-block recent-section" id="recentPosts" data-reveal="true">
  <div class="section-head">
    <h2 class="section-title">최신 글</h2>
  </div>
  <div class="post-grid" id="latestPosts">{memo_card}{recent_cards}</div>
</section>"""

    if skin == "subway":
        first, second = MOCK_POSTS[0], MOCK_POSTS[1]
        home_main = f"""<section class="station-sign" aria-label="최신 글">
  <h2 class="sign-title"><a href="{first['url']}">{html.escape(first['title'])}</a></h2>
  <div class="sign-bar">
    <span class="sign-now">최신 글</span>
    <a class="sign-next" href="{second['url']}">{html.escape(second['title'])}</a>
  </div>
</section>
<section class="section-block recent-section" id="recentPosts" data-reveal="true">
  <div class="section-head">
    <h2 class="section-title">최신 글</h2>
  </div>
  <div class="post-grid" id="latestPosts">{"".join(render_post_card(p) for p in MOCK_POSTS)}</div>
</section>"""

    home_path = preview_dir / "home.html"
    home_path.write_text(
        wrap_preview_page(
            title="PAshKite의 잡동사니",
            page_type="home",
            active_key="home",
            css_bundle=css_bundle,
            js_bundle=js_bundle,
            mock_script=mock_script,
            stickers=template_block(root, "stickers") if skin == "note" else "",
            skin=skin,
            main_html=home_main,
        ),
        encoding="utf-8",
    )
    generated.append(home_path)

    # 2. preview/study.html
    study_posts = [p for p in MOCK_POSTS if any(lbl.startswith("공부-") for lbl in p["labels"])]
    study_cards = "".join(render_post_card(p, "study-card") for p in study_posts)

    study_main = f"""<div class="study-filter-bar" role="region" aria-label="학습 주제 필터">
  <div class="study-filter-head">
    <nav class="breadcrumb" aria-label="현재 위치">
      <a href="home.html">홈</a>
      <span aria-hidden="true">/</span>
      <span aria-current="page">공부</span>
    </nav>
    <span class="study-count" id="studyResultCount">총 {len(study_posts)}편의 학습 노트</span>
  </div>
  <div class="filter-chip-group" role="tablist" aria-label="하위 카테고리">
    <button class="filter-chip is-active" type="button" data-study-filter="all" data-filter="all" aria-selected="true">전체</button>
    <button class="filter-chip" type="button" data-study-filter="일본어" data-filter="일본어" aria-selected="false">일본어</button>
    <button class="filter-chip" id="jlpt-n5" type="button" data-study-filter="JLPT N5" data-filter="JLPT N5" aria-selected="false">JLPT N5</button>
    <button class="filter-chip" id="grammar" type="button" data-study-filter="문법" data-filter="문법" aria-selected="false">문법</button>
    <button class="filter-chip" id="vocab" type="button" data-study-filter="어휘" data-filter="어휘" aria-selected="false">어휘</button>
    <button class="filter-chip" type="button" data-study-filter="회화" data-filter="회화" aria-selected="false">회화</button>
    <button class="filter-chip" type="button" data-study-filter="CS" data-filter="CS" aria-selected="false">CS · 개발</button>
  </div>
</div>

<section class="section-block flashcard-section" data-reveal="true" aria-labelledby="flashcardTitle">
  <div class="section-head">
    <h2 class="section-title" id="flashcardTitle">암기 카드</h2>
    <p class="section-hint">카드를 누르면 뜻이 보입니다.</p>
  </div>
  {template_block(root, "flashcards")}
</section>

<section class="section-block study-posts-section" data-reveal="true">
  <div class="section-head">
    <h2 class="section-title">학습 노트</h2>
  </div>
  <div class="study-grid">{study_cards}</div>
</section>"""

    study_path = preview_dir / "study.html"
    study_path.write_text(
        wrap_preview_page(
            title="공부 — PAshKite의 잡동사니",
            page_type="study",
            active_key="study",
            css_bundle=css_bundle,
            js_bundle=js_bundle,
            mock_script=mock_script,
            stickers=template_block(root, "stickers") if skin == "note" else "",
            skin=skin,
            main_html=study_main,
        ),
        encoding="utf-8",
    )
    generated.append(study_path)

    # 3. preview/post.html
    post0 = MOCK_POSTS[0]
    fig1 = make_svg_thumb("これ · それ · あれ", "#1F5C45", "화자·청자 거리 도식")
    fig2 = make_svg_thumb("preserve-3d", "#A23B45", "3D 카드 깊이 레이어")
    related_cards = "".join(render_post_card(p, "post-card") for p in MOCK_POSTS[2:5])

    # Blogger writes · as &#183; in text nodes; keep that here so the clean-up script is exercised.
    post_title_raw = post0["title"].replace("·", "&#183;")
    breadcrumb_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": n, "name": name, "item": f"https://pashkite.blogspot.com/{path}"}
                for n, (name, path) in enumerate(
                    [("홈", ""), (post0["labels"][0], "search/label/study"), (post_title_raw, "2026/11/japanese-demonstratives.html")], 1
                )
            ],
        },
        ensure_ascii=False,
    )
    blog_posting_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": post_title_raw,
            "inLanguage": "ko-KR",
            "description": post0["summary"],
            "url": "https://pashkite.blogspot.com/2026/11/japanese-demonstratives.html",
            "datePublished": post0["published"],
            "author": {"@type": "Person", "name": "PAshKite"},
            "publisher": {"@type": "Organization", "name": "PAshKite의 잡동사니"},
        },
        ensure_ascii=False,
    )

    reading_progress_html = """<div class="reading-progress" id="readingProgress" role="progressbar" aria-label="읽기 진행률" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
  <div class="reading-progress-bar"></div>
</div>"""

    post_main = f"""<article class="post-article" data-post-id="p-01">
  <header class="post-header">
    <nav class="breadcrumb" aria-label="현재 위치">
      <a href="home.html">홈</a>
      <span aria-hidden="true">/</span>
      <a href="study.html">공부</a>
    </nav>
    {render_tag_list(post0['labels'])}
    <h1 class="post-title">{html.escape(post0['title'])}</h1>
    <div class="post-meta">
      <span>PAshKite</span>
      <time datetime="{post0['date']}">{post0['date']}</time>
      <span id="readingTimeEstimate">{post0['read_time']}</span>
      <button class="btn btn-secondary btn-sm" type="button" data-share-open="true">공유</button>
    </div>
  </header>

  <nav class="post-toc" id="postToc" aria-label="글 목차">
    <h2 class="post-toc-title">목차</h2>
    <ol class="toc-list"></ol>
  </nav>

  <div class="post-body" id="postBody">
    <h2 id="sec-1">1. 화자와 청자의 거리로 이해하는 코·소·아·도</h2>
    <p>일본어 지시어는 말하는 사람(화자)과 듣는 사람(청자)을 기준으로 사물의 위치를 구분합니다. <strong>これ</strong>는 내 손에 닿을 만큼 가까운 것, <strong>それ</strong>는 상대방 가까이에 있는 것, <strong>あれ</strong>는 둘 다에게서 멀리 떨어진 것을 가리킵니다.</p>

    <figure class="post-figure">
      <img src="{fig1}" alt="일본어 지시어 거리 도식" data-lightbox-src="{fig1}" />
      <figcaption>그림 1. 화자·청자 거리 기준에 따른 これ·それ·あれ 구분</figcaption>
    </figure>

    <h3 id="sec-1-1">실전 예문 패턴</h3>
    <p>문장 맨 앞에 지시어를 두고 <code>は</code>를 붙이면 자연스러운 설명 문장이 됩니다.</p>

    <pre><code class="language-css">.flashcard-scene {{
  perspective: 1000px;
}}
.flashcard-inner.is-flipped {{
  transform: rotateY(180deg);
}}</code></pre>

    <h2 id="sec-2">2. 복습 자동화를 위한 간단한 파이썬 체크</h2>
    <p>학습 노트를 블로그에 정리할 때는 계층형 라벨(<code>공부-일본어-JLPT N5</code>)을 일관되게 유지하면 카테고리 트리와 필터가 자동으로 연결됩니다.</p>

    <pre><code class="language-python">def parse_label(label: str) -&gt; str:
    return label.split("-")[-1].strip()</code></pre>

    <figure class="post-figure">
      <img src="{fig2}" alt="3D 카드 레이어 구조" data-lightbox-src="{fig2}" />
      <figcaption>그림 2. 네온 없는 에디토리얼 3D 깊이 레이어</figcaption>
    </figure>
  </div>

  <footer class="post-footer">
    {render_tag_list(post0['labels'], max_visible=3)}
    <button class="btn btn-secondary btn-sm" type="button" data-share-open="true">이 글 공유하기</button>
  </footer>
</article>

<section class="related-posts" id="relatedPosts" data-reveal="true">
  <div class="section-head">
    <h2 class="section-title">관련 글</h2>
  </div>
  <div class="related-grid">{related_cards}</div>
</section>

<section class="comments-section" id="comments" aria-labelledby="commentsHeading">
  <h2 class="comments-title" id="commentsHeading">댓글 (2)</h2>
  <ol class="comment-list">
    <li class="comment-item">
      <strong>학습자 A</strong>
      <p>거리감 기준으로 정리해 주셔서 한눈에 이해되었습니다!</p>
    </li>
    <li class="comment-item">
      <strong>PAshKite</strong>
      <p>도움이 되셨다니 기쁩니다. 다음 편에는 この·その·あの도 이어서 정리해 보겠습니다.</p>
    </li>
  </ol>
</section>"""

    post_path = preview_dir / "post.html"
    post_path.write_text(
        wrap_preview_page(
            title=f"{post0['title']} — PAshKite의 잡동사니",
            page_type="post",
            active_key="all",
            css_bundle=css_bundle,
            js_bundle=js_bundle,
            mock_script=mock_script,
            stickers=template_block(root, "stickers") if skin == "note" else "",
            skin=skin,
            top_bar_html=reading_progress_html,
            main_html=post_main,
            extra_jsonld=f'<script type="application/ld+json">{blog_posting_ld}</script>\n'
            f'  <script type="application/ld+json">{breadcrumb_ld}</script>',
        ),
        encoding="utf-8",
    )
    generated.append(post_path)

    # 4. preview/rss.html: a static page. The themes do not link to it, but a blog may still have it.
    rss_main = """<article class="static-page rss-page">
  <header class="page-header">
    <h1 class="page-title">새 글 구독</h1>
    <p class="page-lead">글이 올라오면 이메일이나 구독 앱으로 받아볼 수 있습니다. RSS는 새 글을 알려 주는 주소이고, 메일이나 리더 앱이 그 주소를 확인해 보내 줍니다.</p>
  </header>

  <section class="subscribe-card" data-reveal="true">
    <h2 class="subscribe-card-title">이메일로 받기</h2>
    <p class="subscribe-card-desc">이메일 주소를 등록하면, 새 글이 게시될 때 메일로 안내가 갑니다.</p>
    <div class="subscribe-actions">
      <a class="btn btn-primary btn-pill" href="https://follow.it/pashkite?leanpub" target="_blank" rel="noopener noreferrer">이메일로 새 글 받기</a>
    </div>
  </section>

  <section class="subscribe-card" data-reveal="true">
    <h2 class="subscribe-card-title">구독 앱으로 받기</h2>
    <p class="subscribe-card-desc">Feedly 같은 리더 앱에 아래 주소를 넣으면, 새 글을 앱에서 받아볼 수 있습니다.</p>
    <div class="rss-url-row">
      <label class="sr-only" for="rssFeedUrl">RSS 피드 주소</label>
      <input class="rss-url-input" id="rssFeedUrl" type="text" readonly="readonly" value="https://pashkite.blogspot.com/feeds/posts/default?alt=rss" />
      <button class="btn btn-secondary btn-pill" type="button" data-rss-copy="true" data-copy-rss="true" data-copy-target="#rssFeedUrl">주소 복사</button>
      <a class="btn btn-secondary btn-pill" href="https://feedly.com/i/subscription/feed%2Fhttps%3A%2F%2Fpashkite.blogspot.com%2Ffeeds%2Fposts%2Fdefault%3Falt%3Drss" target="_blank" rel="noopener noreferrer">Feedly에서 구독</a>
    </div>
  </section>
</article>"""

    rss_path = preview_dir / "rss.html"
    rss_path.write_text(
        wrap_preview_page(
            title="새 글 구독 — PAshKite의 잡동사니",
            page_type="page",
            active_key="rss",
            css_bundle=css_bundle,
            js_bundle=js_bundle,
            mock_script=mock_script,
            stickers=template_block(root, "stickers") if skin == "note" else "",
            skin=skin,
            main_html=rss_main,
        ),
        encoding="utf-8",
    )
    generated.append(rss_path)

    return generated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile Blogger XML theme and generate local preview pages.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="Repository root path")
    parser.add_argument("--skip-preview", action="store_true", help="Skip generating preview/*.html")
    parser.add_argument("--check-only", action="store_true", help="Run validations without writing outputs")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    for skin, conf in SKINS.items():
        try:
            compiled, css_bundle, js_bundle, errors = validate_and_compile(root, check_only=args.check_only, skin=skin)
        except Exception as exc:
            print(f"[BUILD ERROR] {conf['output']}: {exc}", file=sys.stderr)
            return 1

        if errors:
            print(f"[BUILD ERROR] {conf['output']} validation failed:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

        if args.check_only:
            print(f"[BUILD OK] {conf['output']}: all 11 validation checks passed ({len(compiled):,} chars, check-only).")
            continue

        print(f"[BUILD OK] Wrote {root / conf['output']} ({len(compiled):,} chars) — all 11 validation checks passed.")
        if not args.skip_preview:
            previews = generate_previews(root, css_bundle, js_bundle, skin)
            print(f"[BUILD OK] Generated {conf['preview']}: " + ", ".join(p.name for p in previews))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
