# 装扩展 · 手测清单（Windows 版）

> 扩展目录：`F:\ai-lab\projects\github-cn-lab\extension\`

## 1. 加载扩展（Chrome / Edge 都一样）

1. 地址栏打开 `chrome://extensions/`（Edge 是 `edge://extensions/`）
2. 右上角打开「开发者模式」
3. 点「加载已解压的扩展程序」→ 选中 `F:\ai-lab\projects\github-cn-lab\extension`
4. 工具栏出现蓝色「中」图标 → 打开 https://github.com/guiguzi502/dsp-lab（站点看 https://guiguzi502.github.io/github-cn-lab/site/）
   → 仓库页左侧（或顶部）应出现「中文导读」卡片：标题 / 适合谁 / 5 分钟跑起来 / 坑 / 实测记录

## 2. 手测清单（6 条，逐条打勾）

- [ ] 打开已装扩展的页面，访问 `dsp-lab` 页 → 卡片出现，内容为「零依赖 DSP 实验台…」
- [ ] 打开一个未收录仓库（如任意别人的 repo）→ 卡片显示「未收录 + 提交一条实测」
- [ ] 在同一个仓库里点进 issues / pulls → 卡片不重复、不错位（URL 不是 owner/repo 时保留原卡）
- [ ] 切深色模式（GitHub 设置 → Appearance → Dark）→ 卡片配色正常
- [ ] 点扩展图标 → 关闭开关 → 刷新页面 → 卡片消失
- [ ] 点「清空本地缓存」→ 刷新页面 → 卡片重新出现（重新读打包索引）

## 3. 已做的自动化检查（无需手测）

- `python run_tests.py` → 4 tests passed（build_index 校验 + 站点生成）
- `python scripts/smoke_extension.py` → 无头 Edge 加载扩展无报错 + 索引查找命中
- `python scripts/verify.py --all` → 跑实测命令并回填 `verified.*`
