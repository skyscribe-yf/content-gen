# 大纲：问题后面多接 256 个 token，稀疏注意力为什么只剩 dense 的 1–34%？

- 目录：`content/2026-12-26-sparse-prefill-tail-bias`
- 计划发布：2026-12-26 20:00
- 系列：开源大模型技术揭秘
- 支柱：② 开源大模型（DeepSeek 主线）
- 调研 brief：`.grill/2026-12-26-sparse-prefill-tail-bias-research.md`
- grill 日志：`.grill/2026-12-26-sparse-prefill-tail-bias.md`
- 目标：正文约 2000 字，含尾部 ≤2500

## 定位

- 读者：做长上下文推理、稀疏注意力、agent 工具调用或评测的开发者；知道「稀疏注意力只算一部分 token」，不需要重讲 attention 入门。
- 核心判断：稀疏预填充（sparse attention prefilling）方法的高分依赖长上下文基准「问题在末尾」的布局；部分选 token 规则偏好最后 query，有的只在代码里。固定数据与问题、在问题后多接 256 token，带尾部先验的方法在 kv_retrieval 上从 dense 的 68–78% 掉到 1–34%。论文提出不引用问题位置的 PLACE，问题后 1k/4k 追尾下保住 dense 均值的 94%/102%（同密度基线 ≤68%/92%）。
- 不做什么：不重复已发的索引器、NSA、MiniMax MSA 稀疏路线；不重复 KV 压缩证据链、四家架构 KV 体积；**不能写「稀疏注意力全部无效/都在作弊」**。

## 一句话结论

**同一段长文、同一道题，只在问题后面多接 256 个 token，带尾部先验的稀疏预填充方法在 kv_retrieval 上就从 dense 的 68–78% 掉到 1–34%——问题不在稀疏本身，而在这些选 token 的规则默认「问题一定在最后」。论文的 PLACE 不引用问题位置，问题后 1k/4k 追尾下保住 dense 均值的 94%/102%。**

## 结构

### 开头（约 180 字，无标题，禁标题开场）
- 场景：固定一段长文和同一个问题，只在问题后面多接 256 个 token——稀疏注意力预填充方法的成绩突然只剩 dense 的 1–34%。
- 转折：这不是模型突然变笨，而是它的选 token 规则默认「问题一定在 prompt 末尾」。
- 抛问题：问题不在最后时，稀疏注意力到底还行不行？

