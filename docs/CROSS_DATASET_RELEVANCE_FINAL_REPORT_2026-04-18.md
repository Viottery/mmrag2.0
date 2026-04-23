# Cross-Dataset Relevance Final Report

Date: `2026-04-18`

## 1. 结论先行

在当前项目的实际条件下，我不建议现在开展全量的跨数据集相关性标注。

这里的“当前条件”非常关键：

- 我们评估的文档池不是原始数据集的完整语料。
- 它只是“已入选 query 所对应的文档集合”。
- 因此，这次实验要回答的问题不是“原始数据集之间是否可能存在语义相关”，而是：
  在当前 selected-doc pool 设定下，是否已经有足够稳定、足够高比例的跨数据集可用相关性，值得投入正式标注成本。

本次结果不支持这个投入。

最核心的证据有两条：

- 全量启发式扫描里，跨数据集会出现不少“弱相关”假象，但“强相关”几乎抬不起来。
- 对高信号 pair 做小预算 LLM 精判后，绝大多数高分 pair 直接降为 `0`，没有出现任何一个 `strong positive > 0` 的重点 pair。

因此，当前更合理的决策是：

- 不做全量 pair-wise 跨数据集相关性标注。
- 不做 cluster-level 扩展标注。
- 保留少数“观察名单”方向，等后续条件变化后再复核。

## 2. 本次要判断的业务问题

目标不是直接进入标注，而是先判断下面这个命题是否成立到足以支持标注投入：

> 对于某个数据集 A 的 query，是否经常能在另一个相似数据集 B 的 selected-doc pool 中找到“有助于回答”的文档？

如果这件事只偶尔发生，或者多数只是主题擦边、词面重叠、数字重叠，而不是能真实帮助回答，那么正式标注的 ROI 会很低。

我们这次特别关注的是你提出的阈值感受：

- 如果真的有接近 `25%` 的 query 在其他近似数据集里能找到有帮助文档，那就值得认真考虑标注。

所以实验设计必须回答两件事：

1. 这种现象在全局上是否存在。
2. 就算启发式看起来存在，经过更严格判断后，它是否仍然成立。

## 3. 实验设计

### 3.1 总体思路

采用两阶段设计：

1. 第一阶段做全量高召回扫描。
   目标是“宁可多捞一些候选，也不要过早漏掉可能存在的跨集相关性”。
2. 第二阶段只对高信号 pair 做小预算 LLM 复核。
   目标是区分“真实可用相关性”与“看起来像相关但实际上不能帮助回答的假阳性”。

这样既控制成本，也能让结论更有说服力。

### 3.2 数据范围

全量扫描使用了 `17` 个 query set / document pool。

- 构成了 `17 x 17 = 289` 个有向 pairings。
- 每个 query set 采样上限为 `20` 个 query。
- 每个 document pool 采样上限为 `50` 个文档。
- 例外：`mrag_bench_qa_and_corpus_query_routing_v1` 可用 selected query 只有 `11` 个，因此该源实际 query 数为 `11`。

注意：

- 文档池是从各 source 的 `kept.jsonl` 中重建的 selected-doc pool。
- 不是原始数据集全文档。

### 3.3 检索与候选生成

每个 pair 使用同一套轻量混合召回：

- BM25
- 本地 `lexical_hash` dense 表征
- RRF 融合

当前实现没有依赖显卡，运行在 CPU 即可。

### 3.4 第一阶段判断方式

第一阶段使用高召回启发式判断，只看每个 query 的 top-1 候选文档：

- `weak_positive`: 只要有一定主题重叠、词项重叠、或明显候选迹象，就先保守记为弱相关。
- `strong_positive`: 要求更强的匹配信号。

这一步的角色不是给最终业务结论，而是：

- 找出可能值得复核的 pair。
- 估计“如果只看表面匹配，哪些方向看起来最像有跨集相关性”。

### 3.5 第二阶段判断方式

第二阶段只挑重点 pair 做 LLM JSON 精判。

复核配置：

- 重点 pair 数：`10`
- 每个 pair query 数：`8`
- 总 LLM 判断数：`80`
- 每个 query 仍只复核 top-1 候选

