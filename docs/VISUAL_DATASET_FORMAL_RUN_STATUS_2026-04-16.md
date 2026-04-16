# 视觉数据集正式运行状态整理（2026-04-16）

## 1. 目的

这份文档把当前视觉相关数据集的状态统一整理成一张可执行视图，回答四个问题：

1. 每个数据集目前已经正式跑到哪一步
2. 当前 full-filter 的结果大致怎样
3. 这些结果是否已经足够“先采用当前方法继续推进”
4. 哪些数据集还需要继续补正式运行或继续调 spec

这里的“正式运行”优先指：

- full content boundary filtering
- full query routing filtering
- embedding boundary experiment

## 2. 总表

| 数据集 | content boundary full-filter | query routing full-filter | boundary experiment | 当前判断 | 备注 |
|---|---|---|---|---|---|
| `docvqa` | 已完成：`50000` 条，`keep=36237 / review=12381 / drop=1382` | 已完成：`50000` 条，`keep=15432 / review=11800 / drop=22768` | 已有正式结果 | 可以接受 | 内容边界比较稳；query 收缩更严格，但仍可作为 document extraction 子集继续推进。 |
| `chartqa` | 已完成：`32719` 条，`keep=19226 / review=12747 / drop=746` | 已完成：`32719` 条，`keep=13090 / review=11846 / drop=7783` | 已有正式结果 | 可以接受，但要保留备注 | 当前仍主要依赖 query-side cue；`chartqa_visual_pipeline` 的 export/boundary experiment 已使用视觉代理，但 filter 这一步还没有真正消费同一份 visual-proxy records。 |
| `mrag_bench` | 已完成：`1353` 条，`keep=993 / review=360 / drop=0` | 已完成：`1353` 条，`keep=649 / review=393 / drop=311` | 已完成正式结果 | 可以接受 | 内容边界最稳之一；query routing 还能继续优化，但当前已经足够进入下一轮实验。 |
| `finragbench_v` | 已完成：`1394` 条，`keep=276 / review=386 / drop=732` | 已完成 `v2`：`1394` 条，`keep=774 / review=518 / drop=102` | 已完成正式结果 | 可以继续推进，但保留备注 | `query routing` 已从不可用提升到可用；但 `content boundary` 仍偏窄，说明 metadata-first 的内容边界口径还没有完全覆盖金融视觉主干。 |
| `spiqa` | 已完成：`265275` 条，`keep=205555 / review=57827 / drop=1893` | 已完成 `v2`：`265275` 条，`keep=177670 / review=61921 / drop=25684` | 已完成正式结果 | 可以接受 | `query routing` 从 `v1` 的高 review / 高 drop 状态显著修复，现在已经可以作为 scientific visual QA 子集继续推进。 |
| `scigraphqa` | 已完成：`659309` 条，`keep=527291 / review=116304 / drop=15714` | 已完成 `v2`：`659309` 条，`keep=578858 / review=74229 / drop=6222` | 已完成正式结果 | 可以接受 | `content boundary` 的正式 summary/report 已补齐；`query routing` 也从 `v1` 的高 review 状态回到可直接采用的水平。 |

## 3. 各数据集判断

### 3.1 `docvqa`

当前判断：

- **可以接受**
- 适合作为“先采用当前方法继续推进”的代表数据集

原因：

- content boundary `keep` 占比约 `72.5%`
- drop 很低，说明边界没有明显把主干内容错杀
- query routing 虽然只保住约 `30.9%`，但这符合它“只保留 query 本身已经明显指向字段抽取”的设计目标

对应输出：

- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/docvqa_qa_document_extraction_boundary/summary.json`
- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/docvqa_qa_query_routing_v1/summary.json`
- boundary experiment：
  - `outputs/boundary_experiments/docvqa_qa/summary.json`

### 3.2 `chartqa`

当前判断：

- **可以接受**
- 但要明确它是“当前 query-side + light visual proxy 条件下的首版”

原因：

- content boundary `keep` 约 `58.8%`，drop 很低，说明当前边界定义足够把 chart reasoning 主干圈出来
- query routing `keep` 约 `40.0%`，`review` 约 `36.2%`
- 这个比例说明它能筛出一批比较稳的 chart queries，但对隐式图表问法仍然偏保守

额外备注：

- `outputs/chartqa_visual_pipeline/chartqa_boundary_records.json` 已经包含 `visual_proxy_enabled=true` 的记录
- 但 full query filter 这一步仍然是从 dataset 重新读，并没有真正消费那份 visual-proxy export
- 因此当前最好把它理解成：
  - content boundary：可以接受
  - query routing：可以接受的 V1
  - full visual integration：尚未完成

对应输出：

- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/chartqa_qa_chart_reasoning_boundary/summary.json`
- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/chartqa_qa_query_routing_v1/summary.json`
- visual boundary experiment：
  - `outputs/chartqa_visual_pipeline/boundary_experiments/chartqa_qa/summary.json`

### 3.3 `mrag_bench`

当前判断：

- **可以接受**

原因：

- content boundary `keep` 约 `73.4%`
- query routing `keep` 约 `48.0%`
- 数据集本身 query 风格相对稳定，视觉识别意图也比较明显

