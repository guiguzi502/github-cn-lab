"""Smoke tests for scripts/build_index.py -- run with: python run_tests.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "scripts" / "build_index.py"
PY = sys.executable


def _run(*args):
    return subprocess.run([PY, str(BUILD), *args], capture_output=True, text=True)


def test_validate_passes_on_real_items():
    p = _run("--validate")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "validated" in p.stdout


def test_validate_rejects_bad_status():
    bad = {
        "repo": "a/b", "slug": "a-b", "title_cn": "t", "what": "x" * 30,
        "for_who": ["x"], "needs": {"language": "zh", "offline": True, "gpu": False},
        "verified": {"status": "maybe"},
        "license": "MIT", "category": "tooling", "sources": ["README"],
    }
    with tempfile.TemporaryDirectory() as td:
        # copy the script's data dir? simpler: run validate_item directly in-process
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_index
        errs = build_index.validate_item(bad)
        assert any("verified.status" in e for e in errs), errs


def test_build_index_json_shape():
    p = _run()
    assert p.returncode == 0, p.stdout + p.stderr
    data = json.loads((ROOT / "data" / "index.json").read_text(encoding="utf-8"))
    assert data["schema"] == 1
    assert data["count"] == len(data["items"]) >= 1
    for it in data["items"]:
        assert "tail" not in it.get("verified", {})
        assert it["sources"]
