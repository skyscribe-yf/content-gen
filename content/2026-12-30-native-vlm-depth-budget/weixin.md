---
title: "同一批图文数据、同样 28 层，原生视觉缘何不及独立编码器？"
author: 数解AI
date: 2026-12-30
type: 原创
series: 开源大模型技术揭秘
digest: "同一套视觉层、同一批约 130 万条图文 caption、同样 28 层，只改放在语言模型前还是塞进语言模型内，原生视觉仍输给独立编码器。根因不在编码器质量，而在深度预算抢层。"
cover: "00-cover.png"
keywords: ["原生视觉", "深度预算", "多模态", "视觉编码器", "数解AI"]
wechatUrl: "https://mp.weixin.qq.com/s/bsIY-Z8diYZR3E65CGBbOg"
---

同一套视觉层、同一批约 130 万条图文 caption、同样 28 层，唯一变量是“视觉处理层应该放在语言模型前面，还是直接融入语言模型里面，那个选择是最优的？”

按理说，让图像与语言共享同一套网络层、从预训练就一起打磨，应该比外挂一个独立视觉编码器更顺滑、更少信息损耗。然而这个理念最近被一篇有深度的论文给打破了。

早先我们在 [GLM-5.3 说视觉没用，转头带上原生视觉](https://mp.weixin.qq.com/s/HqabnvOdMbq2gX0-V87N6w) 里讨论过“嫁接眼”与“原生视觉”的路线争论，当时侧重路线评论；这篇新论文则把视角切入到更为底层的受控对照与“深度预算”研究。

这篇arXiv:2612.15118v2，题为 How Native Are Native Vision-Language Models? 的论文用一组受控对照实验力图证明：放在语言模型前面的选择（encoder-based），可以达到47.2%的高准确率、76.2的更低困惑度。对应的，多模态原生的语言模型的precision 只有 40.3%、PPL 涨到 107.1，POPE AUROC指标则是70.3 （前者72.2）。

一个从头一起练的原生架构，为什么反而输给外挂编码器？问题到底出在“编码器不够好”，还是别的东西？


## 一、名词解释：native、encoder-based、深度预算

要看懂论文作者采用的对照实验和理论推演，得先把论文里的核心概念搞清楚。很多时候我们争论“原生还是外挂”，其实都没说清**视觉层到底摆在什么位置**，**占了多少层算力**。

### 术语与评估口径

* **Encoder-based VLM**：图像先经过一个独立视觉编码器（常见如 CLIP 或 SigLIP 路线）转成视觉 token，然后再送进语言模型做融合处理。视觉编码层放在语言模型的前面，和语言模型的主干层分开。
* **Native VLM**：image patch 直接进入语言模型，不独立外置编码器；视觉处理与语言处理共享同一个网络深度。
* **Depth budget（深度预算）**：同一个模型深度架构设定（如本文的28层网络），视觉编码要占掉多少层、文本层从哪一层开始真正融入视觉输入，两边其实会抢夺层数预算。显然，神经网络的层数不是无限的，视觉编码多占几层，留给跨模态融合与语言推理的层数就会减少几层。
* **受控对照设置**：论文以同一份 **Qwen3-0.6B（28 层）** 为底座，先冻结语言权重，然后在每层加上从语言权重初始化后，仅作用于 image token 的 visual branch。先在 ImageNet-1K数据集上蒸馏到 SigLIP2 NaFlex模型的视觉特征，随后再使用 **大约1.3M数据量的图像caption对数据**、仅计算caption loss，把**同一套 visual layers** 分别放在 LM 内（对应于native方式）与 LM 前（encoder-based方式），然后就可以做对照了。公开模型侧，则靠观察 SAIL-7B、Gemma-4-12B、Mono-InternVL-2B、EVEv2-7B、Fuyu-8B，并以 NEO1.0/1.5（2B/9B）作 encoder-like的参照系、LLaVA-1.5-7B 与 Qwen2.5-VL-7B 作 encoder 参照。
* **Pre-buffer（预缓冲层）**：一部分 native 模型（如 NEO 1.0/1.5）在预训练语言层前加的一小段新层，图像与文本共享：既承担视觉编码，也在语言模型内把视觉接到语言；图像先在 pre-buffer 里编码，再进入语言层，因此被论文当作 encoder-like 参照（见下文三种架构对比图中间一栏）。
* **评测指标**：包括 COCO val 配合 CAPEval checklist 的 coverage（事实覆盖）与 precision（识别正确的比例）、PPL（图像的caption识别困惑度，越低越好）、POPE AUROC（物体存在性判别），以及 SugarCrepe likelihood（组合理解似然性判定）。
* **探针与干预手段**：attentive probe 用于看某层表征里，是否可以准确读出视觉特征；文中提到的视觉特征读取方法与深度干预，包括 separate softmax、learned reading depth、截短编码层或改变图像进入层位等方法。

![三种架构对比：encoder-based、带 pre-buffer 的 native、不带 pre-buffer 的 native](06-arch-compare.png)

论文其实想搞清楚不是“哪条路线永远更强”，而是当底座权重与训练数据都对齐之后，差距究竟还有多大、究竟由什么机制造成的，这样两个问题。

![受控对决五组主指标对比](01-controlled-showdown.png)

## 二、同权重同数据，五项指标都倒向同一侧

把基本控制变量锁定之后，差距其实非常明显。在 ~1.3M 长 caption 对、仅用 caption loss 的同一套 visual layers 对照中，encoder-based 与 native 的几个测试结果如下：

| 指标 / 维度 | encoder-based | native | 说明 |
| :--- | :--- | :--- | :--- |
| CAPEval coverage | 45.2 | 41.2 | 事实覆盖度，越高越好 |
| CAPEval precision | 47.2% | 40.3% | 判别正确的比例，越高越好 |
| PPL | 76.2 | 107.1 | 困惑度，数值越低越好 |
| POPE AUROC | 72.2 | 70.3 | 物体存在性，越高越好 |
| SugarCrepe | 75.2 | 72.1 | 组合理解似然，越大越好 |


这五项指标显然，都全部支持encoder based架构更好：无论是事实覆盖情况、正确识别说明文字的比例、困惑度，还是物体存在性与组合理解，encoder-based 都显著好于 native。

### 蒸馏前的对齐检查

需要说明的是，在进入端到端 caption 对比前，论文也做了蒸馏对齐检查：在 ImageNet-1K 蒸馏到 SigLIP2 NaFlex 特征后，对教师模型SigLIP2 NaFlex以及受控实验的得分都做了对比，结果如下表：

| 模型 / 分支 | ImageNet | ADE20K | COCO |
| :--- | :--- | :--- | :--- |
| 教师模型 SigLIP2 NaFlex | **86.1** | **36.5** | **67.3** |
| 受控 visual attention 分支 | **69.5** | **27.8** | **43.2** |
| 受控 visual FFN 分支 | **68.6** | **26.3** | **42.9** |

这说明对于拿来做实验的视觉分支本身，已经具备相当程度的视觉表征能力，并非完全是靠“盲人摸象”式的瞎猜。

![同一套视觉层，蒸馏前后 native 与 encoder-based 的对比](07-distill-gap.png)

当然从网络参数规模来看，这仍然是一个基于0.6B尺寸的玩具模型的受控实验，所以不宜和生产环境中能干活的多模态模型去做直接对比，这里的指标肯定都是弱爆了的。

论文也没有给出跨规模的 scaling law。就像旧文 [注意力找人，FFN存知识：跟一句话走完Transformer](https://mp.weixin.qq.com/s/22J8JPkdpVeUx23KahbBmA) 所讨论过的那样，神经网络的不同组件，承担不同计算角色，把它们塞进同一套层叠顺序后，交互成本会立刻暴露无遗。

## 三、改读法救不回来：四种干预都补不上差距

既然 native VLM 落后，一个很自然的猜测会落在注意力机制上，是否是因为：文本层“没有学会分配更多的注意力到读图任务上去”？

这个猜测，其实是针对所谓的“注意力分配被语言token过度压制，导致视觉信息没被有效提取”的说法。对应的，论文专门设计了测试来干预——保持视觉特征本身不动，只尝试修改文本对图像特征的注意力分配机制。

### 拆开注意力与调读取深度

作者做的尝试主要是这样的测试，让图像信息在文本更新中的权重逐步衰减，对于较长的caption文本，比较开头的16个caption token和第256个caption后，把图像部分的attention输出，经过output投影后，取 L2 Norm 然后再除以 attention norm，计算得到一个图像的贡献率。

$$\mathrm{contrib}=\frac{\lVert O(\alpha_I\, i)\rVert_2}{\lVert h\rVert_2}$$

贡献率就是图像那部分注意力输出经过输出投影后的 L2 范数，再除以注意力输入的范数；数值越大说明图像对文本更新的影响越大。

* **separate softmax**：图像的key单独做softmax,图像权重总和固定为1,不再被不断增加的文本key稀释，贡献仅仅缩小到1/1.5，也就是说，衰减了1.5倍（最初是7.9倍）。然而最终结果上来看，PPL 仍为 **98.9**，coverage 为 **42.8**，precision 为 **44.7**，距离 encoder-based 的 76.2 / 45.2 / 47.2 仍有极为明显的差距。
* **learned reading depth**：在 native 模型里，第 $\ell$ 层的文本 token 只能看到同一层、也就是只编码到第 $\ell$ 层的图像 token；下层文本读到的图像特征其实是未完成的中间状态。这样操作后，每个变体其实让每个文本层都学到了一组权重，训练之后，文本层的第4–16层的影响，主要落在了14-24层，这样达到让文本直接去读取更深、更完整的图像特征。然后测试显示，困惑度指标PPL仅仅降低到 **105.4**。
* **其余两种做法**：额外输出投影的做法是保留原来的联合softmax的同时，新开一条通道只对图像key单独做归一化; 同投影联合softmax机制则是使用联合softmax,但是对图像读取部分改走一个独立输出投影不做重新归一化。这两种机制实验下来，都无法弥补前面提到的差距。

经过这些尝试，基本可以断定问题并不是出在注意力机制上，而在别的地方，所以各种尝试效果都乏善可陈。

这也让人联想到前文 [把 Qwen3.5 改成全循环：缓存省 31 倍，代码掉 30 分](https://mp.weixin.qq.com/s/rlhRGYaFWyA1J7VfYK9oYg) 里的观察：层与循环结构的改动会牵动全局能力，单点修补往往难以抵消架构设定上的劣势。

![四种读法干预结果对比](02-reading-interventions.png)

## 四、深度预算：编码、语言处理、读图抢同一份层数

如果修改注意力和图像文本读取方法不顶用，接下来一个更深层次的问题是，那28层里面到底发生了什么？论文的深度干预实验部分，挖掘到了更直接的线索。

### 28层里的挤占与漂移

对不同网络架构层的实验表明：

* **不同注入层的 PPL影响不同**：采用编码器截断方法，把编码器的第7 / 14 / 20 / 24 / 28 层的image token经过ridge映射到末层空间再交给语言层，对应的困惑度PPL 分别为 **115.7 / 86.9 / 76.8 / 72.7 / 77.7**。编码的层次越浅，模型的困惑度就越高；**编码的越深，PPL 大体越低**。
* **层 15 的切换与遮挡**：图像处理如果跳过前面14层，从第15层才进入语言模型时，测试的PPL 为 **100.5**；说明低层确实承担着不可替代的工作。如果前面14层禁止文本读图，PPL 从共享权重 encoder-based 基线（Table 2）的 77.7 恶化到了 89.5，说明读图并不是仅仅靠上层，下层和中层也要承担工作。如果在native里面，在第15层才把image token介入到语言投影，PPL从107.1恶化到了114.5。这是因为视觉分支是按照末层特征蒸馏的，切到14层等于编码其实是被拦腰截断了，所以效果更差。
* **约 20/28 层的编码占用**：在受控模型里，视觉编码大约占掉了**总共28层里面的20层**。截短编码或让图像从不同语言层进入，都会退化回 native 侧，说明视觉编码大致还是需要20层，甚至24层还略好。encoder based方案，其实类似于让同一套的28层在图像上跑了2遍，即先28层编码，然后让image token从第一层走到28层做语言处理，而native只有一趟处理，所以表现上就追不上

公开 native 模型也呈现“编码早、读图不早”的时间差：Gemma-4-12B 在 $\ell/L=0.15$ 就达到 90% 的探针峰值水平，NEO 与 Gemma 最晚在 $\ell/L = 0.23$ 前也已经形成了视觉特征，但文本读图集中在中层——NEO/Gemma 在 0.48–0.63，全部公开模型在 0.46–0.71。

早融合不等于文本就会提早去读图，编码提前完成也不会让读图提前。

![公开 native 模型的编码深度与读图深度](08-public-encoding-reading.png)

Caption 训练还会带来**表征漂移问题**：蒸馏完视觉层的 100最近类均值探针是 87.9%(完全没有蒸馏的native模型是26%)，caption 训练后 native 掉到 38.4%，而同一套层当独立 encoder 用时,末层仍有 75.1%（1.7B 附录的 caption NLL 也同向：encoder-based 好 0.28 nats）。

对于这种现象，一个很直观的解释是，**共享层的视觉分支被 caption 目标带偏**；独立编码器因为在图像单独序列上做了训练，所以保留得更好。

论文还在稍微大一些的1.7B规模模型上做了实验：同一个Qwen3-1.7B模型、同一批数据，CLIP 方案在 1k step 的 POPE 80.2 / MMVP 57.7，已大大超过了 native模型 在 20k step 的 53.4 / 53.0；加入用同 step 比到 20k 则是 84.5 vs 53.4、61.7 vs 53.0。

这是对于不同模型体量的针对性训练的实验，比文章主题讨论的0.6B模型而言，稍微多一些参考意义吧。

![1.7B pilot：CLIP 与 native 在 1k/3k/20k step 的 POPE 与 MMVP](09-pilot-1p7b.png)

工程方向上，论文建议给编码、语言处理、读图三步都留足网络深度，例如在网络更底下的层，完成视觉编码或使用独立视觉编码层，而不是判定 native的多模态路线走不通。

![28 层深度预算与注入层位对比](03-depth-budget.png)

## 五、读到不等于直接能回答：SightLine 旁证

在看探针和层间信号时，还有一个容易踩的坑：内部探针能读出信息，其实并**不能代表模型最终生成答案时就一定用到了它**。另外一篇相关的叫做 *SightLine*（arXiv:2612.28565v1）的工作，做了下面一个很直观的实验。

### Legend lookup 实验

论文使用一个 legend lookup 的任务，要求在有四个符号的带图例legend的图片中，找到相同的符号，读出那一行的标签。实验构造了一个最小对，交换legend里面的标签字母的位置，但是其他像素不变。研究者所做的认证式写入实验，在符号A所在的位置给安插了一个符号B。

基于余弦相似度的对比发现，经过第二个block之后，探针已经达到了 1.000。也就是说，在语言模型介入处理前，视觉编码器已经把标签写进去符号token了，可以正确读出符号B。

但是到了中间层，模型重新算了一遍之后，探针又读回原来的A了。更狠一点的是，如果在每一层都强行注入B,其余图例不变，答案几乎不会发生变化。但是同样的操作，如果放到旁边对应取值的字母上，答案就会明显发生变化。

最终答案其实是经8个注意力头和图例里面显示的标签走的，不是符号token上面被探针读出来的标签。

把这个相关的研究作为旁证放在这里，是为了给“探针能读出什么”加一条边界：能被探针读到，不等于答案生成通路真的采纳了它。这和 [KV 缓存留下了 90% 的关键 token，为什么答案还是错的？](https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ) 探讨的思路有相通之处——中间状态里有信息，不代表最终决策就用对了。

![探针可读与答案生成通路对照示意图](04-read-vs-use.png)

## 六、哪些结论不能顺着标题外推

读这类机制拆解文章，最怕把局部受控实验直接无脑推广成放之四海皆准的结论。这组证据有明确的适用边界：

1. **证据等级与复现状态**：主论文为 arXiv v2 预印本，无代码，数字均来自作者自报且未独立复现；*SightLine* 作为旁证。
2. **模型规模与数据量**：主受控实验基于 Qwen3-0.6B（28 层）与约 1.3M caption 数据，1.7B pilot 只在正文 Fig 4 与附录 Table 5 作小规模验证，文中没有关于结论是否可以 scaling适用其他模型的解释。
3. **参数与架构差异**：受控实验中的图像 token 使用了 image-specific 参数，与完全共享参数的纯 native 架构存在差异，不能直接替所有多模态架构下定论。
4. **禁过度外推**：不能由此得出“native 路线已死”或“encoder-based 永远更强”，论文指向的是深度预算分配以及“早层完成编码或采用独立层”的思路。

![边界与不可外推项对照图](05-boundary-map.png)

## 七、回到开头：同一份 28 层，谁先拿到视觉预算

回到最初的问题：同一套视觉层、同一批约 130 万条的图文caption数据集、同样的28 层Transformer模型架构，只改“放在 LM 前面还是塞进 LM 里面”，encoder-based 拿到 47.2% precision 与 76.2 PPL，native 则为 40.3% precision 与 107.1 PPL。

### 根因不在编码器，而在深度预算

其根本原因，不在编码器本身不够好，而在同一份深度预算里，视觉编码与跨模态读图互相争夺计算（受控模型中视觉编码约占 20/28 层），而单纯调整视觉模态读法（如 separate softmax 得到 98.9 PPL、learned reading depth 得到 105.4 PPL）无法弥补在模型结构上的层数挤压效应。

多模态架构的视觉编码方案和语言模型的融合关系是怎样的？更多可解释性方面的有趣话题，其实还没有被真正琢磨明白，距离形成足够统一的意见可能还为时尚早。

如果这篇对你有用，欢迎点赞、收藏，转给正在做多模态架构的同事。也欢迎在评论区聊聊你遇到过的“探针能读出、生成却用不上”或“层数被编码吃光”的场景。关注“数解AI”，新文第一时间推给你。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[GLM-5.3 说视觉没用，转头带上原生视觉](https://mp.weixin.qq.com/s/HqabnvOdMbq2gX0-V87N6w)  
[注意力找人，FFN存知识：跟一句话走完Transformer](https://mp.weixin.qq.com/s/22J8JPkdpVeUx23KahbBmA)  
[把 Qwen3.5 改成全循环：缓存省 31 倍，代码掉 30 分](https://mp.weixin.qq.com/s/rlhRGYaFWyA1J7VfYK9oYg)  
[KV 缓存留下了 90% 的关键 token，为什么答案还是错的？](https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ)  

**参考资料与数字溯源**

1. How Native Are Native Vision-Language Models?：https://arxiv.org/abs/2612.15118v2（arXiv:2612.15118v2，v1 2026-12-09 / v2 2026-12-23；Yiming Liu、Linjie Li、Jiawei Gu、Shuai Liu、Yuhui Zhang、Qixin Xu、Serena Yeung-Levy、Ranjay Krishna）
2. SightLine: What a Vision-Language Model Reads From an Image Is Not What It Answers From：https://arxiv.org/abs/2612.28565v1（arXiv:2612.28565v1，2026-12-17；Qingtao Xia、Siyao Cheng、Jiahua Bao、Yuanjun Jiang、Jie Liu）

#开源大模型技术揭秘 #原生视觉 #多模态 #视觉编码器 #数解AI
