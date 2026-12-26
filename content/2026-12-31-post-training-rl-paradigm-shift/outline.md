# 大纲：算法公式三年没改，大模型 RL 为什么还是换了三代？

- 目录：`content/2026-12-31-post-training-rl-paradigm-shift`
- 计划发布：2026-12-31 20:00
- 系列：开源大模型技术揭秘 / 强化学习与后训练
- 支柱：⑤ 强化学习机制篇（年度范式回顾，低频）
- 调研 brief：`.grill/2026-12-31-post-training-rl-paradigm-shift-research.md`
- grill 预收敛：`.grill/2026-12-31-post-training-rl-paradigm-shift.md`
- 目标：`draft.md` 首版约 2800–3200 字（`grill-draft` 解释优先、不按 2000 字硬砍，作者改稿删减）；最终成稿以作者 `raw.md` 为准。

## 定位

- 读者：知道 RLHF / GRPO / RLVR 基本概念、关注后训练和大模型技术选型的工程师与研究者；不做 RL 教科书教学。
- 核心判断：**算法公式三年没改，变的是 RL 的体量与工程系统**——配方面上从 RLHF（人类偏好）→ RLVR（可验证奖励）→ MOPD/OPD（多领域 teacher + on-policy 蒸馏合并）三代换道；算力账从 post-training 拿 5% 剩饭倒转为前沿主要去向；系统上从同步 on-policy 变成跨集群异步 off-policy，长尾 rollout、训练-推理不匹配（TIM）把 RL 变成了一个吞吐工程问题。
- 材料主轴：AI2 OLMo 后训练负责人 Nathan Lambert 的两场讲座（2026-11-28 上传 / 2026-12-17 上传）转述 + OLMo 3 全开放 model flow 的可信度背景。
- 国产落点（对照与差距论）：配方切换上国产反应快——MiMo-V2-Flash（2026-01）首次命名 MOPD，DeepSeek-V4（2026-04）用 OPD 替换 Mixed RL，Kimi K3（2026-07）采用多教师 + MOPD；GLM-5 一手报告做的是 on-policy cross-stage distillation（教师为自身前序阶段 checkpoint），只有二手论文把它列入 MOPD 采用者，不能写成多域教师 MOPD。结论：**玩法跟上了，系统能力仍是问号**——异步 RL、长尾 rollout、TIM 处理等细节公开少，算力预算又受限，Lambert 说的「前沿 RL 差距在 infra」对国产同样成立。
- 承接前篇：`2026-11-14-opd-multi-teacher-distillation` 已拆 OPD 机制与「换更强老师反而崩」实验，本篇只作 1–2 句回溯并内链，**不复述 0.9373 / 0.6003 全表**；RLHF / GRPO / RLVR 单篇只作内链，不做入门复讲。
- 不做什么：不写人物特写（人物篇幅 ≤10%，标题不以人名开头）；不写 OpenAI / 闭源采用 MOPD 的传闻；不把 GLM 写成多域教师 MOPD；不做 RL 教科书概念教学；不写「前沿 RL 算法创新为零」绝对话；不把 55% 估算写成实测。

## 一句话结论

**三年里 RL 的策略梯度公式几乎没改，改的是它要跑的东西：2022–23 年 RLHF 拿人类偏好、2025 年 RLVR 拿规则验证器、2026 年 MOPD/OPD 拿多个领域 teacher；同时后训练从 AI2 2024 年的约 5% 算力、R1 时代的小头，涨到前沿实验室的主要算力去向（SemiAnalysis 估算 4Q26 达 55%）。当 rollout 变成成本大头，同步 on-policy 的教科书假设就撑不住了：长尾 rollout 在 OLMo 3 里静态 batching 最多浪费 54% 算力，只能拆 actor/learner 做异步 off-policy，再用 TIS / score centering / 路由重放去修 TIM——前沿 RL 的竞争点因此从「新的策略梯度公式」变成了「更快更稳的基础设施」。国产模型在 MOPD/OPD 配方切换上走在前面，但公开的系统细节和算力预算暴露了未收敛的 infra 差距。**

## 结构

