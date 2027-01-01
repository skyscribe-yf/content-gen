---
title: "算法公式三年未动，大模型RL仍然经历了三次范式转变"
author: "数解AI"
date: "2027-01-02"
type: "原理篇"
series: "开源大模型技术揭秘"
digest: "算法公式几乎没变，变的是 RL 的算力体量与异步基础设施。后训练算力占比从 AI2 2024 口径约 5% 升至 SemiAnalysis 4Q26 估算 55%，结合 Nathan Lambert 两讲与 OLMo 背景拆解三代配方换道及国产对照。"
cover: "00-cover.png"
keywords: ["强化学习", "后训练", "MOPD", "OPD", "OLMo"]
wechatUrl: ""
---

从ChatGPT爆火算起，这一波AI大潮下，强化学习方向似乎在经历着剧烈的变动，各种新算法变种被不断提出，然而细看根子上的策略梯度算法和2022年时候的PPO公式，你会发现其实核心的数学形式几乎未变。

知名开源模型AI2 OLMo的后训练负责人 Nathan Lambert最近两个月陆续公开了两场讲座，把“RL配方怎么变化”和“RL系统为什么必然异步”这两个问题，放在同一个视角下做了一次深度剖析。

值得一提的是，Nathan Lambert 曾任 AI2 OLMo 项目的后训练负责人，参与过 Tülu 2、Tülu 3 以及 OLMo 2、OLMo 3 的后训练工作，撰写《RLHF Book》并经营 Interconnects；他于 2026 年 6 月发布告别信离开 AI2，随后就创办了非营利机构 Trillium Labs。

他这两场回顾之所以有分量，很大程度上是因为 **OLMo 3** 走的是全开放 model flow 路线（官方博客于 2025 年 11 月发布，论文 arXiv:2512.13961 v1 于 2025 年 12 月提交）。

7B 与 32B 模型不仅公开权重，还公开了数据（Dolma 3 / Dolci）、代码、中间 checkpoint 以及涵盖 math、code、instruction following、chat 的 RL Zero 系列。它的价值不在于刷榜 SOTA，而在于提供了少有的可审计完整链路。

原版的视频内容有些长，个人觉得却是非常值得抽出碎片时间来仔细观看，非常有启发性。

## 后训练工具和配方

现代基于语言模型的后训练，所说的语境其实是比较笼统的。ChatGPT诞生之初的时候，后训练仅仅是一个相对预训练的一个后置阶段。

我记得Andrew Ng的Deep Learning Specialization课程里面安排的过渡时，先讲计算机视觉里面的迁移学习概念，然后到了NLP部分的后训练，就说这是迁移学习的一个时髦的叫法。

那时候的后训练包含了监督指令微调SFT, 以及训练一个用户打分的奖励模型，然后基于人类的偏好做相对偏弱的类似模仿学习的RL变种DPO, 然后得到的模型就可以拿，给人们使用了。这个过程中涉及的RL方法，被称作是基于人类反馈的强化学习，简称RLHF。

作为深度强化学习DRL祖师爷的图灵奖得主Sutton老爷子就非常不喜欢这类做法，称之为
非常弱的强化学习，甚至说这些技巧都不是真正的学习，而是基于对人类偏好的拙劣的模仿。

Nathan Lambert在他的视频中，则特意区分了所谓的**工具和配方**的差别：类似于SFT,RL,DPO这些方法，都是属于工具。将工具、数据和组合方式给固化下来的那些隐形的经验是配方。

决定不同模型团队之间的能力差距的，往往不在单一的工具方法论，而在于实际的复杂配方。

## 三条关键路径

围绕前面所说的奖励来源和训练方式，这几年来慢慢地演化出来了三条不同的路线。

第一个是最早ChatGPT所使用的**RLHF**(Reinforcement Learning from Human Feedback)，使用人类偏好比较数据做监督训练得到一个奖励模型，然后用这个奖励模型作为策略梯度算法中的值函数打分器，以便在梯度上升算法中提供信号，使用PPO算法来优化寻找最佳策略。

