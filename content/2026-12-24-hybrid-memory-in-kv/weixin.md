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
wechatUrl: "https://mp.weixin.qq.com/s/4JXvT0Myk6M54zu1xUIcPg"
---

假设一个 3:1 的混合模型（每 4 层包含 3 层线性或循环状态层、1 层全注意力层），在读完一段上下文准备作答时，每处理一个 token 都会同时更新 recurrent state 与 KV cache。当模型真正回答问题时，答案究竟藏在哪一份记忆里？

Princeton 团队的一组反事实干预给出了极为鲜明的对照：在 query 阶段把最终 recurrent state 换掉，答案翻转率是 **0%**；改成在 query 阶段换 KV cache，答案翻转率跳到 **99–100%**。

这是否意味着 recurrent state 白算了？不是。如果在 prefill 阶段把 recurrent 块的贡献换掉，答案翻转率同样会达到 **100%**。

记忆分工的关键不在于“存在哪”，而在于“谁在 prefill 阶段写、谁在 query 阶段读”——即本文探讨的一篇论文所提出的 **Compute-Commit-Retrieve**。

## 一、两个开关：换 state 翻 0%，换 KV 翻 99–100%

这篇来自普林斯顿大学的论文，编号为arXiv:2612.23920v1，2026 年 12 月 15 日发表，其主要实验方法，是用受控因果干预的手段，来追踪混合模型（hybrid LM）的记忆读写路径。

### 名词解释