### 开头（约 180–220 字，无标题，禁标题开场）
- 场景/反直觉钩子：一个每年烧几千万到几亿美元跑 RL 的团队，翻开 2022 年的 PPO / 策略梯度公式，会发现公式几乎没改。但后训练配方已经换了三代，算力账本也翻了个面。
- 信息点：AI2 OLMo 后训练负责人 Nathan Lambert 在 2026 年 11 月和 12 月做了两场讲座，把「配方怎么换道」和「RL 系统为什么必然异步」讲在了一起。
- 抛问题：公式没改，为什么整个行业的 RL 玩法像换了个行业？国产大模型在这场迁移里跟到了哪一步？

### ## 一、先把四个人话概念和讲者身份摆清楚（约 450–550 字）
- 开篇释义（术语解释优先，宁详勿略）：
  - **post-training**：预训练之后的 SFT、RL、DPO 等训练总称；Nathan 强调「工具」（SFT/RL/DPO…）和「配方」（把工具、数据、组合方式固定下来的 tacit knowledge）是两层，行业差距在配方。
  - **RLHF / RLVR**：RLHF 用人类偏好比较训练奖励模型，再用 PPO 优化；RLVR 用规则或验证器给可验证奖励（数学答案、代码单测），Tülu 3（arXiv:2411.15124，2024-11-22）命名了这个词。
  - **MOPD / OPD**：MOPD = multi-teacher on-policy distillation。先按领域训多个 teacher（各自 SFT + scaled RL），再让学生自己生成轨迹、由 teacher 逐 token 打分（reverse-KL）把多个 teacher 合并成一个学生；OPD = on-policy distillation，核心是「在自己的答案上被老师改」而不是在老师写好的答案上背。
  - **TIM（training-inference mismatch）**：训练框架和推理框架即使权重相同，算出来的 token log prob 也不一致；来源是 numerics（kernel/并行/精度/量化差异）与 staleness（推理端用了更旧权重）。
- 讲者身份与可信度（两段合并，不写人物特写）：
  - Nathan Lambert：AI2 OLMo 后训练负责人，参与 Tülu 2 / Tülu 3 与 OLMo 2 / OLMo 3 的后训练；2026-06 发告别信离开 AI2，随后创办非营利 Trillium Labs（不写「当月即创办」）；写《RLHF Book》，经营 Interconnects。
  - OLMo 3（官方博客 2025-11-20；arXiv:2512.13961 v1 2025-12-15）：7B / 32B，fully open model flow——权重、数据（Dolma 3 / Dolci）、代码、中间 checkpoint、RL Zero（math/code/instruction following/chat 四系列）都公开；OLMo 3.1（2025-12-12 Update）32B Think 续训 RL 21 天、224 GPU，AIME +5 / ZebraLogic +4 / IFEval +4 / IFBench +20。他的回顾分量来自「唯一可审计的完整链路」，不是榜单 SOTA。
