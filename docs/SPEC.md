# github-cn-lab 方案（技术规格 · 可直接开工）

> 配套 `github-cn-lab-PLAN.md`（计划书）与 `github-cn-lab-TASK.md`（任务书）
> 目标：写清「怎么做」，照着能写出第一行代码。

---

## 1. 系统总览

```
                       ┌───────────────────────────────┐
                       │  data/items/<slug>.json       │  ← 唯一事实来源
                       │  每条 = 实测记录 + 中文导读    │
                       └───────────────┬───────────────┘
                                       │ build_index.py
                                       ▼
                       ┌───────────────────────────────┐
                       │  data/index.json              │  ← 生成物
                       └───────┬───────────────┬───────┘
                               │               │
                   build_site.py               └─► copy → extension/data/index.json
                               │
                               ▼
                       ┌───────────────────────────────┐
                       │  site/  →  GitHub Pages       │
                       └───────────────────────────────┘

  浏览器打开 github.com/owner/repo
        │  content.js
        ▼
  ┌─────────────────────────────────────┐
  │ 读 index.json（chrome.storage.local）│
  │   ├─ 命中 → 渲染「实测导读卡」        │
  │   └─ 未命中 → 渲染「机器摘要卡」+ 反馈 │
  └─────────────────────────────────────┘
```

**零后端**。所有数据静态、可离线。

---

## 2. 数据模型（核心）

### 2.1 `data/items/<slug>.json`

```json
{
  "repo": "owner/name",
  "slug": "owner-name",
  "title_cn": "一句话中文定位（≤30 字）",
  "what": "这是什么（2-4 句，说人话）",
  "for_who": ["想学前端的", "想自托管的"],
  "not_for": ["不想折腾网络的"],
  "needs": {
    "language": "zh|en|other",
    "offline": true,
    "gpu": false,
    "deps_light": "零依赖|轻|重",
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
    "tail": "…"
  },
  "pitfalls": ["必须先建 venv", "Windows 下路径要反斜杠"],
  "license": "MIT",
  "license_ok": true,
  "category": "learning|tooling|selfhost|ai|student-project",
  "hot_metric": { "stars": 12345, "pushed_at": "2026-12-01" },
  "sources": ["README", "own-run"]
}
```

### 2.2 字段约束（可校验）

| 字段 | 必填 | 规则 |
|---|---|---|
| `repo` | ✔ | 必须 `owner/name` 匹配 `^[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+$` |
| `slug` | ✔ | 小写、连字符；全局唯一 |
| `title_cn` | ✔ | ≤30 字符 |
| `what` | ✔ | 20~200 字 |
| `for_who` | ✔ | ≥1 条，每条 ≤20 字 |
| `needs.language` | ✔ | 枚举 `zh|en|other` |
| `verified.status` | ✔ | 枚举 `ran|failed|skipped` |
| `verified.minutes` | 当 `ran/failed` | 整数 ≥1 |
| `verified.where` | 当 `ran/failed` | 非空 |
| `verified.stuck_at` | 当 `failed` | 非空 |
| `license` | ✔ | SPDX 名或 `NONE` |
| `category` | ✔ | 枚举五类 |
| `sources` | ✔ | 至少含 `"README"` |

**校验器**：`scripts/build_index.py --validate` 内嵌规则（不引 jsonschema 包），非法即 `exit 1` 并打印字段级报错。

### 2.3 `data/index.json`（聚合）

```json
{
  "schema": 1,
  "generated_at": "2026-12-20T12:00:00+08:00",
  "count": 35,
  "items": [ /* 上述 item 的精简版：去掉 tail，保留展示字段 */ ]
}
```

**精简**：`tail` 不进 index（体积考虑），只留在 `items/*.json`。

---

## 3. 三个脚本

### 3.1 `scripts/verify.py`（实测器）

职责：读 item 里的 `verify.command`（可选字段，若填了），在临时目录跑，回填 `verified.*`。

```
python scripts/verify.py --item data/items/xxx.json
python scripts/verify.py --all
python scripts/verify.py --all --dry-run
```

- `subprocess.run(..., capture_output=True, timeout=300, shell=True)`；超时记 `status=failed, stuck_at="timeout"`。
- 输出：只保留最后 40 行写入 `verified.tail`。
- **不自动改 `status` 为 `ran`**，除非 `exit_code==0` 且 item 里填了 `verify.command`。
- `--dry-run` 只打印要跑的命令。

