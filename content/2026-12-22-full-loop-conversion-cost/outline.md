# 大纲：把 Qwen3.5 改成全循环：缓存省 31 倍，代码掉 30 分

- 目录：`content/2026-12-22-full-loop-conversion-cost`
- 计划发布：2026-12-22 20:00
- 系列：开源大模型技术揭秘
- 支柱：② 开源大模型（DeepSeek 主线）
- 调研 brief：`.grill/2026-12-22-full-loop-conversion-cost-research.md`
- grill 日志：`.grill/2026-12-22-full-loop-conversion-cost.md`
- 目标：正文约 2000 字，含尾部 ≤2500

## 定位

- 读者：关心 Qwen3.5/KDA/混合线性注意力、长上下文成本与模型改架构的开发者；知道 KV cache 是什么，不需要重讲 attention 入门。
- 核心判断：把已训好的混合模型转成全循环，**内存与时间账有真实收益，但质量要按任务族分账**；31.74× 缓存与 1.647× 只在 128K/batch1/单卡口径，2K 时反转；LCB-v6 −30.14pp 与 GPQA −21.21pp 不能写成“全部能力掉”。
- 不做什么：不复讲循环 Transformer 原理/latent reasoning（11-28 / 11-22 / 12-02 篇）、不展开 SelfLoop-RL/Penro/ReBasis/GDHC、不碰 12-24 篇的 2612.23920 记忆分工。

## 一句话结论

**把 Qwen3.5 的 3:1 混合层换成 KDA + ES-KDA 全循环后，128K 请求缓存从 4,158 MiB 压到 131 MiB（31.74×）、端到端 1.647×；但同一份代码竞赛基准从 71.47 掉到 41.33，GPQA 从 78.28 掉到 57.07——省下的显存，是按任务族分别付账的。**

## 结构

### 开头（约 180 字，无标题，禁标题开场）
- 场景：把 128K 上下文的请求缓存从约 4 GiB 压到 131 MiB，推理还快 1.6 倍——听起来像“白捡”。同一张代码竞赛卷，分数却从 71.47 掉到 41.33。
- 转折：这不是从零训新模型；是研究者把已经训好的 Qwen3.5 3:1 混合层（24 线性 + 8 全注意力）换成了固定状态全循环。
- 抛问题：省下来的显存与时间，到底拿什么换的？

### ## 一、三本账先摆上桌：内存、时间、质量（约 380 字）
- 论文：Kwen，arXiv:2612.28848v1（2026-12-17；4 位作者，首页无机构署名）；4B teacher = Qwen3.5-4B（32 层：24 linear_attention + 8 full_attention）；2B = 24 层（18+6）。
- 换法：GDN 层→普通 KDA，原 full-attention 层→ES-KDA（状态容量 2×）；迁移兼容的 teacher 投影与 GDN decay；Stage 0 只训 mixer（5.425B unique tokens），Stage 1 全模型 CE（44.076B unique tokens）。
- 内存账（Table 12）：4B 逻辑持久状态 82.25 MiB（recurrence FP32 80 + conv BF16 2.25）；runtime request pages 131 MiB vs Qwen3.5-4B 4,158 MiB = **31.74×**；batch1、2 输出 token、不含 weights/activations/workspaces；**2K 时 Kwen 反而更大**（131 vs 115.5 MiB）。
- 时间账（Table 10，RTX 4090/vLLM/batch1/128 输出 token）：128K Qwen 16.846s vs Kwen 10.226s = **1.647×**；**2K 时 1.293s vs 1.440s（0.898×，更慢）**；2B 128K 1.554×。
- 图 01：`01-memory-ledger.png`（脚本数据图：4,158→131 MiB + 82.25 MiB 逻辑状态 + 2K 反转）。
- 内链：四家架构 KV 篇（缓存体积背景）。

### ## 二、质量账：掉的是长跨度代码，不是全部代码（约 420 字）
- 长上下文平均：RULER 9 任务 × 6 长度（4K–128K）平均 **96.5%**；但 128K 端点 CWE **47.20**（teacher 99.60）、MK-NIAH **70.00**、MV-NIAH 91.00、FWE **93.33**，S-NIAH-2/3 各 98.00。均值掩盖非 S-NIAH 任务。
- 推理/代码（Table 4，think mode）：LCB-v6 **41.33 vs 71.47**（−30.14pp，保留约 58%）；GPQA-Diamond **57.07 vs 78.28**（−21.21pp，保留约 73%）；HumanEval **89.02 vs 87.80**、MBPP **67.80 vs 66.60** 略超 teacher；知识保留 92–97%（Figure 3）。
- 口径纠偏（关键）：LCB-v6 是全 benchmark 聚合分差，**不是一道 LeetCode 题**；HumanEval/MBPP 没掉——“代码全掉”不成立，掉的是长跨度代码与科学推理。
- 图 02：`02-task-family-quality.png`（脚本数据图：LCB/GPQA/HumanEval/MBPP 的 teacher vs Kwen；附 RULER 均值与 CWE 端点）。
- 内链：GLM-5.4 循环篇（循环 Transformer 前作，一句带过）。

