"""Smoke tests for scripts/build_site.py + build_index.py."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def test_build_site_creates_index_and_item_pages():
    p = subprocess.run([PY, str(ROOT / "scripts" / "build_site.py")],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    idx = json.loads((ROOT / "data" / "index.json").read_text(encoding="utf-8"))
    site = ROOT / "site"
    assert (site / "index.html").exists()
    html = (site / "index.html").read_text(encoding="utf-8")
    assert "github-cn-lab" in html
    for it in idx["items"]:
        assert (site / f"{it['slug']}.html").exists()
        assert it["repo"] in html
