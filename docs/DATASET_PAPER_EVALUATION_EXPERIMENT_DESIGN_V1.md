# mmRAG 数据集论文导向评测实验设计（V1）

## 1. 文档目标

本方案面向“数据集论文”而非“单一模型 SOTA”，目标是系统回答三类问题：

1. 当前数据集资产是否已经具备可复现、可路由、可比较的评测基础。
2. 两阶段 query 筛选（query-routing + context-independence）是否真实提升了路由评测价值。
3. 在跨域混合、跨模态混合场景下，benchmark 是否能稳定揭示路由器能力差异与失败模式。

本总纲聚焦“做什么与为什么”，具体可执行方法见：

- [DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md](/home/cxu/mmrag2/docs/DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md)

---

## 2. 当前项目资产快照（作为实验输入口径）

以当前正式产物为准：

- 第一阶段输入清单：`outputs/query_routing_filtering_complete_current/indices/manifest.json`
- 第二阶段正式输出：`outputs/query_context_independent_filtering_formal_complete_current`
- 当前正式覆盖：17 个数据集（文本/表格 11，图表/视觉 6）
- 第二阶段总体规模（已跑结果）：
  - `candidate_count = 448,974`
  - `cluster_count = 12,010`
  - `selected_count = 9,435`
  - `judgment_count = 19,924`

用于论文主实验的数据集集合（17）：

- 文本/表格：`barexam_qa`, `bioasq`, `dochop_qa`, `housing_qa`, `natural_questions`, `omnieval`, `open_australian_legal_qa`, `scidqa`, `scifact`, `scirgen_geo`, `wikitablequestions`
- 图表/视觉：`chartqa`, `docvqa`, `finragbench_v`, `mrag_bench`, `scigraphqa`, `spiqa`

---

## 3. 论文主问题（RQ）与主张（Claim）

### 3.1 RQ

1. RQ1：两阶段 query 筛选是否提升了 query-only 路由可分性？
2. RQ2：这种提升是否在跨域混合输入下依旧成立？
3. RQ3：这种提升是否在跨模态混合输入下依旧成立？
4. RQ4：数据集是否能支持“路由准确率 + 校准/拒答能力”的联合评估？

### 3.2 目标主张

1. Claim-A：`query-routing -> context-independence` 形成的子集显著提升 routeability。
2. Claim-B：跨域混合会暴露单域评测看不到的混淆模式。
3. Claim-C：跨模态混合会显著改变错误分布（尤其 table/chart/document-image 相邻模态）。
4. Claim-D：该 benchmark 可稳定评估路由器在“准确率-覆盖率-校准”三角下的取舍。

---

## 4. 总体实验架构（模块化）

分为 12 个评测模块，避免“只看最终准确率”：

1. M0 数据与可复现性评测
2. M1 边界与可分性评测（阶段 0/1）
3. M2 第一阶段 query-routing 评测
4. M3 第二阶段 context-independence 评测
5. M4 路由主任务评测（单域/标准集）
6. M5 跨域混合评测（核心创新一）
7. M6 跨模态混合评测（核心创新二）
8. M7 跨域+跨模态联合压力测试（核心创新三）
9. M8 检索器横向评测（RAG 子系统）
10. M9 生成器横向评测（RAG 子系统）
11. M10 端到端 RAG 系统矩阵评测
12. M11 自适应 RAG 路由与评测方法调研

---

## 5. 模块详细设计

## 5.1 M0 数据与可复现性评测

评测对象：

- 17 个正式数据集的 `selected_queries.jsonl`、路由 spec、reader 重建链路。

方法：

1. 检查 query 与 document 的可回溯一致性（record_id / provenance）。
2. 检查文档池重建覆盖率（参考 cross-dataset relevance 的 pool 重建路径）。
3. 检查每集输入输出资产完整性（run_config、summary、index）。

指标：

- `Traceability Coverage`：可回溯样本占比。
- `Reader Reconstruction Success`：可成功重建 boundary rows 比例。
- `Usable Document Ratio`：重建后可用文档比例。

---

## 5.2 M1 边界与可分性评测（阶段0/1基础）

评测对象：

- `query_routing_spec.yaml` 中的 positive/negative groups 与 role 阈值。

方法：

1. 利用已产出的 `keep/review/drop`，统计边界规则命中分布。
2. 分析 query-only 视图下各数据集间侵入情况（相邻数据集误吸附）。
3. 结合已有 `summary.json` 的 group 命中、hard rule 命中、score 分布做一致性检验。

指标：

- `Decision Ratio`（keep/review/drop）
- `Positive/Negative Group Balance`
- `Boundary Intrusion Rate`：被相邻边界高频触发的 query 比例
- `Score Separation`：keep vs drop 的 score 分离度

---

## 5.3 M2 第一阶段 query-routing 评测

评测对象：

- 第一阶段 `keep` 候选池及其规则决策依据。

方法：

