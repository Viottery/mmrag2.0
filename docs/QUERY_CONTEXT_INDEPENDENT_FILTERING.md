# Query Context-Independence 第二阶段

## 1. 文档目标

这份文档统一整理 query-routing 第二阶段：

- query context-independence filtering

它同时覆盖：

- 方法设计
- 当前实现
- 运行方式

## 2. 第二阶段要解决什么问题

第一阶段已经把 query 候选池收缩到更“可分”的范围。

但其中仍可能包含一类 query：

- 与目标数据集边界相关
- 但必须依赖原始 document、table、局部指代或上下文才能成立

这类 query 不适合作为最终 routing evaluation 样本。

因此第二阶段新增的目标是：

- 只保留 `context-independent` query

## 3. 正式定义

### 3.1 判定对象

判定对象只有：

- `query`

不向模型提供：

- `document`
- `title`
- `answer`
- 数据集身份信息

### 3.2 `context-independent`

通过条件是：

- query 脱离原始 document 后，问题本身仍然成立

### 3.3 `context-dependent`

不通过条件是：

- query 中的指代对象、比较对象、表项或图项只能依赖当前上下文解释

## 4. 为什么要先聚类

如果直接逐条 LLM 判断，会有两个问题：

1. 成本高
2. 高频模板 query 会占掉太多名额

所以当前第二阶段采用：

- 先聚类
- 再按 cluster 找一个通过 query

最终目标是：

- 每个数据集保留最多 `1000` 条 query
- 尽量覆盖更多 query 亚型

## 5. 当前实现流程

当前代码实现的流程是：

1. 读取第一阶段 manifest。
2. 对每个数据集读取 `keep_index.jsonl`。
3. 做 query 规范化和可选去重。
4. 构建 query embedding。
5. 在数据集内部做 `K <= 1000` 聚类。
6. 按 cluster 大小降序访问。
7. 对每个 cluster 取一组代表 query。
8. 逐个调用 LLM 判断，直到找到第一个通过样本。
9. 记录 cluster summary、judgment log 和 selection index。

## 6. 当前输入输出

### 6.1 当前输入

默认输入来自：

- 第一阶段 query-routing 结果 manifest

当前默认 manifest：

- [outputs/query_routing_filtering_adjusted_full_v2/indices/manifest.json](/home/cxu/mmrag2/outputs/query_routing_filtering_adjusted_full_v2/indices/manifest.json)

### 6.2 当前输出

每个数据集会输出：

- `run_config.json`
- `prompt_preview.json`
- `representative_plan.jsonl`
- `cluster_summary.json`
- `selected_queries.jsonl`
- `selection_index.jsonl`
- `llm_judgments.jsonl`
- `summary.json`

根目录还会输出：

- `all_summaries.json`

## 7. 当前最值得看的产物

人工审查时优先看：

1. `representative_plan.jsonl`
2. `llm_judgments.jsonl`
3. `selected_queries.jsonl`
4. `selection_index.jsonl`
5. `cluster_summary.json`

## 8. 当前模型输入输出约定

模型只看 query，并输出严格 JSON。

核心字段：

- `cot`
- `pass`

可选字段：

- `confidence`
- `context_dependency_type`

## 9. 当前运行配置

当前入口：

- [run_query_context_independence_filter.py](/home/cxu/mmrag2/scripts/run_query_context_independence_filter.py)

核心实现：

- [context_independence.py](/home/cxu/mmrag2/src/mmrag/query_selection/context_independence.py)

配置模板：

- [query_context_independent_filtering_v1.yaml](/home/cxu/mmrag2/configs/query_context_independent_filtering_v1.yaml)

## 10. `.env` 与 API 配置

当前支持通过仓库根目录的：

- `.env`
- `.env.local`

读取：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

模板文件：

- [.env.example](/home/cxu/mmrag2/.env.example)

安全约定：

- `run_config.json` 中的 API key 会被写成 `<redacted>`

## 11. 当前依赖模式

### 11.1 优先模式

如果环境齐全：

- `sentence_transformers`
- `scikit-learn`

则使用：

- sentence-transformer embedding
- `MiniBatchKMeans`

### 11.2 回退模式

如果环境较轻：

- 回退到 lexical-hash embedding
- 回退到 hash-bucket clustering

## 12. 当前状态

这条第二阶段 pipeline 已经完成框架落地，并完成过 prepare-only smoke test。

但生产化增强目前仍未完全补齐，例如：

- 长任务断点续跑
- 更细的预算统计
- 并发请求调度
- 更稳的 malformed JSON 恢复

## 13. 当前推荐理解

这条主线现在可以概括为：

1. 第一阶段先做 query-routing 候选池收缩
2. 第二阶段再做 query context-independence 过滤
3. 最终得到可用于 routing evaluation 的 query 子集
