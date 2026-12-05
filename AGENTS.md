# AGENTS.md — 项目级 Agent 配置

本文件只放**硬红线 + 任务路由表**，每次请求全量加载，每 KB 都计费。详细规则、历史数据、示例模板一律现查 `docs/` 对应文件；**禁止把细节抄回本文件**。

## 0. 任务路由表（动手前先定位）

| 要做什么 | 必读 |
|---|---|
| 新文章选题/大纲（主流程：grill → AI 起草 → 作者改 raw.md → annotation 微调 → 存草稿）。**选题固定动作：先读 `_INDEX.md` 笔记池 + `文章时间线.md` 已发布清单求差集**，规则见 `docs/note-material-source.md` §〇 | **先读 `.agents/skills/grill-draft-to-wechat/SKILL.md`**；选题/大纲细则 `docs/writing-flow.md` + `.agents/skills/grill-me/SKILL.md` + `docs/viral-article-playbook.md`（调研 lane：**Paseo 派 `调研`**（`codebuddy-code/hy4flash`，只读摸复用 `免费`），提示词模板见 `.agents/agents/article-researcher.md`；`content-matrix.md`/`note-material-source.md` 归它读，main 按 brief 指向按需取） |
| 作者扔素材直出 | `.agents/skills/raw-material-to-wechat-draft/SKILL.md` |
| 作者手写 draft.md 直出（建稿+静默等「好了」+润色/查事实/补公式/配图/事实裁决/质检/封面/存草稿） | `.agents/skills/handwritten-draft-to-wechat/SKILL.md`（建稿：`scripts/new-handwritten-topic.sh`） |
| 写 `draft.md` / `weixin.md` 初版（各分支通用） | **走 Paseo 派发**（`mcp__paseo__create_agent`，先 `list_profiles` 读 notes 再选档）：文件 agent 定义只是提示词模板，profile 才是运行档；**Gemini**（`pi/google/gemini-4-hydrogen`）正文润色、**调研**（`codebuddy-code/hy4flash`）选题调研、**文字工作者**（`codebuddy-code/mimo-v2.6-pro`）复审与润色、**CMD** 评审挑错（仅 Asia/Shanghai 00-09/12-14/18-24，先跑 `~/.local/bin/cmd-window-check`）、**免费**（`opencode/hy4-flash-free`）只读调查。材料**全内联进 initialPrompt**（零工具 lane 读不到文件），回传代码块，main 落盘；main 复核 + 替换热门文章占位行 + 补 `quality_check.json`，分支细则见对应 skill（主流程：`grill-draft` / `grill-raw`） |
| 主流程 raw.md 冻结 / annotation 微调 | `scripts/raw_stage.py`（snapshot/verify）+ `scripts/annotations.py`（list/check）+ `scripts/open_in_vscode.sh`；阶段细则见 `.agents/skills/grill-draft-to-wechat/SKILL.md` |
| weixin.md 初版 AI 味审查/改写（循环至收敛；**旧自动成稿/手写/素材分支用，主流程 grill-draft 不跑**） | `docs/ai-flavor-review.md`：4 个并行只读 lane（`ai-flavor-structure`/`ai-flavor-lexicon`/`ai-flavor-rhythm`/`ai-flavor-language`）+ `ai-flavor-rewriter` 自动改写 + `scripts/style_profile.py` 作者风格基准 + `scripts/ai_flavor_gate.py` 机械门禁；**orchestrator 只协调，禁自己改正文** |
| 起标题/封面字 | `docs/article-title-seo.md` |
| 配图/封面 | `docs/image-generation.md` |
| 贴图（图文消息） | `docs/tietu-viral-playbook.md` + `docs/tietu-infographic-flow.md` |
| 成稿质量核查 | 派命名 agent `article-reviewer`（`.agents/agents/article-reviewer.md`）+ `docs/article-quality-check.md`（主流程 annotation 应用后需再复审一次） |
| 发布前最终检查 | `docs/pre-publish-final-check.md` |
| 存草稿箱/发布 | `.agents/skills/baoyu-post-to-wechat/SKILL.md`（grace + blue） |
| 知乎 | `.agents/skills/post-zhihu/SKILL.md` + `docs/zhihu-promotion.md` |
| 小红书 | `docs/xiaohongshu-strategy.md` + `docs/xiaohongshu-copy.md` |
| 视频号 | `.agents/skills/manim-article-video/SKILL.md` 或 `gemini-video-to-shipinhao/SKILL.md` |
| 数据复盘/审计 | `.agents/skills/wechat-data-audit/SKILL.md` + `docs/wechat-data-insights.md` |
| 运营策略/排期 | `docs/wechat-ops.md` |
| 查排期/登记状态/回填 URL | `scripts/schedule.py`（`summary`/`list`/`get`/`set`；主源 `schedule/*.json` + `schema.json`；`draft-status.yaml` 是生成视图，勿手改） |
| 数学公式 | `docs/math-latex.md` |

