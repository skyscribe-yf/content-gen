---
name: grill-draft-to-wechat
description: "公众号主写作流程 grill-draft：grill-me 选题 → AI 起草 draft.md → 作者改稿 raw.md → annotation 微调 → 质检存草稿箱；用于「主流程」「AI 起草我来改」「annotation 微调」。"
---

# grill 起草 → raw.md → annotation 微调 → 公众号草稿

## Overview

主流程有两次作者介入：

1. **内容层**：AI 按 grill 结论起草 `draft.md`，作者在 VS Code 直接改成自己的版本；改完冻结成 `raw.md`。
2. **细节层**：AI 基于 `raw.md` 做成稿 `weixin.md`（事实补全、公式、配图、内链、封面、质量审查），打开 VS Code + 预览给作者确认；作者在 `weixin.md` 里就地插 `<!-- my annotation: ... -->`，AI 按标注做最后一轮微调。风格/AI 味由作者负责。

`raw.md` 是作者原稿基线，全流程冻结；`weixin.md` 是唯一发布基准。AI 不替作者写第一版观点，也不在作者改稿期间抢跑。**本分支不做 AI 味自动改写**：`raw.md` 是作者改过的稿，风格由作者负责；AI 只做事实、结构、图片等必要修正，AI 味问题只记录、交作者在 annotation 轮处理。

## 硬性门禁（无例外）

