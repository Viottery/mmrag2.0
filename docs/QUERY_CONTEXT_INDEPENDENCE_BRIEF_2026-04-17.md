# Query Context-Independence 简要报告（2026-04-17）

## 1. 本轮做了什么

本轮把当前已经正式跑过的一阶段 query-routing 收缩结果统一接入了第二阶段 `query context-independence filtering`，覆盖：

- 文本 / 表格 11 集
- 图表 / 视觉 6 集

总计 `17` 个数据集。

第二阶段定义保持严格版：

- 只看 query
- 不给 document / title / answer
- 只有“脱离原始材料后问题本身仍成立”的 query 才保留

本轮正式配置与输出：

- 配置：`configs/query_context_independent_filtering_formal_complete_current.yaml`
- 输出：`outputs/query_context_independent_filtering_formal_complete_current`

方法上当前是三阶段串联：

1. 先做边界确定：
   明确每个数据集的主信号和与相邻数据集的非重叠关系
2. 再做 query-routing filtering：
   只看 query，把候选池收缩到更可路由的 `keep` 集合
3. 最后做 context-independence filtering：
   在 `keep` 池上聚类，并用 LLM 为每个 cluster 找一个严格意义上可脱离原始材料独立成立的 query

特殊处理上，当前不是所有数据集都走同一条 reader：

- `housing_qa` 用专门法律 reader
- `natural_questions` 用 query-only reader
- `scirgen_geo` 用专门 query reader
- `chartqa` 使用 visual-proxy export 记录
- `docvqa / spiqa / scigraphqa / finragbench_v / mrag_bench` 大量依赖 `analysis_view` 这一层统一中间视图

## 2. 核心结果

总体统计：

- `candidate_count = 448974`
- `cluster_count = 12010`
- `selected_count = 9435`
- `judgment_count = 19924`

按模态汇总：

| 分组 | clusters | selected | selected/cluster | judgments/selected |
|---|---:|---:|---:|---:|
| 文本 / 表格 | 7375 | 6156 | 0.835 | 1.32 |
| 图表 / 视觉 | 4635 | 3279 | 0.707 | 3.61 |

这说明：

- 文本 / 表格组整体表现稳定
- 图表 / 视觉组也不是不能做，但和当前严格标准的张力更明显

图谱数据集本轮没有纳入，当前主要存在三类问题：

- `lc_quad_2` 和 `qald_9_plus` 的本地状态和 schema 还不一致
- 当前手里更多是 `question + sparql` 级任务定义，不是完整图谱知识载体
- 如果后续要把图谱数据集作为原生模态正式纳入 benchmark，还需要补 `Wikidata / DBpedia` dump 或等价 graph backend 的交付方案

## 3. 当前最重要的判断

### 3.1 可以直接保留这版结果

文本 / 表格组里，下面这些数据集已经足够稳定，可以直接把当前 `selected_queries.jsonl` 当作 strict baseline 保留：

- `bioasq`
- `dochop_qa`
- `housing_qa`
- `natural_questions`
- `open_australian_legal_qa`
- `scidqa`
- `scifact`
- `scirgen_geo`
- `wikitablequestions`

### 3.2 可以保留，但要保留备注

- `omnieval`
- `chartqa`
- `docvqa`
- `spiqa`
- `scigraphqa`

这些数据集的问题不是“结果没法用”，而是：

- 当前严格定义对视觉 / 图表 / 文档局部问题更苛刻
- 因此更适合作为保守基线解释

### 3.3 需要重点讨论

- `barexam_qa`
- `finragbench_v`
- `mrag_bench`

原因：

- 最终保留比例偏低
- judgment 压力偏高
- 当前严格标准和任务本体是否完全匹配，值得再讨论

## 4. 当前最值得讨论的问题

### 4.1 视觉组是否要单独定义第二阶段标准

当前最核心的问题已经不是代码是否跑通，而是标准是否统一：

- 文本 / 表格组共享当前 strict 标准是合理的
- 图表 / 视觉组是否也必须共享同一标准，需要讨论

如果继续坚持当前标准：

- 本次结果完全可以保留，作为 strict baseline

如果希望视觉组保留更多对 routing 有意义的 query：

- 应考虑单独定义更宽的第二阶段标准

### 4.2 图谱数据集当前问题

虽然本轮报告主体是文本、表格、图表/视觉数据集，但图谱数据集当前也有明确问题需要记录：

- 还没像文本 / 视觉组一样进入正式的一阶段 manifest 体系
- graph-QA 标准化还在进行中
- benchmark 最终是否附带 graph dump / endpoint 还没定

因此图谱数据集现在还不适合直接接到这轮二阶段正式筛选里

### 4.3 是否要继续提高视觉组 precision

spot check 显示：

- `docvqa`
- `mrag_bench`

里仍有少量通过样本看起来偏宽。

如果后续需要更高精度，可以再加：

- image / page / figure / graph 局部指代规则
- 更强的 prompt 约束

## 5. 当前建议

1. 先保留当前这版结果，不回退。
2. 把它明确记为：
   - strict context-independent baseline
3. 文本 / 表格下游实验可以直接继续推进。
4. 视觉 / 图表下游实验继续推进时，要带上备注：
   - 这是一版严格保守子集
5. 下一轮讨论优先围绕：
   - 视觉组要不要单独放宽第二阶段标准
   - `finragbench_v` 和 `mrag_bench` 是否继续沿用当前 strict 子集
   - 图谱数据集后续到底按“原生图谱模态”还是“折中交付形态”进入 benchmark

## 6. 一句话结论

这次第二阶段已经跑通，并且产出了一版可以保留的正式结果。

文本 / 表格组可以直接用；
视觉 / 图表组也可以保留，但更适合作为“严格保守基线”，后续是否要定义更宽版本，值得专门讨论。
