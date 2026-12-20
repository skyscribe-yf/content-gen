# AGENTS.md — 项目级 Agent 配置

本文件 = **硬红线 + 任务路由表**，每次请求全量加载（目标 **≤9K 字**，超了即写错地方）。细则/历史数据/模板现查 `docs/` 对应文件；**禁抄细节回本文件**。找不到→先看 `docs/` 索引，别猜路径。

## 0. 任务路由表（动手前先定位）

| 要做什么 | 必读 |
|---|---|
| 新文章选题/大纲（主流程 `grill-draft`）。**选题固定动作：先读 `_INDEX.md` 笔记池 + `文章时间线.md` 已发布清单求差集**，规则见 `docs/note-material-source.md` §〇 | **先读 `.agents/skills/grill-draft-to-wechat/SKILL.md`**；选题/大纲细则 `docs/writing-flow.md` + `.agents/skills/grill-me/SKILL.md` + `docs/viral-article-playbook.md`（调研 lane：Paseo 派 `调研`（`codebuddy-code/hy4flash`，只读摸复用 `免费`），提示词模板见 `.agents/agents/article-researcher.md`；`content-matrix.md`/`note-material-source.md` 归它读，main 按 brief 指向按需取） |
| 作者扔素材直出 | `.agents/skills/raw-material-to-wechat-draft/SKILL.md` |
| 作者手写 draft.md 直出 | `.agents/skills/handwritten-draft-to-wechat/SKILL.md`（建稿 `scripts/new-handwritten-topic.sh`） |
| 写 `draft.md` / `weixin.md` 初版 | 走 Paseo 派发（`mcp__paseo__create_agent`），档位见下表；**agent 定义只是提示词模板，profile 才是运行档** |
| 主流程 raw.md 冻结 / annotation 微调 | `scripts/raw_stage.py`（snapshot/verify）+ `scripts/annotations.py`（list/check）+ `scripts/open_in_vscode.sh`；阶段细则见 `grill-draft-to-wechat` skill |
| weixin.md 初版 AI 味审查/改写（**旧自动成稿/手写/素材分支用，主流程不跑**） | `docs/ai-flavor-review.md`：4 只读 lane（`ai-flavor-structure`/`ai-flavor-lexicon`/`ai-flavor-rhythm`/`ai-flavor-language`）+ `ai-flavor-rewriter` 改写 + `scripts/style_profile.py` + `scripts/ai_flavor_gate.py`；**orchestrator 只协调，禁自己改正文** |
| 起标题/封面字 | `docs/article-title-seo.md` |
| 配图/封面 | `docs/image-generation.md` |
| 贴图（图文消息） | `docs/tietu-viral-playbook.md` + `docs/tietu-infographic-flow.md` |
| 成稿质量核查 | 派命名 agent `article-reviewer`（`.agents/agents/article-reviewer.md`）+ `docs/article-quality-check.md`（主流程 annotation 应用后需再复审一次） |
| 发布前最终检查 | `docs/pre-publish-final-check.md` |
| 存草稿箱/发布 | `.agents/skills/baoyu-post-to-wechat/SKILL.md`（grace + blue） |
| 知乎 | `.agents/skills/post-zhihu/SKILL.md` + `docs/zhihu-promotion.md` |
| 小红书 | `docs/xiaohongshu-strategy.md` + `docs/xiaohongshu-copy.md` |
| 视频号 | `.agents/skills/manim-article-video/SKILL.md` 或 `.agents/skills/gemini-video-to-shipinhao/SKILL.md` |
| 数据复盘/审计 | `.agents/skills/wechat-data-audit/SKILL.md` + `docs/wechat-data-insights.md` |
| 运营策略/排期 | `docs/wechat-ops.md` |
| 查排期/登记状态/回填 URL | `scripts/schedule.py`（`summary`/`list`/`get`/`set`；主源 `schedule/*.json` + `schema.json`；`draft-status.yaml` 是生成视图，勿手改） |
| 数学公式 | `docs/math-latex.md` |

**Paseo 派发档位**（先 `paseo_list_profiles` 读 notes 再选）：正文润色 `Gemini`（`pi/google/gemini-4-hydrogen`）｜选题调研 `调研`（`codebuddy-code/hy4flash`）｜复审与润色 `文字工作者`（`codebuddy-code/mimo-v2.6-pro`）｜评审挑错 `CMD`（仅 Asia/Shanghai 00-09/12-14/18-24，先跑 `~/.local/bin/cmd-window-check`）｜只读调查 `免费`（`opencode/hy4-flash-free`）。**材料全内联进 initialPrompt**（零工具 lane 读不到文件），回传代码块、main 落盘。

**Paseo 会话禁内置 `subagent`/`agent`；命名 agent 走 `mcp__paseo__create_agent`。**

## 1. 写作流程硬门禁

