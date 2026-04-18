# 项目状态与下一步

## 1. 当前阶段总览

目前项目主线已经推进到：

1. 数据集盘点基本完成
2. 统一访问入口已经建立
3. 文本主导数据集的边界定义已形成第一版稳定结论
4. query-routing 第一阶段过滤方法已明确并完成多轮调整
5. query context-independence 第二阶段框架已落地
6. 视觉与图谱数据集已形成接入分层方案

## 2. 已完成的核心工作

### 2.1 数据侧

- 数据集盘点与完整性分级已完成
- 多模态数据集的本地组织方式已整理
- 统一访问接口已接通主要数据集

### 2.2 边界侧

- 已完成文本主导数据集的第一版边界审查
- 已完成表格相关数据集的边界可行性判断与边界审查
- 已明确 `wiki-based` 与 `vertical-domain` 的一级赛道口径

### 2.3 query 侧

- 已完成 query-routing 第一阶段方法设计与全量结果整理
- 已明确“可分”优先于“最典型”的方法口径
- 已搭建第二阶段 context-independence filtering 框架

### 2.4 视觉与图谱侧

- 已形成视觉数据集分层接入方案
- 已形成图谱数据集标准化方案
- 已明确 graph dump 问题目前属于交付形态讨论点

## 3. 当前主线框架

当前最稳定的整体框架是：

1. 数据集盘点与统一访问
2. 边界定义与边界审查
3. query-routing 第一阶段候选池收缩
4. query context-independence 第二阶段过滤
5. 视觉与图谱数据集按可用性分层纳入

## 4. 当前仍未完成的重点

### 4.1 query 第二阶段生产化增强

当前还缺：

- 长任务断点续跑
- 更细的成本统计
- 并发请求调度
- 更稳的异常恢复

### 4.2 数据准备侧

仍有一部分数据集处于：

- 未完全补齐
- 仍是 repo snapshot
- 需要进一步标准化

### 4.3 视觉与图谱侧

仍需继续明确：

- 哪些视觉集合要补轻量代理
- `chartqa` 的视觉层策略
- 图谱资源的 benchmark 最终交付形态

## 5. 当前优先级建议

建议当前优先级是：

1. 先把 query 第二阶段真实跑通
2. 再继续整理可直接进入主流程的视觉/表格数据集
3. 再推进需要代理层的视觉集
4. 最后再处理图谱 dump 与更重的交付形态问题

## 6. 当前建议查看哪些文档

建议优先看：

- [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)
- [BOUNDARY_REVIEW.md](/home/cxu/mmrag2/docs/BOUNDARY_REVIEW.md)
- [QUERY_FILTERING_METHOD.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_METHOD.md)
- [QUERY_CONTEXT_INDEPENDENT_FILTERING.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md)
- [VISUAL_AND_GRAPH_BOUNDARY_PLAN.md](/home/cxu/mmrag2/docs/VISUAL_AND_GRAPH_BOUNDARY_PLAN.md)

## 7. 当前结论

项目现在已经从“方法探索期”进入“主流程固化期”。

最大的变化不是又新增了多少单点分析，而是：

- 主线已经相对清晰
- 文档口径已经可以统一
- 后续工作可以围绕少数几份主文档持续推进
