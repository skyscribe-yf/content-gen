# 大纲：以为 LoRA 更防遗忘？连续微调 6 个任务，它为什么比全量忘得更多？

- 目录：`content/2027-01-01-lora-sequential-forgetting`
- 计划发布：2027-01-01 20:00
- 系列：开源大模型技术揭秘
- 支柱：⑤ 强化学习与后训练 / 持续学习专题（2026-12 增量）
- 调研 brief：`.grill/2027-01-01-lora-sequential-forgetting-research.md`
- grill 预收敛：`.grill/2027-01-01-lora-sequential-forgetting.md`
- 目标：正文约 3000–3600 字（`grill-draft` 解释优先、不按 2000 字硬砍），含尾部 ≤3850

## 定位

- 读者：做模型微调/后训练、用过 LoRA/SFT、关心多任务连续训练的工程师；知道 LoRA 是冻结底座、只训低秩适配器，知道 SFT 是监督微调；不重讲 SVD 和矩阵秩。
- 核心判断：**共享 LoRA 不是「遗忘更少」的保险箱**。2026-12-24 的 CoLES 在 4 个模型（Llama-3.2-1B/3B、Qwen3-1.7B/4B-Base）、6 个异质任务（安全、数学、函数调用、翻译、规划、代码）、52 万条样本的顺序后训练里，用同一 checkpoint 顺序评测全部旧任务：Qwen3-4B 上 seqFull ACC 65.94、BWT +0.98、rBWT +1.8%，seqLoRA 只有 55.77、rBWT −10.8%；Llama-3.2-1B 是 33.06 vs 22.89（rBWT −13.3% vs −37.7%）。共享 LoRA 不仅学得少，忘得还更多，rank 16–256 的 Shared/Merged 都追不上 seqFull；反倒是 Qwen3-4B 的顺序全量微调 65.94 略高于联合全量 jointFull 64.63（+1.31 绝对点，6 域均值）。
- 承接前篇：`2026-08-31-SVD` 只讲了 LoRA 为什么省参数（微调 70B 只改 0.026% 参数、$\Delta W$ 低秩、只训两个小矩阵），`2026-07-29-SFT` 讲了 SFT 如何改变输出分布；本篇**第一次把「连续多任务遗忘评测 + 共享 LoRA 反证」当主轴**，正文用一句承接并内链，不复述低秩分解。`2026-11-12-self-iteration-panorama` 只在「频繁自改会灾难性遗忘」一句提过，非主轴。
- 不做什么：不复讲 12-25 的权重级知识擦除/unlearning（有意删事实）；不讲 12-26 同页 A 线（Agent 上下文压缩/Hinge/CARTA/Residency）和 B 线（LLM EDA/MetaEDA/TSUMIKI/CVDP）；不复讲 08-31 LoRA 原理、07-29 SFT、11-14 OPD 全表；不写人物特写；不编造代码/GPU 小时/未核实数字；不用「LoRA 没用」「全量微调一定不忘」这类绝对话。

## 一句话结论

**大家以为冻结底座、只训一小块 LoRA 就不会忘；但 CoLES 在 4 个模型 × 6 个异质任务 × 52 万条样本上反证：共享 LoRA 学得更少、忘得更多（Qwen3-4B：65.94 vs 55.77，rBWT +1.8% vs −10.8%），rank 16–256 的 Shared/Merged 都追不上全量微调；而 Qwen3-4B 顺序全量微调甚至比联合训练高 1.31 个绝对点。遗忘还分三层（format hijacking 的表面判分漂移、隐式任务推断偏移、真实行为/权重覆盖），0.01% replay 就能大幅减忘，1% 反而略降；2026-12 的解法共同方向是「先锚定旧分布，再定向释放新更新」。**

## 结构

### 开头（约 180–220 字，无标题，禁标题开场）
- 场景钩子：模型已经会写代码，接着教数学、教工具调用、教安全对齐——常见做法是冻结底座、只训一小块 LoRA，直觉上「参数动得少，旧本事应该保得住」。
- 反转：4 个模型、6 个任务、52 万条样本的顺序后训练实测里，Qwen3-4B 的共享 LoRA 最终 ACC 55.77、rBWT −10.8%，全量微调 65.94、rBWT +1.8%；Llama-3.2-1B 更是 22.89 对 33.06。
- 抛问题：共享 LoRA 到底是哪里不如全量微调？还是我们一直误判了它「防遗忘」的能力？

