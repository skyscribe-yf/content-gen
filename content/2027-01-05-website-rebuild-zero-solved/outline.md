# 大纲：AI 能修 bug，为什么 40 个真实网站一个都没重建出来？

- 目录 `content/2027-01-05-website-rebuild-zero-solved`｜计划 2027-01-05 20:00｜系列 AI Agent 工程
- 目标：`draft.md` 首版 3000–3800 字（grill-draft 解释优先、不按 2000 字硬砍），含尾部 ≤4300。
- 读者：用 AI 写过代码、看过 SWE-bench/编程 Agent 榜单或负责验收 AI 交付物的工程师；不要求懂浏览器自动化/数据库事务；不重讲模型训练。
- 承接前篇（正文各一句+内链）：12-04 harness、11-04 补测试、10-18 SDLC 诊断；可选 10-20 SDLC 落地、10-09 Rust。不复讲 12-27/12-29/12-30/12-31/01-01/01-03 主卡及扩散基础、世界模型榜单。

## 核心判断
**会修已有仓库里的 bug，不等于能从零重建一个可部署的完整应用。webProgramBench 把「重建」拆成 interface/service/persistence 三层联合断言：40 个真实网站、5 个顶级模型 Solved 0/40、Almost-Solved 0/40；最高 Cross-Layer Pass Rate 41.02%（GPT-6.3 Astra），全三层联合均分 27.06%，只看界面层 53.85%——差距来自验证协议，不是模型不会写代码。**

## 结构（7 个 H2）
### 开头（约 200–240 字，无标题、禁标题开场）
让 AI 把参考网站从零重建：首页能点、按钮能提交、后台能查到订单；跑满 6 小时交出一个很像的页面。结果：5 个顶级模型、40 个真实网站，0 个重建成功、0 个接近成功（≥95% 测试通过）。反转：单看界面层通过率 53.85%；界面+服务+数据库三层一起查，全三层联合均分只有 27.06%。抛问：AI 已经会写代码，到底卡在哪一层——写不出来，还是「看起来能用」和「真的三层跑通」被混成一个分数？

### ## 一、先把六个词说清楚：黑盒参考站、最小结构 contract、跨层协议、断言三态、Solved/Almost-Solved、Pass Rate 与 Reward（约 900–1000 字）
- 文献：2026-12-28 arXiv **webProgramBench**（arXiv:2612.44359v1，ICLR 2027 扩展报告，项目/代码 HTTP 200，作者自报、未独立复现），南京大学+商汤；40 个真实开源网站、6 应用域、16 语言类别、18,510,582 行参考代码；20 站公开、20 站私有。
- **黑盒参考站 + 最小 contract**：给 agent 运行中的参考网站、简短描述和最小 contract（endpoint 方法/路径；表名/列名/类型/主键），隐藏源码和数据库；保留网络但用任务级 blocklist（284,390 URL 前缀）阻断源码检索；目标是黑盒交互后重建可部署实现。
- **跨层协议**：有序、有状态测试序列；每条测试经浏览器触发一个 endpoint 行为，同时验证 **interface**（GUI-agent 逐步语义交互与功能检查）、**service**（HTTP 方法/路径/query/body 与响应状态/头/体断言）、**persistence**（数据库记录增删改、列值与关系断言）；三层全过才算过；断言三态 pass/fail/skip，前置失败记 skip 防级联。
- **测试怎么造**：四阶段自动构造（行为依赖图→拓扑序与资源前置规划→合成跨层测试→在参考应用上执行、用断言级证据迭代修复；至少 3 轮、validated execution coverage 门槛 70%）；构造与 GUI 裁判用 OpenCode + DeepSeek-V4.1-Flash-1017（thinking off）；共 **14,302** 测试（每站均 357.6、13–1,017）、**526,229** 断言（interface 86,594 / service 273,876 / persistence 165,759）。
- **指标**：Solved=完全重建；Almost-Solved=≥95% test pass rate（含完全）；**Cross-Layer Pass Rate**=整条跨层测试通过率，可写 $\mathrm{PassRate}=N_{\mathrm{pass}}/N_{\mathrm{total}}$；**Cross-Layer Reward**=断言级奖励，关系 $\Delta=\mathrm{Reward}-\mathrm{PassRate}$——10 条断言挂 1 条，测试记 fail，断言级仍得 9/10。
- **统一 harness**：mini-swe-agent + Chrome DevTools MCP，Docker 隔离，6 小时/任务 wall-clock，shell 超时 600s，无显式 token 上限；五模型：GPT-6.1 Sol、GPT-6.3 Astra、Claude Opus 5、Gemini 4 Neon、DeepSeek V4.1 Flash-1214。

