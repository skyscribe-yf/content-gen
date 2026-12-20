---
name: wechat-data-audit
description: "公众号数据审计与复盘（阅读/分享/留言/渠道/eCPM/流量主收入）+ 更新项目 insight 文档；用于 检查公众号数据/数据复盘/运营分析。"
---

# WeChat Data Audit

对公众号进行数据审计：采集文章表现数据 + 用户增长数据 + 流量主收入（eCPM）→ 生成洞察 → 写入项目文档。

**前置依赖**：[wechat-stats](../wechat-stats/SKILL.md) 的 Cookie 注入模式。

---

## 工作流（按 Phase 顺序执行）

| Phase | 目标 | 详情文件 |
|---|---|---|
| Phase 0 | 加载/保存本地审计历史 | [references/collection-phases.md](references/collection-phases.md) |
| Phase 1 | Cookie 注入 + 登录 | 同上 |
| Phase 2 | 采集内容分析数据 + 单篇饼图 + 每日流量渠道 + `articles[]` | 同上 |
| Phase 3 | 采集用户分析数据 | 同上 |
| Phase 3.5 | 流量主收入（eCPM，含广告位/日报表/文章收入） | 同上 |
| Phase 3.75 | 视频号数据（可选） | 同上 |
| Phase 4 | 分析 + 生成洞察（推广/标题/SEO/系列回读/留言/eCPM） | [references/analysis-writeback.md](references/analysis-writeback.md) |
| Phase 5 | 将洞察写入 `docs/wechat-data-insights.md`、`wechat-ops.md`、`article-title-seo.md` 等 | 同上 |

**执行要点（细节以 references 为准）**：
- 入场先读 references/collection-phases.md 与本次目标对应的 Phase；不要凭记忆拼命令。
- 台账唯一主源：`docs/wechat-data-audit-log.json`（`scripts/wechat_audit_log.py`）；发布记录 ≠ 全量已发布，带 `wechat_url` 即视为已发布。
- 文章数窗口 ≥30 条；每篇详情饼图必做；每日流量渠道明细 `append-sources` 每次采集必做。
- 发布后回拉：除 `verify_published_urls.py` 核标题外，**还要把后台正文改动逐段回拉覆盖本地 `weixin.md`**（详见 `docs/pre-publish-final-check.md` §12）。
- 每次审计后更新热门文章列表：读 `docs/wechat-data-audit-log.json` 跨快照聚合 Top 6，用 `scripts/hot_articles.py` 生成（禁手写）。

## 关键参考

- 公众号后台地址：`https://mp.weixin.qq.com/`
- 内容分析页面：`https://mp.weixin.qq.com/misc/appmsganalysis?action=report&type=daily_v2&lang=zh_CN`
- 用户分析页面：`https://mp.weixin.qq.com/misc/useranalysis?lang=zh_CN`
- 流量主概览页（需通过菜单进入，禁止直接 URL）：hover「收入变现」→「流量主」→ URL 形如 `.../cgi-bin/frame?t=ad_system/common_frame&t1=publisher/publisher_overview...`
- 流量主数据统计页（日报表）：概览页点击「数据统计」→ URL 形如 `...&t1=publisher/publisher_report&pos=1...`
- Cookie 注入方式详见 `wechat-stats` skill

## 常见问题

**Q: 内容分析页面显示"请重新登录"**
A: 从首页通过导航菜单点进去，不要直接 URL 访问。直接访问 analytics 页面会触发额外鉴权。

**Q: 导航栏点击没反应**
A: 先执行 `snapshot -i` 获取最新 refs，再从新 snapshot 里找到对应 ref 点击。跨页面导航后 refs 会失效。

**Q: 数据不全（只有近7天）**
A: 默认显示近7天。30天数据通常在页面下方有选择按钮，但不是所有账号权限都支持。

**Q: 流量主页面点击「数据统计」tab 没反应**
A: 用 `querySelector('a[href*="publisher_report"]').click()` 直接点 A 标签，不要点 LI 的 onclick。页面是 iframe 架构，内容在 `#wxadcontainer` 中渲染。

**Q: 「文章收入」和「广告位数据」显示相同数据**
A: 新账号 / 文章数少时正常。文章级收入明细需要足够的文章数和曝光量才会出现单独表格。

**Q: 概览页「昨日收入」和日报表当天合计不一致**
A: 概览页可能含多广告位汇总（留言区 + 底部 + 文中广告等），日报表默认只显示单一广告位数据。**运营决策用概览页累计收入**，**分析趋势用日报表分日分广告位数据**。

**Q: 日报表只显示 4-7 天数据**
A: 默认近 7 天。可通过页面上的日期选择器调整范围。新开通流量主可能只有开通后的数据。

**Q: 为什么 `read` 二维码截图只返回文字描述、看不到图片？**
A: 当前模型不支持视觉输入（`input` 不含 `"image"`），`read` 工具会自动降级到讯飞 Kimi 代理。切换到 `gpt-5.6-luna` 或 `xopkimik26` 等视觉模型即可内联显示。
