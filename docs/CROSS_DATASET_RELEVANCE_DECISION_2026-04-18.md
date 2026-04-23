# 跨数据集相关性标注决策说明（2026-04-18）

## 1. 决策问题

当前要决定的不是：

- 能不能技术上做跨数据集相关性标注

而是：

- **在当前 benchmark 资产定义下，这件事现在值不值得做**

这里的“当前资产定义”仍然保持严格口径：

- query 使用第二阶段保留下来的 `selected_queries.jsonl`
- document pool 不是完整原始 corpus
- 而是这些 selected queries 各自对应的文档集合

因此，这份决策说明回答的是：

> **在当前 selected-doc pool 资产里，是否已经存在足够明显、足够稳定的跨数据集 query-document 相关性，以支持启动正式标注工作。**

## 2. 本次依据

方法设计文档：

- [CROSS_DATASET_RELEVANCE_METHOD.md](/home/cxu/mmrag2/docs/CROSS_DATASET_RELEVANCE_METHOD.md)

小规模 heuristic probe：

- [CROSS_DATASET_RELEVANCE_PROBE_NOTE_2026-04-18.md](/home/cxu/mmrag2/docs/CROSS_DATASET_RELEVANCE_PROBE_NOTE_2026-04-18.md)

本次更进一步的小预算 LLM probe 输出：

- 汇总： [outputs/cross_dataset_relevance_llm_probe_v1/summary.md](/home/cxu/mmrag2/outputs/cross_dataset_relevance_llm_probe_v1/summary.md)
- 结构化汇总： [outputs/cross_dataset_relevance_llm_probe_v1/summary.json](/home/cxu/mmrag2/outputs/cross_dataset_relevance_llm_probe_v1/summary.json)

本次 LLM probe 的预算控制为：

- pairing 数：`5`
- 每个 pairing 判定 query 数：`8`
- 每个 query 只判 top-1 候选
- 总 LLM judge 数：`40`

这轮预算是刻意收紧的，目的不是做最终标注，而是做决策验证。

## 3. 本次看了哪些对照

### A. 自对照

- `scifact -> scifact`

### B. 相邻域 pair

- `scifact -> bioasq`
- `bioasq -> scifact`
- `housing -> open_australian_legal_qa`

### C. 负对照

- `bioasq -> housing`

这套设计的含义是：

- 如果相邻域 pair 明显高于负对照，并且能出现稳定 `direct_relevant`，才说明标注有现实意义
- 如果相邻域 pair 也几乎没有强正例，那就不应该因为“可能存在一点语义相邻”而直接进入标注阶段

## 4. 关键结果

## 4.1 总表

| Pairing | 类型 | weak positive | strong positive |
|---|---|---:|---:|
| `scifact_self_control_llm` | 自对照 | `0.25` | `0.125` |
| `scifact_to_bioasq_llm` | 相邻域 | `0.25` | `0.0` |
| `bioasq_to_scifact_llm` | 相邻域 | `0.125` | `0.0` |
| `housing_to_openau_llm` | 相邻域 | `0.0` | `0.0` |
| `bioasq_to_housing_negative_llm` | 负对照 | `0.0` | `0.0` |

## 4.2 最重要的观察

### 观察 1：负对照是 0

这是一个好现象。

它说明在 LLM judgment 这一层：

- 当前方法不会像早期 heuristic 一样，把明显跨域 pair 也打出一堆伪正例

这让本轮 probe 至少具备了基本可信度。

### 观察 2：法律相邻域也是 0

`housing -> openau` 的结果与负对照一样：

- weak positive = `0.0`
- strong positive = `0.0`

这说明：

- 在当前 selected-doc pool 定义下
- 法律相邻数据集之间并没有出现明显的跨集相关性信号

至少没有强到足以支撑进一步标注的程度。

### 观察 3：科学/生医相邻域有少量 weak positive，但没有 strong positive

`scifact -> bioasq`：

- weak positive = `0.25`
- strong positive = `0.0`

`bioasq -> scifact`：

- weak positive = `0.125`
- strong positive = `0.0`

这说明科学/生医邻近集合之间确实存在一些：

- 主题接近
- 通路接近
- 术语接近

的候选 pair。

但关键问题是：

- 这些正例全部停留在 `partial_relevant`
- 没有出现跨集的 `direct_relevant`

而且从具体样本看，它们很多更像：

- 同一通路/同一机制附近的语义邻近

而不是：

- “这个 target document 真的值得当作 source query 的跨集可用证据”

### 观察 4：自对照本身也不算特别强

`scifact -> scifact` 的自对照结果是：

- weak positive = `0.25`
- strong positive = `0.125`

它说明当前链路是可用的，但也说明：

- 在 selected-doc pool 这个严格定义下
- 就连自对照都不是高召回环境

因此不能把跨集结果低估简单解释成“绝对不存在”，但同样也不能把少数 partial 命中夸大成“已经值得标注”。

## 5. 当前判断

基于这轮小预算 LLM probe，我的判断是：

> **当前不建议启动大规模跨数据集相关性标注。**

原因不是“技术上做不到”，而是：

1. 负对照已经被压到 0，说明我们现在看到的弱正例不是纯噪声。
2. 但跨集 pair 里没有出现稳定 `direct_relevant`。
3. 法律邻近域完全没有信号。
4. 科学/生医邻近域虽然有一点 `partial_relevant`，但证据还不足以支撑“现在就做正式标注工程”。

也就是说，当前更像是：

- 存在少量跨集语义邻近

而不是：

- 存在足够规模、足够清晰、足够稳定的跨集证据关系

## 6. 这意味着什么

如果现在直接推进：

- 全量 pairing
- 多路大规模 pooling
- 大批量 LLM 精判
- 或人工标注

很可能会遇到两个问题：

1. 标注收益偏低
2. 标注定义会被迫落在很多“语义接近但证据不够强”的灰区上

这会让标注成本上升，但对 benchmark 的净收益不一定高。

## 7. 当前建议

## 7.1 主结论

当前主线建议是：

> **先不把“跨数据集相关性标注”纳入 benchmark 的默认主流程。**

## 7.2 如果后续还想继续探索

建议只在一个很窄的局部问题上继续，而不是全局铺开。

最合理的候选是：

- `scifact <-> bioasq`

但继续做的前提应该是：

- 明确把它定义成“科学/生医邻近集合的局部研究问题”
- 而不是“全 benchmark 的统一新标注层”

## 7.3 如果以后要重新评估

优先改动的应该不是直接扩大判定预算，而是先改实验条件：

1. 把 document pool 从 selected-doc pool 扩大到更完整的 target corpus
2. 提高科学域的 dense retrieval 质量
3. 用更严格的 LLM prompt 区分：
   - topic overlap
   - evidence-level relevance

只有在这些更有利条件下仍然出现明显 strong positive，才值得重新讨论正式标注。

## 8. 一句话结论

在当前 selected-doc pool 定义和这轮小预算 LLM probe 下，

> **跨数据集相关性更像零散的语义邻近现象，而不是足以支撑正式标注工程的稳定证据关系。**

因此，**当前不建议推进大规模跨数据集相关性标注。**