- 起草大纲前**必须先调 grill-me skill** 与作者讨论；禁止 AI 单方面生成 `.grill/<slug>.md`。**无人值守例外**：仅 `公众号草稿撰写` 定时任务可跳过 grill-me，直接产 `.grill/<slug>.md` + outline/draft，标 `待人工处理`；不得进 raw/weixin/发布。
- **主流程 `grill-draft`**（全链路 `docs/writing-flow.md`）。不可省的硬门禁：
  - `raw_stage.py snapshot` 冻结：正文 <500 字驳回、`raw.md` 已存在禁覆盖、`raw_md5` 写进 `quality_check.json`
  - `grill-raw` 出稿期 **`raw.md` 逐字保留**，AI 新增正文段落默认禁止；只有三种例外——开头钩子一句、公式图前后一句人话、硬断点一句
  - `slots` 从 `raw.md` 抽
  - **本分支不跑 AI 味自动改写循环**：风格由作者在 annotation 轮人工处理；reviewer 标出的 AI 味问题只记录、不改写
- **旧自动成稿原声槽**（仅存量文章）：大纲末尾列槽（进稿 ≥5），作者 VS Code 填 `【作者填入】`；完整口径见 `docs/writing-flow.md`「旧自动成稿口径」，新稿不走此口径
- 成稿必派命名 agent **`weixin-writer`**：`draft.md`（`grill-draft`）与 `weixin.md`（`grill-raw`）初版一律由它生成（Gemini Web auto / thinking medium，**零工具：材料全部内联进 task，agent 只回文本、不碰文件**），main 禁自己从零写正文。回传后 main 落盘 → 立即 `scripts/hot_articles.py --md --cited` 替换 `<!-- HOT_ARTICLES -->` 占位行 → 复核 frontmatter/篇幅/占位符/图片名 → 补 `quality_check.json`
- 旧自动成稿/手写/素材分支随后**必须跑 AI 味并行审查+改写循环**（`docs/ai-flavor-review.md`：4 lane 审结构/词汇/节奏/表达 → `ai-flavor-rewriter` 改写 → 机械门禁，收敛或 3 轮上限；orchestrator 只派发汇总，禁自己写改正文），收敛后才派 `article-reviewer`
- 排版硬规则：① 原声句禁加 ★ 前缀、禁套 blockquote，按正文段落直排；② 正文第一段禁标题开场（禁 `##` 起首、禁把标题抄成第一行）；③ **正文禁日式上下中括号**（U+300C/U+300D），引用强调一律用中文双引号 `“”`——这不是规范汉语（详规 `docs/article-quality-check.md` 12 节）
- 正文 **~2000 字**（含尾部 ≤2500），紧凑优先不拉长；`grill-draft` 首版 `draft.md` 例外——术语/机制/公式/实验设置宁详勿略，不按 2000 字硬砍，`weixin.md` 仍按本口径
- 动笔前必读爆款经验 `docs/viral-article-playbook.md`，标题/开头/结构逐项对照

## 2. 封面与配图红线

- 封面文字**必须脚本叠加**：AI 只出无字底图（prompt 写明 no text；`make_cover.py` 裁 21:9 + PIL 叠金色发光字）；**禁止 AI 生图直写中文**
- 底图风格**严肃但鲜艳**：主题严肃、对比强、颜色敢用（明确撞色，色相跨度 ≥100°），可一点俏皮不花哨；禁花卉/节日/人群堆砌、禁彩虹糖果色
- 封面文字总字数 **≤20** 且**主谓完整**：两行连起来要读得成一句通顺的话，禁缺主语的顺口溜碎片（原 ≤12 口径已废）
- 每篇必跑 `scripts/check_cover.py`（21:9 + 文字块高 ≤25% + 每行字高 ≥8% 防裁切；`precheck_and_open.sh` 自动调用）；验收必须放大文字区逐字看底部笔画
- 默认后端 yairouter / `gpt-image-2.5-sunburst`（快速用 flare）；上游忽略 size 参数，以实际返回为准；prompt 内文字/数字/年份须与正文一致；AI 概念图禁承载数字
- 缺 API Key 先 `source ~/.bash_env` 再重试，禁止未找 key 就换后端

→ 详规（叠字画布陷阱、降级链）：`docs/image-generation.md`

## 3. 发布硬门禁（顺序不可乱；**只存草稿箱，禁止直接发布**）

`weixin.md` 写完先派命名 agent **`article-reviewer`**，main 按回传 findings 修完再进下列门禁。

**主流程（grill-draft）**：全量机器质检（不带 `--skip-voice`）→ `scripts/open_in_vscode.sh` 等作者插 `<!-- my annotation -->` → `scripts/annotations.py list` 逐条应用并删注释 → annotation 后复审 + `annotations.py check` 清零 + `raw_stage.py verify` + `precheck_and_open.sh --no-open` 终检 → 存箱。

**旧自动成稿/手写/素材分支**：

