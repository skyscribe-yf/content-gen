---
title: "GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？"
author: "数解AI"
date: "2026-11-28"
type: "原理篇"
series: "Latent 思维链"
digest: "循环 Transformer 把深度变成可复用计算资产，扩展的是知识操纵而非存储；拆解 GLM-5.4 的 28 层 ×2 与 2–3T 官方宣称。"
cover: "00-cover.png"
keywords: "GLM-5.4, Loop Transformer, 循环深度, latent reasoning, 推理算力"
wechatUrl: "https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA"
---

2026 年 11 月 23 日，智谱发布 GLM-5.4。750B 底座，中间 28 层循环两遍，官方称智能水平达到 2–3T 级。三天前（11 月 20 日），Thinking Machines 的 Inkling 2 Mini 也上场了。它让 24 层跑出 48 次层应用，用约 1/5 有效激活追平阿里 Qwen3.8-27B 总分。同一周两款循环架构模型接连亮相，把一个老问题推到台前：不堆参数，只让同一组层多跑几遍，多出来的智能到底从哪来？

给 agent 选主力，我第一眼盯每任务实际花销和有效算力，而不是总参吹多大

要让「2–3T 级」这句话可核，得先看清循环到底改了什么。

## 一、750B 只跑两遍，怎么敢说 2–3T

GLM-5.4 是智谱首款 Loop Transformer 旗舰。它在 GLM-5 的 78 层存储上，让前 26 层 prelude 与后 24 层 coda 保持单遍。中间 28 层循环两遍，每个 token 因此经历 106 次层应用。关键前提是：它把已预训练基座继续训练改造成循环模型，不是从零训练。官方明确指出，从零训练的循环（looped）模型在相同预训练算力下仍落后于非共享模型。

「2–3T 级」是官方给出的等价宣称，指向有效深度的能力等价，不是参数量。官方英文表述是「与 2T–3T 参数模型相当」，中文文档写「智能水平达到 2-3T 级模型」。不过限定条件也得说清楚：官方发布页没有旗舰级基准表，截至 2026-11-26 也没有第三方复现。唯一公开的受控对照，是 30B 消融。28 层循环两遍不是把 750B 扩成 2–3T 参数，而是把同一组权重的有效计算深度拉长。

看到跨档宣称，我先看同算力对照和硬榜，不信单点吹出来的越级神话

## 二、循环改了什么：把深度变成可复用的资产

标准 Transformer 的深度等于唯一层数，参数随层数线性增长。Loop Transformer 让共享 block $C$ 在前向里反复执行 $P$ 轮，用同一套权重换取更长的计算路径：

$$
h^{(p)} = C\left(h^{(p-1)}\right),\quad p=1,\dots,P
$$

公式说的是：第 $p$ 轮隐状态由同一共享模块 $C$ 迭代更新 $P$ 次，有效深度达到 $P \cdot |C|$，但参数仍只存一份。落到每 token 的层应用数：

$$
L_{\text{app}} = |P| + P\,|C| + |D| = 26 + 2\times28 + 24 = 106
$$

$|P|=26$ 是 prelude 层数，$|C|=28$ 是循环核层数，$|D|=24$ 是 coda 层数，合计 106 次。Inkling 2 Mini 同构：6 + 3×12 + 6 = 48。只循环中段，是因为首尾层负责 token 嵌入与输出表示的转换，中段更集中做抽象组合与多步推理。Inkling 官方实验里，中段循环在 27/28 项评测胜出，末段循环只有 1/28。循环把「深度」从静态参数量拆成了可复用的前向计算步数。多走一遍要付什么代价？显存和速度这两笔账，官方用三项工程改动压了下来。

![78 层存储与 106 次层应用](01-loop-architecture.png)

## 三、多跑一遍，为什么没多花一份显存

如果让隐状态无约束地反复穿过同一组层，工程上会遇到两个问题。一个是直接覆盖隐状态会让激活范数随轮数膨胀，后续层收到的表示尺度失衡。另一个是每轮完整保存一份 KV cache，显存会随轮数成倍增长。

### 门控更新与 KV 共享设计