第二个关键路径是随着DeepSeek-R1的出圈迅速为人熟悉的**RLVR**路径(Reinforcement Learning with Verifiable Rewards)。这条路最初在2024年11月由Tulu3命名。

RLVR的关键想法是，使用机器可验证的结果来作为奖励，完全省去了人类偏好数据的标注和奖励模型的训练、拟合环节。

最初用于打分的奖励规则，基本依赖于数学答案，代码的单元测试等一些确定性规则，后续也被延伸到其它具有明确规则的系统上，比如形式化证明语言Lean代码等。

### 第三条路线：OPD 与 MOPD

第三条路线则是2026年逐渐热门起来的**OPD**路线(On Policy Distillation)。蒸馏这个词本来在AI技术语境下是中性的，所有公司都在用，本身也无所谓好坏。可惜随着海外几家AI巨头对国产模型的道德指控，这个词已经承受了太多负面含义。

OPD的核心不是让学生去机械背会老师写好的固定答案，而是让学生模型自己生成roll out轨迹，然后再由教师模型逐token给出反馈。反馈的办法，通常是基于reverse-KL散度。

基于OPD延伸而来现在比较流行的是**MOPD**：用多个不同的领域训练多个教师模型，然后通过OPD方法把多个教师的能力蒸馏合并到同一个学生模型里面去，最后发布合并的模型给用户。

![三代后训练配方演进时间线](01-three-recipes.png)

## 配方在怎么办

过去几年的配方之变，本质上都在于两个问题上：奖励从哪里来，和由谁去驱动训练。

第一代是 2022–2023 年 InstructGPT 与早期 ChatGPT 确立的 **RLHF** 三段式：先做 SFT，再收集人类偏好比较数据训练奖励模型，最后用 PPO 围绕奖励模型优化策略。