复核集合包含：

- `2` 个自对照 pair
- `8` 个高启发式非自对照 pair

选它们的原因是：

- 它们代表了全量扫描中最强的候选方向。
- 如果这些方向都站不住，那么更弱的 pair 就更没有必要进入正式标注。

## 4. 代码与实验产物

### 4.1 主要代码

- `src/mmrag/cross_dataset/relevance.py`
- `scripts/run_cross_dataset_relevance_experiment.py`
- `scripts/build_cross_dataset_relevance_scan_config.py`
- `scripts/render_cross_dataset_relevance_matrix.py`
- `scripts/summarize_cross_dataset_relevance_results.py`

### 4.2 主要配置

- `configs/cross_dataset_relevance_full_scan_v1.yaml`
- `configs/cross_dataset_relevance_llm_followup_v1.yaml`

### 4.3 主要输出

- 全量扫描：
  `outputs/cross_dataset_relevance_full_scan_v3/summary.json`
- 全量矩阵：
  `outputs/cross_dataset_relevance_full_scan_v3/matrices/pair_matrices.md`
- 全量摘要：
  `outputs/cross_dataset_relevance_full_scan_v3/analysis/analysis.md`
- LLM 复核：
  `outputs/cross_dataset_relevance_llm_followup_v1/summary.json`
- LLM 复核摘要：
  `outputs/cross_dataset_relevance_llm_followup_v1/analysis/analysis.md`

## 5. 第一阶段结果：全量 all-pairs 启发式扫描

### 5.1 控制组聚合结果

按 `control_label` 聚合后的均值如下：

| control_label | pair 数 | mean weak rate | mean strong rate |
|---|---:|---:|---:|
| `cross_group` | 204 | 0.055 | 0.001 |
| `same_domain` | 34 | 0.112 | 0.006 |
| `same_group` | 34 | 0.102 | 0.007 |
| `self_control` | 17 | 0.370 | 0.109 |

这组数字说明：

- 非自对照 pair 的平均 strong rate 几乎贴近 `0`。
- 即使在 `same_domain` / `same_group` 下，也没有出现稳定抬升。
- 自对照显著高于非自对照，说明链路不是完全失灵，但也说明当前 selected-doc pool 的可回答覆盖本来就有限。

### 5.2 非自对照 pair 的阈值统计

在 `272` 个非自对照 pair 中：

| 阈值 | weak hits | weak share | strong hits | strong share |
|---|---:|---:|---:|---:|
| `>= 0.05` | 108 | 0.397 | 11 | 0.040 |
| `>= 0.10` | 72 | 0.265 | 3 | 0.011 |
| `>= 0.15` | 56 | 0.206 | 0 | 0.000 |
| `>= 0.20` | 42 | 0.154 | 0 | 0.000 |
| `>= 0.25` | 32 | 0.118 | 0 | 0.000 |

这组结果很重要。

如果只看 weak rate，会产生一种“好像不少 pair 有信号”的印象。
但一旦看 strong rate，现象立刻消失：

- 没有任何非自对照 pair 的 strong rate 达到 `0.15`
- 没有任何非自对照 pair 的 strong rate 达到 `0.20`
- 没有任何非自对照 pair 的 strong rate 达到 `0.25`

也就是说，启发式确实能捞出很多“看起来像相关”的 pair，但它们大多数不具备足够强的回答支持证据。

### 5.3 启发式 top pair

启发式 top 非自对照 weak pair 包括：

- `spiqa -> scigraphqa`: `0.650`
- `natural_questions -> wikitablequestions`: `0.550`
- `mrag_bench -> scigraphqa`: `0.545`
- `bioasq -> scifact`: `0.500`
- `scidqa -> scigraphqa`: `0.500`
- `docvqa -> scigraphqa`: `0.450`
- `docvqa -> open_australian_legal_qa`: `0.400`
- `wikitablequestions -> docvqa`: `0.400`

这些方向覆盖了你关心的两种情况：

- 近似领域内 pair
- 明显跨组但启发式仍然很高的可疑 pair

这正好适合进入第二阶段复核。

## 6. 第二阶段结果：重点 pair LLM 复核