## 1. 写作流程硬门禁

- 起草大纲前**必须先调 grill-me skill** 与作者讨论；禁止 AI 单方面生成 `.grill/<slug>.md`
- **主流程（2026-12-05 起）**：grill → 派 `weixin-writer`（`grill-draft`）起草 `draft.md` → 作者 VS Code 改稿 → `scripts/raw_stage.py snapshot` 冻结 `raw.md`（正文 <500 字驳回；已存在禁覆盖；`raw_md5` 写入 `quality_check.json`）→ 派 `weixin-writer`（`grill-raw`）基于 raw.md 出 `weixin.md`（raw.md 逐字保留，AI 新增正文段落默认禁止，仅开头钩子一句/公式图前后一句人话/硬断点一句三种例外）→ 事实核查（疑点交作者裁决）→ 公式/配图/封面 → `article-reviewer` → 第一轮全量质检 → 打开 VS Code 让作者插 `<!-- my annotation: ... -->` → `scripts/annotations.py list` 逐条应用并删注释 → annotation 后复审 + `annotations.py check` 清零 + `raw_stage.py verify` + `precheck_and_open.sh --no-open` 终检 → 存草稿箱。`slots` 从 `raw.md` 抽。**本分支不跑 AI 味自动改写循环**：raw.md 是作者改过的稿，风格/AI 味由作者在 annotation 轮人工处理；reviewer 标出的 AI 味问题只记录、不自动改写。
- **旧自动成稿原声槽**（仅存量文章）：大纲末尾列槽（进稿 ≥5），作者在 VS Code 填 `【作者填入】`；原声门禁在发布前终检把关。新稿不走此口径，详见 `docs/writing-flow.md`「旧自动成稿口径」。
- 成稿必派 subagent：主流程 `draft.md` 初版（`grill-draft`）和 `weixin.md` 初版（`grill-raw`）一律由命名 agent **`weixin-writer`** 生成（Gemini Web auto / thinking medium，**零工具：材料全部内联进 task，agent 只回文本、不碰文件**），main agent 禁自己从零写正文；回传后 main 把代码块全文落盘、跑 `scripts/hot_articles.py --md --cited` 替换 `<!-- HOT_ARTICLES -->` 占位行，再复核 frontmatter/篇幅/占位符/图片名，补 `quality_check.json`；**旧自动成稿/手写/素材分支随后必须跑 AI 味并行审查+自动改写循环**（`docs/ai-flavor-review.md`：4 lane 并行审结构/词汇/节奏/表达 → `ai-flavor-rewriter` 改写 → 机械门禁，循环至收敛或 3 轮上限；orchestrator 只协调派发汇总，禁自己写改正文），收敛后才派 `article-reviewer`；**主流程 grill-draft 不跑此循环**，风格由作者 annotation 轮人工处理
- 排版硬规则：① 原声句禁加 ★ 前缀、禁套 blockquote，按正文段落直排；② 正文第一段禁标题开场（禁 `##` 起首、禁把标题抄成第一行）；③ **正文禁日式上下中括号**（U+300C/U+300D），引用强调一律用中文双引号 `“”`——这不是规范汉语（2026-12-05 作者口径，详规 `docs/article-quality-check.md` 12 节）
- 正文 **~2000 字**（含尾部 ≤2500），紧凑优先不拉长
- 动笔前必读爆款经验 `docs/viral-article-playbook.md`，标题/开头/结构逐项对照

→ 详规：`docs/writing-flow.md`

## 2. 封面与配图红线

- 封面文字**必须脚本叠加**：AI 只出无字底图（prompt 写明 no text；**严肃但鲜艳**：主题严肃、对比强、颜色敢用（明确撞色，色相跨度 ≥100°），可一点俏皮不花哨；禁花卉/节日/人群堆砌、禁彩虹糖果色——2026-12-06 作者改口径（原「浅色中性底+低饱和」已废），详规 `docs/image-generation.md`）→ `make_cover.py` 裁 21:9 + PIL 叠金色发光字（Noto Sans CJK Bold）；**禁止 AI 生图直写中文**；封面文字总字数 **≤20**（2026-12-06 作者改口径，原 ≤12）且**主谓完整**（禁缺主语的顺口溜碎片，两行连起来要读得成一句通顺的话）
- 每篇必跑 `scripts/check_cover.py`（21:9 + 文字块高 ≤25% + 每行字高 ≥8% 防裁切；`precheck_and_open.sh` 自动调用）；验收必须放大文字区逐字看底部笔画——PIL 画布高度 ≥ 字体 ascent+descent，否则每字底部被静裁
- 默认后端 yairouter / `gpt-image-2.5-sunburst`（快速用 flare）；上游忽略 size 参数以实际返回为准；prompt 内文字/数字/年份须与正文一致；AI 概念图禁承载数字
- 缺 API Key 先 `source ~/.bash_env` 再重试，禁止未找 key 就换后端

