# 关键脚本参考

`AGENTS.md` §7 只列脚本名；这里放完整参数与行为。脚本都在 `scripts/` 下，从仓库根目录跑。

> 需要 numpy/matplotlib 的分析脚本：若当前 `python3` 缺这些包，用 `uv run --with numpy --with matplotlib python3 ...` 跑。

| 脚本 | 用途 |
|---|---|
| `scripts/precheck_and_open.sh` | 机器质检 + 打开作者工作区（第一轮 `--skip-voice` 不管原声；`--no-open` 终检；`--published` 发布后回拉模式；含 `raw.md` md5 与 `my annotation` 残留门禁） |
| `scripts/quality_check.py` | 质量门禁通用版；每篇定制项（原声/承重数字/术语/内链/豁免/`raw_md5`）外置到 `content/<篇>/quality_check.json`；`--published` 跳过成稿期门禁只查发布不变量；annotation 残留与 raw.md 漂移始终 FAIL |
| `scripts/new-grill-draft-topic.sh` | 主流程建话题目录（**目录名 = 计划发布日**）+ 登记台账（`drafting`）+ 设 `scheduled_publish` |
| `scripts/new-handwritten-topic.sh` | 手写稿分支建稿目录 |
| `scripts/open_in_vscode.sh` | 打开 content-gen 工作区 + 指定 markdown + MPE 自动预览 |
| `scripts/raw_stage.py` | 主流程 `raw.md` 冻结：`snapshot`（draft.md → raw.md + 写 `raw_md5`）/ `verify`（md5 未漂移） |
| `scripts/annotations.py` | 作者 `<!-- my annotation -->` 解析：`list`（位置 + 指令 + 上下文）/ `check`（终检清零） |
| `scripts/schedule.py` | 排期台账唯一入口（主源 `schedule/*.json` + `schema.json`）：`summary`/`list`/`get <slug>` 查询，`add`/`set --status ...` 登记与状态回填，`validate` 校验；`draft-status.yaml` 是生成视图勿手改 |
| `scripts/check_cover.py` | 封面 21:9 / 文字块高 / 每行字高门禁 |
| `scripts/hot_articles.py` | 尾部热门文章生成（`--self-check` 验榜单漂移） |
| `scripts/make_cover.py` | 封面叠字通用版；封面文字外置到 `content/<篇>/cover_spec.json`，产物 `00-cover.png` + `cover_meta.json` |
| `scripts/yairouter_img.py` | AI 配图（默认后端 yairouter） |
| `scripts/tietu_infographic.py` | 贴图归档 + infographic |
| `scripts/burn_shipinhao.py` | 视频号字幕烧录（禁手拼 ffmpeg） |
| `scripts/wechat_audit_log.py` | 审计台账读写（`docs/wechat-data-audit-log.json`） |
| `scripts/verify_published_urls.py` | 已发布 URL 全量或单篇核验 |
| `scripts/style_profile.py` | 作者风格基准（AI 味审查用） |
| `scripts/ai_flavor_gate.py` | AI 味机械门禁 |
| `scripts/latest_cn_models.py` | 现查各家国产模型最新公开权重：按官方 HF 组织 `createdAt` 倒序 + `config.json` 输出表（`--json` / `--org` / `--all-candidates`）；模型时效流程入口，详规 `docs/theory-practice.md` |
