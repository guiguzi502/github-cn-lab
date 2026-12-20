#!/usr/bin/env python3
"""build_site.py -- render data/index.json into a static, JS-free site/ folder.

    python scripts/build_site.py

Outputs:
    site/index.html        -- card wall, grouped by category
    site/<slug>.html       -- one page per item
    site/style.css         -- shared stylesheet (copied from assets/style.css)
"""
from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ASSETS = ROOT / "assets"
INDEX = ROOT / "data" / "index.json"

CATEGORY_LABELS = {
    "learning": "学习 / 教程",
    "tooling": "工具",
    "selfhost": "自托管",
    "ai": "AI",
    "student-project": "学生项目",
}
CATEGORY_ORDER = ["learning", "tooling", "selfhost", "ai", "student-project"]
STATUS_LABEL = {"ran": "跑通", "failed": "失败", "skipped": "跳过"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def page(title: str, body: str, root_prefix: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{root_prefix}style.css">
</head>
<body>
<header class="top">
  <a class="brand" href="{root_prefix}index.html">github-cn-lab</a>
  <span class="tagline">给中文开发者的 GitHub 实测清单</span>
</header>
<main>
{body}
</main>
<footer>
  <a href="https://github.com/guiguzi502/github-cn-lab">源码</a> ·
  每条记录都含实测：跑没跑通、耗时、卡在哪
</footer>
</body>
</html>
"""


def card(it: dict) -> str:
    v = it.get("verified") or {}
    status = v.get("status", "")
    return f"""<a class="card" href="{esc(it['slug'])}.html">
  <div class="card-head">
    <span class="repo">{esc(it['repo'])}</span>
    <span class="status status-{esc(status)}">{esc(STATUS_LABEL.get(status, status))}</span>
  </div>
  <div class="card-title">{esc(it.get('title_cn', ''))}</div>
  <div class="card-meta">{esc(it.get('category', ''))} · {esc(it.get('license', ''))} · {esc(v.get('date', ''))}</div>
</a>"""


def build_index_html(items: list[dict]) -> str:
    groups: dict[str, list[dict]] = {c: [] for c in CATEGORY_ORDER}
    for it in items:
        groups.setdefault(it.get("category", "tooling"), []).append(it)
    parts = []
    total = len(items)
    parts.append(f'<p class="lead">共 <b>{total}</b> 条实测记录。每条都亲自跑过，'
                 '写明跑没跑通、花了多少分钟、卡在哪。</p>')
    for c in CATEGORY_ORDER:
        if not groups.get(c):
            continue
        parts.append(f'<h2>{esc(CATEGORY_LABELS[c])} <span class="count">{len(groups[c])}</span></h2>')
        parts.append('<div class="grid">' + "".join(card(it) for it in groups[c]) + "</div>")
    return page("github-cn-lab · 中文友好 GitHub 清单", "\n".join(parts))


def build_item_html(it: dict) -> str:
    v = it.get("verified") or {}
    qs = it.get("quickstart") or {}
    needs = it.get("needs") or {}
    steps = "".join(f"<li><code>{esc(s)}</code></li>" for s in qs.get("steps", []))
    pitfalls = "".join(f"<li>{esc(s)}</li>" for s in it.get("pitfalls", []))
    for_who = "".join(f"<li>{esc(s)}</li>" for s in it.get("for_who", []))
    for_who_html = f"<h3>适合谁</h3><ul>{for_who}</ul>" if for_who else ""
    body = f"""<article>
  <p class="back"><a href="index.html">← 返回清单</a></p>
  <h1>{esc(it.get('title_cn', ''))}</h1>
  <p class="repo-line"><code>{esc(it['repo'])}</code> ·
     <span class="status status-{esc(v.get('status', ''))}">{esc(STATUS_LABEL.get(v.get('status', ''), ''))}</span> ·
     {esc(it.get('license', ''))}</p>
  <p class="what">{esc(it.get('what', ''))}</p>
  {for_who_html}
  <h3>5 分钟跑起来</h3>
  <ol class="steps">{steps}</ol>
  <h3>坑</h3>
  <ul class="pitfalls">{pitfalls}</ul>
  <h3>实测记录</h3>
  <table class="kv">
    <tr><th>状态</th><td>{esc(STATUS_LABEL.get(v.get('status', ''), v.get('status', '')))}</td></tr>
    <tr><th>耗时</th><td>{esc(v.get('minutes', '-'))} 分钟</td></tr>
    <tr><th>环境</th><td>{esc(v.get('where', '-'))}</td></tr>
    <tr><th>日期</th><td>{esc(v.get('date', '-'))}</td></tr>
    <tr><th>许可</th><td>{esc(it.get('license', '-'))}</td></tr>
    <tr><th>语言</th><td>{esc(needs.get('language', '-'))}</td></tr>
  </table>
  <p class="src">来源：<a href="https://github.com/{esc(it['repo'])}">github.com/{esc(it['repo'])}</a></p>
</article>"""
    return page(f"{it.get('title_cn', it['repo'])} · github-cn-lab", body)


def main() -> None:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    items = index.get("items", [])
    SITE.mkdir(parents=True, exist_ok=True)
    if (ASSETS / "style.css").exists():
        shutil.copyfile(ASSETS / "style.css", SITE / "style.css")
    (SITE / "index.html").write_text(build_index_html(items), encoding="utf-8")
    for it in items:
        (SITE / f"{it['slug']}.html").write_text(build_item_html(it), encoding="utf-8")
    print(f"built site: {len(items)} item page(s) + index.html")


if __name__ == "__main__":
    main()