GLM-5.4 官方给了三项针对性改动。第一是门控渐进更新：逐 token 门控按比例把候选变化写回残差流。第一轮保守写入，以稳住尺度、建立全局上下文；第二轮放开写回，完成精炼。更难的 token 在第一轮加大写入：

$$
u_p = m_0 + g_p \odot m_{p-1}
$$

公式说的是：第 $p$ 轮更新量等于初始基线 $m_0$，加上门控系数 $g_p$ 对前序状态 m_{p-1} 的逐元素加权。第二是 KV 全局共享 + 滑窗独立：跨轮复用第一轮的稀疏 KV。第二轮只额外保留滑动窗口内新产生的 KV，多一轮的额外显存接近一个窗口，而不是整段全量 cache。第三是复用第一轮稀疏注意力索引，第二轮不再重复检索。循环仍是串行深度，难以像 batch 那样并行。官方靠架构与算子融合，把速度控制在非峰约 200 tok/s、峰时 70–80 tok/s。

Inkling 的官方算力账给出了另一面：训练比同模型非循环基线多约 7.5%。但非循环基线要在 512K agentic 轨迹上追平 loss，需要多约 140% 推理算力。交叉熵收益 1.51–1.91×。训练略多、推理省算力，这是循环最现实的商业理由。这个思路与 [MiniMax 稀疏注意力](https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ) 里的稀疏 KV、索引复用一脉相承。

## 四、30B 对照：唯一能核的数字

旗舰基准表缺席，30B 同参数消融是唯一能直接对照的公开数字。官方口径：参数量一致，训练算力增加约 10%，200K 长文本 SFT 后开启 thinking 模式再评测。AIME25 从 19.17 升到 30.42（+11.3）。GPQA-Diamond 从 47.58 升到 56.26（+8.7）。AA-LCR 从 40.33 升到 47.67。MMLU-Pro 从 71.65 升到 75.05，IFBench 从 50.20 升到 53.47。提升区间 +3.3 到 +11.3 分。