1. **grill-me 前置**：选题先派 `article-researcher` 拿 brief，再加载 grill-me 逐轮追问；`.grill/<slug>.md` 与 `.grill/<slug>-research.md` 都在手才写 `outline.md`。禁跳过 grill 直接起草。**无人值守例外**：仅 Paseo 定时任务 `公众号草稿撰写` 可跳过 grill-me，直接产 `.grill/<slug>.md` + `outline.md` + `draft.md`，标 `待人工处理`；不得进入 raw/weixin/发布。
2. **AI 初稿必派 `weixin-writer`**：第一版 `draft.md` 由命名 agent `weixin-writer`（`.agents/agents/weixin-writer.md`，零工具纯文本 lane，分支 `grill-draft`）生成。main agent 只内联材料、收稿落盘、复核，**禁自己从零写正文**。
2b. **深入论文解读稿的开篇释义**：文章若针对一篇论文做深入解读，开头钩子之后先集中解释读懂全文必需的主要术语与概念——概念本身、术语、数学公式、测试集与测试方法、消融/干预实验、论文的理论与外延，都讲清楚易懂，禁堆砌式生硬总结；`grill-draft` 首版整体**解释优先**：术语/机制/公式/实验设置宁详勿略，不按默认 2000 字硬砍。派 `weixin-writer`（分支 `grill-draft`）时把这条要求写进 task。
3. **作者改稿期间 AI 静默**：打开 `draft.md` 后不催、不代写、不主动插话。作者说「好了」（或同义确认）之前不做任何管线动作。
4. **raw.md 冻结**：收到「好了」先跑 `python3 scripts/raw_stage.py snapshot content/<目录>`——空稿（正文 <500 汉字）驳回继续等；`raw.md` 已存在时禁止覆盖，确需重做要作者明确确认后加 `--force`。`raw.md` 一旦生成，AI 禁改；终检用 `python3 scripts/raw_stage.py verify` 复核 md5。
5. **成稿必派 `weixin-writer`（分支 `grill-raw`）**：`weixin.md` 初版基于 `raw.md` 生成，`raw.md` 全文逐字保留，只修明显错别字；AI 新增正文段落默认禁止，仅三种例外：① 开头钩子缺位只补一句；② 公式/图片前后一句人话解释；③ 作者原文有硬断点补一句。禁把口语改书面语、禁加总结段、禁专家式解读。**历史文章内链必须是 Markdown 行内链接 `[篇名](https://mp.weixin.qq.com/s/...)`，链接文字不加《》书名号；禁 `[《篇名》](URL)`、`《篇名》(URL)` 或裸 URL 堆叠**（main 收稿落盘后复核这一项）。
6. **原声基线是 raw.md**：`quality_check.json` 的 `slots` 从 `raw.md` 抽取 8–12 段有代表性的段落（亲历/判断/类比/实测/提问），逐字登记；`raw_md5` 由 snapshot 写入。终检核 slots ≥0.9 且 raw.md md5 未漂移。**旧自动成稿的 `【作者填入】` 原声槽不适用于本分支**。
7. **事实核查闭环**：承重数字/版本号/价格/参数规模/论文结论一律联网核实（AGENTS.md §4），核查范围含 AI 补写的新数字；凡国产模型对照，须按 `docs/theory-practice.md` 时效流程现查各家 HF 最新公开权重并跑 `python3 scripts/latest_cn_models.py` 复核，禁沿用旧 brief / 已发文章 / 同批论文型号。与 `raw.md` 不符 → 列 findings 停下来交作者裁决；作者拍板后才改，禁自行「顺手修正」。疑点必须在一轮里批量问完，禁逐条挤牙膏。
8. **「待补充」全量处理**：`raw.md` 里凡标「待补充」的地方（公式/配图/表格/前文索引/事实数据五种，标点随意，`【图样：描述】`等价），每处都要在 `weixin.md` 落成产物或列入交作者清单；禁静默丢弃。
9. **不跑 AI 味自动改写循环**：`raw.md` 是作者改过的稿，AI 味由作者在 annotation 轮人工处理。`article-reviewer` 若标出 AI 味问题，只记录、不自动改写，交作者裁决；AI 只做事实/结构/图片等必要修正。
10. **质量审查必派**：派 `article-reviewer`（`async: true`），findings 落盘 `.grill/<slug>-review.md`；main agent 按 findings 修事实/结构/图片等必要项，AI 味问题只记录不自动改写，修完才进作者 annotation 轮。
11. **作者 annotation 轮**：第一轮全量机器质检通过后，用 `bash scripts/open_in_vscode.sh content/<目录>/weixin.md` 打开 VS Code + MPE 预览，**AI 停在这里等作者**。作者在文中就地插 `<!-- my annotation: ... -->`；AI 不催、不代改、不提前处理。
12. **annotation 清零**：应用完所有标注后跑 `python3 scripts/annotations.py check content/<目录>/weixin.md`，必须为 0；再跑 `python3 scripts/raw_stage.py verify` 与 `bash scripts/precheck_and_open.sh content/<目录> --no-open`。任何一项 FAIL 不得存草稿箱。
13. **作者标注是作者指令**：局部措辞/删改/顺序调整由 main agent 直接应用；需要整段新写或作者没给内容的，停下来问作者，禁编造第一人称或新观点。若标注改动了 slots 段落，按作者指令更新 `quality_check.json` 对应 slot 并留痕。
14. **只存草稿，禁止直接发布**：走 `baoyu-post-to-wechat` 的 `--submit` / API `draft/add`（grace + blue），不触发群发。存箱后台账翻 `draft_saved` + `draft_media_id`；作者确认发布后再回填四处（含后台正文回拉覆盖本地，见 `docs/pre-publish-final-check.md` §12）。
15. **作者随时说「继续」**：授权剩余阶段连跑，不再逐阶段停机汇报；但阶段 5 的 annotation 等待与存草稿前的终检两处仍必停。

## 工作流

### 阶段 0 · 选题与 grill（不变）

1. 作者给方向 → AI 派生 `<slug>` → `bash scripts/new-grill-draft-topic.sh "<slug>" "<暂定标题>" "<计划发布日 YYYY-MM-DD>"` 建目录并登记台账（`drafting`）。**目录名 = 计划发布日，不是开工日**（作者口径）；第三个参数不给会默认今天并提示。
2. 派命名 agent `article-researcher` 拿 brief，落盘 `.grill/<slug>-research.md`；brief 未回不写 `outline.md`。task 里明确要求：国产模型背景对照必须现查各家官方 HF 最新权重与 `config.json`，输出模型时效表（model id + 仓库 + 上线日期 + 检索日期 + 字段），不得复用旧型号。
3. 加载 grill-me 逐轮追问，收敛后写 `.grill/<slug>.md`。
4. 读 `docs/viral-article-playbook.md`，写 `outline.md`（定位、结论、结构、配图、检查清单）。**本分支不列作者原声槽**——作者会在 `draft.md` 上直接改。标题定稿后用 `python3 scripts/schedule.py set <slug> --title "<标题>"` 更新台账。

### 阶段 1 · AI 起草 draft.md

1. 派 `weixin-writer`（分支 `grill-draft`），task 内联：目录、`slug`、标题要求、`outline.md` 全文、`.grill/<slug>.md` 全文、`.grill/<slug>-research.md` 全文、内链候选清单（标题 + 微信 URL）。**材料不内联 = 白派**（该 lane 零工具）。若本篇是深入论文解读，task 里明确要求按「开篇释义」规则写（见硬性门禁 2b）。
2. 收稿：从 output 的 markdown 代码块取全文落盘 `content/<目录>/draft.md`；复核 frontmatter、篇幅、段落层级、图片占位、`<!-- HOT_ARTICLES -->` 占位行。
3. 打开给作者改：`bash scripts/open_in_vscode.sh content/<目录>/draft.md`。告诉作者：**直接在这份稿上改，改完说「好了」；不用管格式，AI 会在下一步补标题/公式/配图/尾部。**
4. **静默等待**。作者问「这里写什么」只给方向提示，不给成句；禁催稿。

### 阶段 2 · 作者改稿 → raw.md 冻结

1. 作者说「好了」→ `python3 scripts/raw_stage.py snapshot content/<目录>`。
   - 空稿/未保存（正文 <500 汉字）→ 告知作者「稿子还是空的」，继续等，禁启动管线。
   - `raw.md` 已存在 → 不覆盖；问作者是否要重做，明确同意后才 `--force`。
2. snapshot 成功 → `raw.md` 冻结，`raw_md5` 已写入 `quality_check.json`。向作者确认「raw.md 已冻结（md5 …），接下来我做成稿并跑事实核查」。
3. 之后 `draft.md` 保留作历史，`raw.md` 是唯一作者基线；AI 禁改两者。

### 阶段 3 · raw.md → weixin.md

1. 派 `weixin-writer`（分支 `grill-raw`），task 内联：目录、`slug`、标题（**以 `raw.md` frontmatter 为准**，作者可能改过）、`raw.md` 全文、「待补充」清单（五类各几处）、作者豁免（如「篇幅」）、内链候选清单。
2. 收稿落盘 `weixin.md`；立即跑 `python3 scripts/hot_articles.py --md --cited content/<目录>/weixin.md`，用输出**整块替换** `<!-- HOT_ARTICLES -->` 占位行（禁手写榜单）。
3. 写本篇 `quality_check.json`：
   - `slots`：从 `raw.md` 抽 8–12 段作者原话，逐字；
   - `raw_md5`：沿用 snapshot 写入的值；
   - ⚠️ **重写整个 `quality_check.json` 时必须先把 `raw_md5` 读出来、写完再塞回去**——
     2026-12-10 世界模型篇实踩：main agent 直接 `write_file` 整份覆盖配置，把 snapshot
     写入的 `raw_md5` 冲掉了，终检 `raw_stage.py verify` 报「缺 raw_md5」。
     安全做法：`json.load` 现有文件 → 改字段 → `json.dump`，不要从零写新文件；
   - `numbers` / `links` / `terms` / `banned` / `exempt` / 篇幅口径按成稿配置；
   - 作者说过「不要管文章长度」→ `exempt` 加「篇幅」并调大 `body_max`/`all_max`。
4. **不跑 AI 味自动改写循环**：`raw.md` 是作者改过的稿，AI 味由作者在 annotation 轮人工处理；AI 只补「待补充」项与必要的格式/事实修正，禁自行大改作者句子。

### 阶段 4 · 事实补全 + 公式/配图/封面 + 质量审查

