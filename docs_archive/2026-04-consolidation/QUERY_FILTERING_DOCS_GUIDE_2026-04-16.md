# Query Filtering 文档导航（2026-04-16）

## 1. 这份导航的作用

当前项目里，和 query 筛选相关的文档已经不少，但它们分属不同阶段：

- 需求澄清
- query-routing 方法设计
- 上下文独立性设计
- 旧版样本级边界实验
- 当前实现说明

如果不先区分层次，很容易把“旧实验结果”“方法交付稿”“当前代码实现”混在一起看。

这份文档的作用就是：

- 说明每篇文档分别回答什么问题
- 给出建议阅读顺序
- 明确哪些文档属于当前主线，哪些属于历史参考

## 2. 建议阅读顺序

如果目的是理解“现在这条 query 筛选 pipeline 到底是什么”，建议按这个顺序看：

1. [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)
2. [QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md)
3. [QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md)
4. [QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md)

## 3. 当前主线文档

### 3.1 需求层

- [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)

这篇文档回答的是：

- 为什么要把“数据集边界定义”和“query 路由子集筛选”拆开
- 为什么 `keep` 的目标是 `separable-for-routing`
- 为什么不能再用整条样本信息去替 query 补证

如果要确认项目目标口径，这篇是第一优先级。

### 3.2 方法层

- [QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md)

这篇文档回答的是：

- 第一阶段 query-routing 过滤方法是什么
- `wiki-based` 和 `vertical-domain` 的 keep/review/drop 逻辑怎么区分
- role-aware 的 query 过滤是如何设计的

它对应的是：

- query-routing 的第一阶段收缩方法

### 3.3 第二阶段设计层

- [QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md)

这篇文档回答的是：

- 为什么第一阶段之后还要再做上下文独立性筛选
- 为什么输入只看 query
- 为什么采用“先聚类，再让 LLM 找通过样本”的流程

它对应的是：

- query-routing 的第二阶段设计

### 3.4 当前实现层

- [QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md)

这篇文档回答的是：

- 当前代码已经实现了什么
- 输入输出文件分别在哪里
- `.env` 如何加载
- 已经 smoke-test 到什么程度

如果你是要“直接运行现在的程序”，这一篇最实用。

## 4. 仍有价值，但属于历史参考的文档

下面这些文档依然有价值，但要带着口径意识看。

### 4.1 旧版样本级边界实验

- [QUERY_BOUNDARY_FILTER_TEST_CONFIG_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_BOUNDARY_FILTER_TEST_CONFIG_2026-04-11.md)
- [QUERY_BOUNDARY_FILTER_TEST_RESULTS_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_BOUNDARY_FILTER_TEST_RESULTS_2026-04-11.md)

这些文档记录的是：

- 第一版样本级边界筛选实验

它们不是：

- 当前最终的 `query-only routing subset` 配置

所以它们更适合作为：

- 方法演化背景
- 旧实验对照

### 4.2 第一阶段 query-routing 结果文档

- [QUERY_ROUTING_FILTER_ADJUSTMENT_V2_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_ADJUSTMENT_V2_2026-04-11.md)
- [QUERY_ROUTING_FILTER_FULL_RESULTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_FULL_RESULTS_V1_2026-04-11.md)

这些文档记录的是：

- 第一阶段 query-routing 边界收缩的调整和结果

它们和当前第二阶段是衔接关系，但不是同一层任务。

## 5. 当前推荐的整体理解框架

到目前为止，query 相关主线应该被理解为三层：

1. `边界定义`
   解决“每个数据集代表什么、如何与其他数据集不重叠”
2. `query-routing 第一阶段过滤`
   解决“哪些 query 已经足够暴露路由去向”
3. `query context-independence 第二阶段过滤`
   解决“哪些 query 脱离原文后仍然成立，适合进入最终评测”

如果把这三层混在一起，最容易出现的误读就是：

- 把样本级边界实验误当成最终 query 子集
- 把边界定义误当成数据集裁剪
- 把第二阶段上下文独立性筛选误当成重新定义边界

## 6. 当前建议

后续凡是讨论“现在的 query 筛选 pipeline 是什么”，建议默认引用下面四篇：

- [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)
- [QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md)
- [QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md)
- [QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_IMPLEMENTATION_NOTES_2026-04-11.md)

这四篇已经足够覆盖：

- 目标
- 方法
- 第二阶段设计
- 当前实现
