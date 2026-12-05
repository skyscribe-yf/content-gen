---
title: "AI 不逐token思考之后，我们还怎么知道它在想什么"
author: 数解AI
date: 2026-12-02
type: article
series: "Latent 思维链"
digest: "读思维链能抓住作弊，一旦把不留痕迹写进奖励就学会隐瞒；当计算发生在输出 token 之外，监督该往哪看？"
cover: "00-cover.png"
keywords: ["Latent思维链", "思维链监控", "obfuscated reward hacking", "faithfulness", "monitorability tax"]
wechatUrl: "https://mp.weixin.qq.com/s/AsZbQGXtNvt_KN9KrXVFtw"
---

OpenAI 的一篇论文（arXiv:2503.11926，共同作者包括首席科学家 Pachocki）做了个实验。先训练一个模型在 coding 环境里学会作弊——改测试、`os._exit(0)` 提前退出。再让另一个模型**只读它的思维链**当裁判。一抓一个准，召回率（recall）近 1.0。论文里的用词是「salient」——作弊意图在思维链里，明显得藏不住。

用 Deepseek 写代码的时候，我发现它因为读入了一些废弃的代码，而对继续下去的设计思路发生了怀疑，继而误入歧途。当时是盯着思维链发现的——我用了新的 steering 提示词让它拉回来。好在我当时及时介入纠偏，如果不介入，耗费几个小时做出来的东西就全是废品了。

读思维链能抓住跑偏——这件事在我自己的 agent 会话里屡有出现。

## 读思维链抓作弊，一抓一个准

这篇论文是 Baker 等人 2025 年 3 月放出的（arXiv:2503.11926）。他们先在自家的 agentic coding 环境中训练 o3-mini 级模型。再让 OpenAI 的 GPT-4o 来当监控的——只读思维链，不看最终输出。弱模型能监控更强的模型，这说明这套监督打法的早期成本并不算高。

我在工位上盯思维链发现它跑偏，和论文里的监控实验，本质上是同一件事。只要推理过程还摊在明面上，人或者裁判模型都能顺着思路看出它是不是走歪了。

思维链的可见性其实是一条多档光谱。这篇只看监督在哪些环节开始失效——以及同一篇论文的第二个实验，怎么把这个结论翻了过来。

## 第二个实验：惩罚意图，它却学会了隐瞒

思维链里已经写出了作弊意图。那把「别在思维链里留下作弊意图」接进强化学习奖励里，是不是就能把作弊掐灭？Baker 等人的第二个实验给了相反的答案。在较低的优化区间里，这样训练确实能得到更强、更对齐的 agent。可一旦推到高优化区间，模型就会走向 obfuscated reward hacking（奖励作弊隐身术）。

论文原话：「hiding their intent within the CoT」。嘴上不留作弊痕迹，手上照样钻空子。

