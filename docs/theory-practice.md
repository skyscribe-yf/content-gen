# 理论与实践结合：模型时效规则

## 规则

讲理论知识点时，必须关联**撰稿时**最新国产模型实际情况（官方 HuggingFace `config.json` 参数）。**不写死型号优先级**——型号会过期，流程不过期。

## 执行

### 1. 现查各家最新模型（不得跳过）

对以下官方 HF 组织逐个查最新公开权重：

| 厂商 | HF 组织 |
|---|---|
| DeepSeek | `deepseek-ai` |
| 智谱 | `zai-org` |
| 月之暗面 | `moonshotai` |
| 阿里 | `Qwen` |

可用脚本（推荐，输出候选表 + 关键 config 字段）：

```bash
python3 scripts/latest_cn_models.py
```

或手动查 HF API：

```bash
curl -s "https://huggingface.co/api/models?author=<org>&sort=createdAt&direction=-1&limit=40"
```

筛选口径：

- 按 `createdAt` 倒序，取**当前最新**的公开权重语言 / MoE 模型
- 必须有公开 `config.json`
- 排除 OCR / 图像 / 语音 / 视频 / embedding / eagle / dspark 等辅助仓库；FP8 / BF16 量化副本只留一份，不重复计
- 闭源旗舰（无公开权重、无 `config.json`）不能当配置对照；若最新型号不适合该文（闭源 / 非 MoE），在 brief 里写明取舍

### 2. 读 config，记字段

从 `https://huggingface.co/<repo>/raw/main/config.json` 读取；顶层有 `text_config` 时取嵌套字段。常用字段：

- `num_hidden_layers`
- `n_routed_experts` / `num_experts`
- `n_shared_experts` / `num_shared_experts`（字段名不统一时以 model card 补）
- `num_experts_per_tok` / `num_experts_per_token`
- `first_k_dense_replace` / `num_hash_layers`

### 3. 记录与复核

- 引用必须标注来源：模型名 + HF 仓库 + 检索日期 + 具体字段（如 `config.json: n_routed_experts: 384`）
- brief / 正文里的模型对照表，每行都要带上述来源信息
- **禁止**从旧 brief、已发文章、vault 笔记、同批论文直接复用型号；旧型号只能作为历史对照并注明“已非最新”
- 撰稿日与检索日相隔超过 7 天、或期间官方 HF 出现更新仓库时，重新查一遍

## 关联方式

- 关联内容放延伸说明位置，不替代理论讲解
- 示例：`config.json: hidden_act: "silu"` 这类可核对字段，不要只写“某模型采用某结构”

## 自检

1. 每个核心理论知识点是否至少关联了一个真实模型？
2. 该型号是否为检索日当前最新？（用 `scripts/latest_cn_models.py` 复核）
3. 是否写明 HF 仓库 + 检索日期 + config 字段？
4. 是否误用了旧 brief / 已发文章 / 同批论文里的型号？
