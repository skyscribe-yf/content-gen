# 公众号菜单维护

## 菜单结构

```
🔥 热门文章（子菜单≤5）   📚 全部合集（子菜单不限）   📋 关于
├─ 篇1（最优）            ├─ 合集A → 合集页URL        ├─ 联系作者
├─ 篇2                    ├─ 合集B → 合集页URL
├─ ...                    └─ （新系列就加一个子菜单）
└─ 篇5（最弱）
```

## 热门文章（≤5篇，手动管理）

- 从所有已发表**文章**中选阅读量最高的 5 篇（**贴图不计入**，贴图阅读量再高也不进热门列表）
- 每次跑 wechat-data-audit 后必须更新此列表：从 `docs/wechat-data-audit-log.json` 聚合各文章历史最高阅读量 → 过滤贴图 → 重排前 6 → 同步 `content/navigation/menu-config.md` 的热门文章表
- 新文章发布后若数据表现好，替换第 5 篇
- 被替换的文章通过合集页和文末交叉链接仍可访问
- 账号菜单子菜单数受限时（当前仅支持 2 个），实际配置取列表前 N 篇，文档仍维护完整前 6

**2026-12-12 更新（数据截至 12-11；贴图已过滤）**

| 排序 | 文章 | 链接 | 阅读量 |
|-----|------|------|--------|
| 1 | KV缓存存进SSD | `https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA` | 3,119 |
| 2 | 高维空间全是壳 | `https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q` | 2,231 |
| 3 | 高斯为什么二阶就够 | `https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ` | 1,512 |
| 4 | 微软用Go重写TypeScript | `https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g` | 1,185 |
| 5 | DeepSeek-V4为何不用MLA | `https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ` | 1,162 |
| 6 | Adam优化器 | `https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA` | 1,109 |

高维空间篇长尾从 1,765 涨到 **2,231**、DeepSeek-V4 MLA 从 1,107 涨到 **1,162**，DeepSeek-V4 因此升到第 5、Adam 降到第 6。⚠️ 本轮发现热门榜长期低估长尾：快照只存近期条数时，仍在吃推荐的老文永远刷不到新值——已把快照 `content.articles` 扩为「近期 40 条 + 长尾 ≥200 读」（共 69 条）。

**2026-11-07 更新（数据截至 11-06；贴图已过滤）**

| 排序 | 文章 | 链接 | 阅读量 |
|-----|------|------|--------|
| 1 | KV缓存存进SSD | `https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA` | 3,119 |
| 2 | 高维空间全是壳 | `https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q` | 1,765 |
| 3 | 高斯为什么二阶就够 | `https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ` | 1,512 |
| 4 | 微软用Go重写TypeScript | `https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g` | 1,177 |
| 5 | Adam优化器 | `https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA` | 1,109 |
| 6 | DeepSeek-V4为何不用MLA | `https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ` | 1,107 |

榜单结构与上轮一致（仅微软 Go 篇微幅长尾 +1）。⚠️ 同步修复 `scripts/hot_articles.py` 的后台新结构兼容 bug（详见 `content/navigation/menu-config.md` 2026-11-07 注记）。

**2026-10-15 更新（数据截至 10-14；贴图已过滤）**

| 排序 | 文章 | 链接 | 阅读量 |
|-----|------|------|--------|
| 1 | KV缓存存进SSD | `https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA` | 3,119 |
| 2 | 高维空间全是壳 | `https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q` | 1,765 |
| 3 | 高斯为什么二阶就够 | `https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ` | 1,512 |
| 4 | 微软用Go重写TypeScript | `https://mp.weixin.qq.com/s/GmPJAh8ERPkm64KzYirV2g` | 1,177 |
| 5 | Adam优化器 | `https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA` | 1,109 |
| 6 | DeepSeek-V4为何不用MLA | `https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ` | 1,107 |

变化：微软 Go 篇（583→1,176）新入榜第 4，随机变量（615）掉出。⚠️ 本轮发现聚合口径会低估长尾（旧快照只存 10~21 条，老文刷不到新值），10-15 补录快照已把 `articles[]` 扩到近 30 条，**下一轮起固定存近 30 条**。`hot_articles.py --self-check` 通过。

**2026-09-27 更新（数据截至 09-26；贴图已过滤）** — 榜单与 09-19 版一致，`hot_articles.py --self-check` 通过

**2026-09-19 更新（数据截至 09-18；贴图已过滤）**

| 排序 | 文章 | 链接 | 阅读量 |
|-----|------|------|--------|
| 1 | KV缓存存进SSD | `https://mp.weixin.qq.com/s/40BQ06eDTv4-2r8FmQ_rMA` | 3,119 |
| 2 | 高维空间全是壳 | `https://mp.weixin.qq.com/s/Nrfr-90Fpu3mFDML9s0d1Q` | 1,765 |
| 3 | 高斯为什么二阶就够 | `https://mp.weixin.qq.com/s/gs_3y7JXuBLlzR5w6jW6fQ` | 1,512 |
| 4 | Adam优化器 | `https://mp.weixin.qq.com/s/aSLVO-otvr2rxIU1kr2eAA` | 1,109 |
| 5 | DeepSeek-V4为何不用MLA | `https://mp.weixin.qq.com/s/MQEgbY16mLs-N7g2xKW1HQ` | 1,107 |
| 6 | 随机变量为什么不是变量 | `https://mp.weixin.qq.com/s/5BxjOUblW64DXNffHc2sxQ` | 615 |

> 同步自 `content/navigation/menu-config.md`，由 `scripts/hot_articles.py --md --self-check` 生成并校验；过滤 `item_show_type=8` 贴图后按历史最高阅读重排；实际菜单配前 2 篇（KV、高维空间）。
>
> ⚠️ **2026-09-09 修正**：费马大定理（4,670 读）后台实为贴图（`item_show_type=8`，图片消息），已从榜单剔除；若菜单此前配了它，需改回 KV + 高维空间。
>
> **2026-09-19 更新**：随机变量（615 读）超过 SFT 微调（569 读）进入第 6；高斯微升至 1,512。实际菜单配置不变（KV + 高维空间）。

## 全部合集（合集页，一次配好永远不动）

- 每个系列建立一个微信合集（后台 → 内容管理 → 合集）
- 子菜单「跳转网页」可直接输入合集页 URL（`mp.weixin.qq.com/mp/appmsgalbum?...`），个人订阅号也支持
- 合集自动收纳该系列所有文章，菜单地址**永久不变**
- 发新文章时勾选对应合集即可，菜单无需任何修改
- 新系列出现时，才需要在「全部合集」下新增一个子菜单

## 发布后执行

1. 第一时间把 `wechatUrl` 记入该文章 frontmatter
2. 发文章时勾选对应合集（若忘记勾选，去合集管理添加）
3. 若文章数据突出（阅读量进前 6），更新「热门文章」菜单

⚠️ **2026-11-07 起**：正文尾部**不再写合集导航行**（`📖 合集链接 + 箭头链`）——合集聚合全靠第 2 步的后台勾选，下面的合集页 URL 清单仅用于配置菜单与检索，不再往正文里贴。

## 合集页 URL 清单（菜单配置用；2026-11-07 起不再往正文尾部贴）

| 合集 | 合集页 URL |
|---|---|
| AI Agent 工程 | https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzkyMzQyODExNQ==&action=getalbum&album_id=4680422529625325570#wechat_redirect |

> 其余合集（大模型原理 / 开源大模型技术揭秘 / AI中的数学 / 训练回路 / 强化学习原理 / 视觉生成等）URL 散落在各篇历史 weixin.md 尾部，后续配置菜单时随篇回填到这里。
