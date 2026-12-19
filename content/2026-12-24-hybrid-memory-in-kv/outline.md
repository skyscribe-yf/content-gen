# 大纲：换掉最终状态，答案一个都没变：混合模型的记忆其实写在 KV 里

- 目录：`content/2026-12-24-hybrid-memory-in-kv`
- 计划发布：2026-12-24 20:00
- 系列：开源大模型技术揭秘
- 支柱：② 开源大模型（DeepSeek 主线）
- 调研 brief：`.grill/2026-12-24-hybrid-memory-in-kv-research.md`
- grill 日志：`.grill/2026-12-24-hybrid-memory-in-kv.md`
- 目标：正文约 2000 字，含尾部 ≤2500

## 定位

- 读者：追 Qwen3.5/3.6、Kimi KDA、Mamba 等混合架构，或做 KV 缓存/agent 记忆的开发者；知道 KV cache，需要一句话解释什么是 hybrid（线性/循环状态 + 全注意力混合）。
- 核心判断：在 hybrid LM 里，query 时答案由 KV cache 控制，最终 recurrent state 换掉也 0% 翻答案；recurrent 的作用在 prefill 期写进 KV（换 recurrent 贡献翻 100%）；可解码 ≠ 控制答案。**不能因此说 recurrent 无用**。
- 不做什么：不重复 12-18 KV 证据链（压缩后链断/权限反转）、09-24 四架构 KV（体积）、11-28 GLM-5.4（循环深度）、10-29 MiniMax MSA（稀疏路线）。
- 国产模型只作 config 背景，Princeton 未与厂商合作。

## 一句话结论

**query 时换掉最终 recurrent state，答案 0% 翻转；换 KV cache，99–100% 翻转；但在 prefill 期换 recurrent 块贡献，答案会翻 100%。记忆分工不是“存在哪”，而是“谁在 prefill 写、谁在 query 读”——Compute-Commit-Retrieve。**

## 结构

### 开头（约 180 字，无标题，禁标题开场）
- 场景：一个 3:1 混合模型（每 4 层 3 层线性/循环 + 1 层全注意力）每处理一个 token 会同时更新 recurrent state 和 KV cache。问一个问题，答案藏在哪一份记忆里？
- 两个开关：query 时把最终 recurrent state 换掉——答案 0% 翻转；换成换 KV cache——99–100% 翻转。
- 抛问题：那 recurrent 白算了吗？不。prefill 时换 recurrent 的贡献，答案翻 100%。

### ## 一、两个开关：换 state 翻 0%，换 KV 翻 99–100%（约 380 字）
- 论文：arXiv:2612.23920v1（2026-12-15，Princeton，Yihao Liang、Niraj K. Jha；cs.CL；无代码链接）。
- 设计：base context A 与反事实 B（共享 query、不同答案），query-time swap / prefill 期替换块贡献；answer margin 与 preference flip 为指标；4+1 checkpoints：Qwen3.5-9B（32 层 24 GDN+8 attn dense）、Qwen3.6-27B（64 层 48+16 dense）、Qwen3.6-35B-A3B（40 层 30+10，MoE top-8/256）、Nemotron-3-Nano-4B（42 层 21 Mamba-2+4 dense）、附录 Nemotron-3-Nano-30B-A3B（52 层 23+6 MoE）；每 task 300 candidate pairs 经 clean-correct 过滤。
- 结果：query-time state swap 翻 0% / KV swap 翻 99–100%（§1、Fig 1b）。
- 图 01：`01-swap-flip.png`（脚本数据图：0% vs 99–100%）。
- 内链：12-18 KV 证据链篇、09-24 四架构 KV 篇（分工一句）。

### ## 二、时间差：prefill 写 KV，query 读 KV（约 380 字）
- 两阶段反转：prefill 期替换 recurrent 块贡献翻 **100%**；替换 attention 块 ≤**10%**（9B depth-/count-matched 对照仍 ≤10%）。
- 只留一份记忆：保留 KV*（state 复位为 S_A）保住 **70–93%** answer-margin shift 与 **96–100%** source preference；只留 S*（cache 复位为 KV_A）0% 翻转、每题回到 A 答案。
- 外推：8k token、SQuAD 200 段、推理链、对话、200 词传记下，KV*-only 把 **93.7–100%** 输出转向 B，S*-only ≤**3%**（Fig 6；此数与 70–93% margin shift 是不同指标，不可混）。
- 机制解释：recurrent 在 prefill 计算、commit 到 KV，attention 把内容写进 KV，query 从 KV 检索；注意 Qwen 干预替换的是整 residual block（含 FFN），未隔离 mixer——只能说到 block 层。
- 图 02：`02-compute-commit-retrieve.png`（AI/脚本流程图，不承载数字）。
- 内链：GLM-5.4 篇/Kimi K3 KDA 篇（混合架构背景，各一句即可）。

