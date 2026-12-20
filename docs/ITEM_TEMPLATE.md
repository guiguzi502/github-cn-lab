# 实测条目模板（ITEM_TEMPLATE）

把下面整段复制到 `F:\ai-lab\projects\github-cn-lab\data\items\<slug>.json`，逐字段填。

**`slug` 规则**：`owner/name` → 全小写、斜杠换连字符、点保留。例：`guiguzi502/dsp-lab` → `guiguzi502-dsp-lab`。

```json
{
  "repo": "owner/name",
  "slug": "owner-name",
  "title_cn": "一句话中文定位（≤30 字）",
  "what": "这是什么（20~200 字，说人话）",
  "for_who": ["适合谁 1", "适合谁 2"],
  "not_for": ["不适合谁 1"],
  "needs": {
    "language": "zh",
    "offline": true,
    "gpu": false,
    "deps_light": "零依赖",
    "requires": ["Python 3.12+"]
  },
  "quickstart": {
    "steps": ["python app.py", "打开 http://127.0.0.1:8765"],
    "minutes": 5,
    "verified_on": "Windows 11 + Python 3.12"
  },
  "verified": {
    "date": "2026-12-20",
    "status": "ran",
    "minutes": 12,
    "where": "Windows 11 + Python 3.12.0",
    "exit_code": 0,
    "stuck_at": null,
    "tail": ""
  },
  "verify": { "command": "python app.py --help", "timeout_s": 300 },
  "pitfalls": ["坑 1"],
  "license": "MIT",
  "license_ok": true,
  "category": "tooling",
  "hot_metric": { "stars": 0, "pushed_at": "2026-12-01" },
  "sources": ["README", "own-run"]
}
```

## 填写铁律

1. **`status` 三选一**：`ran`（命令跑通）/ `failed`（跑但失败）/ `skipped`（没跑）。
2. `ran` 或 `failed` 必须填 `minutes`（整数 ≥1）与 `where`（系统 + 版本）。
3. `failed` 必须填 `stuck_at`（卡在哪，一句话）。
4. `skipped` 必须写原因到 `stuck_at`（例：「需要 GPU，本机没有」）。
5. **诚实条款**：只看 README 没跑 = `skipped`，不得写成 `ran`。
6. `verify` 字段是可选：填了 `verify.command`，`scripts/verify.py` 才会重跑；命令必须是终端能直接执行的。
7. `category` 只能从 `learning|tooling|selfhost|ai|student-project` 里选。
8. `license` 用 SPDX 名（MIT / Apache-2.0 / GPL-3.0 / BSD-3-Clause）；没有许可证写 `NONE`，并把 `license_ok` 设 `false`。
