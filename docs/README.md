# mmRAG2 Docs

## 1. 目录说明

当前顶层 `docs/` 的“主线文档”保留 8 份，分别覆盖：

1. 文档导航
2. 数据集盘点与访问
3. 边界方法与工程流程
4. 当前边界审查结果
5. Query 收缩第一阶段方法
6. Query 上下文独立性第二阶段
7. 视觉与图谱数据集方案
8. 当前项目状态与下一步

除此以外，`docs/` 中也保留“评测与实验专题文档”，用于论文实验设计与结果沉淀。

历史版本、实验稿和临时拆分文档主要归档到：

- `/home/cxu/mmrag2/docs_archive/2026-04-consolidation`

## 2. 推荐阅读顺序

建议按这个顺序理解当前主线：

1. [PROJECT_STATUS.md](/home/cxu/mmrag2/docs/PROJECT_STATUS.md)
2. [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)
3. [BOUNDARY_METHOD_AND_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_METHOD_AND_WORKFLOW.md)
4. [BOUNDARY_REVIEW.md](/home/cxu/mmrag2/docs/BOUNDARY_REVIEW.md)
5. [QUERY_FILTERING_METHOD.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_METHOD.md)
6. [QUERY_CONTEXT_INDEPENDENT_FILTERING.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md)
7. [VISUAL_AND_GRAPH_BOUNDARY_PLAN.md](/home/cxu/mmrag2/docs/VISUAL_AND_GRAPH_BOUNDARY_PLAN.md)

如果进入论文实验阶段，建议在主线阅读后继续看：

8. [DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md](/home/cxu/mmrag2/docs/DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md)
9. [DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md](/home/cxu/mmrag2/docs/DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md)

## 3. 每份文档回答什么问题

### [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)

回答：

- 现在有哪些数据集
- 各自是什么模态
- 数据是否完整
- 本地怎么访问

### [BOUNDARY_METHOD_AND_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_METHOD_AND_WORKFLOW.md)

回答：

- 边界定义是什么
- 工程上怎么做 first-pass
- 如何从观察、抽样、聚类走到边界归纳

### [BOUNDARY_REVIEW.md](/home/cxu/mmrag2/docs/BOUNDARY_REVIEW.md)

回答：

- 当前已分析数据集怎么划边界
- wiki-based 和 vertical-domain 如何区分
- 表格相关集合之间如何尽量不重叠

### [QUERY_FILTERING_METHOD.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_METHOD.md)

回答：

- query-routing 第一阶段怎么做
- keep/review/drop 的核心标准是什么
- 为什么目标是“可分”而不是“最典型”

### [QUERY_CONTEXT_INDEPENDENT_FILTERING.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md)

回答：

- query-routing 第二阶段怎么做
- 为什么只看 query
- 当前实现和 `.env` 配置是什么

### [VISUAL_AND_GRAPH_BOUNDARY_PLAN.md](/home/cxu/mmrag2/docs/VISUAL_AND_GRAPH_BOUNDARY_PLAN.md)

回答：

- 视觉和图谱数据集现阶段怎么进入主流程
- 哪些能直接跑
- 哪些要轻量代理
- 哪些要等更重的模态层

### [PROJECT_STATUS.md](/home/cxu/mmrag2/docs/PROJECT_STATUS.md)

回答：

- 项目推进到哪里了
- 已完成什么
- 下一步优先做什么

## 4. 当前主线框架

现在的整体主线可以统一理解为：

1. 数据集盘点与统一访问
2. 边界定义与边界审查
3. query-routing 第一阶段候选池收缩
4. query context-independence 第二阶段过滤
5. 视觉与图谱数据集按可用性分层纳入
