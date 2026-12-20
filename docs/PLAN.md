# github-cn-lab 计划书 · 任务书 · 实施方案

> 工作名 **github-cn-lab**（GitHub 中文实验室）
> 立项日 2026-12-19｜版本 v1.0｜维护人 guiguzi502
> 文档位置 `C:\Users\111\.dsh\git project\plans\`，工程目录 `F:\ai-lab\projects\github-cn-lab\`

---

## 0. 一页纸：这是什么

一个**给中文开发者用的 GitHub 导读站 + 浏览器扩展**，由一个共享的数据底座驱动：

1. **awesome-github-cn**：人工策展 + 实测的中文仓库清单（静态站 + GitHub 仓库）。
2. **GitHub 中文伴侣**：Chrome/Edge 扩展，在 GitHub 仓库页注入一张「中文导读卡」——这是干什么的、适合谁、怎么 5 分钟跑起来、有什么坑。

两者共用一套东西：**仓库实测记录**（`data/*.json`）→ **摘要/卡片生成**（规则 + LLM 双轨）→ **静态站**（`site/`）→ **扩展**（`extension/`）。

**不做什么**（写死，防止跑偏）：

- 不做翻译插件。不翻 README 正文，只增补信息。
- 不用浏览器翻译 DOM。扩展**不修改 GitHub 原有 DOM 结构**，只 append 一个容器。
- 不强迫用户提供 token。MVP 默认读公开仓库页面，不调 API；进阶档才用 API（有 rate limit 和 token 可选）。
- **数据只读**：扩展不碰私库、不读 cookie、不上传任何页面数据。本地缓存用 `chrome.storage.local`。

---

## 1. 市场判断：我们打的是哪个缝

| 现状 | 缺陷 | 我们的位置 |
|---|---|---|
| Chrome 自带翻译 | 把代码块、命令、路径全翻了，翻完没法复制 | 不翻正文，只增补中文导读 |
| GitHub 官方界面 | 全英文，缺「这仓库值不值得看」的判断 | 补「导读卡」：干什么/适合谁/怎么跑/坑 |
| gitingest / DeepWiki 类工具 | 英文为主，无中文评估视角，不标「需要什么依赖」 | 结构化抽取 + 中文评估 |
| 各种 awesome 清单 | 只列 star，没实测，没人告诉你「跑不起来」 | **每条带实测：跑没跑起来、卡在哪、耗时** |
| GitHub 中文搜索 | 搜索靠英文关键词，不会解释结果 | 后续阶段：可解释的排序（P4 之后） |

**一句话定位**：中文开发者想「快速判断一个 GitHub 仓库值不值得花时间」时，第一个打开的地方。

---

## 2. 含金量论证：它能被谁验证

| 验证维度 | 指标 | 目标值（2027-03-31 前） |
|---|---|---|
| 有人用 | 仓库 stars | ≥ 50（最低 20） |
| 有人用 | 清单站独立访客 | ≥ 1000 UV |
| 有人反馈 | 有效 issue + PR | ≥ 5 条 |
| 有真实数据 | 实测条目 | ≥ 60 个仓库，每个含「跑通/失败」记录 |
| 有内容输出 | 发布文章 | ≥ 3 篇（V2EX、掘金、知乎各 1） |
| 有可展示物 | 扩展安装 | 上架后 ≥ 100 周安装（Chrome Web Store 数据） |
| 有证据链 | 公开可复现 | 任何人不看源码也能按 README 10 分钟内跑起来 |

**为什么不是又一个「自己写算法」的仓库**：这一项有第三方尺子——陌生读者用不用、装不装、issue 有没有人提。星不是目标，**真实的采用**是目标。

---

## 3. 两条产品线（方案 1 + 方案 2 的绑定方式）

### 3.1 线 A：`awesome-github-cn`（策展 + 实测清单）

**形态**：一个 GitHub 仓库 `guiguzi502/awesome-github-cn`，内含 `README.md`（总览） + `data/items/*.json`（每仓库一份实测记录） + `site/`（静态站，GitHub Pages 发布）。

**每条实测记录的结构**（模板，`docs/ITEM_TEMPLATE.md`）：

```json
{
  "repo": "owner/name",
  "title_cn": "中文一句话定位",
  "for_who": ["想学前端的", "想自托管的"],
  "needs": { "language": "zh", "offline": true, "gpu": false, "dependencies": "零依赖" },
  "verified": { "date": "2026-12-20", "status": "ran|failed|skipped", "minutes": 12,
                "where": "Windows 11 + Python 3.12", "stuck_at": "npm install 卡在 postinstall" },
  "pitfalls": ["必须先建 venv", "Windows 下路径要用反斜杠"],
  "license": "MIT",
  "license_ok": true,
  "category": "learning|tooling|selfhost|ai|student-project",
  "hot_metric": { "stars": 12345, "pushed_at": "2026-12-01" },
  "sources": ["github", "readme", "own-run"]
}
```

**为什么每条要「实测」**：这是和任何中文清单的差异点——别人列 star，我告诉你「我跑了，12 分钟跑通，卡在这里」。**实测记录是你独有的、别人抄不走的资产。**

### 3.2 线 B：`GitHub 中文伴侣` 扩展

**形态**：Manifest V3 Chrome/Edge 扩展，两个入口：

1. **仓库页侧栏卡**：打开 `github.com/*/*` 时，注入一张可折叠的中文导读卡：
   - 标题（中文定位）
   - 「适合谁」
   - 「5 分钟跑起来」（抽取安装/运行命令，标红不可执行项）
   - 「坑」（来自实测数据）
   - 「许可」（是否可以商用）
   - 「我们的数据来源」+ 一个「反馈/补充」链接
   - 数据来源优先级：① `data/items/*.json` 命中 → 直接渲染；② 未命中 → 走本地摘要器（规则抽取 README 结构）并标注「机器生成，未实测」
2. **清单页**：`awesome-github-cn` 的站内页；扩展不重复写，只做跳转。

**技术约束（必须满足）**：

- **零后端**：MVP 不部署任何服务器。扩展读 `chrome.storage.local` 里的内嵌索引文件（`index.json`，打包进扩展）。
- **不调 GitHub API**：MVP 阶段零 API 调用，避免 rate limit 和 token 泄露。数据更新走「扩展发版时带着新索引」或「用户手动点更新」。
- **不触碰页面原有 DOM**：只 `document.body.appendChild(container)`。
- **可关闭/可卸载**：设置里有关闭开关；不注入任何远程脚本。
- **i18n 只做 zh-CN**，预留 `en` 结构。

**为何用 Manifest V3 而不是 Tampermonkey**：能上 Chrome/Edge 商店，是「被采用」的硬证据；Tampermonkey 只能引流到脚本站。前期开发用 Tampermonkey 脚本调试是允许的，但**交付形态必须是 MV3**。

---

## 4. 里程碑与时间表（总 14 周，到 2027-03-28）

> 约束：2027-12 考研初试。**项目主体必须在 2027-03 底前完成**，4 月起进入外语/822 复习期，项目只做维护。3 月是春假，有整块时间。

| 周 | 日期 | 目标 | 产出物（可验收） |
|---|---|---|---|
| W0 | 2026-12-19~12-21 | 骨架 | 建仓 `github-cn-lab`（私有开发仓）+ 本计划书；`docs/ITEM_TEMPLATE.md` |
| W1 | 12-22~12-28 | 清单 v0 | 20 条实测；`README.md` 初版；发 V2EX 帖子 |
| W2 | 12-29~01-04 | 清单 v0.5 + 数据脚本 | `scripts/verify.py`（对每条实测，跑一遍命令，落盘 `verified`）；增到 35 条 |
| W3 | 01-05~01-11 | 抽取器 | `scripts/extract.py`：从 README 抽标题/安装/运行/许可证/依赖信号 → `index.json` |
| W4 | 01-12~01-18 | 扩展 MVP | `extension/`：manifest + content script + popup，仓库页出现导读卡（数据源=index.json） |
| W5 | 01-19~01-25 | 站点 | `site/`：静态生成（纯 HTML 输出，零 JS 框架），GitHub Pages 上线 |
| W6 | 01-26~02-01 | **验证门 #1** | V2EX/掘金第 2 篇；看 star、UV、issue |
| W7 | 02-02~02-08 | 扩展打磨 | 本地缓存、设置开关、未命中降级、样式适配深/浅色 |
| W8 | 02-09~02-15 | 数据扩量 | 清单到 60 条；`--check-links` 校验；引入「最近更新」字段 |
| W9 | 02-16~02-22 | 打包与提交 | 扩展 zip 提交 Chrome Web Store（审核 1-3 天） |
| W10 | 02-23~03-01 | 反馈闭 | 处理 issue；站点搜索（P4 雏形） |
| W11 | 03-02~03-08 | 文章 | 第 3 篇：写「实测 60 个中文友好仓库后的发现」 |
| W12 | 03-09~03-15 | 复盘 | 指标汇总；决定下一步（扩展深挖 or 搜索 or 停） |
| W13 | 03-16~03-22 | 收尾 | 文档整理；`CHANGELOG.md`；README 定稿 |
| W14 | 03-23~03-28 | 冻结 | 只修 bug；发布 v1.0 标签 |

**硬闸门**：W6 若 stars < 5 且 UV < 100，暂停扩展投入，先做内容（多写文章、多收清单）再回来。**此项不可跳过。**

---

## 5. 技术方案

### 5.1 目录结构

```
F:\ai-lab\projects\github-cn-lab\
├─ README.md                 # 总览 + 快速开始
├─ docs\
│   ├─ PLAN.md               # 本文件的副本
│   ├─ ITEM_TEMPLATE.md      # 实测记录模板与填写规则
│   └─ ARCHITECTURE.md       # 数据流
├─ data\
│   ├─ items\<slug>.json     # 每个仓库一份实测记录
│   └─ index.json            # 聚合索引（生成物，不手改）
├─ scripts\
│   ├─ extract.py            # README 抽取器（规则，零依赖）
│   ├─ verify.py             # 实测执行器（跑命令并记录）
│   ├─ build_index.py        # items → index.json
│   └─ build_site.py         # index.json → site/
├─ extension\
│   ├─ manifest.json         # MV3
│   ├─ content.js            # 注入导读卡
│   ├─ popup.html/js/css     # 设置 + 手动更新
│   ├─ data\index.json       # 打包进扩展的索引（构建时拷贝）
│   └─ icons\
└─ site\
    └─ index.html            # 生成物（GitHub Pages 发布）
```

### 5.2 数据流

```
manual notes ──► data/items/*.json
                       │
             build_index.py  ──► data/index.json
                       │              │
                build_site.py      copy to extension/data/
                       │              │
                   site/         extension 打包
```

**原则**：`data/items/*.json` 是唯一事实来源（single source of truth）。`index.json` 和 `site/` 都是生成物，**进 `.gitignore` 或只作为构建产物提交一次**。手改 `index.json` 视为 bug。

### 5.3 关键实现点与坑

1. **GitHub 页面选择器会变**：不要依赖 `data-testid` 这类脆标记；用「最后手段」定位（`document.querySelector('h1[dir="auto"]')` 等），并给每个选择器写一个 `Fallback chain`（`getTitle()` 里三级 fallback）。**每次 GitHub 改版，只需改 1 个文件 `content.js` 的 `selectors` 常量。**
2. **`chrome.storage.local` 有 10MB 配额**：`index.json` 60 条记录 ≈ 100KB，安全。若到 500 条需拆页。
3. **MV3 的 content script 注入时机**：`document_idle` + 用 `MutationObserver` 处理 SPA 导航（GitHub 现在用 Turbo）。不处理刷新，就会「第一次打开有卡片，点链接跳转后没卡片」。
4. **CSP**：不要内联 `<script>`；卡片用 `innerHTML` 只放你自己构造的字符串（先 escape），或用 `textContent` + `createElement`。
5. **深色模式**：GitHub 有 `data-color-mode`；用 CSS 变量 `var(--fgColor-default)` 等官方 token，别写死颜色。
6. **数据抓取的合规**：只用 GitHub 公开页面，遵守 rate limit；`scripts/extract.py` 用 `urllib` 带 `User-Agent`，失败重试 3 次，**不要并行轰炸**。
7. **实测的诚实性**：`status` 只能是 `ran` / `failed` / `skipped`；`skipped` 必须写明原因（例如「需要 GPU，本机没有」）。**不允许把「看了 README 觉得能跑」写成 `ran`。**

### 5.4 依赖选择

- **Python 3.12+ 标准库优先**（`urllib`、`json`、`html.parser`、`re`），与 `dsp-lab` 同风格，零依赖是本项目的品牌特征。
- 确需第三方时锁版本到 `requirements.txt`（仅 `scripts/` 使用），并在 README 说明。
- 扩展**无 npm 依赖**（纯原生 JS），避免构建链。

---

## 6. 任务书（按周可直接领）

### M0 · 立项（2026-12-19 ~ 12-21）
- [ ] T0.1 建仓 `github-cn-lab`（GitHub 私有，完成后转 public 或在 public 第一版直接上线）
- [ ] T0.2 把 PLANS 目录的 3 份文档拷进 `docs/`
- [ ] T0.3 建 `docs/ITEM_TEMPLATE.md`（已是本计划 §3.1 的 JSON 结构 + 填写说明）

### M1 · 清单 v0（12-22 ~ 12-28）
- [ ] T1.1 手写 20 条 `data/items/*.json`
- [ ] T1.2 写 `README.md`（总览 + 分类 + 「怎么参与」）
- [ ] T1.3 发 V2EX 帖子（标题示例：「我实测了 20 个中文友好的 GitHub 仓库，告诉你哪些真能跑」）
- 验收：20 条 JSON 通过 `build_index.py`；无 `status=ran` 但没填 `minutes`/`where` 的条目。

### M2 · 实测器（12-29 ~ 01-04）
- [ ] T2.1 `scripts/verify.py`：读 item 里声明的 `verify.command`，`subprocess` 执行，记录耗时/退出码/尾 40 行输出
- [ ] T2.2 清单扩到 35 条
- 验收：`verify.py --all` 可重跑；失败条目不崩。

### M3 · 抽取器（01-05 ~ 01-11）
- [ ] T3.1 `scripts/extract.py`：从 GitHub 公开页面/README 抽标题、安装章节、运行命令、License、语言
- [ ] T3.2 生成 `data/index.json`（含 60 条内所有已知字段）
- 验收：对 5 个已知仓库，抽取结果与实测记录一致 ≥ 80%。

### M4 · 扩展 MVP（01-12 ~ 01-18）
- [ ] T4.1 `manifest.json`（MV3，权限最小化：`storage` + `host_permissions: github.com`）
- [ ] T4.2 `content.js`：卡片注入 + MutationObserver + 三档降级（命中/未命中/读取失败）
- [ ] T4.3 `popup`：开关、清缓存、手动更新
- 验收：在 Chrome 开发者模式加载后，访问 3 个仓库页均出现卡片；断网后仍能读缓存。

### M5 · 站点（01-19 ~ 01-25）
- [ ] T5.1 `scripts/build_site.py`：纯 HTML 输出（无框架），分类页 + 详情页
- [ ] T5.2 GitHub Pages 发布（`site/` 或 `gh-pages` 分支）
- 验收：`https://guiguzi502.github.io/awesome-github-cn/` 可访问。

### M6 · 验证门 #1（01-26 ~ 02-01）
- [ ] T6.1 发第二篇文章
- [ ] T6.2 30 分钟记录：star / UV / issue / 评论数 → 记入 `docs/METRICS.md`
- 决策：不达标 → 触发「先内容后功能」退路。

### M7-M8 · 打磨与扩量（02-02 ~ 02-15）
- [ ] T7.1 深色模式适配；T7.2 未命中状态文案
- [ ] T8.1 清单 60 条；T8.2 链接校验

### M9 · 上架（02-16 ~ 02-22）
- [ ] 商店素材（截图 1280×800 至少 3 张、描述中英各一）

### M10-M14 · 收尾（02-23 ~ 03-28）
- [ ] 见时间表各周产出物

---

## 7. 验收标准（Definition of Done）

**阶段验收（每 2 周）**：`data/items/*.json` 通过 JSON Schema 校验；`python scripts/build_index.py` 无 warn；`site/index.html` 可打开；扩展在 Chrome 无报错。

**项目验收（2027-03-28）全部满足即算完成**：

1. `awesome-github-cn` 仓库 README 能让陌生人 10 分钟看懂 + 跑起来。
2. 60+ 条实测记录，且每条 `status`/`minutes`/`where` 三字段完整。
3. 扩展上架 Chrome Web Store（或 Edge Add-ons）并至少有 100 周安装。
4. 30 天内产生 ≥ 5 条有效 issue/PR。
5. 三篇文章发布，其中至少 1 篇被收藏数 > star 数的 2 倍（社区认可信号）。

---

## 8. 风险与退路

| 风险 | 概率 | 应对 |
|---|---|---|
| Chrome 商店审核被拒 | 中 | 先上 Edge Add-ons（审核快）；把扩展做薄，只做只读注入 |
| GitHub 页面改版导致选择器失效 | 高 | 选择器集中在一个常量对象；提供 fallback；watch 仓库官方 changelog |
| 清单没人看 | 中 | W6 退路：先写文章、去 V2EX/掘金找人；把 Star 目标降到 10 |
| 实测需要大量时间 | 中 | `verify.py` 自动化；`skipped` 允许且写明原因 |
| 学业冲突（822 复习） | 高 | 项目 3 月底冻结；4 月起每周只花 ≤2 小时维护 |
| 考研结果影响项目投入 | 不确定 | 3 月底后转维护模式，项目价值已在 |

---

## 9. 指标追踪方式

创建 `docs/METRICS.md`，每周日晚 10 点手动记录一次（仅 4 个字段）：

```
## 2027-01-04
- stars: 12
- 站点 UV（本周）: 240
- issue/PR: 1
- 文章阅读: 800
```

只记录，不解读。四月底做一次解读。

---

## 10. 立即可做的第一步（今天）

1. 在 GitHub 建仓库 `github-cn-lab`（public 或 private 均可）。
2. 在 `F:\ai-lab\projects\github-cn-lab\` 建目录，把 `data/items/` 和 `docs/` 建好。
3. 写第一条实测记录：选 `dsp-lab` 自己对号入座——这是你的第一个「真实条目」，也是你标准测量的基准点。

---

## 附：与已有仓库的关系

| 已有 | 本项目的用法 |
|---|---|
| `dsp-lab` | 第一个实测对象；其「零依赖」风格 = 本项目的脚本风格 |
| `weather-collector` | `scripts/extract.py` 的数据采集思路可复用（`urllib` + 重试 + JSON 落盘） |
| `pattern-lab` / `control-lab` | 作为清单条目候选（算法学习类） |
| `guiguzi502` profile | 关联链接：站点与扩展的「作者」入口 |

## 附：命名备选

若 `github-cn-lab` 撞名或不喜欢，备选：`awesome-github-cn`（已有同名仓库若干，需查重）、`ghzh`、`github-zh-pilot`、`tuoluo`（拓路）。**最终名以建仓前查重为准。**
