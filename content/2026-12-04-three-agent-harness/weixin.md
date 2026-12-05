---
title: "同一个模型，换个 harness 为什么就差 30 分？"
author: 数解AI
date: 2026-12-04
type: article
series: "AI Agent 工程"
digest: "同一个模型，换个 harness 名次就反转；会话真相、工具面、耐久性，三条轴决定 agent 翻不翻车。"
cover: "00-cover.png"
keywords: ["harness", "会话真相", "coding agent", "工具面", "耐久性"]
wechatUrl: "https://mp.weixin.qq.com/s/v2pt9-kNw0OcjA0evbbWxA"
---

同一个 Claude，在开源 coding agent 平台 OpenHands 里领先 GPT 7.94 分。换到 Pi 里，落后 30.16 分。数字出自 arXiv:2610.00917（2026-10-01）：66 种配置、6,204 条轨迹。5 个模型里，4 个换个榜单就换个最佳 harness。口径先钉住：这是拿 OpenHands 跟 Pi 比。不是把 Pi、OpenCode、DeepSeekHarness 三家摆一块儿横评。30 分只证明 harness——模型外面那层调度——足以把名次反转，不证明谁最强，漂的是名次，不是模型。

同一个大脑，换一套眼睛、手脚和平衡感。

## 同一个模型，换一套眼睛和手脚

大脑没换，权重没换，端点也是同一个，换掉的是它跟世界接触的那一层。Harness 不是壳。壳是被动的，不替谁做决定。Harness 每时每刻都在做决定：什么能进上下文，手上摆几件工具，崩了之后从哪儿接。这三件事，能把同一个模型的成绩拉开一大截。

三家 harness 对「谁来决定」给了三个答案。Pi 交给用户：源码自改、扩展（extensions）、包（packages），都让你自己拧，改错了得自己兜。OpenCode 交给产品：单后台进程，开箱即用，能拧的地方自然少。DeepSeekHarness（下称 DSH）交给组合者：没有特权内核，一切可替换，怎么拼取决于组合的人。形状不是重点，这篇只看底下三条轴。先看第一条：它记得的东西，凭什么算数？

![同一个大脑，换一套眼睛、手脚和平衡感](01-same-brain.png)

Pi、OpenCode、DSH 这三家我都算重度用过，模型没换、端点没换，换个 harness 结果就换个样子。它不是把模型包起来的那层壳，是壳外面一直在替模型做决定的那层调度。

## 会话真相：模型看到的，是不是它真做过的

Harness 决定什么进入模型上下文，也决定日志里留下什么；模型以为自己「记得」的那份，只是它挑给模型看的。DSH 把这条写成规矩：Model-visible means logged，能看见的，一律记下来，版本永不改写。Pi-durable 是另一种写法，条目不可变，压缩只追加。两家方向一致：先保证它看到的和它做过的对得上。

它看到的和它做过的对不上，后面所有判断都悬空。「版本永不改写」听着抽象，指的却是一件很具体的事：那一版一旦写下，就不再回头改。

### 三家跑的是同一个端点

日本云服务公司 classmethod 的技术博客，在 2026-09-14 做过一次同端点三跑，把这层差摆得很具体。同一个 V4 Flash 0731 端点。首请求输入 Pi 1,744、DSH 7,626、OpenCode 8,084 token。总输入 19,899、148,638、238,856。