### ## 三、23 层变 24 层 KDA + 8 层 ES-KDA：不是重训（约 330 字）
- Qwen3.5-4B config（HF，检索 2026-12-19）：`num_hidden_layers=32`、`layer_types` 24×`linear_attention` + 8×`full_attention`（每 4 层一个 full attention，`full_attention_interval=4`）、`head_dim=256`、`hidden_size=2560`、`Qwen3_5ForConditionalGeneration`；2B 为 24 层（18+6）、hidden 2048。
- KDA 来自 Kimi Linear（arXiv:2510.26692，2025）；KDA/ES-KDA 本体与 GDN 的差异只写一句（KDA 是 Kimi 那套线性注意力核心，本篇复用的是它的 k-th order 结构）。
- 流程：teacher 投影与 GDN decay 迁移 → Stage 0 只练 mixer → Stage 1 全模型 CE；这是“把已训模型换发动机”，不是再训一个同尺寸模型。
- 边界：0.8B 消融（41.70→25.09）同时改初始化，不可外推到 2B/4B；27B 只跑 Stage 0 0.3 epoch（附录 B）不与 2B/4B 并列表；论文未做 RL/OPD，推理缺口能否补回未裁决；abs/HTML 无代码/HF 链接。
- 图 03：`03-all-loop-conversion.png`（脚本示意：3:1 混合层 → KDA+ES-KDA 全循环 + 两阶段训练 token 数）。
- 内链：Kimi K3 KDA 篇（KDA 前作）。

### ## 四、理论上限与混合分工：为什么“多走几圈”不是同一道题（约 300 字）
- 29078 定理（v1，2026-12-17，abs comment Accepted at ICLR 2027）：循环参数-计算前沿
  $$\Theta\left((JT)^{-1/d}\right)$$
  其中 $J$ 是模块数、$T$ 是每个模块调用次数、$d$ 是维度；J=4,T=12 时同等模块调用次数下，调用顺序可影响误差率，W=18 vs 42。口径：exact arithmetic、worst-case、输入无关固定调用序列，**不是训练可达保证**；Appendix E 只降 RMSE 5.5–10.2%（作者自认无法分离近似与优化）。
- 28608（MBZUAI）：5×1.3B 受控系列 0/1/2/4/8-of-24 softmax；8 层时事实回忆的 recurrent 效应缩到 0.05–0.15，但答案仍可线性解码 0.55–0.83（Gated DeltaNet）/1.00（DeltaNet）；末 5% prompt 重建 recurrent state 会丢指令语言（Qwen3.5-4B 0.27、9B 0.40）。本篇只作侧栏，一句带过，不抢 12-24 篇。
- 图 04：`04-theory-and-split.png`（脚本示意：循环参数-计算前沿 + 混合记忆分工两栏，不写中文进公式）。

### ## 五、国产锚点：Qwen3.5 的 3:1 混合结构（约 260 字）
- Qwen3.5-4B/2B 公开 config 参数（见 §三；URL+检索日期 2026-12-19）；Kimi K3 官方：2.8T MoE / 104B 激活 / 1M 上下文，Hybrid Attention 每 block 3×KDA + 1×Gated MLA（3:1），可作同型背景；KDA 来源 Kimi Linear（arXiv:2510.26692）。
- 边界：论文是第三方研究者把 post-trained Qwen3.5 当 teacher 做转换，Qwen 官方未参与；DeepSeek-V4 的 CSA+HCA 本轮未核实，不写承重句。
- 图 05：`05-qwen35-config.png`（脚本表格：4B/2B 层数、24/8 与 18/6、head_dim 256、context 262144）。
- 内链：Kimi K3 架构篇。