1. 用统一路由器在 `all` 与 `keep` 上分别评测 route accuracy，比较可分性增益。
2. 对 `review` 集做误差分解（语义不足、模态不明确、跨域侵入）。
3. 比较不同组别（wiki/legal/science/finance/pdf_multimodal）的过滤强度差异。

指标：

- `Routeability Gain (RG)` = Acc(`keep`) - Acc(`all`)
- `Keep Purity`：keep 中正确可路由比例
- `Review Ambiguity Rate`：review 中高不确定样本占比
- `Filtering Efficiency`：单位被删样本带来的准确率提升

---

## 5.4 M3 第二阶段 context-independence 评测

评测对象：

- 第二阶段 cluster 选择与 LLM 判定日志。

方法：

1. 统计每集 `selected/cluster`、`judgment/selected`，衡量筛选效率。
2. 分析 `context_dependency_type` 分布，提炼上下文依赖主因（指代、表图引用、局部章节依赖）。
3. 比较阶段 1 `keep` 与阶段 2 `selected` 在路由任务上的准确率与校准变化。

指标：

- `Context-Independent Yield (CIY)` = selected_count / cluster_count
- `Judgment Cost per Selected` = judgment_count / selected_count
- `Dependency Composition`（各依赖类型占比）
- `Post-CI Route Gain` = Acc(`selected`) - Acc(`keep`)

---

## 5.5 M4 路由主任务评测（标准集）

评测对象：

- 基于 `selected_queries` 的标准路由集。

比较对象（至少 4 类）：

1. Rule Router（基于现有 spec 规则）
2. Embedding Router（query 向量到数据集原型）
3. LLM Zero-shot Router
4. Hierarchical Router（group -> domain -> dataset）

核心指标：

- `Top-1 Accuracy`（dataset级）
- `Macro-F1`（应对类别不平衡）
- `Group Accuracy` / `Domain Accuracy`
- `ECE`、`Brier Score`（概率校准）
- `Risk-Coverage Curve`（带拒答阈值）

---

## 5.6 M5 跨域混合评测（创新重点）

目标：

- 评估路由器在“同域 + 邻域 + 远域”混合输入时的鲁棒性，而非只看单域。

构造方式：

1. 建立分层 pair：`same_domain`、`same_group`、`cross_group`（可复用当前 cross-dataset 分组口径）。
2. 构造 4 档混合难度：
   - D1：单域纯净
   - D2：同组邻域混合
   - D3：跨组混合
   - D4：跨组+词面干扰（hard negatives）
3. 每档固定采样预算，保证可比较性。

指标：

- `Cross-Domain Confusion Rate (CDCR)`
- `Near-vs-Far Gap`（邻域与远域误路由差）
- `Mixed Robustness Drop (MRD-Dk)` = Acc(D1) - Acc(Dk)
- `Cross-Domain ECE`（混合场景校准误差）

---

## 5.7 M6 跨模态混合评测（创新重点）

目标：

- 评估路由器在 text/table/chart/doc-image 混合时是否仍能做对“模态优先路由”。

构造方式：

1. 按 query 的模态线索标注 `text/table/chart/document/visual-mixed`。
2. 构造 3 类混合集：
   - Mx-1：文本+表格混合
   - Mx-2：表格+图表+文档图像混合
   - Mx-3：跨域跨模态混合（例如 finance-chart vs open-table）
3. 对视觉组额外报告 strict 与 relaxed 两套口径（与当前严格第二阶段保持一致）。

指标：

- `Modality-Aware Route Accuracy`
- `Cross-Modal Confusion Rate (CMCR)`
- `Modality Conflict Error`（query 模态线索与目标数据集主模态冲突）
- `Strict-vs-Relaxed Delta`

---

## 5.8 M7 跨域+跨模态联合压力测试

目标：

- 直接验证最困难真实场景：域和模态同时混淆。

设计：

1. 选取高混淆 pair（由 M5/M6 中错误热点与 cross-dataset 结果共同确定）。
2. 构造联合 stress set（每个 pair 同时包含语义干扰与模态干扰）。
3. 评估拒答机制是否能降低高风险误路由。

指标：

- `Joint Stress Accuracy`
- `High-Risk Misroute Rate`
- `Selective Risk @ Coverage`

---

## 5.9 M8 检索器横向评测

目标：

- 验证 benchmark 对不同检索范式（sparse/dense/hybrid/late-interaction）的区分能力。

评测对象：

- BM25、Dense、Hybrid、Rerank、可选 ColBERTv2。

指标：

- `Recall@k`
- `nDCG@10`
- `MRR@10`
- `Evidence Coverage`
- `Latency/Index Cost`

---

## 5.10 M9 生成器横向评测

目标：

- 在固定上下文条件下比较不同生成器的答案质量与事实一致性。

评测对象：

- 本地开源生成器与 API 生成器（按资源可用性）。

指标：