### 3.2 `scripts/extract.py`（抽取器 · 规则）

职责：对一个 GitHub 仓库，从公开网页抓信息，产出「未实测的机器摘要」。

输入：`python scripts/extract.py owner/name`
输出：`data/auto/<owner>-<name>.json`（机器摘要，**不是** item，不参与事实源）

抽取规则（纯 `html.parser`/正则，零依赖）：

1. **标题**：`<title>` → `owner/name: description` → 取 description。
2. **语言**：页面 `Languages` 区块。
3. **License**：`LICENSE` 链接名 / 侧栏 `License` 文本。
4. **安装命令**：在 README 文本里找 `pip install`、`npm install`、`git clone`、`docker run` 行。
5. **依赖信号**：文件名 `requirements.txt` / `package.json` / `pyproject.toml` 存在性。
6. **活跃度**：`pushedAt`（页面 `relative-time` 属性）。
7. **坑候选**：README 里 `Note:`、`Warning`、`⚠` 附近的句子。

**重试策略**：3 次指数退避（1s/2s/4s）；只 GET，不并发。

### 3.3 `scripts/build_index.py` + `build_site.py`

- `build_index.py`：扫 `data/items/*.json` → 校验 → 写 `data/index.json`。
- `build_site.py`：读 `index.json` → 写 `site/index.html`（分类卡片墙）+ `site/<slug>.html`（详情）。
- **模板用 `string.Template`**（标准库），占位符 `$repo`、`$title`；HTML 转义用手写 `html_escape()`。
- 站点无 JS 也能看；搜索用 `<details>` + 原生 `<input>` 过滤是可选增强。

---

## 4. 扩展（MV3）规格

### 4.1 `manifest.json`

```json
{
  "manifest_version": 3,
  "name": "GitHub 中文伴侣",
  "version": "0.1.0",
  "description": "在 GitHub 仓库页显示中文导读卡：适合谁、怎么跑、有什么坑。",
  "permissions": ["storage"],
  "host_permissions": ["https://github.com/*"],
  "content_scripts": [{
    "matches": ["https://github.com/*/*"],
    "js": ["content.js"],
    "css": ["content.css"],
    "run_at": "document_idle"
  }],
  "action": { "default_popup": "popup.html" },
  "icons": { "16": "icons/16.png", "48": "icons/48.png", "128": "icons/128.png" }
}
```

**权限最小化**：只有 `storage` + `github.com`。不加 `tabs`、不加 `scripting`、不加远程 host。

### 4.2 `content.js` 骨架

```js
const SELECTORS = {
  repoPath: () => location.pathname.split('/').slice(1, 3).join('/').toLowerCase(),
  title: () => [
    'h1[dir="auto"]',
    'strong[itemprop="name"] a',
    'meta[property="og:title"]',
  ],
};

let INDEX = null;

async function loadIndex() {
  if (INDEX) return INDEX;
  const { index } = await chrome.storage.local.get('index');
  if (index) return (INDEX = index);
  const res = await fetch(chrome.runtime.getURL('data/index.json'));
  const data = await res.json();
  INDEX = data;
  await chrome.storage.local.set({ index: data });
  return data;
}

function getField(fn) {
  for (const sel of fn()) {
    const el = document.querySelector(sel);
    if (el) return el.getAttribute('content') || el.textContent.trim();
  }
  return null;
}

function renderCard(item) { /* 构造 DOM，textContent 注入 */ }

async function inject() {
  if (document.getElementById('ghcn-card')) return;
  const path = SELECTORS.repoPath();
  const index = await loadIndex();
  const item = index.items.find(i => i.repo.toLowerCase() === path);
  const host = document.querySelector('.Layout-sidebar, .repository-content') || document.body;
  host.prepend(renderCard(item || null));
}

inject();
new MutationObserver(() => inject()).observe(document.body, { childList: true, subtree: true });
```

**要点**：

- `repoPath()` 只取 `/:owner/:repo` 两段，**排除** `issues`、`pulls`、`tree`、`settings` 等子路径。
- `MutationObserver` 是为了 Turbo 的 SPA 导航；用 `debounce` 200ms 防抖。
- 卡片用 `textContent` 赋值，**绝对不**用 `innerHTML` 拼接外部数据（防 XSS）。
- 卡片 id `ghcn-card` 做幂等检查，避免重复注入。

