# 数据集边界定义文档导航

更新时间：`2026-03-20`

## 1. 拆分说明

原先这份文档同时承担了两类职责：

- 解释为什么这样做
- 说明工程上具体怎么做

为了把“理论”和“实践”拆开，现已重构为两份独立文档。

## 2. 文档入口

### 指导思想与方法论大纲

- [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md)

适合回答：

- 为什么边界不是 cluster 本身
- 为什么每个数据集最终只有一个功能边界
- 为什么语义社群只是辅助证据
- 为什么要坚持“证据优先、人工裁决”

### 工程流程与实践方法

- [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)

适合回答：

- 第一阶段怎么观察数据
- stopwords 和噪声词怎么处理
- 词频分桶和均匀抽样怎么做
- embedding、聚类、可视化怎么跑
- 如何把语义社群归纳成唯一的功能边界

## 3. 当前建议的使用方式

建议按下面顺序阅读：

1. 先看 [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md)，统一概念和判断口径
2. 再看 [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)，执行具体分析流程
3. 最后结合实验结果进行人工归纳：
   - [housing report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)
   - [natural_questions report](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/report.md)

## 4. 当前结论

当前这套文档体系的核心口径是：

- 边界不是 cluster，本质上是数据集功能范围的唯一说明
- 理论问题看 [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md)
- 实践问题看 [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)
