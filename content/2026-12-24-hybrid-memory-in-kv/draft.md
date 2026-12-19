---
title: "换掉最终状态，答案一个都没变：混合模型的记忆其实写在 KV 里"
author: "数解AI"
date: 2026-12-24
type: "原创"
series: "开源大模型技术揭秘"
digest: "query 时换掉最终 recurrent state，答案 0% 翻转；换 KV cache，99–100% 翻转；prefill 期换 recurrent 块贡献却翻 100%。Princeton 在 4+1 个 hybrid 模型上把记忆分工写成 Compute-Commit-Retrieve。"
cover: "00-cover.png"
keywords:
  - 混合模型
  - KV缓存
  - 线性注意力
  - Qwen3.5
  - 记忆
wechatUrl: ""
---

假设一个 3:1 的混合模型（每 4 层包含 3 层线性或循环状态层、1 层全注意力层），在读完一段上下文准备作答时，每处理一个 token 都会同时更新 recurrent state 与 KV cache。当模型真正回答问题时，答案究竟藏在哪一份记忆里？

Princeton 团队的一组反事实干预给出了极为鲜明的对照：在 query 阶段把最终 recurrent state 换掉，答案翻转率是 **0%**；改成在 query 阶段换 KV cache，答案翻转率跳到 **99–100%**。

这是否意味着 recurrent state 白算了？不是。如果在 prefill 阶段把 recurrent 块的贡献换掉，答案翻转率同样会达到 **100%**。记忆分工的关键不在于“存在哪”，而在于“谁在 prefill 写、谁在 query 读”——即论文提出的 **Compute-Commit-Retrieve**。

## 一、两个开关：换 state 翻 0%，换 KV 翻 99–100%

arXiv:2612.23920v1（2026 年 12 月 15 日公开，作者为 Princeton 大学的 Yihao Liang 与 Niraj K. Jha，cs.CL，无代码链接）围绕混合语言模型（hybrid LM）的记忆读写路径做了受控因果干预。实验构造了共享同一 query 但对应不同答案的 base context A 与反事实 context B，每个任务先生成 300 组候选对并经过 clean-correct 过滤，随后在 query 阶段或 prefill 阶段做替换，观察 answer margin 与 preference flip 的变化。

测试覆盖 4 个主测 checkpoint 与 1 个附录 checkpoint：Qwen3.5-9B（32 层，含 24 层 GDN 与 8 层全注意力，dense）、Qwen3.6-27B（64 层，48 层与 16 层配置，dense）、Qwen3.6-35B-A3B（40 层，30 层与 10 层配置，MoE 路由为 256 专家选 top-8）、Nemotron-3-Nano-4B（42 层，21 层 Mamba-2 与 4 层对应配置，dense），以及附录的 Nemotron-3-Nano-30B-A3B（52 层，23 层 Mamba-2 与 6 层对应配置，MoE）。

结果显示，query 阶段替换最终 recurrent state 的答案翻转率为 **0%**，替换 KV cache 的翻转率则为 **99–100%**，说明 query 时刻决定答案走向的主要是 KV cache。这与此前关于 KV 压缩后证据链断裂与权限反转的讨论形成对照——可参见《KV 缓存留下了 90% 的关键 token，为什么答案还是错的？》（https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ ）与《同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层》（https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA ）。

![query 阶段替换 recurrent state 与 KV cache 的答案翻转率对比](01-swap-flip.png)

## 二、时间差：prefill 写 KV，query 读 KV

把干预时机拉回 prefill 阶段，结果发生反转：prefill 期用反事实替换 recurrent 块的贡献，答案翻转率达到 **100%**；替换 attention 块的贡献，翻转率不超过 **10%**（在 9B 模型上做 depth-matched 或 count-matched 对照后，翻转率依然不超过 **10%**）。简言之，query 阶段 KV 的控制作用远强于 state，而 prefill 阶段 recurrent 的贡献远强于 attention。

只保留其中一份记忆时，分工更加明确：保留反事实对应的 KV*（同时把 recurrent state 复位为 $S_A$），可保住 **70–93%** 的 answer-margin shift 与 **96–100%** 的 source preference；只保留 S*（同时把 cache 复位为 $\text{KV}_A$），翻转率为 **0%**，每题都会回到 A 的答案。在 8k token、SQuAD 200 段、推理链、对话与 200 词传记等外推场景下，KV*-only 能把 **93.7–100%** 的输出转向 B，S*-only 仅为 **3%** 及以下（需注意输出转移率与前述 margin shift 是两个不同指标，不可混用）。

![Compute-Commit-Retrieve 两阶段记忆流转概念图](02-compute-commit-retrieve.png)

机制上，recurrent 在 prefill 完成计算并 commit 到 KV，attention 把内容写入 KV，query 阶段再从 KV 中检索。需注意，Qwen 系列干预替换的是整 residual block（含 FFN；单换 mixer 为 19.2 logits、单换 FFN 为 19.8 logits、整块为 19.9 logits），未单独剥离 mixer，归因仅停留在 block 粒度。相关背景可参考《Kimi K3：KDA怎么撑住1M上下文？》（https://mp.weixin.qq.com/s/_RR5LLWgjGNm-qXdSdnAGA ）与《GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？》（https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA ）。

## 三、为什么“可解码”不等于“控制答案”

query 时换最终 recurrent state 翻 **0%** 答案，并不代表 state 没存信息。在 27B 与 35B-A3B 上，线性探针从 post-prefill recurrent matrix state 解码 isolated label 的准确率可达 **100%**（打乱标签后近随机），但 state swap 翻转的题目依然是 **0 对**；在 35B 上，state swap 仅移动 **6.8** logits，而 KV swap 移动 **15.5** logits。

### 深层 KV 与证据 token 的集中效应

进一步定位显示，效应集中在证据 token 与少数深层 attention KV 头的 value 向量上。27B 共 16 个 attention 层，只留前 12 层 KV 几乎不恢复，加上最后 4 层几乎全恢复；累计深度扫描中，recurrent prefill 在 macro-block 1 即达 **21.6** logits，query 阶段 KV 控制在 $d \le 12$ 时不超过 **0.11** logits，主要集中在最深 4 个 block（$d=13\text{–}16$）。实体-标签绑定多在名字 token（Nemotron-3-Nano 等 Mamba-2 在下一 token 经短因果卷积），读取时解析。这提示评估记忆系统时不能只看探针可解码，还要看干预效应与关键写入位置；相关稀疏路线可看《1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？》（https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ ）。

![线性探针解码准确率与因果干预翻转率及 logit 幅度对比](03-probe-vs-control.png)

## 四、边界与例外：不是“state 没用”

论文明确指出，query 阶段 state-swap 效应小，不能作为丢弃 recurrent state 或砍掉 recurrent 层的理由——它正是 prefill 阶段把信息写进 KV 的来源。

例外同样存在：prefill 阶段 MoE checkpoint 的 final state 保留更多 shift（$R_S = 0.29$，高于 dense 模型的 **0.07–0.12**），反映出专家路由与状态保留的差异；query 阶段 Nemotron-3-Nano-30B-A3B（Mamba-2 MoE）是唯一 state swap 会翻答案的 checkpoint（**11%**），其 $C_{\text{KV}} = 0.67$、KV 保留最少；在相隔数千 token 的两跳逆序任务中，final state 携带超三分之一效应（$R_S$ 约 **0.34–0.46**，主要在 9B 上），说明跨长距离多跳时状态仍承担部分桥梁作用。

学术边界上，Afendulev 等人（2026，EMNLP 2026 Findings，arXiv:2609.04434）通过 split-prefill 与 state-swap 指出 attention 侧重携带召回项、recurrence 侧重控制响应方式/语言/persona（语言保留 **70–80%**，仅 KV 时语言准确率约 **1%**）。本篇（2612.23920v1）并非“首次”做两阶段或状态交换，增量在于 4+1 checkpoint、prefill 内部块替换、定位证据 token 与深层 KV value、探针“可解码≠控制”及局部 KV 编辑；arXiv:2612.21548 则从时序窗口角度提供互补视角，两者并不冲突。

![混合模型例外情况与学术边界示意图](04-boundary-map.png)

## 五、局部编辑：改两个 token 的 KV 就够了

在受控的 SQuAD 局部编辑测试中，只覆写“被编辑人名 + 下一 token”这两处 KV，即可恢复 **84–93%** 的编辑答案，随机位置仅为 **0%**。编辑只需重算中位数 **4** 个 token，远低于常规重算的约 **100** 个 token，且不改动陈旧 state。

低比特量化诊断中，最深 4 层 attention KV 量化到 INT2 会使 EM 降至 **14–17%**，只量化浅层仍留 **29–85%** EM，只保 answer span 为 BF16 其余 INT2 可达 **96–99%** EM（随机位置保护仅 **6–12%**）。需要明确的是，这些 INT2 结果属于 oracle 诊断，并非可直接上线的部署策略；全文均为离线精度测试，论文未测量 wall-clock 耗时、显存开销与插删编辑场景。

![局部 KV 编辑准确率、重算 token 数与 INT2 量化诊断对比](05-local-edit.png)

## 六、国产模型怎么对号入座

HuggingFace `config.json` 显示，Qwen3.5-9B 共 **32** 层，`layer_types` 为 3 个 `linear_attention` 加 1 个 `full_attention` 循环 8 次（24 层线性 + 8 层全注意力，`full_attention_interval=4`），上下文 **262144**，16 头/4 KV，`head_dim` 为 **256**；Qwen3.6-27B 为 **64** 层（48 线性 + 16 全注意力，3:1），hidden **5120**，24 头/4 KV；Qwen3.6-35B-A3B 为 **40** 层（30 线性 + 10 全注意力，3:1），**256** 专家选 top-8，hidden **2048**。config 字段名为 `linear_attention`，“GDN”来自论文与技术报告命名。

同类结构中，Kimi K3 官方为 2.8T MoE（104B 激活、1M 上下文），Hybrid Attention 每 block 为 3×KDA + 1×Gated MLA（3:1）；DeepSeek-V4 模型卡（2026 年 4 月发布）则是 CSA + HCA 混合，属于不同混合路线，非 recurrent 与 attention 混合。Princeton 实验仅对开放权重 checkpoint 做受控干预，Qwen、Kimi、DeepSeek 均未参与，Nemotron config 未单独核查。

![Qwen3.5 与 Qwen3.6 配置文件关键参数对照表](06-config-map.png)

## 七、回到开头：记忆写在哪，决定你该测什么

回到开头，3:1 混合模型在 query 阶段换 state 翻 **0%**、换 KV 翻 **99–100%**，是因为 recurrent 在 prefill 阶段已完成计算并写入 KV（prefill 换 recurrent 块翻 **100%**）。评估多记忆系统应关注因果与“写入—读取”时序，结合证据 token、深层 KV value 与 MoE/多跳例外分析，不把离线精度等同线上加速，也不因 query 阶段 state swap 翻 **0%** 否定 recurrent 价值。

如果只能保留一份状态去修正错误回答，你会先换 KV 还是先换 recurrent？

<!-- HOT_ARTICLES -->

#开源大模型技术揭秘 #混合注意力 #KV缓存 #线性注意力 #数解AI