### ## 二、5 个顶级模型，40 个真实网站：0 个重建成功（约 700–800 字）
- 主结果（作者自报）：5 模型 **Solved 0/40、Almost-Solved 0/40**，无任一应用达 95%。
- Cross-Layer Pass Rate（%）：Astra **41.02**（最高，领先其余 14.20–21.79pp）> DeepSeek V4.1 Flash-1214 **26.82** > Gemini 4 Neon **25.16** > Claude Opus 5 **23.08** > GPT-6.1 Sol **19.23**。
- Cross-Layer Reward（%）：Astra **71.62**、Neon **58.83**、DeepSeek **57.71**、Sol **55.14**、Opus 5 **47.83**；各比自己的 Pass Rate 高 **24.75–35.92pp**（断言级过、整条跨层测试挂）。
- 复杂度（按测试数代理）：五模型均值 easy **52.79** → medium **22.40** → hard **10.66**。
- 稳定性：12 个 task-model 对 ×5 次重复，Pass Rate 均 SD **0.32pp**、Reward 均 SD **0.47pp**、节点一致率 **99.13%**。
- 反差：Claude Opus 5 平均 **514,365** completion tokens/站（约 Astra 6.6 倍），Pass Rate 23.08 vs Astra 41.02；轨迹原子命令 Read **30.86%**、Write **10.49%**、Probe **20.43%**、Verify **10.97%**、Execute **5.02%**、Auxiliary **22.23%**；后端 Python 82.5%/JS 16.5%/PHP 0.5%，前端 JS 97.0%。
- 配图：`01-zero-solved-vs-pass.png`（脚本数据图：五模型 Pass Rate 19.23–41.02、Reward 47.83–71.62、Solved 0/40；口径写清）。

### ## 三、为什么是「看起来能用」的错觉：三层缺一层，分数就虚高（约 650–750 字）
- 七种非空层组合消融（全三层联合均值 **27.06**）：去 interface **28.95**、去 service **35.75**、去 persistence **36.27**；**interface-only 53.85**、persistence-only **43.14**。层越少分越高；只测界面高估 26.8pp，三层联合才挡住 frontend-only mock。
- Reward vs Pass Rate：一条跨层测试里 9/10 断言过、1 条挂，Reward 90%、Pass Rate 0；$\Delta$ 的 24.75–35.92pp 就是「部分断言对了、整条链没闭环」的量化；Reward 高 ≠ 功能过关。
- 测试覆盖率：validated coverage 初始 **25.69%** → 最终 **84.04%**；40/40 在 ≤7 轮达 70%（1/2/3 轮累计 11/22/29 站）；已达标 18 站继续精修有 17 站提升（Crater 70.06→81.98）；门槛 70% 会漏掉部分计划行为。
- 失败画像：Astra 在 Docspell 领先 DeepSeek **48.3pp**、在 PinePods 落后 **17.6pp**；GPT-6.1 Sol 重建/参考中位 LOC 比仅 **1.0%**、中位 7 源文件（参考 724）、最大文件占比 **55.3%**（参考 5.5%）。
- 配图：`02-layer-gap.png`（脚本数据图：全三层 27.06 vs 去层三值/53.85/43.14 + Pass vs Reward gap）；`03-cross-layer-protocol.png`（AI 概念图：浏览器→界面/服务/数据库三层链路，零文字零数字）。

