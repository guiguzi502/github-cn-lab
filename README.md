# github-cn-lab

> 给中文开发者的 GitHub 实测清单 + 浏览器扩展。
> 别人列 star，我告诉你**我跑过没有、花了多少分钟、卡在哪**。

## 这是什么

两个东西，共用一个数据底座：

1. **`data/items/*.json`** —— 每个 GitHub 仓库一条实测记录（唯一事实来源）
2. 两样产物：
   - **静态站** `site/`（GitHub Pages）：分类卡片墙 + 每条详情页
   - **Chrome/Edge 扩展** `extension/`：在 GitHub 仓库页侧栏注入一张中文导读卡

```
data/items/*.json  ──build_index.py──▶  data/index.json
                                            ├──build_site.py──▶  site/
                                            └──copy──▶  extension/data/index.json
```

**站点**：https://guiguzi502.github.io/github-cn-lab/site/

**零依赖**：脚本只用 Python 标准库；扩展是原生 JS，没有 npm、没有构建链、没有后端服务器。

## 快速开始

```bash
# 1. 校验并生成索引
python scripts/build_index.py

# 2. 生成静态站（可选）
python scripts/build_site.py

# 3. 装扩展（开发者模式）
#    Chrome：chrome://extensions → 打开「开发者模式」→ 加载已解压的扩展程序 → 选 extension/
```

打开任意 GitHub 仓库页（例如 https://github.com/guiguzi502/dsp-lab ），侧栏会出现「中文导读」卡片。
没收录的仓库显示「未收录 + 提交一条实测」入口。

## 仓库结构

```
data/items/            实测记录（每条一个 JSON，见 docs/ITEM_TEMPLATE.md）
data/index.json        聚合索引（生成物，勿手改）
scripts/
  build_index.py       校验 + 聚合，同步到 extension/data/
  build_site.py        index.json → site/ 纯 HTML 页面
  make_icons.py        用标准库画出扩展图标
  verify.py            实测执行器：跑 item 里声明的命令并回填 verified.*（W2 交付）
  extract.py           README 抽取器（W3 交付）
extension/             Chrome/Edge MV3 扩展（原生 JS）
site/                  静态站（生成物）
docs/                  计划书 / 任务书 / 技术规格 / 条目模板
tests/                 测试
```

## 写一条实测记录（最重要的事）

复制 `docs/ITEM_TEMPLATE.md` 的 JSON 到 `data/items/<slug>.json`，填完跑：

```bash
python scripts/build_index.py
```

三条铁律：

1. **`status` 只能是 `ran` / `failed` / `skipped`**；只看 README 没跑 = `skipped`，不许写成 `ran`。
2. `ran` 或 `failed` 必须填 `minutes`（整数）和 `where`（系统 + 版本）。
3. `failed` 必须在 `stuck_at` 写明卡在哪。

## 扩展做了什么 / 没做什么

- 只读公开信息；不改 GitHub 原有 DOM，只 `insertBefore` 一个 `<aside>`。
- 权限只要 `storage` + `https://github.com/*`；不碰 cookie，不打数据上报，不调任何外部 API。
- 数据全部离线：读打包的 `extension/data/index.json`，缓存进 `chrome.storage.local`。

## 路线

14 周计划见 `docs/PLAN.md`，按周任务见 `docs/TASK.md`，技术细节见 `docs/SPEC.md`。
关键时间点：2027-02-01 验证门（star/UV 不达标就先补内容），2027-03-28 冻结。

## 许可

MIT