- `EM/F1/ROUGE-L`（可用时）
- `LLM-Judge Correctness`
- `Faithfulness`
- `Answer Relevance`

---

## 5.11 M10 端到端 RAG 系统矩阵评测

目标：

- 比较不同“检索器 x 生成器”组合在效果与成本上的 trade-off。

评测对象：

- Sparse-RAG、Dense-RAG、Hybrid-RAG、Rerank-RAG。

指标：

- `Answer Correctness`
- `Faithfulness`
- `Cost/query`
- `Quality-Cost Frontier`

---

## 5.12 M11 自适应 RAG 路由与评测方法调研

目标：

- 评估 query routing 在“选择数据集”和“选择 RAG pipeline”两层是否都能带来收益。
- 调研现有评测方法在 mmRAG 路由数据集上的一致性与稳定性。

评测对象：

- Query-only router、query+retrieval-signal router、cost-aware router。
- 分类指标、校准指标、LLM-judge、RAGAS/ARES/triad 风格指标映射。

指标：

- `Budgeted Utility`
- `Quality under Budget`
- `Evaluator-Human Correlation`
- `Evaluator Stability`

---

## 6. 论文中要报告的消融实验（必须项）

1. 去掉第一阶段，只做第二阶段。
2. 只做第一阶段，不做第二阶段。
3. 不做两阶段，直接全量 query。
4. 不做层级路由，改为平面 17 类直分。
5. 去掉跨域混合集，只看单域（作为反证）。
6. 去掉跨模态混合集，只看单模态（作为反证）。
7. 固定单一检索器，不做检索器横向对比。
8. 固定单一生成器，不做生成器横向对比。
9. 去掉自适应 pipeline 路由，只保留静态 pipeline。

通过消融证明：改进来自数据与任务设计，而不是偶然的模型配置。

---

## 7. 统计显著性与报告规范

1. 所有核心比例指标报告 95% CI（Wilson 或 Bootstrap）。
2. 模型对比使用 paired test（如 McNemar）报告显著性。
3. 多随机种子报告 `mean ± std`。
4. 统一报告 micro + macro 两套结果，避免类别不平衡误导。

---

## 8. 论文图表建议（可直接映射到章节）

1. 图1：整体流程图（阶段0/1/2 + 路由主评测 + 混合评测）
2. 表1：17 数据集统计与模态/域分布
3. 表2：M2/M3 关键指标（RG、CIY、cost）
4. 表3：主任务路由结果（accuracy/F1/ECE）
5. 图2：跨域混合难度曲线（MRD）
6. 图3：跨模态混淆矩阵
7. 表4：检索器横向评测结果
8. 表5：生成器横向评测结果
9. 表6：端到端 RAG 质量-成本前沿
10. 表7：联合压力测试与拒答收益
11. 表8：评测方法与人工一致性对比

---

## 9. 执行顺序（建议）

1. 先完成 M0-M3，锁定“数据资产是否可作为论文基线”。
2. 再完成 M4-M7，完成路由创新主线。
3. 再完成 M8-M10，完成 RAG 子系统与端到端主线。
4. 最后完成 M11，补齐“自适应与评测方法调研”证据链。

---

## 10. 本方案的创新点总结（用于论文贡献段）

1. 提出并验证“query-only 两阶段筛选”作为路由评测数据构建范式。
2. 把跨域混合从“随机拼接”升级为“同域/同组/跨组分层压力测试”。
3. 把跨模态混合纳入标准评测轴，并与 strict/relaxed 口径联动分析。
4. 将“准确率 + 校准 + 拒答风险”统一到同一套路由评测框架中。
5. 将“路由层评测 + 检索器评测 + 生成器评测 + 端到端评测”统一到同一数据资产口径下。
6. 引入“评测方法本身”的一致性调研，提升论文方法学说服力。

---

## 11. 与方法手册映射

本总纲对应的方法细化文档：

- [DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md](/home/cxu/mmrag2/docs/DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md)

建议联动方式：

1. 在总纲里先锁定实验目标与优先级。
2. 在方法手册里确定每个实验的模型池、指标、算法流程和产物格式。
3. 以方法手册为执行标准，以总纲为论文结构主线。

---

## 12. 当前实验入口状态

截至当前版本，`M0-M11` 对应的 `E0-E12` 已全部落地独立启动入口。

入口组织：

1. 每个实验独立目录：`experiments/paper_eval_v1/<E*_name>/`
2. 每个实验目录包含：`config.yaml`、`run.sh`、`README.md`
3. 统一执行器：`scripts/paper_eval_v1/run_experiment.py`
4. 批量 smoke 校验：`scripts/paper_eval_v1/smoke_test_all.sh`

建议执行方式：

1. 先运行批量 smoke，确认本地环境可用。
2. 再逐实验运行并调整 `sample_per_source/max_sources`。
3. 最后关闭 `dry_run` 并扩大样本规模进入正式评测。