### ## 一、先把六个词说清楚：6 个任务、4 个模型、ACC/BWT/rBWT（约 700–800 字）
- 论文与证据等级：CoLES，arXiv:2612.40958v1（2026-12-24，cs.LG，University of Sydney / Sun Yat-sen University），无代码；全部数字作者自报、未独立复现（后续边界再紧一次）。
- 开篇释义集中在这里（硬门禁 2b）：
  - **持续学习 / 顺序后训练（continual post-training）**：不是把 6 个任务的数据混在一起训一遍，而是学完一个再学下一个，最后回头考所有旧任务。
  - **6 个异质任务 × 520K 样本**：safety alignment、math、function calling、translation、Blocks planning、code；planning 20K，其余各 100K；另有 10K/task 分层子集。顺序固定 safety → math → function calling → translation → planning → code。
  - **4 个模型**：Llama-3.2-1B/3B、Qwen3-1.7B-Base/4B-Base。1 epoch/task，有效 batch 128，AdamW β=(0.9,0.95)，余弦衰减至 10%，序列长 512/1024/2048。
  - **full FT vs LoRA**：full FT（lr 1e-5）更新所有权重；LoRA（r=16, α=32, dropout 5%, lr 1e-4）冻结原权重只训两个低秩小矩阵，分 **Shared**（跨阶段共用一个适配器）与 **Merged**（每阶段新适配器再合并）。
  - **指标**：$ACC=\frac{1}{T}\sum_j R_{T,j}$ 是最后所有旧任务分数的均值（6 域 0–100）；$BWT=\frac{1}{T-1}\sum_{j<T}(R_{T,j}-R_{j,j})$ 是学完后相对刚学完时的绝对变化，正值=正向反传、负值=遗忘；$rBWT$ 以各任务学完后分数 $R_{j,j}$ 归一化（不同任务难度被拉平）。安全/函数调用用调和平均，数学/翻译/规划用算术平均。
  - **测试方法的关键**：同一 checkpoint 顺序评测全部旧任务，而不是每学一个新任务就单独微调一个新模型——这样才看得到真正的遗忘曲线。