这套流程很好地对齐了对话语气与通用偏好，但也把上限卡在了人类标注的带宽和奖励模型幻觉上，相关机制可参见[RLHF怎么让模型选出好回答？](https://mp.weixin.qq.com/s/NJDuCLAEfDpILf2J9D6qLQ)。

2024 年随着 Llama 3 与 Tülu 3 推进开放配方并提出 RLVR，后训练开始向可验证任务倾斜，具体脉络见[RLVR：可验证奖励怎么重塑后训练？](https://mp.weixin.qq.com/s/NvemnDdtkinRKEbmtcckzA)。

### 从 RLVR 到 MOPD：痛点转移与路线切换

第二代是以 2025 年 DeepSeek-R1 为代表的规模化 **RLVR** 路线。

通过在数学、代码等可验证环境上扩大 RL 规模并配合 GRPO 家族方法，行业公开验证了“把 RL 做大就能长出推理能力”，整个研发重心也随之转向推理与智能体工具调用。

关于 GRPO 的机制与长程局限，可参考[GRPO为什么省显存，却撑不住长程任务？](https://mp.weixin.qq.com/s/t4sO-zC5v1_jq8hJT_YTGA)与[没人教它做一道题，DeepSeek 正确率凭什么从 15.6% 涨到 71%](https://mp.weixin.qq.com/s/PQj1EFBotvBTzwU7lVG9Ug)。

不过，Lambert也点出了 GRPO 本身带来的新问题。

同一个prompt 采样多条回复时，只有组内出现对错混合才会产生有效的梯度信号，推动梯度优化算法正常上升，**全对或全错的答案都会导致零梯度**，进而导致策略梯度算法REINFORCE基本框架失效。

同时GRPO算法对算力的分配显得太过于粗糙，大量推理预算消耗在简单题上，难题反而拿不到足够梯度，而简单的基准测试又很快趋于饱和。

Lambert也提到了 Michael Nukovich 提出的动态采样思路（给没有正确样本的 prompt 按概率再采一批），把采样预算往难题倾斜，但这类方法面向异步 RL 设计，在原始的同步设置下并不成立，想稳定跑赢标准 GRPO 依然困难。

第三代则是 2026 年走向台前的 **MOPD / OPD** 路线，前面已经简单介绍了一遍。

当不同领域各自适合不同的训练设置、优化器甚至组织分工时，先按领域分别训练多个教师模型，再通过在线策略蒸馏把多个教师的能力合进一个学生模型，成为一种新的合并思路（相对于在数据空间做 Mix-RL 或在权重空间做平均）。

可惜论文里面经常把这里的不同领域叫做专家，或者领域专家，如果不仔细区分，很容易和MoE的专家混为一谈。

小米 MiMo-V2-Flash 引入了 multi-teacher on-policy distillation 这一术语，DeepSeek 也在相关方向推进，Nemotron 3 Ultra 等模型采用了类似思路；在他看来，**on-policy distillation 是 2026 年真正值得关注的新变化**。

## 算力分配：RL从点缀对齐变成主战场

配方切换的背后，是后训练在整体算力分配上的地位反转。

在 AI2 早期做 OLMo 的阶段，后训练占训练总算力的**比例还大约只有 5%**。那时候的后训练还是不太被重视的，很多时候直接就认为是一种偏好对其。

直到2025 年 DeepSeek-R1 公开的技术细节中，预训练约 2.66M GPU-h，而 RL 约为 0.14M H800 GPU-h，RL 依然还是相对较小的部分。

到了 2026 年，格局依然发生了极为明显的变化。

根据 SemiAnalysis 的估算口径，Anthropic 与 OpenAI 的算力结构中，预训练占比从 1Q24 的 67% 降到 4Q26 的 7%，而 post-training / RL 则从 4–5% 升至 55%（此外线上推理估算约占 38%）。

Lambert则提到 2026 年前沿 RL 占比已跃升至 55–60% 量级（需注意这是估算数值，非实测统计）。**个别新模型的RL投入甚至已经追上或超过预训练**。

比如，Reflection AI 的 Beam 预训练低于 4.1M GB300 GPU-h，RL 约 7.1M GB300 GPU-h（超过 1.7 倍）；Thinking Machines 的 Inkling 2 Small 预训练估算约 0.11M，RL 约 0.44M（约 4 倍，预训练为估算值）。

成本量级也随之水涨船高。过去可能只需几百万美元量级投入，如今做前沿级别的 RL 运行已经迈向几千万甚至上亿美元级别。

后训练不再只是便宜的对齐环节或者点缀，而是摇身一变，成为了核心的算力去向。与此同时，前沿实验室越来越少公开基座模型，OLMo 这类全开放模型反而成了研究 RL 系统的公共底座。

![前后训练算力占比与典型投入对比](02-compute-flip.png)

## 训推不一致问题
其实前面说的RL训练方法，是需要模型一边做推理产生roll out,一边针对改进做策略梯度算法进行模型训练的。因为大模型的推理实在是很慢，每次走推梯度步之前都等待缓慢的推理roll out完成实在太浪费时间，大家不得不将两个部分给拆开并行做。

然而一旦这样拆开，马上就会遇到**TIM**（training-inference mismatch，训练-推理不匹配）这类系统层面的麻烦。

即便模型权重相同，训练框架和推理框架算出来的同一 token 的对数概率也可能是不一致。这种偏差主要来自两部分：一是数值与计算细节差异（如算子内核、并行切分、精度或量化设置不同），二是权重陈旧度（staleness，因为推理端采样时，用的可能是稍早一些时候的旧权重）。

这个问题之所以重要，是因为它触及到了RL训练的on policy假设的合理性，如果采样模型和策略模型之间的差异很大，那么RL过程本身就变成off policy了，而off policy的算法往往收敛更慢，噪音更大从而导致训练成本高企。

这也解释了为什么最近大模型厂商的技术报告里面会如此频繁地提到他们如何解决训推不一致难题。

## 为什么 RL 必然变成异步

经典 agent–environment 交互通常围绕状态、动作、状态转移、奖励与折扣因子展开。

到了 RLHF 与 RLVR 时代，状态近似于 prompt、动作对应输出 token，环境转移几乎消失，折扣因子也大多被简化或去掉。

而进入 agentic RL 后，多轮工具调用与外部环境反馈重新回到循环中，环境动态性再次变得显著。当把这类 RL 推向大规模推理与长上下文时，教科书里面写的同步执行算法到实际大规模后训练环节，根本走不通。

### 从同步空转到TIM治理

具体来说，空转问题其实是有两种因素：

一个是**同步交替时直接空转等待**。推理端（如 vLLM、SGLang 偏重低精度与高吞吐）和训练端（如 Megatron、TorchTitan 偏重高精度与数值稳定）往往是两套软件栈与并行切分方案；同步交替会有切换开销，拆开后又容易在节点间互相等待。

二是**长尾 rollout 带来的算力浪费**。生成序列的长度分布，往往是存在长尾的。少数特别长的推理轨迹会拖慢整个 batch。

以 OLMo 3 论文里面的研究为例，长度上限设为 32K、均值 14628 时，静态 batching 最多会浪费 54% 的算力；在 32B 模型实验中，推理用 20 个节点、训练用 8 个节点时，learner 甚至有 75% 的时间在等待。

解决问题的方法是**拆分 actor 与 learner，走向异步 off-policy**。把负责采样的 actor 和负责算梯度更新的 learner 解耦，各自按节奏跑起来，不再死等彼此。

即便出现一步甚至多步陈旧（one-step stale 等情况），打破了严格 on-policy 策略梯度的理论假设，但在工程上“真的能用”。只能说是略微近似即可吧。

再进一步就是引入 **in-flight updates**（如 PipelineRL，arXiv:2509.19128，2025 年 9 月）。

在推理还在进行时就推进权重更新，OLMo 3 论文 Table 23 显示 in-flight updates 达到 2949 tokens/s，明显高于 OLMo 2 基线的 881 tokens/s，GPU 利用率接近高水位，但代价是采样策略与更新策略之间的 off-policy 程度进一步加大。

然后就是 **TIM** 浮出水面。

当推理端和训练端存在算子内核、并行切分、精度/量化差异或权重延迟时，训练端算出的 token log prob 会偏离推理端采样时的真实分布。

MiniMax 2025 年相关工作曾画出训练概率与推理概率的散点对比并偏离对角线，将 LM head 改为 FP32 可显著缓解 mismatch；而在 MoE 模型中，路由决策对 TIM 尤为敏感，R3（arXiv:2510.11370，2025 年 10 月）提出在推理采样时记录路由选择、训练时加以重放，以降低路由漂移带来的影响。

好在还有不少东西在**分布偏移与漂移的修补工具箱**里面。

工程上通常会结合 TIS（截断重要性采样比值）在偏差与方差之间做取舍；针对 off-policy 采样导致 score 期望不再为零、从而产生系统性漂移（drift）的问题，score centering（arXiv:2609.20807，2026 年 9 月）通过减去 score 期望来消除这一 drift，代价是词表级别的开销，实操中可用 top-K 或额外采样少量 token（如额外采样 7 个 token 等近似方式）来估计。

此外，Sampler Replay（arXiv:2611.41862，2026 年 11 月）进一步在隐状态层面让训练端对齐采样端。

Lambert提到，这类修补方法在工业界可能早已在实践中使用，只是随着论文公开才被更广泛地讨论。

把这些拼在一起，Nathan Lambert 的总评很直白：前沿 RL **并没有多少凭空冒出来的全新算法公式，大量工作都花在吞吐、稳定性、数值精度和系统调度**上；前沿实验室在 RL 上并不是变出了什么魔法，而是把基础设施做得更快、更稳。

![强化学习异步化与 TIM 修补因果链](03-async-causal-chain.png)

## 国产大模型的现状：配方跟上了，infra 差距未收敛

把镜头拉回国内，国产大模型在 RL 配方的切换上其实相当敏捷。

前面已经说过，小米 MiMo-V2-Flash（arXiv:2601.02780，2026 年 1 月，309B 总参数 / 15B 激活）较早明确提出了 MOPD 命名。

DeepSeek-V4（arXiv:2606.19348，2026 年 4 月，V4-Pro 1.6T/49B、Flash 284B/13B）在 §5.1 中用 OPD 替代了 V3.2 阶段的 Mixed RL。

Kimi K3（arXiv:2607.24653，2026 年 7 月，2.8T/104B）则采用了多教师结合 MOPD 的路线。

GLM-5（arXiv:2602.15763，2026 年 2 月）在 §3.5 中一手报告的是 On-Policy Cross-Stage Distillation（即教师来自自身前序阶段的 checkpoint），后续论文 arXiv:2610.04272 将其归入 MOPD 采用者行列。

但如果把视角从“配方名称与模型版本”拉回到“系统工程与算力底座”，**差距并没有因为跟上了 MOPD/OPD 就自动缩小**。

配方层面的切换相对容易在论文与公开报告中对齐，但异步调度粒度、长尾 rollout 削峰、TIM 数值与路由对齐、score centering 落地细节等**属于工程方面的壁垒**，公开披露细节的还很少，大部分依然侧重于算法本身。

加上算力极度紧缺的现实约束，国产大模型的系统能力依然存在较大不确定性。进入 2027 年，异步 RL 工程、RL scaling ladder、推理效率、算力分配以及多智能体 scaling laws 都是值得持续观察的点。

![国产 RL 范式演进与最新公开权重概览](04-domestic-timeline.png)

## 公式没改，大模型RL如何换了三代范式

回到开头的问题：2022 年的策略梯度与 PPO 公式今天还在被使用，变的是奖励来源（从人类偏好到可验证规则再到多领域教师蒸馏）、团队结构（从单一流程走向多教师与多优化器协作）、算力分配（从早期约 5% 的小头变成前沿的主要去向）以及系统约束（从同步交互走向异步 off-policy 与 TIM 修补）。

### 瓶颈在基础设施，不在公式

在方法上，研究 RL 的数学依然非常有价值——能从公式走到 PyTorch loss 才能真正看懂算法变化——但现实瓶颈反而更多卡在基础设施上。

给 RL 建立 **scaling ladder、推理效率、算力分配以及多智能体 scaling laws**，是作者眼中最值得投入的开放问题。对国内团队而言，配方跟上了只是第一步，异步系统细节与算力预算的差距何时收敛，将在 2027 年继续接受时间的检验。

你觉得国产和前沿实验室在 RL infra 上差的是工程文化、算力预算，还是公开程度？欢迎留言讨论。

如果这篇对你有用，欢迎点赞、收藏，转给正在做 RL 后训练的同事。也欢迎在评论区聊聊你看到的 RL 工程细节。关注“数解AI”，新文第一时间推给你。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[RLHF怎么让模型选出好回答？](https://mp.weixin.qq.com/s/NJDuCLAEfDpILf2J9D6qLQ)  
[RLVR：可验证奖励怎么重塑后训练？](https://mp.weixin.qq.com/s/NvemnDdtkinRKEbmtcckzA)  
[GRPO为什么省显存，却撑不住长程任务？](https://mp.weixin.qq.com/s/t4sO-zC5v1_jq8hJT_YTGA)  
[没人教它做一道题，DeepSeek 正确率凭什么从 15.6% 涨到 71%](https://mp.weixin.qq.com/s/PQj1EFBotvBTzwU7lVG9Ug)  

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
- Tülu 3 (arXiv:2411.15124): https://arxiv.org/abs/2411.15124
- GLM-5 采用者二手论文 (arXiv:2610.04272): https://arxiv.org/abs/2610.04272
- Hugging Face 官方组织模型元数据（检索日 2026-12-26）: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214 , https://huggingface.co/zai-org/GLM-5.4 , https://huggingface.co/Qwen/Qwen4-35B-A3B , https://huggingface.co/moonshotai/Kimi-K3.1-Pro , https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-MOPD , https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash
- Alex Alemi, *KL is All You Need* (blog.alexalemi.com, 2024-01): https://blog.alexalemi.com/kl-is-all-you-need.html

#强化学习 #后训练 #MOPD #OLMo #数解AI