1. **素材扫描**（作者提示 vault 有素材或主题明显相关时）：读 `~/vaults/papers/AI-Chats/_INDEX.md` 定位笔记，只读摘线索；vault 原文禁搬进 `content/`、禁提交。
2. **联网核实**：抽取承重数字/版本号/价格/论文结论，逐条核实，产出疑点表（位置 / 原文断言 / 核实结果 / 来源 / 建议）。若正文出现国产模型对照，先在阶段 4 重跑 `python3 scripts/latest_cn_models.py`，确认 brief/正文型号仍为检索日最新；发现更新则列为疑点交作者裁决。有疑点 → **STOP**，一次性交作者裁决（「改 / 不改 / 你的措辞」）；作者回复后先逐条复述结论再应用，同步重画受影响的图。
3. **补公式/配图/表格/内链/尾部**：按「待补充」清单逐项落地；公式 LaTeX（`docs/math-latex.md`），图与 `weixin.md` 同级、无 `images/` 前缀；数字图只用核实通过的数字；外文表格脚本重画，禁截图。历史文章内链统一改/写为 `[篇名](https://mp.weixin.qq.com/s/...)`，链接文字直接写标题，**不加《》书名号**（禁 `[《篇名》](url)`）。
4. **出图 + 封面**：按 `docs/image-generation.md` 出正文图；封面走「AI 无字底图 → `cover_spec.json` → `make_cover.py` 叠字 → `check_cover.py`」，确保第一轮质检能过。
5. **派 `article-reviewer`**：findings 落盘 `.grill/<slug>-review.md`，按 findings 修事实/结构/图片等必要问题。**AI 味问题只记录、不自动改写**——留给作者 annotation 轮人工处理。
6. **第一轮全量机器质检**：`bash scripts/precheck_and_open.sh content/<目录> --no-open`（本分支无 `【作者填入】` 占位符，不用 `--skip-voice`）。FAIL 项修完再进作者轮；WARN 项整理成一句话，留给作者确认。

### 阶段 5 · 作者 annotation 轮

1. `bash scripts/open_in_vscode.sh content/<目录>/weixin.md`——打开 content-gen 工作区并定位 `weixin.md`，MPE 预览自动弹出。
2. 告诉作者：
   - 全文已过质量门禁，封面/配图/内链都已就位；
   - 要改的地方**就地插** `<!-- my annotation: 你的要求 -->`，空标注 `<!-- my annotation -->` 表示「这里帮我复核/优化」；
   - 若 `article-reviewer` 标了 AI 味/风格问题，把清单一并贴给作者（AI 不自动改写，由作者决定怎么改）；
   - 改完说「好了」；如果不需要改，也说「好了，直接存」。
3. **AI 停在这里等**，不催、不代改、不提前处理。作者可能只加 annotation 不动正文，也可能顺手改正文——都以作者最终保存的 `weixin.md` 为准。

### 阶段 6 · 应用 annotation → 复审 → 存草稿箱

1. `python3 scripts/annotations.py list content/<目录>/weixin.md` 提取全部标注（含位置、上下文、指令）；同时落盘 `.grill/<slug>-annotations.md` 初始清单。
2. 逐条应用：
   - **局部措辞/删改/顺序调整**：main agent 直接改；
   - **补事实/数字**：先核实来源再补，写进「参考资料与数字溯源」；
   - **整段新写或作者没给内容**：停下来问作者，禁编造第一人称/新观点；
   - **空标注**：复核该处逻辑、事实、语句通顺；AI 味问题指出来，能小改就小改（不整段重写），不改就说明理由；
   - 每应用一条，删除对应 annotation 注释，并在 `.grill/<slug>-annotations.md` 记「标注 → 处理结果」。
3. 若标注改动了 `quality_check.json` 的 slot 段落：按作者指令把该 slot 更新为新文本（作者明确要求，不算破坏原声），在日志里注明。
4. `python3 scripts/annotations.py check content/<目录>/weixin.md` 必须 0；`python3 scripts/raw_stage.py verify` 必须通过。
5. 风格问题不在本分支自动改写：若标注新增/重写了段落，只做事实/语句通顺的必要修正；AI 味留给作者在标注里继续指认。
6. 派 `article-reviewer` 做 **annotation 后复审**（task：审查目录 + 「对比 `.grill/<slug>-annotations.md` 列出的改动，重点核改动处 + 全文机器门禁」）；按 findings 修完。
7. `bash scripts/precheck_and_open.sh content/<目录> --no-open` 全量终检；通过或作者明确豁免后才存草稿箱。
8. `baoyu-post-to-wechat` 存草稿（grace + blue，`--submit` / `draft/add`）；台账 `python3 scripts/schedule.py set <slug> --status draft_saved --draft-media-id <media_id>`。**只存草稿，不发布。**

### 阶段 7 · 发布后回填（作者确认已发布后）

