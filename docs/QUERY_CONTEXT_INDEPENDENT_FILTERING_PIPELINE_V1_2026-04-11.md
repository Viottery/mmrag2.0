# Query 上下文独立性筛选 Pipeline 设计稿（V1，2026-04-11）

## 1. 文档目的

本文定义 query-routing pipeline 的下一阶段：

- 输入是已经完成边界收缩的 query 候选池
- 任务是进一步筛掉“必须依赖给定文档才有意义”的 query
- 输出是适合进入最终 routing evaluation 的 query 子集

这一步不是重新做边界定义，而是做：

- `query context-independence filtering`

它回答的问题只有一个：

- 这个 query 脱离原始 document 后，问题本身是否仍然成立？

## 2. 与前一阶段的关系

前一阶段已经完成的是：

- 基于 query-routing 边界，对各数据集已有 query 做收缩
- 得到更接近“可路由、可分”的候选 query 池

但那一步仍可能保留一类 query：

- 在 benchmark 里合法
- 与该数据集边界相关
- 但问题本身强依赖当前 document / table / local context

这类 query 不适合作为最终路由评测样本。

因此，本步骤只负责新增一层筛选：

- 在已收缩候选池中保留 `context-independent` query

## 3. 正式定义

### 3.1 判定对象

判定对象是：

- `query`

不是：

- `query + document`
- `query + answer`
- 样本整体

这一步的 LLM 输入只包含：

- `query`

不提供：

- `document`
- `title`
- `answer`
- 原始数据集身份信息

### 3.2 正样本：`context-independent`

如果一个 query 满足下面条件，则判为通过：

- 脱离原始 document 后，问题本身仍然成立
- 问题中的对象、关系或事实在客观上独立存在
- 它不是只对“当前这份材料”才成立的问题

典型例子：

- `人民币汇率市场化改革都经历了哪些重要步骤？`
- `不良资产投资与股权投资相比有哪些主要差异？`
- `How do transcriptome analysis and the identification of disease-specific proteins differ in addressing the molecular mechanisms of rheumatoid arthritis?`
- `what is the name of the first french movie`

### 3.3 负样本：`context-dependent`

如果一个 query 满足下面条件，则判为不通过：

- 脱离原始 document 后失去明确指向
- 问题中的对象、比较对象、表项、图项或指代词只能依赖当前上下文解释
- 问题更像“读取这份给定材料”，而不是“客观上独立成立的问题”

典型例子：

- `它们的远期结售汇签约情况怎样？`
- `文档1和文档2的主要不同点是什么？`
- `这个表中哪一项更高？`
- `该公司在报告期内的这一项金额是多少？`
- `What is the main point of Table 1 in the given document?`

## 4. 目标口径

最终目标是：

- 每个数据集保留最多 `1000` 条 query
- 如果实际通过数少于 `1000`，则按实际数量保留

因此这一步的目标不是做一份“全量 query 二分类统计”，而是做：

- `数量受控`
- `覆盖尽可能均匀`
- `只保留上下文独立 query`

## 5. 为什么要先聚类，再让 LLM 判定

如果直接把候选 query 逐条送入 LLM，会有两个问题：

1. 成本高
2. 高频模板 query 会主导最终结果，覆盖不均

因此这里采用：

- 先在数据集内部聚类
- 再按 cluster 找通过样本

这一步的目的不是做聚类分析本身，而是：

- 让最终子集对 query 空间的覆盖更均匀
- 避免大量重复模板占位
- 用有限的 LLM 判断预算获取更好的多样性

## 6. 设计流程

### 6.1 输入

每个数据集的输入是：

- 上一阶段 query-routing filtering 产出的 `keep` 候选池

在当前实现中，推荐输入口径已经固定为：

- 通过 manifest 定位的 `keep_index.jsonl`

而不是旧实验阶段的：

- 直接手工指定 `kept.jsonl`

### 6.2 表征与聚类

对每个数据集的候选 query：

1. 生成 query embedding
2. 在该数据集内部做聚类
3. 聚类数上限设为 `K <= 1000`

这里的准确含义是：

- 最多 1000 个聚类

而不是：

- 强制得到恰好 1000 个非空 cluster

