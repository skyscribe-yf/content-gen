# Outline: 技能库跨上下文，Agent 为什么越用越错？

## 定位

- 支柱① AI Agent 工程；矩阵 H6「Agent 技能系统」；承接 10-11《OpenAI 1 亿局的弯路，和一个还没人做的实验》文末承诺。
- 读者：用过 Claude Code / Codex / 自建 agent 的开发者，写过或想写 skill 文件的人；不需要论文背景。
- 不做什么：不科普 SKILL.md 格式/渐进式披露/与 MCP 区别；不重讲三家 harness；不碰 replay 契约；不写下一篇预告。

## 一句话结论

技能库的问题不是「装不下」，而是「判不了」：一条经验该在什么任务上用（适用条件）、在什么上下文里有权用（作用域）。缺这两个字段，扩容只会同时放大误路由与越界。

## 结构（正文 2200–2400 字，含尾部 ≤2500）

### 开头（180–220 字，无 `##`）

场景：本项目 14 个技能，每个一份 SKILL.md，最短 69 行，最长 510 行；模型每次只看到 name + description 两行。10-11 说过「下一篇聊技能系统：文本这个形式，到底把什么外包给了模型」——今天兑现，并往前推一层。

钩子句：问题不是它记不住，是它不知道「这条经验此刻该不该用」。

内链：10-11 篇（微信 URL）。

### 一、文本形式到底外包了什么（320–380 字）

- 技能是 Markdown/文本：可读、可改、可 diff；模型看到的是路由元数据（name+description），全文按需加载。
- 文本把三件事外包给模型：什么时候加载、和哪个技能组合、在当前任务里怎么改。
- 表示层的代价：文本能表达「做什么」，很难表达「什么时候不该做」；能表达步骤，很难表达权限。
- 过渡：于是工程上开始补三层——预制、准入、作用域。
- 图 01：14 个 SKILL.md → name+description → 模型路由。

### 二、预制：组合是 task type 的属性（430–480 字）

- SkillRSI：同一 task type 的轨迹高度结构化（cosine >0.9），共享一条有序 state-changing 序列；所以组合可以离线编译成 prefab。
- prefab 四件套：slotted procedure / outcome-verified rules / 接口统计 / 可选 exemplar；测试期只做 TF-IDF 分类 + 一次绑槽。
- 数字：六设置均值 85.3/83.3/72.3，超最强 baseline +8.9/+14.0/+18.2；17/18 设置第一（不是 all）；误路由 −16.7/−12.8，单一全局 prefab −15.4/15.5；编译 241.1k tokens，break-even 3.66 集；flat table 增长不劣化（全表 +15.4）。
- 边界：模拟器/静态题库；task type 直取 benchmark metadata；无 artifact；误路由是最大代价。
- 图 02：误路由柱状图；图 03：prefab 流水线。
- 过渡：预制解决了「怎么组合」，没解决「哪条经验有资格进库」。

### 三、准入：什么经验有资格入库（380–430 字）

- S-Code：Experience ≤400 字符 + applicability ≤200 字符 + bounded evidence + 90 天过期 + (actor, workspace)。
- 准入信号：失败 check 在编辑后通过（exit 0 + 参数 SHA-256 相同）→ 蒸馏 → secret 过滤 → owner 审批 → 可检索；共享为 Skill 还要双 evaluator。
- 数字：vs 无记忆 +10.6/+12.0pp（Holm 显著）；vs summary memory +4.6/+6.9pp 不显著；迁移距离 near +8.3 / adjacent +2.8 / broad −0.7；单模型 Claude Sonnet 4.5。
- 关键判断：修复可观察 ≠ 隐藏测试通过 ≠ 对后续任务有用；准入是计数门，不是统计检验。
- 图 04：距离衰减。
- 过渡：就算入库了，还要问「在哪个上下文有权用」。

### 四、作用域：经验越界的代际漂移（430–480 字）

- Ambient Authority：没人攻击，正常学习也会越界；六代学习释放倍数 ×1.7–3.2；首轮 consolidation 已占 59%–79%；未学过的 key 上 3,672 次比较全 0 差异。
- 三条规则：标签铸造（policy key）、派生交集（不是并集）、先过滤后排序。
- 代价：只把 scope 写进 prompt 不执行，只消除 30%/64%；raw task completion Qwen −1.8 分。
- 诚实结论：冻结分析器判 INCONCLUSIVE，H3 两代模型都没过；repo 已上线（纠正笔记 404）。
- 图 05：三条规则/越界倍数。
- 过渡：三层拼起来，就是两个字段。