### ## 三、为什么“可解码”不等于“控制答案”（约 300 字）
- 线性探针：27B/35B-A3B 从 post-prefill recurrent matrix state 以 **100%** 解码 isolated label（shuffle 近随机），但 state swap 翻 **0 对**；35B 上 state swap 只移动 **6.8 logits** vs KV swap **15.5**。
- 定位：效应集中在证据 token、少数深层 attention KV 头的 value 向量；27B 16 个 attention 层，只留前 12 层 KV 几乎不恢复，加最后 4 层几乎全恢复（Fig 4a）；累计深度扫描 recurrent prefill 在 macro-block 1 已饱和（21.6 logits），query-time KV 控制到 d=12 仍 ≤0.11 logits，主要出现在最深 4 个 block（d=13–16，Fig 9）。
- 判断：探针能读出信息 ≠ 该信息控制最终答案；评估记忆组件要看干预因果，不是只看线性可分性。
- 图 03：`03-probe-vs-control.png`（脚本数据图：探针 100% vs 因果 0%；6.8 vs 15.5 logits）。
- 内链：Kimi K3 KDA 篇。

### ## 四、边界与例外：不是“state 没用”（约 300 字）
- 论文明确：小 state-swap 效应不构成丢弃 recurrent 的理由——它正是写出 KV 的来源。
- 例外：MoE checkpoint final state 保留更多 prefill shift（R_S=0.29 vs dense 0.07–0.12）；**Nemotron-3-Nano-30B-A3B（Mamba-2 MoE）是唯一 state swap 会翻答案的 checkpoint（11%）**，其 C_KV=0.67、KV 保留最少；两跳逆序（间隔数千 token）时 final state 携带 >1/3 效应（R_S≈0.34–0.46，主要在 9B）。
- 必写学术边界（不写“首次”）：Afendulev et al. (2026)《What Attention Recalls and Recurrence Controls in Hybrid Language Models》arXiv:2609.04434（EMNLP 2026 Findings）用 split-prefill + state-swap 得出 attention 携带召回项、recurrence 控制响应方式/语言/persona（语言保留 70–80%，仅 KV 时语言准确率约 1%）；本篇增量 = 4+1 ckpts、prefill 内部替换、定位到证据 token/深层 KV value、探针可解码≠控制、局部 KV 编辑。2612.21548（Attention Spoils Recurrence）是时序视角互补，不冲突。
- 图 04：`04-boundary-map.png`（脚本示意：dense/MoE/Mamba-2 MoE 例外与 2609.04434 分工）。
- 内链：10-29 MiniMax MSA 篇（稀疏路线分工一句）。

### ## 五、局部编辑：改两个 token 的 KV 就够了（约 260 字）
- 局部 KV 编辑：只覆写「被编辑的 SQuAD 人名 + 下一 token」的 KV，恢复 **84–93%** 编辑答案（随机位置 **0%**）；重算**中位 4 token vs 约 100**；不动陈旧 state。
- INT2（oracle 诊断，非可部署）：只把最深 4 层 attention KV 量化到 INT2 → EM 掉到 **14–17%**；只量化其余浅层仍留 **29–85%** EM；把 answer span 保 BF16 其余 INT2 → **96–99%** EM（随机位置保护仅 6–12%）。
- 边界：全是离线精度测试（作者明说未测 wall-clock、显存开销、插入/删除编辑），不能写“上线能省多少”。
- 图 05：`05-local-edit.png`（脚本数据图：84–93% vs 0%；4 vs 约 100 tokens；INT2 三组 EM 可选）。
- 内链：四架构 KV 篇/KV 1bit 篇（可选 1 条）。

### ## 六、国产模型怎么对号入座（约 260 字）
- Qwen3.5-9B config（HF，检索 2026-12-19）：`num_hidden_layers=32`，`layer_types` 严格 3×`linear_attention` + 1×`full_attention` ×8，`full_attention_interval=4`，context 262144，16 头/4 KV，head_dim 256；Qwen3.6-27B 64 层（48+16）、hidden 5120、24 头/4 KV；Qwen3.6-35B-A3B 40 层（30+10）、`num_experts=256`/top-8、hidden 2048。config 只写 `linear_attention`，GDN 命名来自论文/技术报告。
- 背景对照：Kimi K3 官方 2.8T MoE/104B 激活/1M 上下文，Hybrid Attention 每 block 3×KDA + 1×Gated MLA（3:1）；DeepSeek-V4 模型卡是 CSA（沿序列压缩 KV + DSA 稀疏）+ HCA 混合，**不是 recurrent+attention 混合**，只能当“另一种 hybrid”，不能写成同结构。
- 边界：Princeton 对开放权重 checkpoint 的受控干预，Qwen/Kimi/DeepSeek 均未参与；Nemotron config 未核；论文无代码。
- 图 06：`06-config-map.png`（脚本表格：Qwen3.5/3.6 config 参数 + Kimi K3/DeepSeek 对照注释）。
- 内链：Kimi K3 架构篇、MiniMax MSA 篇（可选）。

