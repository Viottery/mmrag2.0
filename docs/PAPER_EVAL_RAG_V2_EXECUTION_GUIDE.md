# RAG V2 实验执行说明（文本模态）

## 1. 目标

RAG V2 是当前论文实验中的文本模态端到端 RAG 复核实验。它和 V1 的 RAG matrix 互补，重点是：

1. 排除视觉相关数据源，只保留文本可用样本。
2. 使用强制回答提示词，避免模型用 `unknown`、`uncertain` 等方式规避回答。
3. 标准化 chunk 检索、Top-K 文档拼接和生成流程。
4. 同时比较 `direct`、`oracle_doc` 和 `rag_doc_topk` 三种模式。
5. 使用 `gold_hit` / `hallucination_rate` 作为更直接的答案命中与幻觉代理指标。

## 2. 当前配置

主配置文件：

```text
experiments/paper_eval_v2_rag/config.yaml
```

当前关键配置：

| 项 | 当前值 |
|---|---|
| 输入根目录 | `outputs/query_context_independent_filtering_formal_complete_current` |
| 输出根目录 | `outputs/paper_eval_v2_rag` |
| 默认 seed | `42` |
| `sample_per_source` | `80` |
| `max_sources` | `6` |
| 排除视觉源 | `true` |
| chunk 大小 | `500` words |
| chunk overlap | `30` words |
| chunk 召回数 | `top_k_chunks=30` |
| LLM 上下文文档数 | `top_k_docs_for_llm=[3, 5]` |
| 同源检索约束 | `same_source_only=true` |
| prompt | `docs/prompts/RAG_V2_FORCE_ANSWER_PROMPT.md` |

排除的视觉关键词：

```text
chartqa, docvqa, finragbench_v, spiqa, scigraphqa, mrag_bench
```

## 3. 方法设置

### 3.1 检索器

当前配置中的检索器：

1. `bm25`
2. `dense_bge_base`
3. `dense_e5_base`
4. `dense_contriever`
5. `hybrid_rrf_bge`
6. `bm25_rerank_bge`

### 3.2 生成器

当前配置中的生成器：

1. `api_gen:GLM-4-FlashX`
2. `api_gen:DeepSeek-V3.1`
3. `api_gen:Kimi-K2.5`

这些生成器通过 OpenAI-compatible API 调用，因此需要 `.env` 中的 API 配置。

### 3.3 对比模式

| 模式 | 含义 | 输出文件 |
|---|---|---|
| `direct` | 不给文档，直接回答 | `results/direct_rows.jsonl` |
| `oracle` | 给 gold document 后回答 | `results/oracle_doc_rows.jsonl` |
| `rag` | 检索 Top-K chunks，聚合文档后回答 | `results/rag_rows.jsonl` |

检索诊断输出：

```text
results/retrieval_rows.jsonl
```

## 4. 输出结构

每个 shard 都会生成：

```text
chunks/chunk_corpus.jsonl
chunks/chunk_stats.json
results/direct_rows.jsonl
results/oracle_doc_rows.jsonl
results/rag_rows.jsonl
results/retrieval_rows.jsonl
results/summary.json
```

其中部分文件只在对应模式启用时生成。例如 `shard4_baselines` 只跑 `direct` 和 `oracle`，不生成 RAG 检索结果。

## 5. 四路执行入口

这四路互不重复：前三路只跑 RAG 检索器，第四路只跑 direct/oracle baseline。

```bash
cd <repo>
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_1.sh
```

```bash
cd <repo>
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_2.sh
```

```bash
cd <repo>
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_3.sh
```

```bash
cd <repo>
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_4.sh
```

脚本行为：

1. 自动读取根目录 `.env`。
2. 使用 `PYTHONPATH=src` 调用主脚本。
3. 如果对应 `summary.json` 已存在，则直接 skip。
4. 失败后会等待并重试，适合长任务前台运行或 tmux/nohup 管理。

## 6. Shard 映射

| Shard | 输出目录 | 模式 | 检索器 |
|---|---|---|---|
| 1 | `outputs/paper_eval_v2_rag/seed_42/shard1` | `rag` | `bm25`, `dense_bge_base` |
| 2 | `outputs/paper_eval_v2_rag/seed_42/shard2` | `rag` | `dense_e5_base`, `dense_contriever` |
| 3 | `outputs/paper_eval_v2_rag/seed_42/shard3` | `rag` | `hybrid_rrf_bge`, `bm25_rerank_bge` |
| 4 | `outputs/paper_eval_v2_rag/seed_42/shard4_baselines` | `direct`, `oracle` | none |

## 7. 当前本地输出摘要

当前 `seed=42`、`SAMPLE_PER_SOURCE=80`、`MAX_SOURCES=6` 的本地结果均为 `rows_after_filter=381`、`chunk_count=398`。

检索命中摘要：

| Retriever | `hit@k_doc` |
|---|---:|
| `bm25` | 0.755906 |
| `dense_bge_base` | 0.918635 |
| `dense_contriever` | 0.832021 |
| `dense_e5_base` | 0.934383 |
| `bm25_rerank_bge` | 0.742782 |
| `hybrid_rrf_bge` | 0.926509 |

Baseline 示例（DeepSeek-V3.1）：

| Mode | EM | Token-F1 | Gold Hit | Hallucination |
|---|---:|---:|---:|---:|
| `direct` | 0.107612 | 0.152160 | 0.112861 | 0.887139 |
| `oracle_doc` | 0.191601 | 0.301751 | 0.212598 | 0.787402 |

这些结果是本地运行快照；如果 API 模型版本、样本过滤或 prompt 变化，应重新生成。

## 8. 指标定义

| 指标 | 含义 |
|---|---|
| `exact_match` | 预测答案与 gold answer 规范化后严格匹配 |
| `token_f1` | token-level F1 |
| `gold_hit_rate` | 预测中是否命中 gold answer 的严格代理 |
| `hallucination_rate` | `1 - gold_hit_rate` |
| `gold_hit_relaxed_rate` | 更宽松的 gold answer 命中代理 |
| `hallucination_relaxed_rate` | `1 - gold_hit_relaxed_rate` |
| `hit@k_doc` | gold document 是否出现在 Top-K chunks 对应的文档集合中 |

## 9. 重点审查文件

1. `experiments/paper_eval_v2_rag/config.yaml`
2. `scripts/paper_eval_v2/run_rag_v2.py`
3. `scripts/paper_eval_v2/run_rag_v2_shard_*.sh`
4. `docs/prompts/RAG_V2_FORCE_ANSWER_PROMPT.md`
5. `outputs/paper_eval_v2_rag/seed_42/*/results/summary.json`

## 10. 注意事项

1. 该实验依赖 `numpy`、`sklearn`、`requests`、`yaml` 以及 `src/mmrag` 包；建议先按 `docs/REPRODUCIBILITY.md` 安装依赖。
2. 生成器调用前会做一次 API reachability check；`.env` 不完整会导致快速失败。
3. 当前检索在默认配置下启用 `same_source_only=true`，解释结果时要明确这一约束。
4. 视觉源被排除，因此该实验不代表完整多模态 RAG 能力，只代表文本可用样本上的复核实验。
