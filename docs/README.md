# mmRAG2 文档总览

本目录是论文配套仓库的主文档区。整理后的阅读原则是：

1. 根目录 `README.md` 面向论文读者和 artifact reviewer。
2. 本文档负责解释 `docs/` 中哪些文档是主线、哪些是实验专题、哪些是历史证据。
3. 阶段性长文档不再作为第一入口，但保留为可复核证据链。

## 推荐阅读路径

| 读者目标 | 建议顺序 |
|---|---|
| 快速理解论文仓库 | `../README.md` -> `REPRODUCIBILITY.md` -> `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` |
| 复现实验 | `REPRODUCIBILITY.md` -> `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` -> `../experiments/paper_eval_v1/README.md` |
| 理解数据构建 | `DATASET_INVENTORY.md` -> `BOUNDARY_METHOD_AND_WORKFLOW.md` -> `QUERY_FILTERING_METHOD.md` -> `QUERY_CONTEXT_INDEPENDENT_FILTERING.md` |
| 写论文方法章节 | `DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md` -> `DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md` -> `CROSS_DATASET_RELEVANCE_FINAL_REPORT_2026-04-18.md` |
| 写论文实验章节 | `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` -> `OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md` -> `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` |
| 准备公开 release | `REPOSITORY_AUDIT_2026-05-14.md` -> `PROJECT_STATUS.md` -> `REPRODUCIBILITY.md` |

## 当前主线文档

| 文档 | 定位 | 状态 |
|---|---|---|
| `PROJECT_STATUS.md` | 当前项目状态、完成项、release 前剩余事项 | 主入口 |
| `REPOSITORY_AUDIT_2026-05-14.md` | 本地文件结构、数据/输出体量、git 状态与发布检查 | 主入口 |
| `REPRODUCIBILITY.md` | 环境、数据、实验与输出复现说明 | 主入口 |
| `DATASET_INVENTORY.md` | 数据集盘点、可用性分级、统一访问说明 | 主线 |
| `BOUNDARY_METHOD_AND_WORKFLOW.md` | 内容边界定义与工程流程 | 主线 |
| `BOUNDARY_REVIEW.md` | 当前边界审查结论 | 主线 |
| `QUERY_FILTERING_METHOD.md` | 第一阶段 query-routing filtering 方法 | 主线 |
| `QUERY_CONTEXT_INDEPENDENT_FILTERING.md` | 第二阶段 query context-independence filtering 方法与实现 | 主线 |
| `VISUAL_AND_GRAPH_BOUNDARY_PLAN.md` | 视觉和图谱数据集接入策略 | 主线 |

## 论文实验文档

| 文档 | 作用 |
|---|---|
| `DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md` | 论文实验设计总纲，说明 RQ、claim、模块划分 |
| `DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md` | 实验方法手册，说明模型、指标、运行协议 |
| `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` | 当前结果综合说明，适合作为实验章节素材 |
| `OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md` | 开放候选路由实验设计与结果 |
| `OPEN_ROUTER_BGE_SMALL_V2_PLAN.md` | BGE-small open-router V2 训练计划、脚本和消融结果 |
| `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` | RAG V2 文本实验执行说明 |
| `prompts/RAG_V2_FORCE_ANSWER_PROMPT.md` | RAG V2 强制回答提示词 |

## 支撑性研究文档

| 文档 | 什么时候看 |
|---|---|
| `CROSS_DATASET_RELEVANCE_METHOD.md` | 需要解释跨数据集相关性存在性实验方法时 |
| `CROSS_DATASET_RELEVANCE_FINAL_REPORT_2026-04-18.md` | 需要引用“为什么暂不做跨数据集标注”的最终判断时 |
| `CROSS_DATASET_RELEVANCE_DECISION_2026-04-18.md` | 需要更短的决策说明时 |
| `CROSS_DATASET_RELEVANCE_PROBE_NOTE_2026-04-18.md` | 需要查看早期 probe 限制和观察时 |
| `QUERY_CONTEXT_INDEPENDENCE_FULL_REPORT_2026-04-17.md` | 需要查第二阶段正式运行的详细过程和分数据集结果时 |
| `QUERY_CONTEXT_INDEPENDENCE_BRIEF_2026-04-17.md` | 需要短版第二阶段结论时 |
| `QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_2026-04-18.md` | 需要人工抽样审查证据时 |
| `QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_SUMMARY_2026-04-18.svg` | 需要抽样审查可视化时 |
| `VISUAL_DATASET_FORMAL_RUN_STATUS_2026-04-16.md` | 需要追踪视觉数据集早期正式运行状态时 |

## 工程数据文档

| 文档 | 当前定位 |
|---|---|
| `ENGINEERING_FILTERED_DATASET.md` | 工程化规范化数据集说明，作为下游导出参考 |
| `FILTERED_UNIFIED_DATASET.md` | 筛选后统一 query 数据集说明，作为数据 schema 参考 |
| `../README_data_prep.md` | 数据注册表、下载、审计和本地访问入口 |

## 已合并或降级的旧文档

早期探索文档已经集中到 `../docs_archive/2026-04-consolidation/`。当前 `docs/` 中保留的 dated 文档主要有两个用途：

1. 作为论文写作的可追溯证据。
2. 在结果或方法需要复核时提供更细粒度记录。

阅读时优先使用上面的“当前主线文档”和“论文实验文档”。如果主线文档与 dated 文档表述不一致，以主线文档和当前代码/配置为准。

## 文档维护约定

1. 新读者入口只放在 `../README.md` 和本文档中。
2. 新实验如果会进入论文正文，需要补一份执行说明或结果综合，并在本文档登记。
3. 纯临时记录应进入 `docs_archive/`，不要继续堆在 `docs/` 根目录。
4. 所有面向公开仓库的链接尽量使用相对路径，不使用本机绝对路径。
5. 涉及 API、模型版本、输出路径的文档要和当前 `configs/`、`experiments/`、`scripts/` 保持一致。