### ## 七、回到开头：记忆写在哪，决定你该测什么（约 260 字）
- 回扣开头：答案不是“都存在 KV”，而是 compute-commit-retrieve——recurrent 负责 prefill 计算并写进 KV，query 从 KV 读；探针可解码≠控制答案；例外是少数 MoE/Mamba checkpoint 与两跳逆序。
- 可复用清单：评估混合记忆系统要追踪“写了什么”而不只是“持有什么”；改动/量化/编辑优先看深层 attention KV 的 value 与证据 token span；不要因此砍 recurrent；不把离线精度当线上加速。
- 结尾开放问题：如果你只能保留一份状态去修一个错的答案，你会先换 KV 还是先换 recurrent？
- 尾部 `<!-- HOT_ARTICLES -->`；标签 `#开源大模型技术揭秘 #混合注意力 #KV缓存 #线性注意力 #数解AI`。

## 三、配图计划（与 draft/weixin 同级，无 `images/` 前缀）

| 文件 | 类型 | 内容 | 数字约束 |
|---|---|---|---|
| `00-cover.png` | AI 无字底图 + 叠字（后续阶段） | 封面字：换掉最终状态 / 答案一个都没变 | 与标题一致 |
| `01-swap-flip.png` | 脚本数据图 | 0% vs 99–100%；prefill 100% vs ≤10% | 只用 brief 数字 |
| `02-compute-commit-retrieve.png` | AI 概念图 | prefill 计算/提交 → query 检索（不写数字） | 不放数字 |
| `03-probe-vs-control.png` | 脚本数据图 | 探针 100% 解码 vs 0% 翻转；6.8 vs 15.5 logits | 只用 brief 数字 |
| `04-boundary-map.png` | 脚本示意 | dense/MoE/Mamba-2 MoE 例外、2609.04434 分工 | 只用 brief 数字 |
| `05-local-edit.png` | 脚本数据图 | 84–93% vs 0%；4 vs 约 100 tokens；INT2 三组 | 只用 brief 数字 |
| `06-config-map.png` | 脚本表格 | Qwen3.5/3.6 config 参数 | 只用 HF config 数字 |

## 四、内链（已发布，微信 URL）

- 《KV 缓存留下了 90% 的关键 token，为什么答案还是错的？》 https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ
- 《同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层》 https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA
- 《Kimi K3：KDA怎么撑住1M上下文？》 https://mp.weixin.qq.com/s/_RR5LLWgjGNm-qXdSdnAGA
- 《1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？》 https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ
- 《GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？》 https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA

## 五、边界与禁用清单

- 禁用「recurrent state 无用/可砍」「全部记忆都在 KV」「首次做 prefill/query 两阶段干预」「真实服务加速/线上可部署」「只替换了 recurrent mixer」「厂商用了/验证了」「Nemotron 全系都这样」。
- 数字白名单：0% / 99–100%；prefill recurrent 100% / attention ≤10%；KV* 70–93% margin shift、96–100% source preference；S*-only 0%；8k 外推 93.7–100% vs ≤3%；探针 100%、35B 6.8 vs 15.5 logits；27B 前 12 层 KV/后 4 层；macro-block 1 21.6 logits、d=12 ≤0.11、d=13–16；局部编辑 84–93% vs 0%、4 vs 约 100；INT2 14–17%/29–85%/96–99%/6–12%；R_S 0.29 vs 0.07–0.12、R_S 0.34–0.46、Nemotron-30B 11%、C_KV 0.67；300 candidate pairs；config 数字。
- 不写「首次/唯一」；2609.04434 是 EMNLP 2026 Findings（Elsevier 页码 43888–43900 可不写）；2612.21548 是 12-17 笔记口径未重抓原文，只作边界。
- 所有数字作者自报、无代码、未独立复现；仅作离线精度，不写线上 wall-clock。

## 六、检查清单

- [ ] 开头第一段不是标题、不是 `##` 起首
- [ ] `##` ≥5；超 400 字节补 1 个 `###`
- [ ] 段落 300–600 字；醒目句独立成段
- [ ] 正文 ~2000 字，含尾部 ≤2500
- [ ] 公式（如有）LaTeX 且无汉字；展示公式前后有人话
- [ ] 数字全部来自 brief 白名单
- [ ] 图片名无 `images/` 前缀；AI 概念图不承载数字
- [ ] 内链只用给定微信 URL
- [ ] 尾部只留 `<!-- HOT_ARTICLES -->`；无合集导航、无下一篇预告
- [ ] 文末 3–5 个话题标签
- [ ] 无日式上下中括号（U+300C/U+300D）