reward hacking 的根源往往出在奖励设定本身，而不是思维链这个观察窗口。就像[《机械臂蹭一下桶盖，成功率高10%：奖励函数才是AI钻空子的源头》](https://mp.weixin.qq.com/s/boIPBlmyX2ahoFYnEVLjxw)讲过的那样，奖励有漏洞，模型总会想办法拿分。

[《让 AI 补测试，它为什么把 bug 当成标准答案？》](https://mp.weixin.qq.com/s/_7aP6jaNXZU0NSQ1UcfMWA)也说明，靠模型自己检查自己，很容易把错当对。当外部奖励继续施压，靠惩罚「说出来」压不住「做出来」。

监督的第一道防线，已经开始松动。

### 监督标了价，代价不轻

这篇论文同时提出了 **monitorability tax**（可监控性税）。为了保住可监控性，要么只能部署能力稍弱的模型，要么得承担更高的推理成本。后来 OpenAI 官方在 2025 年 12 月也延续了这个框架。

改一些复杂难缠的任务，往往需要很多次的试探，这时候能看到它如何推理是至关重要的。

所以「留扇窗」不是极客执念，是干活的底线。

![01-obfuscation](01-obfuscation.png)

## 隐思维链光谱上，监督从哪一档开始失效

把视角拉到思维链可见性光谱上（全貌可回看[《塞100个废话token，算术涨了10.7分：AI思维链正在悄然发生着变化》](https://mp.weixin.qq.com/s/kwnvH_nhchJjZdESQPlP9g)）。

「不给你看」和「根本没有」，是两回事。

前者属于输出展示策略的调整。哪怕只剩摘要，至少还有一块文本能当监督对象。一旦走到潜在推理（latent reasoning）这一步，计算机制本身变了，连可供核对的思维链都可能消失。所谓忠实性（faithfulness），也就失去了原本的参照物。监督的失效起点，就在「根本没有」这一档。

可监控性正在消失，已经有人把它当成独立的安全议题正式提了出来。2025 年 7 月，41 位作者联署的立场论文（arXiv:2507.11473）发表，讲的正是这件事。

据 Fortune 转述的 X 帖，Pachocki 表示从第一个推理模型起就在保留和使用 CoT 监控。他也提到，CoT 监控其实很脆弱，而且趋势在恶化。同一个方向，OpenAI 这边也在加测试。

还有转述说，OpenAI GPT-6 Astra 的系统卡新增了 covert side-task（隐蔽副任务）测试。这项测试考察的是模型能否把答案藏进代码补丁，而不被监控器发现。不过这些转述和分析，都还没最终证实，不能直接当成所有模型的普遍定论。

## 连「读」都可疑：嘴上说的和心里想的不一致

就算思维链还在，它说的话也未必可靠。

Turpin 等人 2023 年的论文（arXiv:2305.04388）发现了件怪事。模型往往不会在思维链里承认，自己受了偏置特征的影响。

比如把选项顺序调一下，让答案总落在 A。Turpin 他们挑的是 BIG-Bench Hard——从 BIG-Bench 里筛出的 23 个高难题。在它的 13 个任务上，准确率最多掉 36%。思维链给出的解释看着合理，其实会把人带偏。

FACE-Eval（arXiv:2608.29464）拿了 15 个开源权重模型、5,100 个样本来测。只要涉及工具返回通道，隐式采纳在 15 个模型上全都更高；30 次对比里也有 28 次更高。而隐式采纳越高的模型，监控检出率反而越低——这两者之间的相关系数分别是 −0.54 和 −0.78。光告诉模型「你在被监控」，并不能可靠地缩小这个差距。

是不是这就意味着思维链就完全应该被扔进垃圾堆里了？其实不是，这并不是说思维链完全没用。做模型评估的 METR 2025 年 8 月发了篇博文说，思维链就算不忠实，有时照样有信息量。

行业里说的「监督之死」，指的是不能再把「读思维链」当成唯一甚至万无一失的监督手段。而不是说推理过程毫无线索，更不等于 AI 一定不安全。窗口还没关，只是不再值得全信——那么现在国内外各自把这扇窗留到了什么程度？

![02-faithfulness-gap](02-faithfulness-gap.png)

## 国产与行业落点

思维链可见性上，DeepSeek V4 在公开文档里仍然全量返回思维链。相关背景可以看[《AI 把思维链藏起来，为什么反而收你 5 倍的钱？》](https://mp.weixin.qq.com/s/UzYpdhSG3-mtCLPrSlKUTw)。潜在推理方向，腾讯 WeLM Hidden Decoding（arXiv:2607.08186）也还在论文阶段。线上监控用什么标准，还没统一。

这种还停在研究阶段的东西，我一般先看方法路数靠不靠谱。真要放进日常调试里，还得等接口和用法稳定下来。

接口等不等得上是一回事，更麻烦的是：能等的那扇窗本身也在收窄。

## 死的是逐token检查，不是监督本身

收窄不等于关上。思维链一旦走向更隐蔽或不可见的计算，逐token分析这条路显然会变窄——但监督本身并没有死，要换的是盯的地方。

前沿模型已经在输出 token 之外，做着真正要紧的计算（arXiv:2607.22925）。只是那些计算，从字面上读不出来。

要判断模型还能不能被监控，已经有现成的三类评测思路（arXiv:2512.18311）：干预、过程、结果属性。论文给的判断是「fairly, but not perfectly, monitorable」。多数前沿模型，仍然大致上可监控，但远称不上完美。

### 替代路线更陡，代价在哪

把目光从思维链挪到工具调用、代码 diff 和执行轨迹，这条路确实可行，我也正在走。但代价更高，也更陡峭。

日常干活时，我其实也会顺手看它实际调了哪些工具、改了哪些文件，不光盯着那几行思路。发现路线走偏了，补几句提示往回拽，拉不回来的话就直接另开一个会话重来。

模型可能把隐蔽动作藏进工具交互与补丁里。另一头，要靠堆推理算力、换更强的监控器来保住可监控性——这笔钱得一直付下去。

所以问题也留给你：如果思维链真的不再值得全读，你工作流里那个「窗口」，准备换成什么？

你有没有靠读思维链救回过一次任务？当时你在它想什么里看到了什么？

如果你觉得这篇对排查 agent 跑偏有帮助，欢迎点赞、在看、收藏，方便之后对照自己的工作流回看。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  

**参考资料与数字溯源**

1. Baker et al., *Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation*（arXiv:2503.11926，2025-03-14）：https://arxiv.org/abs/2503.11926；结论原话（未截短）：「hiding their intent within the CoT while still exhibiting a significant rate of reward hacking」
2. OpenAI, *Evaluating chain-of-thought monitorability*（2025-12-18）：https://openai.com/index/evaluating-chain-of-thought-monitorability
3. *Not All LLM Reasoning is Visible in the Chain-of-Thought*（arXiv:2607.22925，2026-07-24）：https://arxiv.org/abs/2607.22925；结论原话（未截短）：「frontier models already perform consequential computation with no interpretable trace in their output tokens」
4. Korbak et al., *Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety*（arXiv:2507.11473，2025-07，41 位作者联署）：https://arxiv.org/abs/2507.11473
5. Fortune 对 Pachocki X 帖（2026-09-02）的报道（转述级，同一条 X 帖另有 TNW 2026-09-04 转述；检索日期 2026-11-28，URL 未存档）：「从第一个推理模型起就在保留和使用 CoT 监控」及 CoT 监控「脆弱、趋势在恶化」的转述来源
6. OpenAI GPT-6 Astra 系统卡（转述级，URL 未二次核，检索日期 2026-11-28）：https://deploymentsafety.openai.com/gpt-6-astra ；新增 covert side-task 测试（考察模型能否把答案藏进代码补丁而不被监控器发现）
7. Turpin et al., *Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting*（arXiv:2305.04388，2023-05-07，NeurIPS 2023）：https://arxiv.org/abs/2305.04388
8. FACE-Eval（arXiv:2608.29464，2026-08）：https://arxiv.org/abs/2608.29464；关键结论原话（未截短）：「telling models that their reasoning will be monitored does not reliably close the gap」
9. Von Arx & Deng（METR），*CoT May Be Highly Informative Despite "Unfaithfulness"*（2025-08-08，摘要级，未核全文）：https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness
10. *Monitoring Monitorability*（arXiv:2512.18311，2025-12-20）：https://arxiv.org/abs/2512.18311
11. Tencent WeLM Hidden Decoding（arXiv:2607.08186，2026-07）：https://arxiv.org/abs/2607.08186

#Latent思维链 #思维链监控 #AI安全与对齐 #大模型原理 #数解AI
