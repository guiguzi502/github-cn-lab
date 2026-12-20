#!/usr/bin/env python3
"""run_tests.py -- run tests/test_*.py with stdlib only (no pytest required).

    python run_tests.py
"""
from __future__ import annotations

import importlib.util
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    test_dir = ROOT / "tests"
    files = sorted(test_dir.glob("test_*.py"))
    if not files:
        print("no tests found")
        return 1
    total = passed = failed = 0
    for f in files:
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            failed += 1
            print(f"LOAD FAIL {f.name}")
            traceback.print_exc()
            continue
        for name in dir(mod):
            if not name.startswith("test_"):
                continue
            fn = getattr(mod, name)
            if not callable(fn):
                continue
            total += 1
            try:
                fn()
                passed += 1
            except Exception:
                failed += 1
                print(f"FAIL {f.name}::{name}")
                traceback.print_exc()
    print(f"\n{total} tests: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
