# 项目状态与发布前事项

## 1. 当前阶段总览

截至 `2026-05-14`，mmRAG2 已从“方法探索和数据准备”进入“论文配套仓库整理与发布准备”阶段。

当前已经形成相对完整的闭环：

1. 数据注册表和本地统一访问入口已经建立。
2. 内容边界方法、第一阶段 query-routing filtering、第二阶段 context-independence filtering 已形成稳定文档口径。
3. 正式二阶段 query 子集已经落盘，并支撑论文主实验。
4. V1 论文实验 E0-E12 已形成结果综合。
5. 开放候选路由 E17-E20 与 BGE-small V2 open-router 已补充到结果叙事中。
6. RAG V2 文本实验已有分片执行入口和本地输出。
7. README、复现说明、文档索引和本地仓库审计已整理为论文 artifact 入口。

## 2. 已完成的核心工作

### 2.1 数据与边界

- `configs/datasets.yaml` 已登记 24 个候选数据集。
- `data/processed/boundaries/` 已保留 29 份边界/路由 YAML spec。
- `docs/DATASET_INVENTORY.md`、`docs/BOUNDARY_METHOD_AND_WORKFLOW.md`、`docs/BOUNDARY_REVIEW.md` 已形成主线说明。

### 2.2 Query 筛选

- 第一阶段 query-routing filtering 方法已明确：目标是筛出 `query-only routeable` 样本，而不是只保留最模板化样本。
- 第二阶段 context-independence filtering 已落地：通过聚类和 LLM 判断保留脱离原始上下文仍成立的 query。
- 当前正式输出位于 `outputs/query_context_independent_filtering_formal_complete_current/`。
- 当前正式输出规模：17 个 source、448,974 个候选 query、12,010 个 cluster、9,435 个 selected query、19,924 条 LLM judgment。

### 2.3 论文实验

- V1 主实验 E0-E12 已有统一入口、配置和本地结果。
- 结果综合文档已整理为 `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`。
- 开放式路由实验 E17-E20 已补充，并包含 BGE-small bi-encoder 和 V2 profile-aware 结果。
- RAG V2 文本实验已拆分为四路 shard，执行说明已更新。

### 2.4 文档和 artifact 入口

- 根目录 `README.md` 已改写为论文配套仓库首页。
- `docs/README.md` 已改为文档总导航。
- `docs/REPRODUCIBILITY.md` 已补充环境、数据、实验和输出复现步骤。
- `docs/REPOSITORY_AUDIT_2026-05-14.md` 已记录本地文件结构、数据体量、输出目录和发布检查项。

## 3. 当前最重要的结果口径

论文写作时建议优先引用以下主线：

1. 两阶段筛选提升 query-only 路由可分性。
2. `tfidf_svm` 在多个路由设置下是稳定强基线。
3. 风险-覆盖曲线支持可控路由叙事。
4. 跨域/跨模态混合会暴露传统单域评测看不到的退化和错误模式。
5. RAG 端到端效果明显受检索器、文档可用率和严格词面指标限制。
6. LLM-as-Judge 结果说明 EM/F1 会低估部分语义正确回答。
7. 开放候选路由仍难，但 profile-aware bi-encoder 是当前最有价值的开放路由方向。

## 4. 发布前仍需处理

### 4.1 必须处理

1. 在 `README.md` 中补最终论文 BibTeX。
2. 添加或确认根目录代码 `LICENSE`。
3. 确认哪些 `outputs/` 摘要需要作为小型 artifact bundle 发布。
4. 确认所有正式结果是否需要重跑多 seed 或冻结模型版本。
5. 检查公开仓库中不包含 `.env`、API token、gated raw data、临时日志、checkpoint 或不应发布的二进制。

### 4.2 建议处理

1. 将最终论文表格对应的 summary JSON 单独复制到一个小型、可追溯的 release 目录。
2. 对 `nju_thesis_template/` 做取舍：公开仓库可只保留与论文复现相关的 TeX/生成表格，或将其移出 artifact。
3. 对 `docs_archive/` 做最终清理：若公开仓库追求精简，可将 archive 移到单独 release 附件。
4. 在干净环境中跑一次 `sh scripts/paper_eval_v1/smoke_test_all.sh` 和 RAG V2 `--help`/小样本检查。

## 5. 当前推荐入口

新读者应从这些文件开始：

1. `README.md`
2. `docs/README.md`
3. `docs/REPRODUCIBILITY.md`
4. `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`
5. `docs/REPOSITORY_AUDIT_2026-05-14.md`

## 6. 一句话结论

项目主体已经具备论文配套仓库形态；剩余工作主要是 release hygiene、最终引用信息、许可证、数据许可边界和结果冻结，而不是重新设计主线方法。
