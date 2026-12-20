#!/usr/bin/env python3
"""verify.py -- run an item's declared verify.command and record the result.

    python scripts/verify.py --item data/items/guiguzi502-dsp-lab.json
    python scripts/verify.py --all
    python scripts/verify.py --all --dry-run

Writes verified.{date,status,minutes,exit_code,tail,where,stuck_at} back into
the item JSON. Only stdlib. Timeout default 300s, overridable per item.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITEMS = ROOT / "data" / "items"
TAIL_LINES = 40


def run_item(path: Path, dry: bool) -> int:
    item = json.loads(path.read_text(encoding="utf-8"))
    spec = item.get("verify") or {}
    cmd = spec.get("command")
    if not cmd:
        print(f"SKIP {path.name}: no verify.command")
        return 0
    cwd = spec.get("cwd") or str(ROOT)
    timeout = int(spec.get("timeout_s") or 300)

    if dry:
        print(f"DRY  {path.name}: ({cwd}) {cmd}")
        return 0

    print(f"RUN  {path.name}: ({cwd}) {cmd}")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True,
                           text=True, timeout=timeout)
        out = (p.stdout or "") + (("\n" + p.stderr) if p.stderr else "")
        rc = p.returncode
    except subprocess.TimeoutExpired:
        out = ""
        rc = -1
    minutes = max(1, round((time.time() - t0) / 60.0))

    tail = "\n".join(out.strip().splitlines()[-TAIL_LINES:])
    v = item.setdefault("verified", {})
    v["date"] = date.today().isoformat()
    v["minutes"] = minutes
    v["where"] = platform.platform()
    if rc == 0:
        v["status"] = "ran"
        v["exit_code"] = 0
        v["stuck_at"] = None
    else:
        v["status"] = "failed"
        v["exit_code"] = rc
        v["stuck_at"] = "timeout" if rc == -1 else f"exit code {rc}"
    v["tail"] = tail

    path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  -> status={v['status']} exit={rc} minutes={minutes} tail={len(tail)}B")
    return 0 if rc == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--item", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    paths: list[Path] = []
    if args.all:
        paths += sorted(ITEMS.glob("*.json"))
    for p in args.item:
        pp = Path(p)
        paths.append(pp if pp.is_absolute() else ROOT / pp)
    if not paths:
        print("nothing to do (use --all or --item)")
        return 1

    worst = 0
    for p in paths:
        worst |= run_item(p, args.dry_run)
    return worst


if __name__ == "__main__":
    sys.exit(main())