循环/线性注意力架构的背景讨论可参考[线性注意力机制全是弯路吗？](https://mp.weixin.qq.com/s/blwd2MuVgBQGoa-1ygPGaA)。

- **混合模型（hybrid LM）**：是指的循环层与全注意力层交替叠放的架构方法。循环层用固定大小状态压缩历史，开销更低；全注意力层使用传统的架构，需要存逐 token 的 KV向量，可以使用更精确的softmax处理，但显存开销随长度增加。3:1 混合即每 4 层里 3 层循环、1 层全注意力。
- **recurrent state**：循环层的固定大小的记忆状态。Qwen 的 GDN 每层存一个矩阵状态（固定容量，逐 token 递推更新）和一个短的因果卷积状态（卷积核设置为4，也就是说，需要记住最近 4 个 token 的局部信息）；换 state 时两个一起换。
- **KV cache**：全注意力层为每个历史 token 存一对向量——分别是参与注意力计算的，和窗口大小相等的KV向量缓存
- **macro-block（宏块）**：Qwen 混合结构的重复单元，每块 3 层 GDN + 1 层全注意力；9B 有 8 块（24+8 层），27B 有 16 块（48+16），35B-A3B 有 10 块（30+10）。
- **GDN / Mamba-2**：两类循环层。GDN（Gated DeltaNet）是 Qwen 的线性注意力层，HF config 里只写 `linear_attention`；Mamba-2 是 Nemotron 用的状态空间模型（SSM）层。
- **dense 与 MoE**：dense 每个 token 都走全部 FFN（前馈网络）参数；MoE（混合专家）把 FFN 换成多个专家，每 token 只激活 top-k 个（35B-A3B 是 256 个专家选 8 个）。
- **对抗反事实对 A/B 干预**：A、B 共享同一 query、token 对齐等长、只更换关键事实，答案不同（如 A 用 AdamW、B 则用 SGD）。干预不改权重、query 与 token 位置，只把某块或某位置的激活、state 或 KV 换成另一输入计算得来的版本。
- **prefill / query**：prefill 是模型先读完上下文、建立两份记忆的阶段，此时不会提供新的输入；query 阶段才接上问题，读取答案位置的 logits。

### 实验设置与干预

合成任务共四类：

- 精确检索任务，问某实体的 access label
- 指令遵循任务，要求只输出某 label
- 状态跟踪任务，两个 slot 的 label 交换后问 slot one
- 一位数算术任务，如给两数求和

此外还要加上名为SQuAD的完整答案生成任务，主要是针对英文阅读理解问答集，按段落提问回答。

每个合成任务按固定模板生成 300 对候选：A、B 共享 query、token 对齐等长、答案均为单 token。候选再过 clean-correct 过滤：A、B 各自干净运行时，正确答案 logit 都要比另一答案高出 3 以上（τ=3），核心任务通过率 97–100%。

各模型检索/预填充样本量为 60–300 / 60–120。

模型先只读上下文、不给 query；改完缓存记忆后再跑共享 query，读取答案位置的logits。使用的answer margin 记作 $m = \mathrm{logit}(y_A) - \mathrm{logit}(y_B)$，为正则表示偏好 A 的答案。

preference flip 指 m 符号翻转（偏好的答案，从 A 变成了 B）；更严格的 top-1 甚至需要 yB 在整词表最高。

query 阶段做 2×2 交叉互换记忆的内容：A、B 的 KV 与 state 两两配对，每一次做控制变量，仅仅替换 KV 或换 state。

prefill 阶段做针对块贡献大小的替换：记 B 干净运行某块输出的增量

$$\Delta h_B = h_B^{\mathrm{out}} - h_B^{\mathrm{in}}$$

把 A 对应块的输出改成

$$h_A^{\mathrm{in}} + \Delta h_B$$

后续层用新残差流重算并重写缓存。

9B的模型，则覆盖全部 8 个 macro-block，recurrent 与 attention 分两轮单独替换。后 prefill 的选择性复位（selective reset）从 $(\mathrm{KV}^{*}, S^{*})$ 出发：KV*-only 保留 $\mathrm{KV}^{*}$、state 复位为 $S_A$，S*-only 反之得 $(\mathrm{KV}_A, S^*)$。

对于多次实验的数据，可以使用如下的期望公式来计算两个百分比指标来衡量对比效果：

$$D = \mathbb{E}[m_A - m(\mathrm{KV}^*, S^*)]$$

$$C_{\mathrm{KV}} = \mathbb{E}[m_A - m(\mathrm{KV}^*, S_A)]/D$$

$$R_S = \mathbb{E}[m_A - m(\mathrm{KV}_A, S^*)]/D$$

对照实验，包括在A自身上的块替换（基本上算做no-op，最多变换 0.1875/0.125 logits）、等范数噪声、第三方来源的 C、深度/层数匹配对照等。

测试覆盖了来自Qwen/Nvidia的4个模型的checkpoint权重和额外的跨Mamba和MoE架构的对照：

- Qwen3.5-9B（32 层）
- Qwen3.6-27B（64 层）
- Qwen3.6-35B-A3B（40 层，MoE 256 选 top-8）
- 来自Nvidia的开源模型 Nemotron-3-Nano-4B（21 Mamba-2 + 4 attn + 独立 FFN）
- 附录也包含了 Nemotron-3-Nano-30B-A3B（23 Mamba-2 + 6 attn + MoE），横跨 GDN、Mamba-2、dense 与 MoE。

实验结果显示：

- query 阶段换 final state 翻转率为 **0%**
- 换 KV cache 翻转率 **99–100%**

query 时刻决定答案走向的主要还是 KV cache。这与此前关于 KV 压缩后证据链断裂与权限反转的讨论形成对照——可参见[KV 缓存留下了 90% 的关键 token，为什么答案还是错的？](https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ)与[同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层](https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA)。

![query 阶段替换 recurrent state 与 KV cache 的答案翻转率对比](01-swap-flip.png)

## 二、时间差：prefill 写 KV，query 读 KV

把干预时机拉回 prefill 阶段，结果就发生了反转：

- prefill 阶段如果用反事实替换 recurrent 块的贡献，答案翻转率达到 **100%**；
- 替换 attention 块的贡献，翻转率不超过 **10%**，9B 上跳过首个 macro-block、只换后半部分、或让两类被替换层数相等来测试，翻转率仍 ≤**10%**）。

只保留其中一份记忆时，分工更加明确。

保留反事实对应的 KV*（同时把 recurrent state 复位为 $S_A$），可保住 **70–93%** 的 answer-margin shift 与 **96–100%** 的 source preference（回答偏好仍跟着 B 走的 pair 的比例）。

只保留 S*（同时把 cache 复位为 $\mathrm{KV}_A$），翻转率为 **0%**，每题都会回到 A 的答案。

在 8k token 长上下文，SQuAD 200 段设置，需要3–4 步推理链，多轮对话更正，和200词五属性传记等外推场景下，KV*-only 能把 **93.7–100%** 的输出转向 B，S*-only 仅为 **3%** 及以下。需要注意的是，输出转移率与前述的margin shift 是两个不同指标，不可混用）。

![Compute-Commit-Retrieve 两阶段记忆流转概念图](02-compute-commit-retrieve.png)

如果从机制上来理解，就是recurrent 在 prefill阶段就完成计算，并 commit 到 KV，attention 把内容写入 KV，query 阶段再从 KV 中检索。

需要留意的是，Qwen 的一个 residual block（残差块）含 token 混合的 mixer（GDN/attention）与 FFN 两个子层，论文替换的是整块，未隔离 mixer，归因分析，仅仅到 block 级别。

相关背景可参考前文：

- [Kimi K3：KDA怎么撑住1M上下文？](https://mp.weixin.qq.com/s/_RR5LLWgjGNm-qXdSdnAGA)
- [GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？](https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA)

## 三、为什么“可解码”不等于“控制答案”

query阶段，更换最终 recurrent state 测试得到的翻转率**0%**，其实并不是意味着state就完全没有存储任何信息。

在 27B 与 35B-A3B 上，线性探针从 post-prefill recurrent matrix state 上面尝试解码 isolated label，其准确率仍然可达 **100%**（打乱标签后几乎是随机的）。但 state swap 翻转的题目依然是 **无一正确**；在 35B 上，state swap 仅改变了 **6.8** logits，而 KV swap却更改了 **15.5** logits。

论文所说的线性探针，即冻结模型，只拿 post-prefill recurrent state 当特征来训练线性分类器。Isolated label 指上下文只有一个 entity-label 绑定、没有竞争性的事实标签。标签打乱后准确率只有 **6–7%**。当竞争事实加到 24 条时，50 选 1 探针其实也掉到了 **2.5–3.1%**。

### 深层 KV 与证据 token 的集中效应

进一步定位显示，效应集中在证据 token 与少数深层 attention KV 头的 value 向量上。

这些定位到的证据token，就是 A、B 仅仅相差一个事实、决定了答案不同的 token 位置：只在那里装回 KV* 就能复现 **79–86%** 的效应。

KV 里 key 负责寻址、value 存内容；只更改 key 几乎没有什么变化（**−0.14–0.02**），只修改 value 与整对一起修改接近。

对27B 共 16 个 attention 层做消融实验对比

- 只留前 12 层 KV 几乎不恢复，加上最后 4 层几乎全恢复。
- 逐层累加，看每一层能贡献多少的累积深度扫描实验表明，recurrent prefill 在第一个macro-block 差异即达 **21.6** logits
- query 阶段 KV 控制在 $d \le 12$ 时，变化不超过 **0.11** logits，主要集中在最深的 4 个 block（$13 \le d \le 16$）。

至于某个实体对应哪个标签的绑定关系，主要在名字 token自身的位置。Nemotron-3-Nano 等 Mamba-2架构，则因为带了一个很短的因果卷积，卷积核需要往后看，绑定关系其实在下一个token的位置才成形。

这就暗示了我们在评估记忆系统时，不能只看探针是否可解码，还要看干预效应与关键写入位置；相关稀疏路线可看[1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？](https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ)。

![线性探针解码准确率与因果干预翻转率及 logit 幅度对比](03-probe-vs-control.png)

## 四、边界与例外：不是“state 没用”

论文明确指出，query 阶段 state-swap 效应小，不能作为丢弃 recurrent state 或砍掉 recurrent 层的理由——它正是 prefill 阶段把信息写进 KV 的来源。

例外情况在其他地方同样是存在的：

- prefill 阶段 MoE checkpoint 的 final state 保留更多 shift（$R_S = 0.29$，高于 dense 模型的 **0.07–0.12**），反映出专家路由与状态保留的差异
- query 阶段 Nemotron-3-Nano-30B-A3B（Mamba-2 MoE）是唯一一个 state swap 会翻答案的 checkpoint（**11%**），其 $C_{\mathrm{KV}} = 0.67$、KV 保留最少；在两跳检索（经理名字与房间事实分两处给出、问经理在哪间房）的房间事实在前顺序里，final state 携带超过三分之一的效应（$R_S$：9B **0.34–0.36**，27B **0.44–0.46**）
- query 前再补 2k token 后 9B 掉到 **0.10**。跨长距离多跳时状态仍承担部分桥梁作用，但会被后续写入冲淡。

相关研究看，Afendulev 等人（2026，EMNLP 2026 Findings，arXiv:2609.04434）通过 split-prefill 与 state-swap 指出：
- attention 侧重携带召回项
- recurrence 侧重控制响应方式/语言/persona（语言保留 **70–80%**，仅 KV 时语言准确率仅仅只有 **1%**）。

因此本文的研究（2612.23920v1）并非“首次”做两阶段或状态交换，主要的增量在于 4+1 checkpoint、prefill 内部块替换、定位证据 token 与深层 KV value、探针“可解码≠控制”及局部 KV 编辑；arXiv:2612.21548 则从时序窗口角度提供互补视角，两者并不冲突。

![混合模型例外情况与学术边界示意图](04-boundary-map.png)

## 五、局部编辑：改两个 token 的 KV 就够了

既然答案的落点已经锁定，下一个问题就是：能不能只改记忆里的一小块，就把答案改过来？在受控的 SQuAD 局部编辑测试中，只覆写“被编辑人名 + 下一 token”这两处 KV，即可恢复 **84–93%** 的编辑答案，随机位置仅为 **0%**。

EM 指完整生成答案的精确匹配，统计在 clean-correct pairs（A、B 干净运行都答对）上。编辑只需重算中位数 **4** 个 token，远低于常规重算的约 **100** 个 token，且不改动陈旧的状态。

### 量化诊断：把 attention KV 压到 INT2

既然前面已确认了，答案就藏在某些深层次attention块的KV上，作者就换个手段，把这些KV使用极低比特做量化，效果仍然差异明显。这里用EM表示完全匹配的Exactly match：
- 最深 4 层 attention KV 量化到 INT2 会使 EM 降至 **14–17%**，虽然节省了很多显存，但是误差也太大了
- 只量化浅层仍留 **29–85%** EM
- 只保 answer span 为 BF16 其余使用INT2 可达 **96–99%** EM（随机位置保护仅 **6–12%**）。这说明只要保护了关键位置的token,**其他的token做极致压缩**，效果还是不错的

grouped INT2 是逐 token 在 head 维取 $\mathrm{absmax}$ 做分组量化，recurrent state 与 query 计算保持 BF16，测试集是 A 干净运行答对的 SQuAD 段落（n=180–183）。


略有遗憾的是，作者没有提供 wall-clock（端到端实测耗时）、显存开销与插入、删除编辑的表现。这部分的测试仅仅是精度测试和保留效果对比。
所以也不宜对这个结果欢欣鼓舞，如果你不知道对应的关键位置，想着靠这种定向保留来节省显存，恐怕你得失望了。真实的复杂场景里面，压根就不知道答案对应的token位置在哪里。

![局部 KV 编辑准确率、重算 token 数与 INT2 量化诊断对比](05-local-edit.png)


## 六、结论：记忆写在哪，决定你该测什么

回到开头所说的结论，3:1 混合模型在 query 阶段换 state 几乎无翻转、换 KV 答案几乎完全翻转，是因为 recurrent 在 prefill 阶段已完成计算并写入 KV（prefill 换 recurrent 块翻 **100%**）。

评估多记忆系统应关注因果与“写入—读取”时序，结合证据 token、深层 KV value 与 MoE/多跳例外分析，不宜直接把离线精度等同于线上加速，也不应该单纯是因为query 阶段 state swap没有看到效果，就断然否定 recurrent的价值。

关于循环注意力架构与传统的注意力机制的可解释性研究，还有多少秘密等待好奇的大脑去挖掘？果然理解还是非常困难的事情，尤其对于小的可怜的人类脑容量来说，路漫且长。

如果这篇对你有用，点赞、收藏一下，转给正在研究混合架构的同事；关注“数解AI”，新文第一时间推给你。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[线性注意力机制全是弯路吗？](https://mp.weixin.qq.com/s/blwd2MuVgBQGoa-1ygPGaA)  
[KV 缓存留下了 90% 的关键 token，为什么答案还是错的？](https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ)  
[同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层](https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA)  
[Kimi K3：KDA怎么撑住1M上下文？](https://mp.weixin.qq.com/s/_RR5LLWgjGNm-qXdSdnAGA)  
[GLM-5.4 只让 28 层跑两遍，750B 凭什么打出 2–3T 级智能？](https://mp.weixin.qq.com/s/-HsyBLaeVzpJF2Woawd7xA)  
[1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？](https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ)  

### 参考资料与数字溯源

1. 2612.23920v1：https://arxiv.org/abs/2612.23920v1
2. 2609.04434：https://arxiv.org/abs/2609.04434
3. 2612.21548：https://arxiv.org/abs/2612.21548

#开源大模型技术揭秘 #混合注意力 #KV缓存 #线性注意力 #数解AI