### ## 四、把「修已有仓库」和「从零重建」放一起看：61.4% 与 0/40 不矛盾（约 600–700 字）
- **SWE-Xplorer**（arXiv:2612.44936v1，28 Dec，项目 200）：迭代树搜索；SWE-bench Verified 预算 30→50 从 54.6→61.4%（+6.8pp），同预算 mini-SWE-agent +1.6pp、SWE-Search +0.6pp；61.4% @ **$0.137/task**，相对 SWE-Search 成本 **−64.9%**、时长 **−32.2%**。修的是已有仓库里的 issue，有现成代码/测试/结构。
- **ECAH**（arXiv:2612.44815v1，28 Dec，匿名包 401）：864 次 direct repair 中 **816（94.4%）报 FIXED**，独立行为检查只筛出 **263** supported；同 claim 数下均匀选择期望 **261**、完美上限 **269**（excess +2，P(≥263)=0.204）。
- 各一句：**C2A-Kernel-Bench**（2612.44332v1）115 任务/1,150 轨迹，四强 pass 91–97%、NormScore 54.85–91.91；**AlgoEng**（2612.43668v1）51 篇/1,224 次，GPT-6.1-Sol/Claude-Opus-5.5 加速 30.22×/20.50×；**FlashCodeReview**（2612.45092v1）AACR-Bench v2 F1 31.03 vs 28.81、15.04 vs 110.40s/PR、89.2k vs 1,943.1k token。
- 承接 1 句：[让 AI 补测试，它为什么把 bug 当成标准答案？](https://mp.weixin.qq.com/s/_7aP6jaNXZU0NSQ1UcfMWA)；内链：[同一个模型，换个 harness 为什么就差 30 分？](https://mp.weixin.qq.com/s/v2pt9-kNw0OcjA0evbbWxA)、[写代码已经不再是瓶颈，交付依然困难重重，AI Native SDLC能解决吗](https://mp.weixin.qq.com/s/ljp5ovIFPI3l9rmlGDDZUw)（各一句，不复述）。
- 配图：`04-benchmark-contrast.png`（脚本表格图：SWE-Xplorer 61.4、ECAH 816→263、webProgramBench 0/40、五模型 Pass Rate；标分母）。

### ## 五、国产模型对照：DeepSeek 排第二，但离「重建」还差在第三层（约 450–550 字）
- 本次五模型里 **DeepSeek V4.1 Flash-1214** Pass Rate **26.82** 第二（Astra 41.02 第一）、Reward **57.71**；Solved/Almost-Solved 仍 **0/40**——高分不是重建成功，是通过了一部分跨层测试。
- 国产时效（检索日 **2026-12-31**，`latest_cn_models.py` 现查，禁沿用旧 brief）：DeepSeek-V4.1-Flash-1214（`deepseek-ai/DeepSeek-V4.1-Flash-1214`，2026-12-12；config: 40 层/384 路由/1 共享/top6）；GLM-5.4（`zai-org/GLM-5.4`，2026-12-01；78/256/1/top8/dense3）；Kimi-K3.1-Pro（`moonshotai/Kimi-K3.1-Pro`，2026-11-02；93/896/2/top16/dense1）；Qwen4-35B-A3B（`Qwen/Qwen4-35B-A3B`，2026-12-03；40/256/1/top8）。**写明**：论文被测的是 DeepSeek V4.1 Flash-1214；构造/GUI 裁判另用 DeepSeek-V4.1-Flash-1017（thinking off），不是同一版本；本表只做时效对照，不代表这些最新权重参加了该基准。
- 机制一句：从「修 issue」到「从零重建」多了需求反推、跨文件/跨层状态一致性、可部署交付；前者有结构，后者靠黑盒探索补完整结构。

### ## 六、边界、数字口径与可复用判断（约 500–600 字）
- 边界：webProgramBench/ECAH/FlashCodeReview/C2A/SWE-Xplorer 均 28 Dec 2026 v1，AlgoEng 27 Dec，作者自报、未独立复现；ECAH 匿名包 401；40 站 20 私有；不评视觉保真/运行时性能/并发；70% 覆盖门槛会漏计划行为；测试由 LLM 构造并自我修复，构造器偏差未隔离；6h/站 wall-clock 未折美元。
- 口径：Solved=完全重建；Almost-Solved=≥95% pass（含完全）；Pass Rate=整条跨层测试通过率；Reward=断言级；**27.06** 是七种非空组合均值，**41.02** 是 Astra 最高 Pass Rate，**53.85** 是 interface-only 高估，**0/40** 是 Solved/Almost-Solved 不是测试 0% 通过；Reward 高 24.75–35.92pp 按论文组内总述。
- 可复用判断：①先问「修已有 vs 从零建」——后者考需求反推与跨层系统对齐；②先问验证协议——单层 53.85 vs 全三层 27.06 高估 26.8pp；③分三本账——Solved 0/40、Pass Rate 41.02、Reward 71.62 不能互替，$\Delta=\mathrm{Reward}-\mathrm{PassRate}$；④看有效动作——Opus 5 花约 6.6 倍 token 却 23.08 vs Astra 41.02，读/探高、写/验证低。
- 回到开头：页面像 ≠ 三层跑通；不是「不会写代码」，而是从黑盒行为反推出完整、可部署、三层一致的软件系统仍是下一台阶。实操：①验收至少抽一条「界面→接口→数据库」链路；②从零造先给最小 contract 再探索；③同时报断言级覆盖与整条链路通过率，别让 9/10 断言掩盖 0/1 测试。
- 互动：你验收 AI 写的应用时最常卡在哪一层——页面看起来对、接口调不通，还是数据库写错了？欢迎留言。
- 配图：`05-boundary-map.png`（脚本表格图/概念图：40 站/14,302/526,229、0/40 vs 41.02 vs 27.06、边界、国产时效表；标分母与口径）。
- 尾部：`<!-- HOT_ARTICLES -->` 一行 + 3–5 标签（如 `#AI Agent 工程 #Coding Agent #webProgramBench #软件工程 #数解AI`）；无合集导航/下一篇预告。

## 配图计划（写手只留占位）
1. `01-zero-solved-vs-pass.png` 脚本数据图；2. `02-layer-gap.png` 脚本数据图；3. `03-cross-layer-protocol.png` AI 概念图（零文字零数字）；4. `04-benchmark-contrast.png` 脚本表格图；5. `05-boundary-map.png` 脚本表格图/概念图。
## 写作自检
- 不插 `【作者填入】`；开头禁 `##` 起首、禁抄标题；正文第一段是钩子；`##` 7 个、超 400 字段补 `###`。
- 公式内禁汉字（含 \text{}、\mathrm{}、下标）；图片占位同级无 `images/` 前缀；末尾只留 `<!-- HOT_ARTICLES -->`。
- 内链 `[篇名](URL)` 无《》；禁日式括号 U+300C/U+300D；引用/强调用中文双引号或粗体；尾部 3–5 标签，无合集导航/下一篇预告。