### 4.3 三档渲染

| 数据状态 | 卡片内容 |
|---|---|
| 命中 `index.items` | 中文导读卡：定位、适合谁、5 分钟跑起来、坑、许可、数据来源「实测」 |
| 未命中 | 「这个仓库还没有中文实测条目」+ 反馈链接（GitHub issue 模板） |
| index 读取失败 | **不渲染**，`console.warn`；确保不影响页面 |

### 4.4 `popup`

- 开关：`chrome.storage.local.set({ enabled })`；`content.js` 读 `enabled` 决定是否注入。
- 清缓存：`chrome.storage.local.remove('index')`。
- 手动更新：`fetch(chrome.runtime.getURL('data/index.json'))` 重新写入。
- 显示版本号与条目数。

### 4.5 样式

- 用 GitHub 官方 CSS 变量：`var(--bgColor-muted)`、`var(--fgColor-default)`、`var(--borderColor-default)`、`var(--borderRadius-medium)`。
- 卡片 `position: sticky; top: 16px`；窄屏（`< 768px`）自动改为静态块。
- 摘要 style：`font-size: 13px; line-height: 1.5`。

---

## 5. 第一期清单（20 条候选 · 选样标准）

选样三条标准（至少满足两条）：

1. 中文文档完整（README 有中文或本身就是中文项目）
2. 和你的现有积累沾边（DSP/控制/模式识别/AI/小工具）
3. 最近 60 天有 push（避免推荐死仓库）

**候选（待实测筛选）**：

| 类 | 候选（示例） |
|---|---|
| 学习/教程 | 自己写的 `dsp-lab`、`control-lab`、`pattern-lab`；一些中文算法笔记仓库 |
| 工具 | `weather-collector`；中文文档的 CLI 工具 |
| 自托管 | 有中文 README 的自托管服务（如 Uptime Kuma 类） |
| AI | 中文 LLM 相关小仓库（如 MiniMind 类） |
| 学生项目 | 中文课程设计/毕业设计类仓库 |

> 具体 20 条由 T1.1 现场选，此处只定标准。选完记入 `data/items/`。

---

## 6. 测试与验证

- **JSON 校验**：`build_index.py --validate`（字段、枚举、必填、`ran` 必须有 `minutes`/`where`）。
- **抽取器单测**：`tests/test_extract.py` 用 3 个固定 HTML fixture（放在 `tests/fixtures/`）。
- **脚本冒烟**：`python scripts/verify.py --dry-run --all` 不报错。
- **扩展手测清单**（写成 `docs/TESTING.md`）：
  1. 加载未打包扩展 → 无错误
  2. 打开 3 个仓库页 → 卡片出现
  3. 点进子页（issues）→ 卡片不重复、不错位
  4. 深色模式切换 → 颜色正常
  5. 清缓存 → 卡片消失，再手动更新 → 恢复
  6. 关闭开关 → 不注入

---

## 7. 时间与资源预算

| 项 | 值 |
|---|---|
| 总工期 | 14 周（2026-12-19 → 2027-03-28） |
| 每周投入 | ≤12h（工作日 1.5h + 周末 3h×2） |
| 总投入上限 | ≈160h |
| 现金开销 | ≈0 元（Chrome 商店注册费 $5 一次性，若需要；Edge 免费） |
| 需要的环境 | Python 3.12+、Chrome/Edge、Git；**不需要 GPU** |

---

## 8. 与已有仓库的复用

| 已有 | 复用点 |
|---|---|
| `dsp-lab` | 零依赖脚本风格；JSON 落盘 + 报告生成；作为第一号实测条目 |
| `weather-collector` | `urllib` 抓取 + 重试 + 落盘模式（`scripts/extract.py` 照抄结构） |
| `pattern-lab` / `control-lab` | 清单候选 |
| `guiguzi502` profile | 作者入口链接 |

---

## 9. 开工清单（照做即可）

1. `mkdir F:\ai-lab\projects\github-cn-lab\{data\items,scripts,docs,tests,extension}`
2. 复制本目录三份文档到 `docs/`
3. `git init` + 第一条 commit：`chore: bootstrap github-cn-lab (plan/task/spec)`
4. 写 `docs/ITEM_TEMPLATE.md`，然后填第一条：`data/items/dsp-lab.json`
5. 写 `scripts/build_index.py`（校验 + 聚合），跑通
6. 按 TASK 第 1 周继续