### ## 六、回头算账：31 倍缓存不等于总显存（约 260 字）
- 回扣开头：三本账分开看——① 质量按任务族（RULER 均值 96.5% 但 CWE 47.20；LCB −30.14pp、GPQA −21.21pp；HumanEval/MBPP 略升）；② 内存分逻辑/请求页（82.25 MiB vs 131 MiB；4,158 MiB 是 4B teacher 的 request pages）；③ 时间分 recurrence/E2E 且 2K 反转（1.293 vs 1.440s）。
- 结论不是“全循环一无是处”，也不是“白捡”：128K 缓存/端到端收益是真的；代价集中在长跨度代码/科学推理；未做 RL/OPD，缺口可能补回但也可能补不回。
- 结尾开放问题：如果能省 31 倍请求缓存、换掉代码竞赛 30 分，你会在什么任务上换？
- 尾部 `<!-- HOT_ARTICLES -->`；话题标签 `#开源大模型技术揭秘 #全循环 #Qwen3.5 #线性注意力 #数解AI`。

## 三、配图计划（与 draft/weixin 同级，无 `images/` 前缀）

| 文件 | 类型 | 内容 | 数字约束 |
|---|---|---|---|
| `00-cover.png` | AI 无字底图 + 叠字（后续阶段） | 封面字：缓存省 31 倍 / 代码掉 30 分 | 与标题一致 |
| `01-memory-ledger.png` | 脚本数据图 | 4,158 vs 131 MiB（31.74×）；82.25 MiB 逻辑状态；2K 131 vs 115.5 | 只用 brief 数字 |
| `02-task-family-quality.png` | 脚本数据图 | LCB 71.47→41.33、GPQA 78.28→57.07、HumanEval 87.80→89.02、MBPP 66.60→67.80；RULER 96.5 vs CWE 47.2 | 只用 brief 数字 |
| `03-all-loop-conversion.png` | 脚本示意 | 3:1 GDN+attn → KDA+ES-KDA；Stage 0/1 token 数 | 只用 brief 数字 |
| `04-theory-and-split.png` | 脚本示意 | (JT)^(-1/d) 前沿 + 混合记忆分工 | 公式无中文 |
| `05-qwen35-config.png` | 脚本表格 | Qwen3.5-4B/2B config | 只用 HF config 数字 |

## 四、内链（已发布，微信 URL）

- 《GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？》 https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA
- 《加入 100 个 dummy token，算术能力飞涨 10.7 分》 https://mp.weixin.qq.com/s/kwnvH_nhchJjZdESQPlP9g
- 《Kimi K3：KDA 怎么撑住 1M 上下文？》 https://mp.weixin.qq.com/s/_RR5LLWgjGNm-qXdSdnAGA
- 《Kimi K3 架构怎么撑住 2.8T 参数？三轴拆给你看》 https://mp.weixin.qq.com/s/6GJ2781jJh-dqYswJ07dfA
- 《同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层》 https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA

## 五、边界与禁用清单

- 禁用「一道 LeetCode 题掉 30 分」「缓存从 4GB 降到 131MB 是总显存」「全循环全面提速」「代码能力整体掉」「96.5% 长上下文无敌」「Qwen 官方参与」「训练网络已被证明可达 (JT)^(-1/d)」。
- 数字白名单：96.5%、CWE 47.20 / teacher 99.60、MK-NIAH 70.00、MV-NIAH 91.00、FWE 93.33、S-NIAH 98.00；LCB 41.33 vs 71.47（−30.14pp）、GPQA 57.07 vs 78.28（−21.21pp）、HumanEval 89.02 vs 87.80、MBPP 67.80 vs 66.60、知识 92–97%；82.25 MiB / 131 / 4,158 / 31.74× / 2K 115.5 / 0.88×；16.846/10.226s/1.647×；2K 1.293/1.440s/0.898×；2B 1.554×；32 层 24+8、24 层 18+6、head_dim 256、hidden 2560/2048、context 262144；Stage 5.425B/44.076B；29078 W=18 vs 42；28608 effect 0.05–0.15、0.55–0.83、1.00、0.27、0.40。
- 不写「首次/唯一」；不做生产 serving/吞吐承诺（单 4090 batch1）。
- 所有论文为 v1 自报、无独立复现、无代码；Kwen 机构未核实（只写 4 位作者无机构署名）。

## 六、检查清单

- [ ] 开头第一段不是标题、不是 `##` 起首
- [ ] `##` ≥5；超 400 字节补 1 个 `###`
- [ ] 段落 300–600 字；醒目句独立成段
- [ ] 正文 ~2000 字，含尾部 ≤2500
- [ ] 公式 LaTeX，公式内无汉字；展示公式前后有人话
- [ ] 数字全部来自 brief 白名单
- [ ] 图片名无 `images/` 前缀；AI 概念图不承载数字
- [ ] 内链只用给定微信 URL
- [ ] 尾部只留 `<!-- HOT_ARTICLES -->`；无合集导航、无下一篇预告
- [ ] 文末 3–5 个话题标签
- [ ] 无日式上下中括号（U+300C/U+300D）