### 6.1 复核摘要

LLM 复核的 `10` 个重点 pair 结果如下：

| pair | control | weak | strong |
|---|---|---:|---:|
| `scigraphqa_self_control_llm` | self_control | 0.125 | 0.000 |
| `docvqa_self_control_llm` | self_control | 0.125 | 0.000 |
| `bioasq_to_scifact_llm_followup` | same_group | 0.000 | 0.000 |
| `spiqa_to_scigraphqa_llm_followup` | same_domain | 0.000 | 0.000 |
| `nq_to_wtq_llm_followup` | same_domain | 0.000 | 0.000 |
| `mrag_to_scigraphqa_llm_followup` | same_group | 0.000 | 0.000 |
| `scidqa_to_scigraphqa_llm_followup` | same_domain | 0.250 | 0.000 |
| `docvqa_to_scigraphqa_llm_followup` | same_group | 0.000 | 0.000 |
| `docvqa_to_openau_llm_followup` | cross_group | 0.125 | 0.000 |
| `wtq_to_docvqa_llm_followup` | cross_group | 0.000 | 0.000 |

如果换成更直观的 query 级口径，只看非自对照 pair：

- 弱相关命中：`3 / 64 = 4.69%`
- 强相关命中：`0 / 64 = 0%`

这个数字比 pair 级别的启发式分数更能代表“真实可帮助回答的跨集命中比例”。

### 6.2 与启发式结果对比

同一批重点 pair，在启发式与 LLM 判断下的均值变化如下：

- mean heuristic weak rate: `0.550`
- mean LLM weak rate: `0.062`
- mean heuristic strong rate: `0.110`
- mean LLM strong rate: `0.000`

这是这次实验最有说服力的对比结果。

换句话说：

- 第一阶段高召回方法把“像相关”的候选捞上来了。
- 第二阶段更严格判断表明，这些高分大多不是真正“有助于回答”的跨集相关性。

### 6.3 关键 pair 的具体解释

#### `bioasq -> scifact`

这是最应该成为正例的候选之一，因为它位于相近科学方向。

- 启发式：`weak=0.500`, `strong=0.100`
- LLM：`weak=0.000`, `strong=0.000`
- label 分布：`8 not_relevant`

这说明即使在最看好的文本科学候选上，也没有形成稳定的可用跨集证据。

#### `spiqa -> scigraphqa`

- 启发式：`weak=0.650`, `strong=0.100`
- LLM：`weak=0.000`, `strong=0.000`

这表明高启发式分数主要来自术语重叠、图文科学写法相似，而不是 query 真能被对方 selected-doc pool 支撑。

#### `natural_questions -> wikitablequestions`

- 启发式：`weak=0.550`
- LLM：`weak=0.000`, `strong=0.000`

这类 pair 很容易因为开放域问句中的泛词、表格字段词、时间/地点类表述而出现假阳性。

#### `scidqa -> scigraphqa`

这是 LLM 复核中唯一还留下一点信号的方向：

- 启发式：`weak=0.500`, `strong=0.050`
- LLM：`weak=0.250`, `strong=0.000`
- label 分布：`6 not_relevant`, `2 partial_relevant`

但需要注意：

- 没有 `direct_relevant`
- 没有 `strong_positive`
- 保留下来的只是 `partial_relevant`

因此它更像“同主题擦边可参考”，还不足以支持正式跨集标注工程。

#### `docvqa -> open_australian_legal_qa`

这是一个故意保留的高可疑跨组候选：

- 启发式：`weak=0.400`, `strong=0.100`
- LLM：`weak=0.125`, `strong=0.000`
- label 分布：`7 not_relevant`, `1 partial_relevant`

它很好地说明了当前 false positive 的典型来源：

- `amount`
- `date`
- `fax`
- `account`
- 其他文档型/OCR 型通用槽位词

这些词足以把检索分数推高，但并不意味着目标文档真的能回答 query。

### 6.4 自对照结果的含义

两个自对照 pair 都只有：

- `weak=0.125`
- `strong=0.000`

这并不表示方法失效，反而说明了一个更重要的事实：