### 6.3 cluster 内部筛选

对每个 cluster：

1. 先取一组代表 query
2. 依次调用 LLM 做 `context-independent / context-dependent` 判定
3. 如果某个代表通过，则该 cluster 暂时停止，转到下一个 cluster
4. 如果该 cluster 的代表都不通过，则该 cluster 暂时不贡献样本

因此，这一步实际采用的是：

- `每个 cluster 至多先贡献 1 条通过 query`

### 6.4 结果汇总

处理完所有 cluster 后：

- 汇总所有通过 query
- 若总数超过 `1000`，按 cluster 顺序与配置上限截断
- 若总数不足 `1000`，则按实际通过数输出

## 7. cluster 代表选择原则

cluster 内部不能随意抽样。

建议优先选择：

1. 靠近 cluster centroid 的 query
2. 能覆盖簇内不同表述的 query
3. 避免重复模板连续占满前几个代表位的 query

因此每个 cluster 应维护一个有序候选列表，而不是只保留一个中心样本。

当前实现已经采用了：

- 每个 cluster 取 `top-m` 个代表
- 优先按中心接近度排序
- 再按顺序逐个尝试

## 8. LLM 在流程中的角色

LLM 在这一步只负责：

- 判定 query 是否 `context-independent`

LLM 不负责：

- 重新定义数据集边界
- 判断 query 属于哪个数据集
- 判断 query 的答案是否正确
- 用 document 或 title 帮 query 补语义

因此，给 LLM 的任务应该被严格限制为：

- 一个狭义、可验证的二分类判断

## 9. LLM 输入输出规范

### 9.1 API 调用方式

通过 OpenAI 兼容 API 调用模型。

当前实现支持：

- 环境变量
- 本地 `.env`
- 本地 `.env.local`
- YAML 显式配置

推荐环境变量命名：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

### 9.2 模型输出要求

模型必须输出：

- 严格 JSON

不应返回：

- 自由文本结论
- Markdown 包裹 JSON
- JSON 前后夹杂解释性文本

### 9.3 CoT 输出要求

本任务要求模型把思考过程显式输出为 JSON 的一个字段。

输出至少应包含：

1. `cot`
2. `pass`

推荐格式：

```json
{
  "cot": "该问题中的主语和比较对象都明确，不依赖文档编号、表格位置或上下文指代；即使不给原始材料，这仍然是一个成立的问题。",
  "pass": true,
  "confidence": 0.94,
  "context_dependency_type": "none"
}
```

## 10. 当前实现对应关系

当前代码入口：

- [context_independence.py](/home/cxu/mmrag2/src/mmrag/query_selection/context_independence.py)
- [run_query_context_independence_filter.py](/home/cxu/mmrag2/scripts/run_query_context_independence_filter.py)

当前实现已经落地了下面这些要点：

- 从 manifest 读取数据集任务
- 默认使用 `keep` 候选池
- 对 query 做清洗和可选去重
- 聚类数上限为 `K <= 1000`
- cluster 按大小降序访问
- 每个 cluster 逐个检查代表 query，直到出现一个通过样本
- 输出 `selection_index.jsonl`、`llm_judgments.jsonl`、`cluster_summary.json` 等中间结果

## 11. 当前产物与审查重点

每个数据集当前会输出：

- `run_config.json`
- `prompt_preview.json`
- `representative_plan.jsonl`
- `cluster_summary.json`
- `selected_queries.jsonl`
- `selection_index.jsonl`
- `llm_judgments.jsonl`
- `summary.json`

如果要人工审查，最值得优先看的文件是：

- `representative_plan.jsonl`
- `llm_judgments.jsonl`
- `selected_queries.jsonl`
- `selection_index.jsonl`
- `cluster_summary.json`

## 12. 当前状态总结

到目前为止，这条 pipeline 的定位已经清晰固定为：

- 它不是边界定义流程
- 它不是样本级边界筛选
- 它是 query-routing pipeline 的第二阶段
- 它只处理 query 是否具备上下文独立性

因此它在整体工程中的位置可以简写为：

1. 先做 query-routing 边界收缩
2. 再做 query context-independence filtering
3. 最终得到适合 routing evaluation 的 query 子集
