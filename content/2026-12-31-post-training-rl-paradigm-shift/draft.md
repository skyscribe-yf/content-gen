---
title: "算法公式三年没改，大模型 RL 为什么还是换了三代？"
author: "数解AI"
date: "2026-12-31"
type: "原理篇"
series: "开源大模型技术揭秘"
digest: "算法公式几乎没变，变的是 RL 的算力体量与异步基础设施。后训练算力占比从 AI2 2024 口径约 5% 升至 SemiAnalysis 4Q26 估算 55%，结合 Nathan Lambert 两讲与 OLMo 背景拆解三代配方换道及国产对照。"
cover: "00-cover.png"
keywords: ["强化学习", "后训练", "MOPD", "OPD", "OLMo"]
wechatUrl: ""
---

一个每年烧几千万甚至上亿美元跑强化学习的团队，翻开 2022 年的策略梯度与 PPO 公式，会发现核心数学形式几乎没改。但后训练的配方已经换了三代，算力账本也翻了个面。

AI2 OLMo 后训练负责人 Nathan Lambert 在 2026 年 11 月和 12 月公开了两场讲座，把“配方怎么换道”和“RL 系统为什么必然异步”放在同一个视角下讲透了。公式没改，为什么整个行业的 RL 玩法像换了个行业？国产大模型在这场迁移里又跟到了哪一步？

## 一、先把几个核心概念和讲者背景摆清楚

在进入具体拆解前，先对齐几个贯穿全篇的术语与机制。后训练（post-training）指的是预训练之后进行的 SFT、RL、DPO 等训练阶段的总称。Nathan Lambert 在讲座中特别区分了“工具”与“配方”：SFT、RL、DPO 这些属于工具，而把工具、数据和组合方式固定下来的隐性经验才是配方，不同团队之间的差距往往卡在配方而不是单一算法名。

围绕奖励来源与训练方式，这几年演化出了三条关键路线。**RLHF** 是用人类偏好比较训练奖励模型（reward model），再用 PPO 等算法优化策略；**RLVR** 则是可验证奖励强化学习（由 Tülu 3 在 2024 年 11 月命名），用数学答案、代码单测等确定性规则或验证器打分，省去了人类偏好标注与奖励模型拟合环节。到了 2026 年，**OPD** 指的是 on-policy distillation（在线策略蒸馏），核心不是让学生去背老师写好的静态答案，而是让学生自己生成 rollout 轨迹，再由教师模型逐 token 给出反馈（通常用 reverse-KL 散度）；**MOPD** 则是 multi-teacher on-policy distillation，先按不同领域训练多个教师模型，再通过在线策略蒸馏把多个教师的能力合并进同一个学生模型。

当训练与推理拆开或进入多轮生成时，**TIM**（training-inference mismatch，训练-推理不匹配）成为系统层面的常见麻烦。即便模型权重相同，训练框架和推理框架算出来的同一 token 对数概率也可能不一致。这种偏差主要来自两部分：一是数值与计算细节差异（如算子内核、并行切分、精度或量化设置不同），二是权重陈旧度（staleness，推理端采样时用的是稍早一步的旧权重）。

讲者 Nathan Lambert 曾任 AI2 OLMo 项目的后训练负责人，参与过 Tülu 2、Tülu 3 以及 OLMo 2、OLMo 3 的后训练工作，撰写《RLHF Book》并经营 Interconnects；他于 2026 年 6 月发布告别信离开 AI2，随后创办非营利机构 Trillium Labs。