1. 第一轮质检：旧自动成稿 `bash scripts/precheck_and_open.sh content/<日期>-<slug> --skip-voice`（`--skip-voice` = 不管原声，作者正在填）；手写/素材分支无占位符，不带 `--skip-voice`
2. `scripts/open_in_vscode.sh` 打开工作区等作者改，AI 停在这里等
3. 终检 `--no-open`（全量含原声门禁：≥5 逐字在场 + 占位符清零；终检前把 outline 已填原声同步进 `quality_check.json` 的 `slots`）；FAIL 若由作者改稿产生，作者拍板，AI 禁擅自改回
4. 才存草稿箱：`baoyu-post-to-wechat`（grace + blue，remote-api）

- 成稿后必须过 `docs/article-quality-check.md` 全清单（19 项 + 发布后回拉第 20 项 `--published`）
- 封面 `00-cover.png` 必须存在；图片与 `weixin.md` 同级、**无 `images/` 前缀**；目录名 = 发布日期（变更即重命名目录）
- 发布入口必须交 `weixin.md` 走 mdnice 管线，**禁止预渲染 HTML 再发布**；主题双线固定 grace+blue（`.baoyu-skills` 两处 EXTEND.md，改主题两处同改）
- 发布后第一时间把微信 URL 写进 frontmatter `wechatUrl`；并把后台正文改动**逐段回拉覆盖本地 `weixin.md`**（后台为准；见 pre-publish-final-check §12）

→ 9 项最终检查清单：`docs/pre-publish-final-check.md`；图片路径事故根因：`docs/wechat-image-path.md`

## 4. 内容红线

- 衍生内容（小红书卡片/文案等）**必须以 `weixin.md` 为准**，禁参照 draft.md；weixin.md 不存在则暂停生成
- 价格/版本号/参数规模**必须实时搜索验证**，标题数字与正文一致；发布日期以官方仓库/公告为准，不写旧年份、不复用旧文日期
- 人物禁独立成篇：只能作嵌入技术文的钩子（≤10% 篇幅），标题禁人名开头
- 理论须挂**撰稿时**最新国产模型：不写死型号名单，按 `docs/theory-practice.md` 的模型时效流程现查官方 HF 最新权重与 `config.json`（记录模型名 + 仓库 + 检索日期），标注来源；旧 brief / 已发文章 / vault / 同批论文里的型号一律禁止直接复用
- 文章间导航链接**必须微信 URL**（`https://mp.weixin.qq.com/s/...`），禁相对路径；未发布用 `（待发布）` 标注，发布后补 URL
- 尾部：**不放合集导航、不放下一篇预告**（2026-11-07 废止，合集聚合改由后台勾选）；「🔥 热门文章」必须 `scripts/hot_articles.py --md --cited <本文weixin.md>` 生成（禁手写）——`weixin-writer` 零工具跑不了脚本，只在稿里留占位行 `<!-- HOT_ARTICLES -->`，**main 收稿落盘后立即整块替换**；行间不留空行、行尾两空格，发布前跑 `--self-check`；正例见 `docs/pre-publish-final-check.md` 6c 节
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
- **每轮审计结论与历史摘要不在本文件** → 现查 `docs/wechat-data-insights.md`（按 0xx 节定位）；2026-07~09 逐轮明细已归档到 `docs/archive/wechat-data-insights-2026Q3.md`
- 发布节奏：每 2 天 1 篇，固定 **20:00**（恢复期可断更，合格才发优先于节奏）
- 恢复期规则、双轨框架、文章级 KPI（T+7 阅读 150–300 / 分享率 ≥10%）→ `docs/wechat-ops.md`
- 标题/台账/frontmatter 一律以后台 `msg_title` 为准；`scripts/verify_published_urls.py` 可全量或单篇核验
- ⚠️ 后台「发表记录」只收录群发记录，未群发已发布文章不在其中，不能当「全量已发布」校验源
- 菜单：「热门文章」≤5 篇手动管理，「全部合集」永久不变 → `docs/wechat-menu.md`

## 7. 关键脚本

常用（改脚本前先看这个，别凭记忆拼参数）：

`scripts/new-grill-draft-topic.sh`（建话题目录，**目录名 = 计划发布日**）· `scripts/precheck_and_open.sh`（质检 + 开稿；`--skip-voice` / `--no-open` / `--published`）· `scripts/quality_check.py` · `scripts/raw_stage.py snapshot\|verify` · `scripts/annotations.py list\|check` · `scripts/schedule.py` · `scripts/hot_articles.py --cited` · `scripts/check_cover.py` · `scripts/make_cover.py` · `scripts/yairouter_img.py` · `scripts/tietu_infographic.py` · `scripts/burn_shipinhao.py`（禁手拼 ffmpeg）· `scripts/wechat_audit_log.py` · `scripts/latest_cn_models.py`（现查各家最新国产模型与 config）

→ 完整参数与行为：`docs/scripts-reference.md`

## 8. 任务收尾

- 任务完成、作者未说不要时：`git add -A` → commit → `git push`，提交全部本地改动
- 例外：生成物/本地产物不提交（`*.png`/`*.mp4`/`media/`/`.tmp/` 均已 ignore）