对应输出：

- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/mrag_bench_qa_and_corpus_general_visual_boundary/summary.json`
- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/mrag_bench_qa_and_corpus_query_routing_v1/summary.json`
- boundary experiment：
  - `outputs/visual_boundary_formal_runs/boundary_experiments/mrag_bench_qa_and_corpus/summary.json`

### 3.4 `finragbench_v`

当前判断：

- **可以继续推进**
- 但要保留“content boundary 仍偏窄”的备注

原因：

- content boundary `keep` 仅约 `19.8%`
- `query routing v2` 已提升到 `keep=774 / review=518 / drop=102`
- 相比 `v1` 的 `keep=232 / review=374 / drop=788`，这已经把主要问题从“严重漏检”拉回到“可以接受但仍偏保守”
- 当前真正还偏窄的部分主要是 `content boundary`，不是 `query routing`

更合理的解释是：

- 当前内容边界定义还没有充分覆盖：
  - 更广的 finance chart / report page
  - metadata 不够显式但仍属于金融视觉材料的样本
  - 一部分 `Text Inference` / `Chart-Numerical Calculation` 的自然表述

对应输出：

- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/finragbench_v_dataset_repo_finance_visual_boundary/summary.json`
- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/finragbench_v_dataset_repo_query_routing_v2/summary.json`
- boundary experiment：
  - `outputs/visual_boundary_formal_runs/boundary_experiments/finragbench_v_dataset_repo/summary.json`

### 3.5 `spiqa`

当前判断：

- **可以接受**

原因：

- content boundary `keep` 约 `77.5%`
- `query routing v2` 已达到 `keep=177670 / review=61921 / drop=25684`
- 相比 `v1` 的 `keep=57922 / review=124570 / drop=82783`，本轮已经显著把大量 scientific visual QA 从 `review/drop` 拉回了 `keep`

这说明：

- 以 `query + caption + explanation` 为代理做内容边界是有效的
- 只要把 scientific explanation / comparison / best-model / function / difference 这类 phrasing 补足，query-only routing 也可以工作

对应输出：

- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/spiqa_dataset_repo_scientific_visual_boundary/summary.json`
- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/spiqa_dataset_repo_query_routing_v2/summary.json`
- boundary experiment：
  - `outputs/visual_boundary_formal_runs/boundary_experiments/spiqa_dataset_repo/summary.json`

### 3.6 `scigraphqa`

当前判断：

- **可以接受**

原因：

- content boundary full-filter 现已正式完成：`keep=527291 / review=116304 / drop=15714`
- query routing `v2` 现已完成：`keep=578858 / review=74229 / drop=6222`
- 相比 `v1` 的 `keep=180925 / review=461173 / drop=17211`，这轮已经把“高 review、难以直接采用”的问题基本消掉了
- 说明这类 scientific figure QA 并不是不能做 query-only routing，而是需要覆盖 `takeaway / implication / observation / difference / conclusion` 这类图解释问法

对应输出：

- query routing：
  - `outputs/visual_boundary_formal_runs/query_routing/scigraphqa_qa_query_routing_v2/summary.json`
- content boundary：
  - `outputs/visual_boundary_formal_runs/content_boundary/scigraphqa_qa_scientific_figure_boundary/summary.json`
- boundary experiment：
  - `outputs/visual_boundary_formal_runs/boundary_experiments/scigraphqa_qa/summary.json`

## 4. 当前可直接采用的口径

如果当前需要一个“先用起来”的版本，建议按下面的分层判断推进：

### A. 可以直接采用当前方法继续推进

- `docvqa`
- `mrag_bench`
- `chartqa`
- `spiqa`
- `scigraphqa`

补充：

- `chartqa` 要明确是 **V1，可接受，但仍要保留视觉代理未完全接入 filter 的备注**

### B. 可以继续推进，但要保留边界备注

- `finragbench_v`

## 5. 当前仍需保留的备注

截至这次整理写入时，视觉数据集的 formal run 已经补齐，但仍有两项备注需要保留：

1. `chartqa` 目前仍然是“visual proxy 已用于 export / boundary experiment，但 filter 阶段还没有真正消费同一份 visual-proxy records”的状态。
2. `finragbench_v` 的 `content boundary` 仍偏窄。如果后续目标是定义更完整的 finance visual 内容边界，而不是只做一个可用的 query-routing 版本，还需要再补一轮更宽的内容边界 spec。

## 6. 建议的下一步

优先级建议如下：

1. 以当前版本继续推进 `docvqa / mrag_bench / chartqa / spiqa / scigraphqa` 的后续实验。
2. 把 `finragbench_v` 当前这版记为“可用的 query-routing 基线”，后续如果需要更完整的 finance visual 边界，再单独扩 content boundary。
3. 修正 `chartqa_visual_pipeline`，让 filter 阶段真正消费 visual proxy export，而不是只在 export / boundary experiment 阶段使用。
4. 如果还要继续做 query 侧精修，优先看 `finragbench_v` 的 `review` 桶，其次再看 `spiqa/scigraphqa` 中残留的少量单组命中样本。