他这两场回顾之所以有分量，很大程度上是因为 **OLMo 3** 走的是全开放 model flow 路线（官方博客于 2025 年 11 月发布，论文 arXiv:2512.13961 v1 于 2025 年 12 月提交）。7B 与 32B 模型不仅公开权重，还公开了数据（Dolma 3 / Dolci）、代码、中间 checkpoint 以及涵盖 math、code、instruction following、chat 的 RL Zero 系列；随后的 OLMo 3.1（2025 年 12 月更新）32B Think 在 224 GPU 上续训 RL 21 天，在 AIME（+5）、ZebraLogic（+4）、IFEval（+4）、IFBench（+20）上带来提升（均为论文与官方更新口径）。它的价值不在于刷榜 SOTA，而在于提供了少有的可审计完整链路。关于 OPD 的具体机制以及“换更强的老师为什么反而可能崩溃”，我们在[换个更强的老师，模型训练为什么反而崩溃了](https://mp.weixin.qq.com/s/kz8N8jQKnwOD6GUCfdtc6w)中已有专门拆解，这里只看它在整个范式谱系里的位置。

![三代后训练配方演进时间线](01-three-recipes.png)

## 二、配方三代：每次换道，换的是什么

回看过去几年，大模型后训练配方的每一次换道，本质上都在改变“奖励从哪来”以及“由谁去驱动训练”。

第一代是 2022–2023 年 InstructGPT 与早期 ChatGPT 确立的 **RLHF** 三段式：先做 SFT，再收集人类偏好比较数据训练奖励模型，最后用 PPO 围绕奖励模型优化策略。这套流程对齐了对话语气与通用偏好，但也把上限卡在了人类标注带宽和奖励模型幻觉上，相关机制可参见[RLHF怎么让模型选出好回答？](https://mp.weixin.qq.com/s/NJDuCLAEfDpILf2J9D6qLQ)。2024 年随着 Llama 3 与 Tülu 3 推进开放配方并提出 RLVR，后训练开始向可验证任务倾斜，具体脉络见[RLVR：可验证奖励怎么重塑后训练？](https://mp.weixin.qq.com/s/NvemnDdtkinRKEbmtcckzA)。

### 从 RLVR 到 MOPD：痛点转移与路线切换

第二代是以 2025 年 DeepSeek-R1 为代表的规模化 **RLVR** 路线。通过在数学、代码等可验证环境上扩大 RL 规模并配合 GRPO 家族方法，行业公开验证了“把 RL 做大就能长出推理能力”，整个研发重心也随之转向推理与智能体工具调用。关于 GRPO 的机制与长程局限，可参考[GRPO为什么省显存，却撑不住长程任务？](https://mp.weixin.qq.com/s/t4sO-zC5v1_jq8hJT_YTGA)与[没人教它做一道题，DeepSeek 正确率凭什么从 15.6% 涨到 71%](https://mp.weixin.qq.com/s/PQj1EFBotvBTzwU7lVG9Ug)。

不过，讲者也点出了 GRPO 带来的新痛点。同一 prompt 采样多条回复时，只有组内出现对错混合才会有有效梯度，全对或全错会导致零梯度；同时算力分配显得粗糙，大量推理预算消耗在简单题上，难题反而拿不到足够梯度，而简单基准又很快趋于饱和。讲座中也提到了 Michael Nukovich 提出的动态采样思路（给没有正确样本的 prompt 按概率再采一批），把采样预算往难题倾斜，但这类方法面向异步 RL 设计，在旧同步设置下并不成立，想稳定跑赢标准 GRPO 依然困难。

第三代则是 2026 年走向台前的 **MOPD / OPD** 路线。当不同领域各自适合不同的训练设置、优化器甚至组织分工时，先按领域分别训练多个教师模型，再通过在线策略蒸馏把多个教师的能力合进一个学生模型，成为一种新的合并思路（相对于在数据空间做 Mix-RL 或在权重空间做平均）。Nathan Lambert 在讲座中指出，小米 MiMo-V2-Flash 引入了 multi-teacher on-policy distillation 这一术语，DeepSeek 也在相关方向推进，Nemotron 3 Ultra 等模型采用了类似思路；在他看来，on-policy distillation 是 2026 年真正值得关注的新变化。

## 三、算力账倒转：RL 从“拿剩饭”变成主战场

配方换道的背后，是后训练在整体算力账本上的地位反转。

在 AI2 早期做 OLMo 的阶段，讲者口播口径显示 post-training 占训练算力的比例大约只有 5%。到了 2025 年 DeepSeek-R1 公开的技术细节中（讲座幻灯片口径），预训练约 2.66M GPU-h，而 RL 约为 0.14M H800 GPU-h，RL 依然只是相对较小的部分。

到了 2026 年，格局明显变化。根据 SemiAnalysis 的估算口径，Anthropic 与 OpenAI 的算力结构中，预训练占比从 1Q24 的 67% 降到 4Q26 的 7%，而 post-training / RL 则从 4–5% 升至 55%（此外线上推理估算约占 38%）；讲者口播中也提到 2026 年前沿 RL 占比已跃升至 55–60% 量级（需注意这是估算与口播口径，并非实测统计）。个别新模型的 RL 投入甚至已经追上或超过预训练：讲座幻灯片显示，Reflection AI 的 Beam 预训练低于 4.1M GB300 GPU-h，RL 约 7.1M GB300 GPU-h（超过 1.7 倍）；Thinking Machines 的 Inkling 2 Small 预训练估算约 0.11M，RL 约 0.44M（约 4 倍，预训练为估算值）。

成本量级也随之抬升。过去拿一阶近似配方可能只需几百万美元量级投入，如今做前沿级别的 RL 运行已经迈向几千万甚至上亿美元级别（讲座口径为 O($50M+/yr)）。后训练不再是便宜的收尾环节，而是核心算力去向；与此同时，前沿实验室越来越少公开基座模型，OLMo 这类全开放模型反而成了研究 RL 系统的公共底座。

![前后训练算力占比与典型投入对比](02-compute-flip.png)

## 四、为什么 RL 必然变成异步工程：一条因果链

经典 agent–environment 交互通常围绕状态、动作、状态转移、奖励与折扣因子展开；到了 RLHF 与 RLVR 时代，状态近似于 prompt、动作对应输出 token，环境转移几乎消失，折扣因子也大多被简化或去掉；而进入 agentic RL 后，多轮工具调用与外部环境反馈重新回到循环中，环境动态性再次变得显著。当把这类 RL 推向大规模推理与长上下文时，同步执行的教科书假设就会在工程上卡死。

### 从同步空转到 TIM 治理：工程因果链

顺着 Nathan Lambert 第二场讲座的脉络，这条演进是一条环环相扣的因果链：

第一步是**同步交替时的空转**。推理端（如 vLLM、SGLang 偏重低精度与高吞吐）和训练端（如 Megatron、TorchTitan 偏重高精度与数值稳定）往往是两套软件栈与并行切分方案；同步交替会有切换开销，拆开后又容易在节点间互相等。

第二步是**长尾 rollout 带来的算力浪费**。生成序列长度分布往往存在长尾，少数特别长的推理轨迹会拖慢整个 batch。以 OLMo 3 论文 §4.4.3 为例，长度上限设为 32K、均值 14628 时，静态 batching 最多会浪费 54% 的算力（讲者口播常概括为“约 50%”）；在 32B 模型实验中，推理用 20 个节点、训练用 8 个节点时，learner 甚至有 75% 的时间在等待。

第三步是**拆分 actor 与 learner，走向异步 off-policy**。把负责采样的 actor 和负责算梯度更新的 learner 解耦，各自按节奏跑起来，不再死等彼此。即便出现一步甚至多步陈旧（one-step stale 等情况），打破了严格 on-policy 策略梯度的理论假设，但在工程上“真的能用”。

第四步是进一步引入 **in-flight updates**（如 PipelineRL，arXiv:2509.19128，2025 年 9 月）。在推理还在进行时就推进权重更新，OLMo 3 论文 Table 23 显示 in-flight updates 达到 2949 tokens/s，明显高于 OLMo 2 基线的 881 tokens/s，GPU 利用率接近高水位，但代价是采样策略与更新策略之间的 off-policy 程度进一步加大。

第五步是 **TIM** 浮出水面。当推理端和训练端存在算子内核、并行切分、精度/量化差异或权重延迟时，训练端算出的 token log prob 会偏离推理端采样时的真实分布。MiniMax 2025 年相关工作曾画出训练概率与推理概率的散点对比并偏离对角线，将 LM head 改为 FP32 可显著缓解 mismatch；而在 MoE 模型中，路由决策对 TIM 尤为敏感，R3（arXiv:2510.11370，2025 年 10 月）提出在推理采样时记录路由选择、训练时加以重放，以降低路由漂移带来的影响。

第六步是**分布偏移与漂移的修补工具箱**。工程上通常会结合 TIS（截断重要性采样比值）在偏差与方差之间做取舍；针对 off-policy 采样导致 score 期望不再为零、从而产生系统性漂移（drift）的问题，score centering（arXiv:2609.20807，2026 年 9 月）通过减去 score 期望来消除这一 drift，代价是词表级别的开销，实操中可用 top-K 或额外采样少量 token（如额外采样 7 个 token 等近似方式）来估计；此外，Sampler Replay（arXiv:2611.41862，2026 年 11 月）进一步在隐状态层面让训练端对齐采样端。讲者提到，这类修补方法在工业界可能早已在实践中使用，只是随着论文公开才被更广泛地讨论。

把这些拼在一起，Nathan Lambert 的总评很直白：前沿 RL 并没有多少凭空冒出来的全新算法公式，大量工作都花在吞吐、稳定性、数值精度和系统调度上；前沿实验室在 RL 上并不是变出了什么魔法，而是把基础设施做得更快、更稳。

![强化学习异步化与 TIM 修补因果链](03-async-causal-chain.png)

## 五、国产大模型跟到哪了：配方跟上了，infra 差距未收敛

把镜头转回国内，国产大模型在 RL 配方的切换上其实相当敏锐。公开论文显示，小米 MiMo-V2-Flash（arXiv:2601.02780，2026 年 1 月，309B 总参数 / 15B 激活）较早明确提出了 MOPD 命名；DeepSeek-V4（arXiv:2606.19348，2026 年 4 月，V4-Pro 1.6T/49B、Flash 284B/13B）在 §5.1 中用 OPD 替代了 V3.2 阶段的 Mixed RL；Kimi K3（arXiv:2607.24653，2026 年 7 月，2.8T/104B）则采用了多教师结合 MOPD 的路线。GLM-5（arXiv:2602.15763，2026 年 2 月）在 §3.5 中一手报告的是 On-Policy Cross-Stage Distillation（即教师来自自身前序阶段的 checkpoint），虽然后续二手论文 arXiv:2610.04272 将其归入 MOPD 采用者行列，但严谨起见仍应以一手报告的跨阶段蒸馏为准，不能直接写成多域教师 MOPD；此外，MiniMax-M1（arXiv:2506.13585，2025 年 6 月，提出 CISPO）走的是另一条 RL 算法路线，不属于 MOPD。

截至检索日 2026-12-26，从 Hugging Face 官方组织公开权重与 `config.json` 的基础结构信息来看，几家代表性团队的最新公开权重也已迭代到新一批版本（以下参数与时间均以检索日公开元数据为准，具体训练配方未在 `config.json` 中体现）：

| 模型名称 | 公开/创建日期 | 架构与规模关键字段（config.json 摘要） |
| :--- | :--- | :--- |
| DeepSeek-V4.1-Flash-1214 | 2026-12-12 | 40 层，384 路由专家 / 1 共享专家，top-6，词表 129280 |
| GLM-5.4 | 2026-12-01 | 78 层，256 专家 / 1 共享专家，top-8，first_k_dense_replace=3 |
| Qwen4-35B-A3B | 2026-12-03 | 40 层，256 专家，top-8，词表 248320 |
| Kimi-K3.1-Pro | 2026-11-02 | 93 层，896 专家 / 2 共享专家，top-16，dense=1 |
| MiMo-V2.6-Pro-MOPD | 2026-09-27 | 70 层，384 专家，top-8 |
| MiniMax-M3.1-Flash | 2026-10-17 | 60 层，1 共享专家，top-4 |

但如果把视角从“配方名称与模型版本”拉回到“系统工程与算力底座”，差距并没有因为跟上了 MOPD/OPD 就自动抹平。配方层面的切换相对容易在论文与公开报告中对齐，但异步调度粒度、长尾 rollout 削峰、TIM 数值与路由对齐、score centering 落地细节等属于重工程壁垒，公开披露远少于算法名本身，叠加算力预算的现实约束，系统能力依然存在不确定性。因此，看到国产模型命名或采用 MOPD 就宣布基础设施层面已经全面领先，显然还为时过早；进入 2027 年，异步 RL 工程、RL scaling ladder、推理效率、算力分配以及多智能体 scaling laws 都是值得持续观察的看点。

![国产 RL 范式演进与最新公开权重概览](04-domestic-timeline.png)

## 六、回到开头：公式没改，为什么换了三代

回到开头的问题：2022 年的策略梯度与 PPO 公式今天还在用，变的是奖励来源（从人类偏好到可验证规则再到多领域教师蒸馏）、团队结构（从单一流程走向多教师与多优化器协作）、算力账（从早期约 5% 的小头变成前沿的主要去向）以及系统约束（从同步交互走向异步 off-policy 与 TIM 修补）。

在方法上，研究 RL 数学依然有价值——能从公式走到 PyTorch loss 才能真正看懂算法变化——但现实瓶颈更多卡在基础设施上。给 RL 建立 scaling ladder、推理效率、算力分配以及多智能体 scaling laws，是讲者眼中最值得投入的开放问题。对国内团队而言，配方跟上了只是第一步，异步系统细节与算力预算的差距何时收敛，将在 2027 年继续接受检验。

你觉得国产和前沿实验室在 RL infra 上差的是工程文化、算力预算，还是公开程度？欢迎留言。

<!-- HOT_ARTICLES -->

#强化学习 #后训练 #MOPD #OLMo #数解AI

## 参考资料与数字溯源
- Nathan Lambert, *Today's Most Impactful Post-Training Research Directions* (2026-11-28 上传 / 2026-11-20 Cornell 讲座及 slides): https://natolambert.com/slides/2026/cornell-post-training/talk.pdf
- Nathan Lambert, *From Classical RL to Frontier LLMs* (2026-12-17 上传 / CS4789 slides): https://rlhfbook.com/teach/Cornell-CS4789-2026/slides.pdf
- OLMo 3 官方博客与论文 (arXiv:2512.13961): https://allenai.org/blog/olmo3
- PipelineRL (arXiv:2509.19128): https://arxiv.org/abs/2509.19128
- R3 (arXiv:2510.11370): https://arxiv.org/abs/2510.11370
- Score Centering (arXiv:2609.20807): https://arxiv.org/abs/2609.20807
- Sampler Replay (arXiv:2611.41862): https://arxiv.org/abs/2611.41862
- MiMo-V2-Flash (arXiv:2601.02780): https://arxiv.org/abs/2601.02780
- GLM-5 (arXiv:2602.15763): https://arxiv.org/abs/2602.15763
- DeepSeek-V4 (arXiv:2606.19348): https://arxiv.org/abs/2606.19348
- Kimi K3 (arXiv:2607.24653): https://arxiv.org/abs/2607.24653
- MiniMax-M1 (arXiv:2506.13585): https://arxiv.org/abs/2506.13585
- Hugging Face 官方组织模型元数据（检索日 2026-12-26）: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214 , https://huggingface.co/zai-org/GLM-5.4 , https://huggingface.co/Qwen/Qwen4-35B-A3B , https://huggingface.co/moonshotai/Kimi-K3.1-Pro , https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-MOPD , https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash
