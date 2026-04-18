# 数据集边界定义与筛选文档导航

更新时间：`2026-03-21`

## 1. 拆分说明

原先这份文档主要聚焦“边界如何定义”。  
目前仓库里的流程已经扩展为两个连续阶段：

- 第一阶段：边界观察与人工定义
- 第二阶段：在边界确定后筛选满足约束的 `QAD`

为了避免“理论、观察、筛选 demo”混在一起，现已拆成独立入口。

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

### 边界筛选 Demo Pipeline

- [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)

适合回答：

- 边界确定后如何做低成本全量筛选
- 当前 `keep / review / drop` 判分逻辑是什么
- demo 版怎么运行、输出什么
- `housing` 和 `NQ` 的 demo 结果怎么看
- 当前 demo 的限制和下一步科研升级方向是什么

### 边界筛选科研协议

- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)

适合回答：

- 第一阶段筛选的词表怎么确定
- 分数字段权重、group weight 和阈值怎么定
- 为什么不需要对每个数据集都做完整标注
- `family-level calibration + dataset overlay` 应该怎么落地

## 3. 当前建议的使用方式

建议按下面顺序阅读：

1. 先看 [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md)，统一概念和判断口径
2. 再看 [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)，执行具体分析流程
3. 根据分析证据写出数据集的人工边界说明
4. 看 [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)，了解当前已落地的工程 demo
5. 再看 [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)，了解科研版参数校准与迁移流程
6. 结合实验结果查看当前示例产物：
   - [housing report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)
   - [natural_questions report](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/report.md)
   - [demo comparison report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/comparison_report.md)

## 4. 当前结论

当前这套文档体系的核心口径是：

- 边界不是 cluster，本质上是数据集功能范围的唯一说明
- 边界定义阶段的问题看 [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md) 和 [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)
- 边界筛选 demo 阶段的问题看 [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)
- 边界筛选科研版参数流程看 [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)
