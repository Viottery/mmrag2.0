# Query Routing 全量结果交付（2026-04-11）

## 1. 本次范围

本次全量运行严格只覆盖前面已经做过边界分析的 11 个数据集：

- `wikitablequestions`
- `housing_qa`
- `bioasq`
- `scidqa`
- `natural_questions`
- `barexam_qa`
- `open_australian_legal_qa`
- `scifact`
- `scirgen_geo`
- `dochop_qa`
- `omnieval`

没有扩到其他尚未做边界分析的数据集。

## 2. 本轮补充与修正

### 2.1 新增/补齐的 query-routing spec

- [natural_questions spec](/home/cxu/mmrag2/data/processed/boundaries/natural_questions/qa/query_routing_spec.yaml)
- [barexam_qa spec](/home/cxu/mmrag2/data/processed/boundaries/barexam_qa/qa/query_routing_spec.yaml)
- [open_australian_legal_qa spec](/home/cxu/mmrag2/data/processed/boundaries/open_australian_legal_qa/qa/query_routing_spec.yaml)
- [scifact spec](/home/cxu/mmrag2/data/processed/boundaries/scifact/claims/query_routing_spec.yaml)
- [scirgen_geo spec](/home/cxu/mmrag2/data/processed/boundaries/scirgen_geo/qa/query_routing_spec.yaml)
- [dochop_qa spec](/home/cxu/mmrag2/data/processed/boundaries/dochop_qa/qa/query_routing_spec.yaml)
- [omnieval spec](/home/cxu/mmrag2/data/processed/boundaries/omnieval/qa/query_routing_spec.yaml)

### 2.2 工程修正

- [filtering.py](/home/cxu/mmrag2/src/mmrag/boundary/filtering.py)
  - 新增 `scirgen_geo_queries` reader，把 `scirgen_geo` 的 `native["query"]` 多类别问题字典展开成可过滤的 query 行。
  - 新增中文短语匹配修正：含 CJK 的 term 改为子串匹配，避免 `omnieval` 因英文式单词边界导致 0 命中。
- 法律数据集负词表小修：
  - 去掉 `barexam_qa` / `open_australian_legal_qa` 中的 `gene` 负词，避免被人名 `Gene` 误伤。
- [export_query_routing_indices.py](/home/cxu/mmrag2/scripts/export_query_routing_indices.py)
  - 新增全量结果的紧凑索引导出脚本。

## 3. 全量输出位置

全量过滤输出根目录：

- [query_routing_filtering_full_v1](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1)

全量 summary 汇总：

- [all_summaries.json](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/all_summaries.json)

索引导出目录：

- [indices](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices)
- [indices manifest](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/manifest.json)
- [all_query_routing_index.jsonl](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/all_query_routing_index.jsonl)
- [keep_query_routing_index.jsonl](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/keep_query_routing_index.jsonl)

索引总规模：

- 全部 `keep/review/drop` 合计 `510,539` 条
- `keep` 索引合计 `61,733` 条

## 4. 全量统计总表

| 数据集 | keep | review | drop | keep 占比 |
|---|---:|---:|---:|---:|
| `wikitablequestions` | 2,651 | 9,416 | 6,429 | 14.33% |
| `housing_qa/questions_aux` | 6,051 | 3,145 | 101 | 65.09% |
| `bioasq` | 1,596 | 768 | 2,355 | 33.82% |
| `scidqa` | 294 | 1,077 | 1,566 | 10.01% |
| `natural_questions` | 23,282 | 117,288 | 182,463 | 7.21% |
| `barexam_qa` | 1,242 | 921 | 227 | 51.97% |
| `open_australian_legal_qa` | 975 | 1,000 | 149 | 45.90% |
| `scifact` | 236 | 846 | 929 | 11.74% |
| `scirgen_geo` | 22,398 | 73,808 | 26,546 | 18.25% |
| `dochop_qa` | 2,000 | 4,233 | 5,146 | 17.58% |
| `omnieval` | 1,008 | 4,135 | 6,258 | 8.84% |

## 5. 结果解释

### 5.1 `keep` 高的集合

- `housing_qa`：query 模板化很强，住房驱逐语义和法律程序语义经常同时出现，所以 `keep` 高是合理现象。
- `barexam_qa`：长题干里通常既有 doctrinal law 词，也有明显的 bar-style reasoning frame。
- `open_australian_legal_qa`：case citation / jurisdiction / case-law frame 很强，query 自描述性也强。

### 5.2 `keep` 低但合理的集合

- `natural_questions`：我们现在只保留 query 本身已经很像“开放域文本 QA 路由 query”的子集，因此筛得明显偏严。
- `scidqa`：当前 spec 明确偏向 paper rebuttal / experiment / clarification 型 query，所以保守是预期行为。
- `scifact`：只有 claim 内容和 claim-style 验证形态都足够明显时才进 `keep`。
- `omnieval`：很多 query 有金融语义，但并不一定同时显出足够强的“分析/比较型路由信号”，所以更多落在 `review`。

### 5.3 `review` 明显偏多的集合

- `scirgen_geo`：大量 query 有 geoscience dataset 语义，但未必都显出足够强的 dataset-understanding 模态，因此 `review` 很高。
- `dochop_qa`：多文档比较模态很强，但不是每条都能同时命中足够强的 scientific semantic group。

## 6. 如何审查

如果要快速抽查，建议直接从下面几个入口看：

- 总 keep 池：
  - [keep_query_routing_index.jsonl](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/keep_query_routing_index.jsonl)
- 某个数据集的 keep 池，例如：
  - [wikitablequestions keep index](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/wikitablequestions_qa_query_routing_v1/keep_index.jsonl)
  - [natural_questions keep index](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/natural_questions_qa_query_routing_v1/keep_index.jsonl)
  - [omnieval keep index](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/omnieval_qa_query_routing_v1/keep_index.jsonl)
- 某个数据集的完整索引：
  - [all index manifest](/home/cxu/mmrag2/outputs/query_routing_filtering_full_v1/indices/manifest.json)

每条索引都保留了：

- `dataset / artifact / split / record_id`
- `decision`
- `score`
- `query`
- `query_positive_groups`
- `query_positive_group_counts_by_role`
- `positive_groups / negative_groups`
- `source_jsonl`

这样你可以直接：

- 按 `record_id` 回到原始过滤结果
- 按 `decision=keep` 抽样复核
- 按 `query_positive_groups` 看某类规则究竟在筛什么

## 7. 后续建议

- 如果你下一步要做正式路由评测，建议优先从 `keep_query_routing_index.jsonl` 建第一版评测池。
- 对 `review` 较高的数据集，推荐后续再做一轮“review 子类型抽样”，决定是否要细化某些 modality group。
- `omnieval` 和 `scirgen_geo` 已经能用，但如果后面你希望 `keep` 再扩一点，最自然的方向是放宽 modality phrase，而不是放宽领域语义。