### 五、回扣：给每条经验加两个字段（300–350 字）

- 适用条件（applicability）：这条经验在什么任务类型/距离内有效；broad −0.7 说明「通用经验」常常是负资产。
- 作用域（policy key）：这条经验在哪个角色/用途/同意状态下有权生效；越界 ×1.7–3.2 说明「学过」不等于「可以用」。
- 工程落点：技能库的下一步不是更多技能，而是给每条经验加这两个字段；扩容前先补判定。
- 国产信号：SkillRSI 附录表 7 DeepSeek-V4.1-Flash Terminal-Bench 2.0 88.5（GraSP 70.8），非主结论；Ambient 的 Qwen3-30B-A3B 越界 ×3.2（六模型最高）。
- 结尾：一句提问/邀请（不预告下一篇）。
- 内链：12-04 harness、10-09 pi-durable、11-05 self-play、11-20 memory-curse（分散在前文，不堆文末）。

## 配图

| 文件 | 轨道 | 内容 | 数据源 |
|---|---|---|---|
| 00-cover.png | AI 无字底图 + make_cover.py 叠字 | 封面字：技能库跨上下文 / Agent 越用越错 | 标题 |
| 01-skill-metadata.png | AI 概念图 | 14 个 SKILL.md → name+description 两行 → 路由 | 本项目技能库统计（不写具体内容） |
| 02-misroute-cost.png | 脚本数据图 | 误路由 −16.7/−12.8/−15.4 | SkillRSI Table 3 |
| 03-prefab-pipeline.png | 脚本流程图 | prefab 四件套 + 编译/测试期两段 | SkillRSI §1.2/§1.3 |
| 04-distance-decay.png | 脚本数据图 | near +8.3 / adjacent +2.8 / broad −0.7 | S-Code §4.5 Fig 7b |
| 05-scope-rules.png | AI 概念图/脚本 | policy key 三条规则 + ×1.7–3.2 | Ambient §3.2/§3.3 |

## 内链候选（只用已发布微信 URL）

- 《OpenAI 1 亿局的弯路，和一个还没人做的实验》 https://mp.weixin.qq.com/s/Psa6FOPl57phHn-pfNUfKg
- 《同一个模型，换个 harness 为什么就差 30 分？》 https://mp.weixin.qq.com/s/v2pt9-kNw0OcjA0evbbWxA
- 《Pi Durable：工具调用中途崩溃，重发还是放弃？》 https://mp.weixin.qq.com/s/_gnfMHGfYW5yxtm6UJkfxg
- 《AI 自己出题自己考：零人类数据，为什么反而更强？》 https://mp.weixin.qq.com/s/ZiQlEtB-vL5nzJo7ye4RvA
- 《给 Agent 多加点记忆，它们为何不再有合作精神？》 https://mp.weixin.qq.com/s/Q7ysx_uF3lykJSs3kVaYSg

## 检查清单

- [ ] 正文 2200–2400 字，含尾部 ≤2500
- [ ] 开头第一段不是标题、不是 `##`，是场景钩子
- [ ] `##` ≥5；>400 字的节有 `###` 且放在逻辑转折
- [ ] 术语 ≤2：技能预制、作用域；准入/适用条件用大白话
- [ ] 无日式「」；引用用“”
- [ ] 标题与正文口径一致：不是「大」有罪，是「没有作用域的大」有罪；明确 flat table 增长不劣化
- [ ] 数字口径：17/18、S-Code vs summary 不显著、Ambient INCONCLUSIVE、repo 已上线
- [ ] 国产锚点：DeepSeek-V4.1-Flash 附录表 7 + Qwen3-30B-A3B ×3.2
- [ ] 内链 3–5 条微信 URL，无相对路径，不堆文末
- [ ] 配图 5 张 + 封面，文件名与 weixin.md 同级、无 images/ 前缀
- [ ] 尾部无合集导航、无下一篇预告；「🔥 热门文章」占位行
- [ ] 话题标签 3–5 个（#AI Agent 工程 #技能系统 #数解AI）
- [ ] 参考资料与数字溯源：arXiv ID + 检索日期
- [ ] 证据边界写清：模拟器/单模型/INCONCLUSIVE/无独立复现
- [ ] 事实疑点交作者裁决（如有）