### ## 一、先看断崖：256 个追尾 token，成绩从 68–78% 掉到 1–34%（约 380 字）
- 论文：arXiv:2612.28503v1（2026-12-17；Quang Nguyen、Cong Tran，越南 Posts and Telecommunications Institute of Technology；cs.CL；12 页/8 图/8 表；无代码链接）。
- 四类尾部偏置（T1–T4）：T1 完整尾部窗口（ProxyAttn 最后 256 个 query 全注意力，论文正文未写、只在发布的代码里）；T2 从尾部 query 估计预算（ProxyAttn 128 / MInference 64 / FlexPrefill 128）；T3 改 prompt 把 query 内容搬到靠前（TokenSelect 的 kv template）；T4 把多 query/head 平均成一个分数。
- 256 token 断崖：固定数据与问题、问题后追加 256 token，三种带尾部先验方法在 kv_retrieval 上从 dense 的 68–78% 掉到 1–34%（§IV-C/图 1）。
- 图 01：`01-tail-cliff.png`（脚本数据图：68–78% → 1–34%，加 PLACE 94%/102% 对照；只用 brief 数字）。
- 内链：[《稀疏注意力怎么挑重点？DeepSeek-V4 只算 1/64》](https://mp.weixin.qq.com/s/QcZUcxYZUw27_J2ykESUHA)（稀疏挑重点背景一句）。

### ## 二、错在哪几行、哪几层：干预把范围缩到问题与证据行（约 340 字）
- 干预：每次只让 64 行（top-8192 keys）变稀疏——问题行 NLL +7.6 nats、evidence 行 +23.7 nats、尾部/随机行 ≤0.13。
- 层位置：只在网络前半（0–13 层）把 question/evidence 行改回 dense，ProxyAttn 从 22→67。
- 读法：选择错误不是均匀分布在整个序列/整个网络，而是集中在承载问题与证据的行、集中在网络前半层。
- 图 02：`02-row-layer-error.png`（脚本数据图：NLL +7.6/+23.7/≤0.13；22→67）。
- 内链：[《DeepSeek 注意力只算 8.6%，为什么 V4 反而不用？》](https://mp.weixin.qq.com/s/HIBJliEXWtVyJqvH_Ocbog)（稀疏路线背景一句）。

### ## 三、PLACE 怎么不引用问题位置：4-query 聚类与无位置先验选 token（约 400 字）
- 方法：每 4 个相邻 query 一 cluster；指纹 = 未旋转 query 均值再按 cluster 中心做 RoPE；层 0–13 每 GQA KV group 的 7 个 head 指纹做 spherical k-means 取 3 个代表；层 14–27 取 1 组均值。
- 预算与选中集：候选 key 分数为各代表 softmax 加权和；预算
  $$b_l(i)=\max\left(1024,\,2^{\lfloor \log_2(\alpha_l i)\rfloor}\right)$$
  其中 $l$ 是层号、$i$ 是 query 位置、$\alpha_l$ 是每层系数；选中集 = 前 128 个 sink + top-b + 本 cluster；层 15–27 复用层 14 排序（保住 93–98% attention mass）；**没有任何规则引用问题位置**。
- 结果：问题后 1k/4k 追尾文本下，PLACE 保住 dense 均值 94%/102%（Qwen2.5-7B 94/66、GLM-4-9B 102/98），同密度基线最多 68%/92%；同 TTFT 下 96/102 vs 91/94（Table VI；2 个 1M 模型 7–9B、4 个检索任务、~128k）。
- 图 03：`03-place-results.png`（脚本数据图：两模型 Table VI 的 PLACE vs 四基线；同密度/同 TTFT 两组）。
- 内链：[《1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？》](https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ)（稀疏取舍一句）。

### ## 四、边界：不能写成“稀疏注意力全没用”（约 340 字）
- 规模：2 个 7–9B 模型（Qwen2.5-7B、GLM-4-9B）、4 个检索任务、~128k；GLM dense 在 kv_retrieval 上不合格（只有 Qwen 该任务）；未测更大模型/真实 agent。
- 追尾文本：与原文同类型且末句声明「额外阅读材料」；未测 evidence 在问题之后；真实工具输出未必如此。
- PLACE 不是免费：同密度下比基线慢（1.79×/1.98× 相对 dense），只在同 TTFT 口径下保持最准；无代码链接；v1 预印本、作者自报、未独立复现。
- 不能写「所有方法都在作弊」：只有部分规则偏好最后 query（T1–T4）；PLACE 本身仍是稀疏方法。
- 图 04：`04-boundary-map.png`（概念示意图：适用条件/未测项，零数字约束可只写标签；若承载数字只用 brief 白名单）。
- 内链：[《KV 缓存留下了 90% 的关键 token，为什么答案还是错的？》](https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ)（KV 压缩证据链对照一句）。

### ## 五、对评测与工程的启示：先问问题坐在哪（约 300 字）
- 评测：长上下文基准总把问题放在末尾；稀疏预填充成绩要先问 same-density 还是 same-TTFT，再做「问题后追尾文本」的位置对照。
- 工程推论（标注为推论，不是论文实测）：真实 agent 里常是问题在前、工具输出/检索材料在后，正是「问题后面还跟着文本」的布局；服务/评测要按真实消息顺序重测，不只看末尾提问的 benchmark。
- 笔记可复用判断：比较稀疏方法前先统一问题位置、预算密度与速度口径（同密度 vs 同 TTFT），否则排名会被布局改写。
- 图 05：`05-eval-checklist.png`（概念/清单示意：问题位置、same-density/TTFT、追尾文本，不承载数字）。
- 内链：[《同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层》](https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA)（1M 上下文背景一句）。

### ## 六、回到开头：不是稀疏无效，是评测没把问题挪开（约 220 字）
- 回扣开头：问题后多 256 个 token 的断崖来自尾部先验，不是稀疏注意力本身无效；PLACE 不引用问题位置，在追尾下保住 dense 均值 94%/102%，但同密度更慢、只测了两个 7–9B 模型与四个检索任务，不能当通解。
- 可复用清单：评测先做位置对照；同密度/同 TTFT 分开比；别把「问题在最后」的 benchmark 分数当成任意消息顺序下的能力。
- 结尾开放问题：你最近跑过的长上下文评测里，问题是不是都放在最后？把问题挪到前面、后面跟一段材料，成绩会掉多少？
- 尾部 `<!-- HOT_ARTICLES -->`；话题标签 `#开源大模型技术揭秘 #稀疏注意力 #长上下文 #KV缓存 #数解AI`。

## 三、配图计划（与 draft/weixin 同级，无 `images/` 前缀）

| 文件 | 类型 | 内容 | 数字约束 |
|---|---|---|---|
| `00-cover.png` | AI 无字底图 + 叠字（后续阶段） | 封面字与标题一致（问题后 256 token / 1–34%） | 与标题一致 |
| `01-tail-cliff.png` | 脚本数据图 | 带尾部先验方法 68–78% → 1–34%；PLACE 94%/102% | 只用 brief 数字 |
| `02-row-layer-error.png` | 脚本数据图 | NLL +7.6 / +23.7 / ≤0.13；ProxyAttn 22→67 | 只用 brief 数字 |
| `03-place-results.png` | 脚本数据图 | Table VI：Qwen PLACE 94/66 vs 68/31、68/31、22/3、65/10；GLM PLACE 102/98 vs 65/27、85/48、69/65、92/73；同 TTFT 96/102 vs 91/94 | 只用 brief 数字 |
| `04-boundary-map.png` | 概念示意图 | 适用条件 / 未测项 / 不能外推 | 不承载数字 |
| `05-eval-checklist.png` | 概念示意图 | 问题位置 / 同密度 vs 同 TTFT / 追尾文本核查清单 | 不承载数字 |

## 四、内链（已发布，微信 URL）

- 《稀疏注意力怎么挑重点？DeepSeek-V4 只算 1/64》 https://mp.weixin.qq.com/s/QcZUcxYZUw27_J2ykESUHA
- 《DeepSeek 注意力只算 8.6%，为什么 V4 反而不用？》 https://mp.weixin.qq.com/s/HIBJliEXWtVyJqvH_Ocbog
- 《1M 上下文只算 2048 个 token，MiniMax 的稀疏为什么这次成了？》 https://mp.weixin.qq.com/s/9m_vkJpWr__Ce7JJQYOyIQ
- 《KV 缓存留下了 90% 的关键 token，为什么答案还是错的？》 https://mp.weixin.qq.com/s/EnVnjRHiayScK5ma7p1_EQ
- 《同样 1M 上下文，KV 缓存差 15 倍：四家架构差在哪一层》 https://mp.weixin.qq.com/s/7BdQlueJrRJ5f-x3v_2VqA

## 五、边界与禁用清单

- 禁用「稀疏注意力全部无效」「都在作弊」「稀疏注意力靠作弊拿高分」（结论句可保留问句，但正文不能下普遍断言）、「1–34% 是所有稀疏方法的普遍结果」「所有规则都是代码私货」「PLACE 全面更快」「真实 agent 已验证」「最新国产模型」「厂商参与」「KV 压缩/索引器/NSA 重复」。
- 数字白名单：2 个 1M 模型 7–9B（Qwen2.5-7B、GLM-4-9B）、4 检索任务、~128k；256 token；68–78% → 1–34%；题后 1k/4k；PLACE 94/66、102/98；基线 68/31、68/31、22/3、65/10、65/27、85/48、69/65、92/73；同密度最多 68%/92%；同 TTFT 96/102 vs 91/94；Table VIII：Dense 90/75/54、Place 82/64/41、Proxy 86/39/29、MInference 85/60/35、Flex 80/4/4、XAttention 59/45/43；NLL +7.6 / +23.7 / ≤0.13；0–13 层；22→67；0–13 层 7 head 3 代表；前 128 sink；93–98% attention mass；1.79×/1.98× 相对 dense；4 个规则；12 页/8 图/8 表。
- 不写「首次/唯一」；不做生产服务/吞吐承诺；所有论文为 v1 自报、无独立复现、无代码。

## 六、检查清单

- [ ] 开头第一段不是标题、不是 `##` 起首
- [ ] `##` ≥5；超 400 字节补 1 个 `###`
- [ ] 段落 300–600 字；醒目句独立成段
- [ ] 正文 ~2000 字，含尾部 ≤2500
- [ ] 公式 LaTeX，公式内无汉字；展示公式前后有人话
- [ ] 数字全部来自 brief 白名单
- [ ] 图片名无 `images/` 前缀；AI 概念图不承载数字
- [ ] 内链只用给定微信 URL（Markdown `[篇名](URL)`，无《》书名号）
- [ ] 尾部只留 `<!-- HOT_ARTICLES -->`；无合集导航、无下一篇预告
- [ ] 文末 3–5 个话题标签
- [ ] 无日式上下中括号（U+300C/U+300D）