- 当前 selected-doc pool 本身就是稀疏、受限、且不保证 query 一定能在同源池中找到明确支持文档。

因此，如果连自对照都不高，那么投入更昂贵的跨集标注，其收益只会更不稳定。

## 7. 为什么现在不建议做跨数据集标注

### 7.1 没有看到“强相关可规模化存在”的证据

你提出的直觉阈值是：

- 如果有接近 `25%` 的 query 能在其他近似数据集中找到有帮助文档，那么值得做标注。

本次更严格结果并不支持这个阈值。

在 LLM 复核中：

- 非自对照 `8` 个重点 pair 中，仅 `1` 个 pair 达到 `weak=0.25`
- 但它的 `strong=0.0`
- 其余高启发式 pair 几乎都降为 `0`

所以“25% 级别的真实可用跨集相关性”并没有成立。

### 7.2 启发式高分主要来自假阳性模式

复核后能看到，当前假阳性主要来自：

- 通用问句模板
- 常见 scientific wording
- 时间、数字、金额、表头字段
- OCR 片段中的格式词
- “dataset / method / performance / model / compare” 这类泛科研表达

这类现象会让检索看起来很像“相关”，但并不能稳定帮助回答 query。

### 7.3 当前瓶颈不是“还没做跨集标注”

更像是下面这些因素在限制结果：

- selected-doc pool 覆盖本身有限
- 文档池不是原始全量语料
- 多模态文档在当前实验中被压缩成 OCR/caption 文本
- top-1 候选里大量命中的是表面相似而非答案支持文档

在这种条件下，直接上大规模跨集标注，投入会先被文档池覆盖和候选质量吃掉。

## 8. 现阶段建议

### 8.1 结论性建议

当前建议是：

- 不做全量两两跨数据集相关性标注
- 不做按 cluster 扩展的广覆盖跨集标注
- 不进入“多路混合召回 pooling + LLM 精判”的正式生产标注阶段

### 8.2 更值得做的事

如果要继续推进，我更建议优先做下面三件事之一：

1. 先提升同源 selected-doc pool 的可回答覆盖。
2. 把 selected-doc pool 扩展到更接近原始数据集的完整候选文档。
3. 只保留极少数观察名单方向做人工小样复核。

当前最值得保留观察的方向只有：

- `scidqa -> scigraphqa`

但即使是这个方向，目前也只值得做“再观察”，还不值得进入正式标注流水线。

## 9. 如果未来要重新评估，建议的触发条件

未来可以在以下任一条件满足时重新评估是否做跨集标注：

1. 文档池从“selected query 对应文档”扩展为更完整的原始语料候选池。
2. 同域 pair 在 `20-30` 个 query 的 LLM 复核里，稳定达到：
   - `weak >= 0.20`
   - `strong >= 0.10`
3. 自对照 pair 先明显改善，说明文档池覆盖问题已缓解。
4. 通过多路 pooling 后，非自对照 pair 出现稳定 `direct_relevant`，而不是只有 `partial_relevant`。

只有在这些前提下，再谈正式跨集相关性标注，ROI 才更可能为正。

## 10. 这次实验的局限性

为了避免过度解读，这里也明确写出局限性：

1. 本结论只针对当前 selected-doc pool 设定成立。
2. 这不等于否认原始完整数据集之间可能存在跨集相关性。
3. LLM 复核是小预算样本，不是全量精判。
4. 多模态文档被文本化后，部分视觉证据可能丢失。
5. 第二阶段只看 top-1 候选，没有做更深的 pooling 复核。

但这些局限性不会推翻当前结论，因为：

- 我们复核的是“最值得相信的一批高信号 pair”
- 如果连这些都没有形成 strong positive，那么更广覆盖的正式标注就缺少充分依据

## 11. 最终判断

最终判断如下：

> 在当前项目的 selected-doc pool 条件下，没有看到足够强、足够稳定、足以支撑正式跨数据集相关性标注投入的证据。

因此当前最稳妥、最符合成本收益比的决定是：

> 暂不开展跨数据集相关性标注工程。

如果后续文档池扩大、同域 pair 复核增强、或者出现稳定的 strong positive，再启动下一轮方法设计会更合适。
