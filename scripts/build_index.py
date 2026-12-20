#!/usr/bin/env python3
"""build_index.py -- validate data/items/*.json and aggregate into data/index.json.

    python scripts/build_index.py --validate     # validate only
    python scripts/build_index.py                # validate + write data/index.json
    python scripts/build_index.py --check-links  # also check http(s) links in items

Zero third-party dependencies (stdlib only).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITEMS_DIR = ROOT / "data" / "items"
INDEX_PATH = ROOT / "data" / "index.json"

SCHEMA = 1
CATEGORIES = ("learning", "tooling", "selfhost", "ai", "student-project")
STATUSES = ("ran", "failed", "skipped")
LANGUAGES = ("zh", "en", "other")
REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

# Fields kept in index.json (tail is dropped to keep the extension payload small)
INDEX_FIELDS = (
    "repo", "slug", "title_cn", "what", "for_who", "not_for", "needs",
    "quickstart", "verified", "pitfalls", "license", "license_ok",
    "category", "hot_metric", "sources",
)


def load_item(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_item(item: dict) -> list[str]:
    errs: list[str] = []

    def need(field: str, cond: bool, msg: str) -> None:
        if not cond:
            errs.append(f"{field}: {msg}")

    for f in ("repo", "slug", "title_cn", "what", "for_who", "needs",
              "verified", "license", "category", "sources"):
        need(f, f in item, "missing (required)")

    if "repo" in item:
        need("repo", bool(REPO_RE.match(str(item["repo"]))), "must match owner/name")
    if "slug" in item:
        need("slug", bool(SLUG_RE.match(str(item["slug"]))), "lowercase, digits, hyphens only")
    if "title_cn" in item:
        need("title_cn", 1 <= len(str(item["title_cn"])) <= 30, "length 1..30 chars")
    if "what" in item:
        need("what", 20 <= len(str(item["what"])) <= 400, "length 20..400 chars")
    if "for_who" in item:
        fw = item["for_who"]
        need("for_who", isinstance(fw, list) and len(fw) >= 1, "non-empty list")
        if isinstance(fw, list):
            for s in fw:
                need("for_who[]", isinstance(s, str) and 1 <= len(s) <= 20, "each 1..20 chars")

    needs = item.get("needs") or {}
    need("needs.language", needs.get("language") in LANGUAGES,
         f"must be one of {LANGUAGES}")
    need("needs.offline", isinstance(needs.get("offline"), bool), "must be bool")
    need("needs.gpu", isinstance(needs.get("gpu"), bool), "must be bool")

    v = item.get("verified") or {}
    status = v.get("status")
    need("verified.status", status in STATUSES, f"must be one of {STATUSES}")
    if status in ("ran", "failed"):
        m = v.get("minutes")
        need("verified.minutes", isinstance(m, int) and m >= 1, "int >= 1 required when ran/failed")
        need("verified.where", isinstance(v.get("where"), str) and len(v["where"]) > 0,
             "non-empty string required when ran/failed")
    if status == "failed":
        need("verified.stuck_at", isinstance(v.get("stuck_at"), str) and len(v["stuck_at"]) > 0,
             "non-empty string required when failed")
    if status == "skipped":
        need("verified.stuck_at", isinstance(v.get("stuck_at"), str) and len(v["stuck_at"]) > 0,
             "reason required in stuck_at when skipped")
    if v.get("date"):
        need("verified.date", bool(re.match(r"^\d{4}-\d{2}-\d{2}$", str(v["date"]))),
             "YYYY-MM-DD")

    need("license", isinstance(item.get("license"), str) and len(item["license"]) > 0, "non-empty string")
    need("category", item.get("category") in CATEGORIES, f"must be one of {CATEGORIES}")
    src = item.get("sources")
    need("sources", isinstance(src, list) and "README" in src, 'list containing "README"')

    return errs


def validate_all(items: list[tuple[Path, dict]]) -> int:
    bad = 0
    seen: dict[str, str] = {}
    for path, item in items:
        errs = validate_item(item)
        slug = item.get("slug")
        if slug:
            if slug in seen:
                errs.append(f"slug: duplicate with {seen[slug]}")
            else:
                seen[slug] = path.name
        if errs:
            bad += 1
            print(f"FAIL {path.name}")
            for e in errs:
                print(f"  - {e}")
    return bad


def build_index(items: list[dict]) -> dict:
    slim = []
    for it in sorted(items, key=lambda x: x.get("slug", "")):
        rec = {k: it[k] for k in INDEX_FIELDS if k in it}
        if isinstance(rec.get("verified"), dict):
            rec["verified"] = {k: v for k, v in rec["verified"].items() if k != "tail"}
        slim.append(rec)
    tz = timezone(timedelta(hours=8))
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(tz).isoformat(timespec="seconds"),
        "count": len(slim),
        "items": slim,
    }


def check_links(items: list[dict]) -> int:
    """Check http(s) URLs found in `links` field (optional). 0-indexed failures."""
    bad = 0
    for it in items:
        for url in it.get("links", []) or []:
            if not str(url).startswith("http"):
                continue
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "github-cn-lab/1.0"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    if r.status >= 400:
                        bad += 1
                        print(f"LINK {r.status} {url} ({it.get('slug')})")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"LINK ERR {url} ({it.get('slug')}): {e}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true", help="validate only, do not write index")
    ap.add_argument("--check-links", action="store_true", help="check http(s) links in items")
    args = ap.parse_args()

    files = sorted(ITEMS_DIR.glob("*.json"))
    if not files:
        print(f"no items under {ITEMS_DIR}")
        return 1

    items: list[tuple[Path, dict]] = []
    for p in files:
        try:
            items.append((p, load_item(p)))
        except json.JSONDecodeError as e:
            print(f"FAIL {p.name}: invalid JSON: {e}")
            return 1

    bad = validate_all(items)
    if bad:
        print(f"validation failed: {bad} item(s)")
        return 1
    print(f"validated {len(items)} item(s) OK")

    if args.check_links:
        nbad = check_links([it for _, it in items])
        print(f"link check: {nbad} problem(s)")

    if args.validate:
        return 0

    index = build_index([it for _, it in items])
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {INDEX_PATH.relative_to(ROOT)} ({index['count']} items, {INDEX_PATH.stat().st_size} bytes)")

    # keep the copy bundled with the extension in sync
    ext = ROOT / "extension" / "data" / "index.json"
    if ext.parent.exists():
        ext.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"synced {ext.relative_to(ROOT)} ({ext.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