还有一组数字更该仔细看：GPQA 与 MMLU-Pro 上平均输出长度下降 10–14%，缩减主要来自思维链。这意味着同参、略增训练算力，一部分原本要写出来的推理步骤干脆挪进了循环层的隐式迭代。少写一点 token，多算一点深度。当然，30B 不等于 750B 旗舰，这些数字均为厂商自报。截至 2026-11-26，仍缺第三方复现与 AA/LMArena 收录。这种「多算一点、少写一点」的取舍，也让人想到 [DeepSeek MTP](https://mp.weixin.qq.com/s/EmjgFu5C6bkpltYidQhLRQ) 在推理效率上的类似探索。

![30B 同参循环对照与输出长度变化](02-30b-ablation.png)

算力只多一成数学分涨十一分，按 agent 任务算这账，多数场景真划算

## 五、多出来的是「操纵」，不是「存储」

循环到底补上了哪块短板？不能只看跑分，还要看它改变了哪类能力。Ouro（arXiv:2510.25741，7.7T token）做了两组合成任务。第一组是 Capo 合成传记，测算知识存储效率（比特/参数）。相同参数量下，循环与非循环的知识存储容量几乎没有差距。在 Mano 模算术树任务上，循环版优于同参数基线，并与同算力基线相当或更优。论文摘要写得很直接：这种优势并非来自更大的知识容量，而是来自更强的知识操纵能力。

总参堆得再大，长链路没多步推演和稳定状态传递，一样容易跑偏掉链子

### 迭代先验与生产样本印证

Inside the Loop（arXiv:2610.24135，NeurIPS 2026）给出了相似侧写。4 层 block 迭代 8 次，就能在所有随机种子上解出多跳置换任务。相同有效深度的非共享（untied）模型，在同等训练下从未成功。循环带来的是「迭代程序」式的计算先验。它不是简单堆层。

同周发布的 Inkling 2 Mini 是另一个生产侧样本。它的 AA Intelligence Index 20.1，与阿里 Qwen3.8-27B 打平，但有效激活仅约 1/5。优势集中在 agentic coding、搜索、工具调用与长上下文。知识类评测（AA-Omniscience −8.6 对 −6.4）和多轮指令偏弱。CoT token 在 1、3、5 圈下，从 3703 降到 1731、再到 1661。循环扩展的是组合、追踪与操纵能力，不是凭空变出参数存储。latent 推理的光谱与四条路线，可参考 [《加入100个dummy token，算术能力飞涨10.7分》](https://mp.weixin.qq.com/s/kwnvH_nhchJjZdESQPlP9g)。

单价便宜五倍但知识库薄，我就让它干重跑试错和局部改码，别碰架构拍板

![Ouro Capo 知识存储与多跳操纵对比](03-ouro-capo.png)

## 六、2–3T 是宣称，循环也不是万能钥匙

看清收益，也要划边界。第一，GLM-5.4 的 28 层循环两遍是焊死在架构里的固定深度。它不是 Ouro 或 Huginn（arXiv:2502.05171）那样随时可调的深度旋钮。官方待答问题第一条，就是自适应计算还没落地。不能把固定两遍，等同于测试时任意拉长的深度轴。

第二，截至 2026-11-26，「2–3T 级」仍停留在官方宣称。没有旗舰基准表。Hugging Face 的 zai-org 仓库仍停在 GLM-5.3。GLM-5.4 的权重、config、model card 均未发布。按量计费的 API 尚未开放，目前主要面向 Coding Plan（编程订阅）用户。第三方独立评测与完整训练成本也未公开。

「循环不是免费午餐」恰恰是官方自己印证的。循环把更多推理留在隐状态，对可监控性的影响留待后续专题。强依赖事实记忆与知识召回的场景，单靠 loop 远远不够，仍需检索、更大参数或针对性后训练。

没权重没独立跑分之前，我不会拿线上主力赌，先开个套餐小流量摸底

## 七、选模型时该看什么

回到选型：与其盯着「2–3T 级」去跟发布会口径对齐，不如按任务形态拆瓶颈。长程 agentic 执行、复杂数学推理、长上下文梳理，循环带来的迭代深度与每任务综合成本更值得评估。高度依赖事实知识、多轮指令遵循、稳定知识召回，参数容量与外部检索往往才是决定因素。循环不是免费午餐，它是用迭代程序的先验换有限参数下的计算深度。

轮到你给 agent 挑主力模型，单价、吞吐、推理深度还是总参，哪个最戳你

觉得这篇有用，点赞 👍、收藏 ⭐，转发给关心大模型原理的朋友。关注「数解AI」，AI 原理和工程，慢慢深入拆解。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  
[1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？](https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ)  
[多Token预测：一次猜两个词，快1.8倍](https://mp.weixin.qq.com/s/EmjgFu5C6bkpltYidQhLRQ)  
[加入100个dummy token，算术能力飞涨10.7分：AI思维链正在悄然发生着变化](https://mp.weixin.qq.com/s/kwnvH_nhchJjZdESQPlP9g)  

**参考资料与数字溯源**

- 智谱官方博客《GLM-5.4: Toward Generalized Coding with Our First Loop Transformer》（2026-11-23）与官方文档（docs.bigmodel.cn/cn/guide/models/glm-5.4，核查日期 2026-11-26）：https://z.ai/blog/glm-5-4 、 https://docs.bigmodel.cn/cn/guide/models/glm-5.4
- Thinking Machines 发布 Inkling 2 Mini（2026-11-20）及 Hugging Face 仓库（thinkingmachines/Inkling-2-Mini，检索核查日期 2026-11-26）：https://huggingface.co/thinkingmachines/Inkling-2-Mini
- Ouro 论文（arXiv:2510.25741，v1 2025-10-29 / v6 2026-10-11）：https://arxiv.org/abs/2510.25741
- Inside the Loop 论文（arXiv:2610.24135，NeurIPS 2026）：https://arxiv.org/abs/2610.24135
- Recurrent Depth / Huginn 论文（arXiv:2502.05171，2025-02）：https://arxiv.org/abs/2502.05171
- 官方英文原句与 Ouro 摘要原句：「reaching intelligence levels comparable to 2T-3T parameter models」；「this advantage stems not from increased knowledge capacity, but from superior knowledge manipulation capabilities」。

#Latent思维链 #LoopTransformer #GLM54 #推理算力 #数解AI