1. `weixin.md` frontmatter `wechatUrl` = 真实 URL；`title` 同步为后台 `msg_title`。
2. `python3 scripts/schedule.py set <slug> --status published --published-date <日期> --wechat-url <url>`。
3. `branding/style-corpus/wechat-published-index.json` 首行追加 `{title, url}`。
4. `python3 scripts/verify_published_urls.py --slug <slug>` 核验 URL 与标题。

## annotation 语法

支持写法（大小写不敏感，可跨行）：

```markdown
<!-- my annotation: 这里改短一点 -->
<!-- my annotation 这里补一个具体数字 -->
<!-- my annotation
  这一段和上一段重复了，删掉
-->
<!-- my annotation -->   <!-- 空指令 = 请复核/优化该处 -->
```

规则：

- 放在要改的段落**紧邻位置**（段前、段后、行内都行）；HTML 注释在 MPE 预览里不显示。
- 代码块（``` / ~~~）里的同样文本不算 annotation，`scripts/annotations.py` 会跳过。
- 应用完必须删除注释；终检 `quality_check.py` 与 `annotations.py check` 双重把关，任何残留都算 FAIL。
- 不要在 annotation 里写「帮我重写整篇」这类超大指令；整段新写会被要求补内容或拆成多条。

## 输出约定

- `content/<目录>/draft.md`：AI 初稿 + 作者改稿现场；`raw.md` 生成后仅作历史
- `content/<目录>/raw.md`：作者原稿基线，冻结不改
- `content/<目录>/weixin.md`：成稿，唯一发布基准
- `content/<目录>/quality_check.json`：`slots` 从 raw.md 抽取；含 `raw_md5`
- `content/<目录>/cover_spec.json` + `00-cover.png` + `NN-*.png`：封面与配图，与 weixin.md 同级
- `.grill/<slug>-review.md`：article-reviewer findings（初检 + annotation 后复审）
- `.grill/<slug>-annotations.md`：annotation 清单与逐条处理结果
- `schedule/*.json`：建稿 `drafting` → 存箱 `draft_saved` + media_id → 发布 `published` + URL

## 常见错误（禁止）

- 作者说「好了」之前催稿、代写、主动插话
- 收到「好了」不校验空稿直接 snapshot
- 覆盖已存在的 raw.md（除非作者明确要求重做且加 `--force`）
- main agent 自己从零写 draft.md / weixin.md 初版（应派 `weixin-writer`）
- 派 `weixin-writer` 时只给路径不内联材料（零工具 lane 读不到）
- 在 `weixin.md` 里加 `raw.md` 没有的桥接段/过渡段/总结段/专家式解读
- 在 raw→weixin 阶段跑 AI 味自动改写循环（本分支由作者人工处理，AI 只记录）
- 跳过 `article-reviewer` 或第一轮机器质检直接开 annotation 轮
- annotation 没处理完就存草稿箱；或把 `<!-- my annotation -->` 带进终稿
- 作者标注要求整段新写时自己编第一人称/新观点
- 用 draft.md 当发布基准（唯一基准是 weixin.md）
- 只存草稿箱却直接发布

## 相关资源

- 风格语料：`branding/style-corpus/style-features.md`
- 标题：`docs/article-title-seo.md`；数学公式：`docs/math-latex.md`
- 配图/封面：`docs/image-generation.md` + `scripts/yairouter_img.py` + `scripts/make_cover.py` + `scripts/check_cover.py`
- 质检：`scripts/precheck_and_open.sh` + `scripts/quality_check.py` + `docs/article-quality-check.md` + `docs/pre-publish-final-check.md`
- AI 味（旧自动成稿/手写/素材分支用，主流程不跑）：`docs/ai-flavor-review.md` + `scripts/ai_flavor_gate.py`
- 尾部热门文章：`scripts/hot_articles.py --md --cited <本文weixin.md>`（禁手写）
- 存草稿：`baoyu-post-to-wechat` skill（`--submit` / `draft/add`）
- 脚手架：`scripts/new-grill-draft-topic.sh`；raw 冻结：`scripts/raw_stage.py`；标注解析：`scripts/annotations.py`；VS Code 打开：`scripts/open_in_vscode.sh`