→ 详规（含叠字脚本画布陷阱、降级链）：`docs/image-generation.md`

## 3. 发布硬门禁（顺序不可乱；只存草稿箱，禁止直接发布）

`weixin.md` 写完先后台派命名 agent **`article-reviewer`**，main agent 按回传 findings 修完再进下列门禁。

**主流程（grill-draft）**：第一轮**全量**机器质检（不带 `--skip-voice`）→ `scripts/open_in_vscode.sh` 打开 VS Code + 预览等作者插 `<!-- my annotation -->` → `scripts/annotations.py list` 逐条应用并删注释 → annotation 后复审 + `scripts/annotations.py check` 清零 + `scripts/raw_stage.py verify` + `precheck_and_open.sh --no-open` 终检 → 存箱。

**旧自动成稿/手写/素材分支**：

1. **第一轮机器质检**：旧自动成稿 `bash scripts/precheck_and_open.sh content/<日期>-<slug> --skip-voice`（`--skip-voice`=不管原声，作者正在 VS Code 填）；手写/素材分支无占位符，不带 `--skip-voice`
2. **VS Code 等作者改**（自动打开 content-gen 工作区定位 weixin.md），AI 停在这里等
3. **终检** `--no-open`（全量含原声门禁：≥5 逐字在场 + 占位符清零；终检前 AI 把 outline 已填原声同步进 quality_check.json 的 slots）；FAIL 若由作者改稿产生，作者拍板，AI 禁擅自改回
4. **才存草稿箱**：`baoyu-post-to-wechat`（grace + blue，remote-api）
- 成稿后必须过 `docs/article-quality-check.md` 全清单（19 项 + 发布后回拉第 20 项 `--published`）
- 封面 `00-cover.png` 必须存在；图片与 `weixin.md` 同级、**无 `images/` 前缀**；目录名 = 发布日期（变更即重命名目录）
- 发布入口必须交 `weixin.md` 走 mdnice 管线，**禁止预渲染 HTML 再发布**；主题双线固定 grace+blue（`.baoyu-skills` 两处 EXTEND.md），改主题两处同改
- 发布后第一时间把微信 URL 写进 frontmatter `wechatUrl`

→ 9 项最终检查清单：`docs/pre-publish-final-check.md`；图片路径事故根因：`docs/wechat-image-path.md`

## 4. 内容红线

- 衍生内容（小红书卡片/文案等）**必须以 `weixin.md` 为准**，禁参照 draft.md；weixin.md 不存在则暂停生成
- 价格/版本号/参数规模**必须实时搜索验证**，标题数字与正文一致；⚠️ DeepSeek V4 Pro 发布于 **2026 年 4 月**，禁写 2025
- 人物禁独立成篇：只能作嵌入技术文的钩子（≤10% 篇幅），标题禁人名开头
- 理论须挂最新国产模型（优先级 DeepSeek-V4 > GLM-5.2 > Kimi K2.6 > Qwen3，引 HF config.json），标注来源
- 文章间导航链接**必须微信 URL**（`https://mp.weixin.qq.com/s/...`），禁相对路径；未发布用 `（待发布）` 标注，发布后补 URL
- 尾部：**不放合集导航、不放下一篇预告**（2026-11-07 废止，合集聚合改由后台勾选）；「🔥 热门文章」必须 `scripts/hot_articles.py --md --cited <本文weixin.md>` 生成（禁手写）——`weixin-writer` 零工具跑不了脚本，只在稿里留占位行 `<!-- HOT_ARTICLES -->`，**main agent 收稿落盘后必须立即用脚本输出整块替换**；行间不留空行、行尾两空格，发布前跑 `--self-check`；正例模板见 `docs/pre-publish-final-check.md` 6c 节
- 文末 3-5 个话题标签（系列 + 主题 + `#数解AI`）
- 数学公式用 LaTeX：独立 `$$...$$`，内联 `$...$`
- 贴图标题/封面定稿前必读 `docs/tietu-viral-playbook.md`：品牌词/事件词前置 + 情绪立场 + 利益钩子至少中两个，封面大字 = 标题核心句，禁谜语，热点当天/次日发 + 开群发
- 小红书：文案写独立 `copy.txt`（纯文本 ≤1000 字、末尾话题标签），禁嵌入 cards.json；卡片 ≤6 张
- 知乎：不支持 Markdown，输出 `.md` + `.html` 两份；公式 Unicode；须有独立价值 + ≥3 处公众号引流钩子

## 5. 素材源与 vault 纪律