三家都跑通。差距在第一步就出现了：Pi 的前缀是 1,744 token，OpenCode 是 8,084 token。跑到结束，总输入的差距还更大；这些 token 不是白烧的，背后是 harness 的一次次取舍。模型读到的每一行，都是 harness 事先挑过的。差的不是模型想得多少，是 harness 往里塞了什么：同一个模型，吃的是三份不同的「记忆」。这条线我在《[Context Rot 是真的吗？](https://mp.weixin.qq.com/s/6bdNSe1hiGFUvL1qV_ICUw)》里拆解过，这里不展开。不过上下文再准，手上工具给错了，它照样伸错手。

![一条记下来的记忆路径，和一条实际发生过却分叉的路径](02-session-truth.png)

我现在养成个习惯：觉得它跑偏了，先不急着改提示，先去翻日志，看它看到的跟我以为它看到的是不是同一份东西。对不上，问题就不在提示上。

同一句话，我在三家之间来回试过，答出来的东西不是一个路数。模型是同一个，开头那几步被安排得不一样，后面的路就分岔了。

## 工具面：4 只手还是 53 只手

Pi 那 4 个工具，我用起来反而更清楚每一步——路是它自己拼的，日志里一步是一步。工具一多，选择多了，出错的面也跟着宽。

Pi 的桌面很干净：4 个工具，加一层 QuickJS（一个小 JavaScript 引擎）codemode。模型要干什么，就自己写一段代码把工具组合起来。OpenCode 2.0 里，MCP 默认也走 codemode，背后另有 80+ 内部插件。DSH 反过来，53 个自带工具直接摆在桌上，配 PTC（程序化工具调用）。codemode 和 PTC 是一回事：都是让模型写段程序去调工具。

工具少，组合的路径要模型自己铺。工具多，路是现成的，挑哪条却成了新问题。窄工具面逼模型组合，要绕，但每一步它自己都推得出来；宽工具面省掉绕路，选择一多，出错的地方也跟着变多。工具多不等于手脚灵。

### 一次配置失误，能碰到多少东西

OpenCode 在 1.0.216 之前有个洞：一个 CORS 配置失误直接变成 RCE。编号是 CVE-2026-22812，CVSS 8.8（满分 10），影响 1.0.216 以下，修复在 1.0.216。权限摊得越开，一次配置错误能碰到的东西越多。这条线我在《[骂 MCP 最响的人，最终把 MCP 请进了核心](https://mp.weixin.qq.com/s/qp7XGIEJdMgSto5YN2T-rg)》里写过。也在《[pi 和 OpenAI 不约而同：MCP 工具，答案本来就应该长这样](https://mp.weixin.qq.com/s/jJHG1bn2_F10kmZ0pBCm5Q)》里碰过。工具面的边界，从来不只看给几个，还得看它们拿什么身份去碰外面的世界。

配置失误这一层好歹查得到；崩在半路那一次，日志里写不出结果。

![一只手边几件顺手的工具，对着一整面墙的工具](03-tool-surface.png)

工具面的权限，我现在先看它拿什么身份跑，再看它能碰到哪些东西。这两样没问清楚，工具给得再顺手，我也不太敢让它跑长任务。

## 耐久性：崩了之后，重发还是接上

崩在半路，我最怕的不是重跑，是它已经写了一半、日志里却看不出来。所以现在先看它有没有把这一步标成未知，再决定重发还是停手；标不出来的，我一律当它做过了。

崩的那一刻，系统怎么知道这条调用到底发生过没有？工具调用跑到一半，进程崩了或者连接断了，只有两条路：当作它没发生过，重发；当作它可能已经发生过，停手等人。选错的成本，两边一样吗？不一样。重发一个已经生效的写操作，比停下来问一句贵得多。重发看起来快，代价却可能已经落在外面。停手等人慢，但它把不确定性留在了明面上。

Pi-durable 的做法是意图先落盘：`execute()` 之前，先把「要做什么」写进持久化记录。真崩了，只有标了 `replay:"safe"` 的调用才允许重跑，其余一律 fail-closed。DSH 是另一套写法。`session-checkpoint-policy` 有三道屏障，再配 `TOOL_OUTCOME_UNKNOWN`。结果未知就不重试，同样 fail-closed。

### 两家不约而同：意图先落盘，未知结果不重试

语义上两家收敛了，意图先落盘、未知结果不重试、失败就 fail-closed。机制上不一样，Pi 是状态机，把每一步允许什么写死在转移里；DSH 是策略包装，把判断裹在调用外面，改口味不改语义。机制差异是工程口味，语义一致才是信号。

耐久性我在《[Pi Durable：工具调用中途崩溃，重发还是放弃？](https://mp.weixin.qq.com/s/_gnfMHGfYW5yxtm6UJkfxg)》里写透过，这里只当一个轴。它们在同一条边界上做了同一个判断：宁可停下来，也不替用户猜。

顺带说一句：pi 的非 durable 路径是模型层启发式修补，dsh 则是显式记 TOOL_OUTCOME_UNKNOWN。语义更清楚的是 dsh。我看重发还是停手，主要看这个。

## 选 harness，先问三句

### 三条判据，和它们的权重

话说回来，宁可停下来，这话放到挑 harness 上，就是三句问话。模型看到的是不是它真做过的？工具给得刚好够用还是无限宽？崩了之后重发、放弃，还是接上？

三问里，最后一问最容易漏掉。三句问完，再看谁的文档漂亮、谁的插件多、谁的口号响，心里的顺序就不一样了。这三句问的其实是同一件事：harness 替模型做了哪些它自己看不见的决定。

我的三条判据就是这三句：会话真相、工具面、耐久性。顺序会变——赶进度的时候先看工具面顺不顺手，跑长任务的时候先看它崩了以后怎么接。

我主力用 Pi，因为它的护城河是自改：4 个工具不够，就自己补；改错了也知道从哪儿兜。这是我的用法，不是结论。换个任务、换个团队，三条判据的权重也会变。

同一个模型，换个 harness 就差 30 分。差的不是模型，是 harness 决定它能看到什么、记得什么、能做什么。

你有没有遇到过换个 harness 就翻车的任务？当时差在哪一步？

如果这篇对你有用，欢迎点赞、在看、收藏。

🔥 **热门文章**：

[KV缓存存进SSD：慢50倍的硬盘，为什么反而更快？](https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA)  
[高维空间为什么全是壳？内积才是那把尺子](https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q)  
[高斯为什么二阶就够？非线性去哪了](https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ)  
[微软用 Go 重写 TypeScript，他一个人用 C++ 又写了一遍](https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g)  
[学习率怎么自动调？Adam 优化器拆给你看](https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA)  
[DeepSeek-V4为何不用MLA？](https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ)  
[Context Rot 是真的吗？上下文还没满，模型为什么就先认输了](https://mp.weixin.qq.com/s/6bdNSe1hiGFUvL1qV_ICUw)  
[骂 MCP 最响的人，最终把 MCP 请进了核心](https://mp.weixin.qq.com/s/qp7XGIEJdMgSto5YN2T-rg)  
[pi 和 OpenAI 不约而同：MCP 工具，答案本来就应该长这样](https://mp.weixin.qq.com/s/jJHG1bn2_F10kmZ0pBCm5Q)  
[Pi Durable：工具调用中途崩溃，重发还是放弃？](https://mp.weixin.qq.com/s/_gnfMHGfYW5yxtm6UJkfxg)  

**参考资料与数字溯源**

1. arXiv:2610.00917（2026-10-01）：https://arxiv.org/abs/2610.00917 ；66 种配置、6,204 条轨迹；Claude 在 OpenHands 领先 GPT 7.94 分、在 Pi 落后 30.16 分
2. arXiv:2608.25512（2026-08-26）：https://arxiv.org/abs/2608.25512 ；Cordis = revertible effects + reactive coeffects（DSH「无特权内核」的理论出处）
3. classmethod 技术博客（2026-09-14）：同一 V4 Flash 0731 端点三跑；首请求输入 Pi 1,744 / DSH 7,626 / OpenCode 8,084 token；总输入 19,899 / 148,638 / 238,856（URL 未存档）
4. GHSA-vxw4-wv6m-9hhh / CVE-2026-22812：https://github.com/advisories/GHSA-vxw4-wv6m-9hhh ；影响 `<1.0.216`，修复 `1.0.216`，CVSS 8.8
5. Pi 官方文档（pi-durable 条目）：intent committed before `execute()`；仅 `replay:"safe"` 才重跑；工具清单与条目路径同见官方 docs（URL 未存档）
6. OpenCode 2.0 notes：https://anoma.ly/notes/opencode-2-0 ；单后台进程、80+ 内部插件、MCP 默认 codemode
7. DeepSeekHarness docs：`docs/architecture.md`（no privileged core to patch；工具清单）、`session-checkpoint-policy`（三屏障 + `TOOL_OUTCOME_UNKNOWN` 不重试）（仓库 docs）

#AIAgent工程 #harness设计 #codingAgent #数解AI