- 图 01：`01-three-recipes.png` —— 脚本数据图 / 时间线（三代配方 RLHF→RLVR→MOPD/OPD，标注代表模型与年份）。
- 内链：[换个更强的老师，模型训练为什么反而崩溃了](https://mp.weixin.qq.com/s/kz8N8jQKnwOD6GUCfdtc6w)（一句承接：OPD 的机制与换师崩溃已在那篇拆过，这里只回顾范式位置）。

### ## 二、配方三代：每次换道，换的是「奖励从哪来」和「谁去训」（约 550–650 字）
- 第一代 RLHF（InstructGPT / ChatGPT 时代，2022–23）：SFT → 人类偏好比较 → 训 reward model → PPO 对 RM 优化；RLHF 基本三段式。
- 过渡期 Llama 3 / Tülu 3（2024）：开放 post-training recipe，Tülu 3 命名 RLVR。
- 第二代 DeepSeek-R1（2025）：大规模 RLVR（数学、代码等可验证奖励）+ GRPO 家族，公开证明「scale up RL 就能长出 reasoning」；全行业重新围绕 reasoning + agentic tool use 组织。
  - GRPO 的痛点（讲者口径）：同 prompt 采多条 completion，只有组内对错混合才有梯度，全对/全错零梯度；算力分配笨——大量算力花在简单题，难题反而拿不到足够梯度，简单基准饱和。
  - 一句提到 Michael Nukovich 的动态采样（Never Give Up）：给无正确样本的 prompt 以概率再采一批，把 inference 预算往难题倾斜；为 async RL 设计，旧同步设置不成立，且稳定超过 vanilla GRPO 很难。
- 第三代 MOPD/OPD（2026）：按领域训 teacher（多 teacher、多 optimizer、复杂 org chart）→ 多教师 on-policy 蒸馏合并。讲者原话：小米 MiMo-V2-Flash 引入了 multi-teacher on-policy distillation 这个术语；DeepSeek 之前在/在做，Nemotron 3 Ultra 等采用；他评价 on-policy distillation 是 2026 年真正新的东西。
  - 内链：[换个更强的老师，模型训练为什么反而崩溃了](https://mp.weixin.qq.com/s/kz8N8jQKnwOD6GUCfdtc6w) + 一句：OPD 是策略空间合并（对比数据空间 Mix-RL、权重空间平均），不是本篇重点。
  - 口径：不写 OpenAI 闭源采用 MOPD 的传闻。
- 图 01 可在此节出现（或第一节出现一次）；无第二张。
- 内链：[RLHF怎么让模型选出好回答？](https://mp.weixin.qq.com/s/NJDuCLAEfDpILf2J9D6qLQ)、[RLVR：可验证奖励怎么重塑后训练？](https://mp.weixin.qq.com/s/NvemnDdtkinRKEbmtcckzA)、[GRPO为什么省显存，却撑不住长程任务？](https://mp.weixin.qq.com/s/t4sO-zC5v1_jq8hJT_YTGA) 各做一句背景内链。

### ## 三、算力账倒转：RL 从「拿剩饭」变成主战场（约 400–500 字）
- 2024 AI2 做 OLMo 时，post-training 占训练算力约 5%（讲者口播口径，不是实测）。
- 2025 DeepSeek-R1：幻灯片口径预训练约 2.66M GPU-h、RL 约 0.14M H800 GPU-h（RL 约 5% 小头）。
- 2026 前沿：SemiAnalysis 估算 Anthropic + OpenAI 预训练占比 1Q24 的 67% → 4Q26 的 7%；后训练/RL 从 4–5% → 55%（线上推理约 38%）——注意这是估算、非实测，不写成 55–60% 精确数字。
- 新模型 RL 算力与预训练同量级：Reflection AI 的 Beam 预训练 <4.1M → RL ~7.1M GB300 GPU-h（>1.7×）；Thinking Machines 的 Inkling 2 Small 预训练 ~0.11M* → RL ~0.44M（~4×*，预训练为估算）。
- 成本量级：以前完整配方几百万美元能跑出一阶近似；现在做好 post-training 是几千万到几亿美元级 RL run（讲座口径 O($50M+/yr)）。
- 后果一句：post-training 从便宜收尾变成主战场；前沿实验室越来越不发 base model，OLMo 这种 fully-open 模型成为 RL 研究的公共品。
- 图 02：`02-compute-flip.png` —— 脚本数据图（1Q24 67%→4Q26 7%；RL 4–5%→55%；R1 2.66M/0.14M；Beam 1.7×；所有估算标「SemiAnalysis 估算 / 讲座口径」）。

### ## 四、为什么 RL 必然变成异步工程：一条因果链（约 650–750 字）
- 经典 RL vs LM RL vs agentic RL（1 段）：经典 agent–environment 图有 state/action/transition/reward/discounting；RLHF/RLVR 时代 state≈prompt、action=token、没有真正 transition、discounting 基本删掉；agentic RL 让多轮工具调用和环境交互回来，dynamics 重新出现。
- 因果链（不推公式）：
  1. **同步交替空转**：生成（vLLM/SGLang 低精度、重吞吐）与训练（Megatron/TorchTitan 高精度、重数值）是两套软件栈、两套并行拓扑；同步交替有切换开销，拆开后又互相等。
  2. **长尾 rollout 浪费**：一个 batch 里少数超长样本拖住整批。OLMo 3 论文 §4.4.3：32K 上限、均值 14628，静态 batching 最多 54% 算力浪费（口播「约 50%」）；32B 推理 20 节点 vs 训练 8 节点，learner 75% 时间在等待。
  3. **拆 actor/learner + 异步 off-policy**：生成端继续用旧权重产数据，learner 训练新版；one-step stale 打破 policy gradient 的 on-policy 数学假设，但工程上「真的能用」。
  4. **in-flight updates（PipelineRL）**：推理不停，新权重在线热更新；OLMo 3 Table 23 inflight updates 2949 tokens/s vs OLMo 2 基线 881；GPU 利用率接近 100%，代价是 off-policy 更进一步。
  5. **TIM 出现**：数值差异 + 陈旧度导致训练/推理算出的 log prob 不一致。例：MiniMax 2025 论文画训练概率 vs 推理概率散点偏离恒等线，把 LM head 改 FP32 大幅减少 mismatch；MoE router 对 TIM 特别敏感，R3（arXiv:2510.11370，2025-10-13）做推理时记录路由、训练时重放。
  6. **稳定性工具箱**：TIS 重要性采样比值截断（bias-variance 取舍）；score centering（arXiv:2609.20807，2026-09-17）——on-policy 的 score 期望为 0，off-policy 采样来自推理框架 Q 后该期望不再为 0，变成 drift；对每个 token 减掉 score 期望把 drift 消掉，代价是词表级别开销，可用 top-K 或额外采样 7 个 token 近似；Sampler Replay（arXiv:2611.41862，2026-11-30）进一步在 hidden state 上让 trainer 对齐 sampler。讲者说这类方法可能工业界早就在用、论文发表后大家才知道。
- 讲者总评：前沿 RL 算法创新少，大部分工作集中在吞吐、稳定性、数值和系统；「frontier labs 在 RL 上没做魔法，只是把基础设施做得更快更稳」。
- 图 03：`03-async-causal-chain.png` —— 脚本流程/概念图（同步空转 → 长尾 54% → actor/learner 异步 → TIM → TIS/score centering/路由重放；数字只标已核值）。

### ## 五、国产大模型跟到哪了：配方跟上了，infra 差距未收敛（约 550–650 字）
- 国产 RL 范式公开时间线（每个都是官方报告/论文，写清日期）：
  - 小米 MiMo-V2-Flash（arXiv:2601.02780，v1 2026-01-06 / v2 01-08，309B/15B）：首次命名 MOPD。
  - DeepSeek-V4（arXiv:2606.19348，2026-04-26，V4-Pro 1.6T/49B、Flash 284B/13B）：§5.1 用 OPD 替换 V3.2 的 Mixed RL。
  - Kimi K3（arXiv:2607.24653，2026-07-27，2.8T/104B）：9 专家 + MOPD。
  - GLM-5（arXiv:2602.15763，2026-02-17）：§3.5 一手为 On-Policy Cross-Stage Distillation（Eq.2，教师为自身前序阶段 checkpoint）；arXiv:2610.04272 把它列为 MOPD 采用者——只可写二手口径；不写「GLM 多域教师 MOPD 已证实」。
  - 一句提到 MiniMax-M1（arXiv:2506.13585，2025-06-16，CISPO，512 H800 三周 $534,700）是另一条路线，不是 MOPD。
- 最新公开权重时效表（检索日 2026-12-26，HF 官方组织 createdAt + config.json，写作时引用必须标检索日）：
  - DeepSeek-V4.1-Flash-1214（2026-12-12；40 层、384 路由/1 共享、top6、vocab 129280）
  - GLM-5.4（2026-12-01；78 层、256/1、top8、first_k_dense_replace=3）
  - Qwen4-35B-A3B（2026-12-03；40 层、256 专家、top8、vocab 248320）
  - Kimi-K3.1-Pro（2026-11-02；93 层、896/2、top16、dense=1）
  - 补充：MiMo-V2.6-Pro-MOPD（2026-09-27；70 层/384/top8）、MiniMax-M3.1-Flash（2026-10-17；60 层/1 共享/top4）
- 差距论落点：
  - 配方端：国产不是「美国提出、中国跟随」——MiMo 命名了 MOPD，DeepSeek 直接删掉 Mixed RL 换 OPD，Kimi 采用 MOPD，GLM 做跨阶段 on-policy 蒸馏。这一轮换道，国产反应很快。
  - infra 端：Lambert 说前沿 RL 没魔法，差距在基础设施更快更稳；国产公开材料里，异步 RL、长尾 rollout、TIM、score centering / 路由重放这些系统细节少得多；同时算力预算受限（前沿 RL run 几千万到几亿美元级），国产更多是有限预算下的工程适配。
  - 结论句：配方跟上了，但「系统能力仍在问号」——不能因为命名了 MOPD 就宣布领先；这也是留给 2027 的观察点（异步 RL、scaling ladder、reasoning efficiency、compute allocation、multi-agent scaling laws 是 Lambert 列的开放问题）。
- 图 04：`04-domestic-timeline.png` —— 脚本数据图/表格（国产 MOPD/OPD 时间线 + 最新权重时效表，标检索日 2026-12-26）。
- 内链：[没人教它做一道题，DeepSeek 正确率凭什么从 15.6% 涨到 71%](https://mp.weixin.qq.com/s/PQj1EFBotvBTzwU7lVG9Ug)（一句背景，若合适）。

### ## 六、回到开头：公式没改，为什么换了三代（约 300–400 字）
- 回扣：2022 年的策略梯度公式今天还在用；变的是奖励来源（人类偏好 → 规则验证器 → 多领域 teacher）、团队结构（一条 pipeline → 多 teacher / 多 optimizer）、算力账（5% 剩饭 → 前沿主要去向）和系统约束（同步 on-policy → 异步 off-policy + TIM 修补）。
- 一句方法提醒：研究 RL 数学仍有价值（能从公式走到 PyTorch loss 才看得懂算法变化），但真正瓶颈在 infra；给 RL 建 scaling ladder、reasoning efficiency、compute allocation、multi-agent scaling laws 是讲者眼中最值得做的开放问题。
- 国产收口：MiMo 命名 MOPD、DeepSeek 换 OPD、Kimi 采用、GLM 跨阶段蒸馏，说明玩法跟上了；但系统细节与算力预算的差距还没收敛，2027 年看谁先把异步 RL 工程摊开。
- 互动问题（开放）：你觉得国产和前沿实验室在 RL infra 上差的是工程文化、算力预算，还是公开程度？欢迎留言。
- 尾部：`<!-- HOT_ARTICLES -->` 占位行 + 3–5 个话题标签（建议 `#强化学习 #后训练 #MOPD #OLMo #数解AI`，最终写手定）。

## 配图计划（写手只留占位，不出图）
1. `01-three-recipes.png` —— 脚本数据图 / 时间线（RLHF → RLVR → MOPD/OPD 三代配方）
2. `02-compute-flip.png` —— 脚本数据图（算力占比倒转：67%→7%、RL 4–5%→55%、R1 2.66M/0.14M、Beam 1.7×；标注估算/讲座口径）
3. `03-async-causal-chain.png` —— 脚本流程/概念图（同步空转 → 长尾 54% → actor/learner 异步 → TIM → TIS/score centering/路由重放）
4. `04-domestic-timeline.png` —— 脚本数据图/表格（国产 MOPD/OPD 时间线 + 最新 HF 权重表，检索日 2026-12-26）

## 写作与自检清单
- `grill-draft` 分支：不插 `【作者填入】` 占位符；不列原声槽；作者改稿时会自己补 3–5 处第一人称判断，AI 不代编。
- 开头禁 `##` 起首、禁把标题抄成第一行；正文第一段必须是钩子。
- 无日式上下中括号（U+300C/U+300D）；引用强调用中文双引号 `“”`。
- 历史文章内链只用给定微信 URL，Markdown 行内链接 `[篇名](URL)`，链接文字不加《》书名号；不外链堆文末（外链放文末参考资料与数字溯源）。
- 公式仅用 LaTeX/ASCII，禁中文入公式；本文基本不推公式，score centering 只用文字说明 drift/期望即可。
- 口径标注：所有讲座数字标「讲座口播 / 幻灯片口径」；论文数字标论文口径；55% 标「SemiAnalysis 估算」；OLMo 3 长尾浪费写论文「最多 54%」而不是精确 50%。
- 不写清单：不复述 OPD 换师崩溃实验细节（只内链 11-14 篇）；不写 OpenAI/闭源采用 MOPD 传闻；不把 GLM 写成多域教师 MOPD；不做 RL 教科书概念教学；不写「前沿 RL 算法创新为零」绝对话。
- 标题：「算法公式三年没改，大模型 RL 为什么还是换了三代？」（定稿前可在候选里调整；标题不以人名开头、不含系列导航词）。
- 摘要 digest 必须区分「AI2 2024 约 5%」口径与「SemiAnalysis 4Q26 55% 估算」。