- 公式内禁止汉字（中文解释放公式外）。
- 图 01：`01-six-tasks-lora-gap.png`（脚本数据图：4 模型 seqFull vs seqLoRA ACC）。
- 内链：[微调70B模型为什么只需要改0.026%的参数](https://mp.weixin.qq.com/s/sl0jZTNLPps5l6qvoeyTHw)（承接一句：那篇只讲 LoRA 为什么省参数，这篇讲连续多任务为什么反而更差）；[SFT微调：1万条数据就能让模型听话？](https://mp.weixin.qq.com/s/vwXGbjm9Ai1GPvQi5O3UyQ)（一句背景：SFT 改变输出分布，连续教多个任务时旧分布会被挤掉）。

### ## 二、4 个模型、6 个任务：共享 LoRA 为什么学得少还忘得多（约 650–750 字）
- 主表（Table 2，6 域 0–100 均值，作者自报）：
  - Llama-3.2-1B：seqFull 33.06 / BWT −5.63 / rBWT −13.3% vs seqLoRA 22.89 / rBWT −37.7%；jointFull 36.58 vs jointLoRA 33.60。
  - Llama-3.2-3B：45.12 / −7.35 / −12.7% vs 29.10 / −32.2%；joint 51.24 vs 45.42。
  - Qwen3-1.7B：54.21 / −1.96 / −2.9% vs 43.54 / −22.4%；joint 54.44 vs 51.57。
  - Qwen3-4B：**65.94 / +0.98 / +1.8%** vs **55.77 / −10.8%**；jointFull 64.63 vs jointLoRA 61.95。
- 三句解读：
  1. 4 个模型上 seqLoRA 的 ACC 全部低于 seqFull，rBWT 全部更负——**共享 LoRA 学得少也忘得多**。
  2. 唯一正向反传是 Qwen3-4B 的 seqFull（+0.98 BWT，比 jointFull 64.63 高 **1.31 绝对点**）；这不是「顺序训练一定更好」的普适结论，其余 3 个模型仍为负，jointFull 多数更高。
  3. rank 16–256 的 Shared/Merged 都追不上 seqFull；Merged 也不等于 Shared，但在该实验里都没追上全量微调。
- 图 02：`02-rbwt-forgetting.png`（脚本数据图：4 模型 rBWT% 对比，标出 Qwen3-4B 的 +1.8 vs −10.8 和 +1.31 绝对点）。
- 内链：[1,250 篇论文之后：AI 自己练自己，为什么只有两条线敢上生产？](https://mp.weixin.qq.com/s/8O45vlW6bCqOlObyf2lF7Q)（一句：那篇只在自改权重处提过「频繁自改会灾难性遗忘」，这里第一次用 6 个任务把遗忘量出来）。

### ## 三、遗忘不是只有一种样子：format hijacking 与 replay/正则化账本（约 700–800 字）
- 引入一句：一次 ACC 下跌，可能不是知识被覆盖，而是新任务的输出格式/判分约定污染旧任务评测——CoLES 把这种现象叫 `format hijacking`：表面遗忘，但知识仍在。于是评测「遗忘」要分层：判分/格式漂移、隐式任务推断偏移、真实行为/权重覆盖。
- 用两个 H3 拆：
  - `### 0.01% replay 就能大幅减忘，但 1% 反而略降`：0.01%/0.1%/1% 消融里，0.01% 已明显降低遗忘；1% 因稀释较小的 Planning 集让 seqFull ACC 略降。**具体 ACC 数值只在图 7/16，正文没有，禁编造**。
  - `### 正则化、蒸馏与优化器：减忘不是「加约束越多越好」`：Llama-3B EWC λ=0.01 让 BWT 转正（seqFull +0.27 / seqLoRA +0.42，ACC 48.38/42.85），λ=1.0 反而压制塑性（40.97/36.82）；LwF λ=0.8 反降 ACC；O-LoRA λ=5 的 ACC 42.44、rBWT −1.45%；Muon 更新稳定秩 246–534 vs AdamW 15–31，减早期遗忘但重创从零学的 Planning；纯 OPD 蒸馏 Planning 崩溃到 0.80 分（SOR=100% 只做 stack/unstack 循环），加 λ_SFT=1.0 才恢复 28.60。
- 直觉解释：遗忘不是加一个正则项就能压住的单一变量；不同任务/模型/判分口径下，约束、蒸馏、优化器都在改「可写子空间」，代价往往是新任务塑性或总均分。
- 图 03：`03-format-hijacking.png`（AI 概念图：新任务的输出格式/判分约定污染旧任务评测，表面忘了但知识还在，零文字零数字）。
- 内链：[换个更强的老师，模型训练为什么反而崩溃了](https://mp.weixin.qq.com/s/kz8N8jQKnwOD6GUCfdtc6w)（一句：OPD 的换师崩溃机制在那篇拆过，这里只引用纯 OPD 蒸馏在 Planning 上的反例）。

### ## 四、2026-12 的四条防线：先锚定旧分布，再定向释放新更新（约 800–900 字）
- 总起句：同批 2026-12 的方法收敛到同一个结构——不改推理图，不靠大规模旧样本回放，而是先保住/恢复旧分布，再把新更新限制在安全方向。
- **Catalyzed Finetuning**（arXiv:2612.34081v1，21 Dec，CMU / UC Berkeley）：先拿 300M token 通用预训练数据（FineWeb-Edu/DCLM-Baseline）把 post-trained 模型副本短训成模拟「pretrained」的 $\theta_{\mathrm{sim}}$，再在 $\theta_{\mathrm{sim}}$ 上学新数据，最后只移植第二段更新 $\theta(\lambda)=\theta_{\mathrm{post}}+\lambda(\theta_{\mathrm{sim\text{-}ft}}-\theta_{\mathrm{sim}})$。四个单步新任务设置（proof / alignment / hard math / science）相对各任务最强基线新任务增益 **1.4×–3.8×**；仓库 CSV 可复算：proof 31.35/31.83 vs 最佳 SFT+merge 24.37、alignment 82.64、hard math 6.64/7.04、science 89.69/89.75。代码+数据+CSV 可访问，但评分依赖闭源 GPT-6.1 Sol/GPT-6 Astra、且是单步不是长链。
- **PAL**（arXiv:2612.30389v1，18 Dec，Tsinghua / XPeng）：U-Probe **10 项能力 × 256 例**做背景画像，只放行「新任务强、旧技能弱」的 FFN 行并硬锁 **5%** 行；Qwen3.5-4B/Gemma-3-12B/Qwen3-8B 的 Final Avg. 分别为 **23.17/24.76/29.75**（分母是适配域数，VLM 3 域、纯文本 2 域），Qwen3.5-4B 峰值显存 **12.08 GiB vs Full SFT 80.31 GiB**（降 85%）。但 Llama-3.1-8B 上 two-stage 只有 **11.80 < Frozen 20.90**，被 O-LoRA 24.65 击败；Qwen3.5-4B 逻辑训练后 two-stage 的 HumanEval/MBPP 归零，idle-lock 才保住。
- **TASR**（arXiv:2612.21572v1，14 Dec，Texas A&M / Boston University）：用原模型 π0 对旧提示每提示采 **10 条自生成回答**，以经验 KL 做每任务约束；1.5B 通用保留 **0.6039**（SeqFT 0.3656）、7B **0.8076**（SeqFT 0.6821）。口径：数学增益 +0.1154/+0.1447 是相对 Base，SeqFT 的数学增益更高（0.3411/0.5021 vs 0.3017/0.4797），TASR 胜在保留与 Ave.（分母 7）。
- **TopoLearner**（arXiv:2612.12846v1，8 Dec，UCF 等）：用注意力投影行点云的持续同调（仅 H0）+ sliced Wasserstein 排「冻结谁」，T5-Large 分类基准 **80.2** vs SeqFT 74.9 / SeqLoRA 75.2，15 任务 **72.0** vs 69.8/62.9；**主基准是分类，不是生成式 LLM 后训练**。
- 一句话带过 SW-Tune（ViT 类增量，非 LLM）与 Ungrafted Shampoo 留到下一节；图 04：`04-four-defenses.png`（脚本数据图/表格图：Catalyzed 四设置、PAL 三模型、TASR 1.5B/7B，标分母）。
- 内链：[给 Agent 多加点记忆，它们为何不再有合作精神？](https://mp.weixin.qq.com/s/Q7ysx_uF3lykJSs3kVaYSg)（一句：那篇用 LoRA 微调后通用能力几乎没受损，本文说明这种好事不能默认到连续多任务）。

### ## 五、为什么共享 LoRA 反而更差：可写子空间才是隐形账本（约 500–600 字）
- 机制解释（只写论文/同批证据支持的范围，不做过度推断）：
  - 全量微调每个任务都能调整整个网络，顺序学习可能出现正向迁移（Qwen3-4B seqFull +0.98 BWT）；共享 LoRA 把更新压进固定低秩瓶颈（r=16）并跨阶段复用同一组适配器，新任务会挤占旧任务用过的方向/容量，合并适配器（Merged）也追不上 full FT。
  - 同一逻辑贯穿解法：O-LoRA 正交约束、Muon 稳定秩、PAL 5% 行锁、TopoLearner 冻高敏投影、SW-Tune 展平梯度谱——本质都是「定向调控可写子空间」。
  - 优化器状态是隐性跨任务记忆：Ungrafted Shampoo（arXiv:2612.16785v1，10 Dec，GPT-2 五分类，3 seed）用跨步求和累积梯度统计，把遗忘从 AdamW 29.9 / Muon 21.7 压到 12.5，最终 ACC 59.7 vs 47.5/53.0；PAL 则主动在域末释放 Adam state，方向相反，但都说明优化器状态和参数冻结同等重要（仅 GPT-2 分类，需边界）。
- 国产模型时效一段（检索日 2026-12-26，`latest_cn_models.py`）：Qwen4-35B-A3B（HF `Qwen/Qwen4-35B-A3B`，2026-12-03，40 层/256 路由专家/top8）、DeepSeek-V4.1-Flash-1214（`deepseek-ai/DeepSeek-V4.1-Flash-1214`，2026-12-12，40 层/384 路由/1 共享/top6）、GLM-5.4（`zai-org/GLM-5.4`，2026-12-01，78 层/256/top8）、Kimi-K3.1-Pro（`moonshotai/Kimi-K3.1-Pro`，2026-11-02，93 层/896/2/top16）。论文实测是 **Qwen3-1.7B/4B-Base 与 Llama-3.2**，不是这些当前最新公开权重；结论在 Qwen4 等新模型上尚未复测，写作时只能标「未复测」。

### ## 六、边界与读数：哪些结论不能顺着标题外推（约 450–550 字）
- 证据等级：以 arXiv v1 预印本为主（CoLES 2612.40958v1；同批 2612.34081v1/2612.30389v1/2612.21572v1/2612.12846v1/2612.16785v1），**除 Catalyzed 与 SW-Tune 外无代码**；全部作者自报、未独立复现。
- 适用域：CoLES 4 模型 1B–4B、6 个生成任务、520K 样本、默认顺序固定；不覆盖更大模型、更多任务、RL 阶段与多轮长链。Qwen3-4B 的 seqFull 正向反传不是普适规律。
- 口径别混：CoLES ACC 是 6 域均值；PAL Final Avg. 分母是适配域数（3/2）；Catalyzed 1.4×–3.8× 是相对最强基线的新任务增益且四设置单步；TASR 数学增益相对 Base、Ave. 分母 7；TopoLearner 是 T5/Llama 分类基准；Ungrafted Shampoo 是 GPT-2 五分类 3 seed；SW-Tune 是 ViT 类增量。
- 禁写：「LoRA 没用」「全量微调一定不忘」「所有模型通用」「共享 LoRA 代表全部 LoRA」；0.01% replay 的精确 ACC 未给；format hijacking 机制未完全解耦，不能说所有遗忘都是假象；跨论文百分比不可横比。
- 图 05：`05-boundary-map.png`（脚本表格图/概念图：证据等级、适用域、不可外推项）。

### ## 七、回到开头：连续微调先看旧任务账本（约 400–500 字）
- 回扣：4 个模型、6 个任务、52 万条样本里，共享 LoRA 学得少忘得多（Qwen3-4B 65.94 vs 55.77、rBWT +1.8% vs −10.8%；Llama-1B 33.06 vs 22.89）；冻结底座并没有自动保住旧能力。
- 实操建议（全部在论文边界内）：
  1. 连续微调时不要只看新任务分数，把旧任务在**同一 checkpoint** 上回头测，记 ACC、BWT、rBWT。
  2. 区分「判分/格式变了」和「知识真丢了」：先固定旧任务的输出格式与评分口径，再谈遗忘。
  3. 小比例旧数据 replay（CoLES 的 0.01% 口径已大幅减忘）比直接加满正则/纯蒸馏更稳；但 1% 反而因稀释 Planning 略降，要按任务配比试。
  4. 共享 LoRA 不是默认防忘方案；需要强保留时比较全量微调、Merged、replay 和 2026-12 的锚定式方法，并在自己模型规模上复测（Qwen4/GLM-5.4 等最新权重尚未测）。
- 互动问题（结合内容+开放）：你连续微调多个任务时，是共享一个 LoRA、每阶段合并，还是混数据重训？有没有遇到过「新任务分数涨了，旧任务却悄悄掉了」？欢迎留言说说你的账本。
- 尾部：`<!-- HOT_ARTICLES -->` 占位行 + 3–5 个话题标签（如 `#开源大模型技术揭秘 #LoRA #持续学习 #灾难性遗忘 #数解AI`，最终由写手定 3–5 个）。

## 配图计划（写手只留占位，不出图）
1. `01-six-tasks-lora-gap.png` —— 脚本数据图（4 个模型 seqFull vs seqLoRA ACC：33.06/22.89、45.12/29.10、54.21/43.54、65.94/55.77）
2. `02-rbwt-forgetting.png` —— 脚本数据图（rBWT%：seqFull −13.3/−12.7/−2.9/+1.8 vs seqLoRA −37.7/−32.2/−22.4/−10.8，标 Qwen3-4B +1.31 绝对点）
3. `03-format-hijacking.png` —— AI 概念图（新任务判分格式污染旧任务评测：表面忘了、知识仍在；零文字零数字）
4. `04-four-defenses.png` —— 脚本数据图/表格图（Catalyzed 四设置 vs 最强基线、PAL 三模型、TASR 1.5B/7B；标分母）
5. `05-boundary-map.png` —— 脚本表格图/概念图（证据等级、1B–4B/6 任务/520K、无代码/作者自报、分类 vs 生成、不可外推项）

## 写作与自检清单
- `grill-draft` 分支：不插 `【作者填入】` 占位符；材料缺项写进回传 report 的「存疑点」，禁编数字。
- 开头禁 `##` 起首、禁把标题抄成第一行；正文第一段必须是钩子。
- 第一节集中解释术语（持续学习、6 任务/4 模型、full FT/Shared/Merged LoRA、ACC/BWT/rBWT、同一 checkpoint 评测）。
- `##` ≥5，超 400 字的节补 `###`（在真逻辑转折处）。
- 公式用 LaTeX（$...$ / $$...$$），公式内禁汉字（包括 \text{}、\mathrm{} 和下标）。
- 图片占位与 `weixin.md` 同级、无 `images/` 前缀；末尾仅保留 `<!-- HOT_ARTICLES -->` 一行占位。
- 历史文章内链一律 `[篇名](https://mp.weixin.qq.com/s/...)`，链接文字不加《》书名号；只用本大纲给出的已发布链接（5 条）。
- 禁日式上下中括号（U+300C/U+300D）；引用、强调用中文双引号 `“”` 或粗体。
- 禁写：LoRA 没用、全量微调一定不忘、所有模型通用、共享 LoRA 代表全部 LoRA、代码开源（除 Catalyzed/SW-Tune）、跨论文横比百分比、未核实数字（0.01% replay 精确 ACC、Catalyzed 总 GPU 小时、PAL 超参等）、人物特写。
- 尾部不放合集导航、不放下一篇预告；话题标签 3–5 个。