- 作者 Obsidian 笔记是**一等素材源**：主 vault `~/vaults/papers`（先读 `AI-Chats/_INDEX.md` 一屏扫题）；旧 vault 在未挂载 NTFS，只读挂载用完卸掉
- 三类内容分清：一手事实（带 arXiv ID/issue 号，仍要开原文复核）/ 作者原生观点（`我的判断` 等，**逐字保留禁改写**）/ AI 归纳（只当线索，进稿重写）
- ⚠️ vault 属作者私人资料：**禁止把原文搬进 `content/` 或提交**；`学习/未命名.md` 含明文 API 密钥，禁止读取/引用
- 贴图归档走 `scripts/tietu_infographic.py`，产物统一放 `content/<日期>-tietu/<标题>/`，禁放项目外目录

→ 详规：`docs/note-material-source.md`、`docs/tietu-infographic-flow.md`

## 6. 数据与运营口径

- 数字事实源：`docs/wechat-data-audit-log.json`（结构见同名 `.schema.json`，操作 `scripts/wechat_audit_log.py`）、`docs/wechat-daily-sources-log.json`、`docs/shipinhao-data-log.json`（视频号独立）
- **每轮审计结论与历史摘要不在本文件** → 现查 `docs/wechat-data-insights.md`（按 0xx 节定位）；该文件只留被其他文档引用的近期轮次（0ae~0am、0q.7），**2026-07~09 的逐轮明细已归档**到 `docs/archive/wechat-data-insights-2026Q3.md`
- 发布节奏：每 2 天 1 篇，固定 **20:00**（2026-11-15 作者改档，此前每天 1 篇 22:00；恢复期可断更，合格才发优先于节奏）
- 恢复期规则、双轨框架、文章级 KPI（T+7 阅读 150–300 / 分享率 ≥10%）→ `docs/wechat-ops.md`
- 标题/台账/frontmatter 一律以后台 `msg_title` 为准；`scripts/verify_published_urls.py` 可全量或单篇核验
- ⚠️ 后台「发表记录」只收录群发记录，未群发已发布文章不在其中，不能当「全量已发布」校验源
- 菜单：「热门文章」≤5 篇手动管理，「全部合集」永久不变 → `docs/wechat-menu.md`

## 7. 关键脚本速查

| 脚本 | 用途 |
|---|---|
| `scripts/precheck_and_open.sh` | 机器质检 + 打开作者工作区（第一轮 `--skip-voice` 不管原声；`--no-open` 终检；`--published` 发布后回拉模式；含 `raw.md` md5 与 `my annotation` 残留门禁） |
| `scripts/quality_check.py` | 质量门禁通用版；每篇定制项（原声/承重数字/术语/内链/豁免/`raw_md5`）外置到 `content/<篇>/quality_check.json`；`--published` 跳过成稿期门禁只查发布不变量；annotation 残留与 raw.md 漂移始终 FAIL |
| `scripts/new-grill-draft-topic.sh` | 主流程建话题目录（**目录名 = 计划发布日**）+ 登记台账（`drafting`）+ 设 `scheduled_publish` |
| `scripts/open_in_vscode.sh` | 打开 content-gen 工作区 + 指定 markdown + MPE 自动预览 |
| `scripts/raw_stage.py` | 主流程 `raw.md` 冻结：`snapshot`（draft.md → raw.md + 写 `raw_md5`）/ `verify`（md5 未漂移） |
| `scripts/annotations.py` | 作者 `<!-- my annotation -->` 解析：`list`（位置 + 指令 + 上下文）/ `check`（终检清零） |
| `scripts/schedule.py` | 排期台账唯一入口（主源 `schedule/*.json` + `schema.json`）：`summary`/`list`/`get <slug>` 查询，`add`/`set --status ...` 登记与状态回填，`validate` 校验；`draft-status.yaml` 是生成视图勿手改 |
| `scripts/check_cover.py` | 封面 21:9 / 文字块高 / 每行字高门禁 |
| `scripts/hot_articles.py` | 尾部热门文章生成（`--self-check` 验榜单漂移） |
| `scripts/make_cover.py` | 封面叠字通用版；封面文字外置到 `content/<篇>/cover_spec.json`，产物 `00-cover.png` + `cover_meta.json` |
| `scripts/yairouter_img.py` | AI 配图 |
| `scripts/tietu_infographic.py` | 贴图归档 + infographic |
| `scripts/burn_shipinhao.py` | 视频号字幕烧录（禁手拼 ffmpeg） |
| `scripts/wechat_audit_log.py` | 审计台账读写 |

---

*2026-11-07 重构：原 40KB 混合索引/规则/审计历史的版本已拆分——详情进 `docs/` 各专题文件，审计历史移至 `docs/wechat-data-insights.md`，尾部正例模板移至 `docs/pre-publish-final-check.md` 6c 节。改动前完整版见 git 历史。*
