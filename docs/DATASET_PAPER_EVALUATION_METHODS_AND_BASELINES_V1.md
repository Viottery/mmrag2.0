# mmRAG 数据集论文评测方法手册（V1）

## 1. 文档定位

这份文档是 [DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md](/home/cxu/mmrag2/docs/DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md) 的“可执行细化版”，重点回答：

1. 每个实验具体怎么做（方法、模型、指标、算法思路）。
2. 路由数据集上如何系统比较“现有评测方法/路由方法”。
3. 如何把评测扩展到 RAG 检索器、生成器、端到端系统。

---

## 2. 全局实验协议

## 2.1 数据口径

统一使用当前正式产物：

- 一阶段清单：`outputs/query_routing_filtering_complete_current/indices/manifest.json`
- 二阶段样本：`outputs/query_context_independent_filtering_formal_complete_current/*/selected_queries.jsonl`
- 辅助文档池重建：沿用 `cross_dataset/relevance.py` 的 reader + record_id 回溯路径

## 2.2 评测子集与划分

每个实验必须声明以下划分类型之一：

1. `in_domain_split`：同数据集内 train/dev/test（建议 70/15/15，按 `record_id` hash 稳定划分）。
2. `cross_domain_split`：按 group/domain 进行 train-test 断开。
3. `cross_modal_split`：按模态标签（text/table/chart/doc-image）进行 train-test 断开。
4. `mixed_stress_split`：混合压力集，不训练，只用于评测。

## 2.3 复现实验约束

1. 固定随机种子：`42/43/44` 三种子报告均值和方差。
2. 全部输出落盘：配置、样本索引、预测、指标、错误分析。
3. 同一实验只允许一个变量变化（其余固定）。

## 2.4 成本与效率口径

每个实验都记录：

- 平均时延（ms/query）
- 检索开销（index size、top-k、rerank cost）
- 推理开销（prompt tokens、completion tokens）
- 估计单 query 成本（USD/query 或 相对成本）

---

## 3. 指标体系（统一定义）

## 3.1 路由指标

- `Top1 Accuracy`
- `Macro-F1`
- `Group Accuracy`
- `Domain Accuracy`
- `ECE`（Expected Calibration Error）
- `Brier Score`
- `Risk@Coverage`（可拒答路由时）

## 3.2 检索指标

- `Recall@k`
- `Hit@k`
- `MRR@10`
- `nDCG@10`
- `Evidence Coverage`（对 gold supporting docs 的覆盖率）

## 3.3 生成指标

- 参考答案可用场景：`EM`、`Token-F1`、`ROUGE-L`
- 参考答案弱可用场景：LLM judge `Correctness`、`Helpfulness`
- 证据一致性：`Faithfulness/Groundedness`

## 3.4 端到端 RAG 指标

- `Answer Correctness`
- `Answer Relevance`
- `Faithfulness`
- `Citation Precision/Recall`（若有证据标注）
- `Utility`（正确率-成本联合指标）

---

## 4. 受评测对象与候选模型池

## 4.1 路由器（受评测模型/方法）

1. `RuleRouter`：基于 `query_routing_spec` 的规则路由。
2. `TFIDF+LinearSVM`
3. `TFIDF+LogReg`
4. `MiniLM/BGE Embedding + MLP/XGBoost`
5. `LLM Zero-shot Router`
6. `LLM Few-shot Router`
7. `Hierarchical Router`（group -> domain -> dataset）
8. `Cost-aware Router`（输出“低/中/高成本 pipeline”）

## 4.2 检索器（受评测模型/方法）

1. Sparse：`BM25`
2. Sparse+Rerank：`BM25 + Cross-Encoder`
3. Dense：`BGE` / `E5` / `Contriever`（按资源选择）
4. Late Interaction：`ColBERTv2`（资源允许时）
5. Hybrid：`BM25 + Dense (RRF)`
6. Multimodal Proxy：`analysis_view` 文本代理 + 可选视觉代理标签

## 4.3 生成器（受评测模型/方法）

1. 轻量本地：`7B~8B Instruct` 级模型
2. 中型本地：`14B~32B` 级模型（资源允许）
3. API 模型：统一走 OpenAI-compatible 接口（如已配置）

## 4.4 端到端 RAG 系统（受评测系统）

1. `Sparse-RAG`：BM25 -> Generator
2. `Dense-RAG`：Dense -> Generator
3. `Hybrid-RAG`：BM25+Dense/RRF -> Generator
4. `Rerank-RAG`：Retriever -> Reranker -> Generator
5. `Adaptive-RAG`：Router -> 选择以上 pipeline

---

## 5. 实验清单（详细设计）

## E0 数据资产与可复现性审计

目标：

- 先确认评测输入“可追溯、可重建、可复现”。

评测方法：

1. 对每个 `selected_queries.jsonl` 检查 `record_id` 唯一性和回溯可用性。
2. 用 manifest + spec reader 重建文档池，计算覆盖率。
3. 对 run 配置和产物完整性做结构校验。

评测模型：

- 规则校验器 + reader 重建链路（非 ML）。

指标：

- `Traceability Coverage`
- `Reader Reconstruction Success`
- `Document Usability Rate`

算法思路：

```text
for source in selected_sources:
  load selected_queries
  check unique(record_id)
  rebuild boundary rows by spec reader
  keep rows by record_id
  compute matched/usable/failed stats
aggregate and export audit_report
```

---

## E1 一阶段 query-routing 有效性评测

目标：

- 验证一阶段 keep/review/drop 是否真实提升 routeability。

受评测对象：

- 一阶段过滤策略本身。

评测方法：

1. 在同一套路由器下，比较 `all` vs `keep` 的路由指标。
2. 分析 `review` 错误类型（语义歧义/模态歧义/边界侵入）。

评测模型：

- `RuleRouter` + `TFIDF+LinearSVM`（最小基线）

指标：

- `Routeability Gain`
- `Keep Purity`
- `Review Ambiguity Rate`

算法思路：

```text
run router on ALL pool
run router on KEEP pool
delta = metric(KEEP) - metric(ALL)
for REVIEW samples:
  classify error taxonomy
report gains and error distribution
```

---

## E2 二阶段 context-independence 有效性评测

目标：

- 验证二阶段 selected 子集是否进一步提升 query-only 路由质量。

受评测对象：

- 二阶段 cluster+LLM 筛选策略。

评测方法：

1. 比较 `keep` 与 `selected` 的路由指标和校准指标。
2. 分析 `context_dependency_type` 分布与数据集差异。
3. 评估 `judgment_count / selected_count` 成本收益。

评测模型：

- 同 E1 路由器集（避免额外变量）。

指标：

- `Post-CI Route Gain`
- `Context-Independent Yield`
- `Judgment Cost per Selected`

---

## E3 路由基线总评测（核心）

目标：

- 系统比较现有路由方法在 mmRAG 路由数据集上的表现。

受评测模型/方法：

1. Rule Router
2. TFIDF+SVM
3. TFIDF+LogReg
4. Embedding+MLP
5. LLM Zero-shot
6. LLM Few-shot
7. Hierarchical Router

评测方法：

1. `in_domain_split`：常规性能比较。
2. `cross_domain_split`：跨域泛化。
3. `cross_modal_split`：跨模态泛化。

指标：

- `Top1 Accuracy`、`Macro-F1`、`ECE`、`Brier`
- `Group/Domain Confusion Matrix`
- `Latency`、`Cost/query`

算法思路：

```text
for router in router_pool:
  fit(train) if trainable
  predict(dev/test)
  collect prob/confidence
  compute accuracy/f1/ece/brier
  log cost and latency
rank by macro_f1 + calibration + cost
```

---

## E4 路由层级化与拒答策略评测

目标：

- 评估层级路由和拒答阈值是否能降低高风险误路由。

受评测方法：

1. 平面 17 类直分
2. 层级分解（group -> domain -> dataset）
3. 带拒答阈值的层级分解

指标：

- `Risk-Coverage Curve`
- `High-Risk Misroute Rate`
- `Abstention Utility`

算法思路：

```text
predict p(dataset|q)
if max_prob < tau: abstain
else output dataset
sweep tau in [0,1]
compute risk-coverage and utility
```

---

## E5 跨域混合路由评测（创新）

目标：

- 评估同域/邻域/跨组混合输入下的鲁棒性。

受评测对象：

- 全部路由器（E3）。

构造：

1. D1：单域纯净
2. D2：same_group 邻域混合
3. D3：cross_group 混合
4. D4：cross_group + lexical hard negatives

指标：

- `CDCR`
- `MRD-Dk`
- `Cross-Domain ECE`

算法思路：

```text
build mixed sets by control_label
for each difficulty Dk:
  evaluate all routers
compare drop from D1 to Dk
analyze confusion drift
```

---

## E6 跨模态混合路由评测（创新）

目标：

- 评估 text/table/chart/doc-image 混合条件下模态敏感性。

受评测对象：

- 全部路由器（E3）。

构造：

1. Mx-1：text + table
2. Mx-2：table + chart + doc-image
3. Mx-3：cross-domain + cross-modal

指标：

- `CMCR`
- `Modality Conflict Error`
- `Strict-vs-Relaxed Delta`

---

## E7 检索器横向评测（RAG 子系统）

目标：

- 比较不同 retriever 在 mmRAG 各域各模态上的证据覆盖能力。

受评测模型：

- BM25、Dense、Hybrid、ColBERTv2（可选）、BM25+Rerank。

评测方法：

1. 用 query -> top-k 文档检索。
2. 与可回溯 gold evidence 对齐（基于 provenance / linked docs）。
3. 统计整体与分组指标。

指标：

- `Recall@k`、`nDCG@10`、`MRR@10`
- `Evidence Coverage`
- `Latency`、`Index Cost`

---

## E8 生成器横向评测（RAG 子系统）

目标：

- 对比不同生成器在“同检索上下文”下的答案质量与事实一致性。

受评测模型：

- 本地开源生成器 + API 生成器（按可用性）。

评测方法：

1. 固定同一组上下文（oracle context 与 retrieved context 分开做）。
2. 比较生成质量与 groundedness。
3. 对长答与短答分任务汇总。

指标：

- `EM/F1/ROUGE-L`（可用时）
- `LLM-Judge Correctness`
- `Faithfulness`
- `Answer Relevance`

---

## E9 端到端 RAG 系统矩阵评测

目标：

- 评估“检索器 x 生成器”组合在真实任务上的表现与成本。

受评测系统：

1. Sparse-RAG
2. Dense-RAG
3. Hybrid-RAG
4. Rerank-RAG

评测方法：

1. 固定统一 prompt 与 top-k 设置。
2. 网格跑 `(retriever, generator)` 组合。
3. 同时报告效果和成本。

指标：

- `Answer Correctness`
- `Faithfulness`
- `Cost/query`
- `Quality-Cost Frontier`

算法思路：

```text
for retriever in R:
  retrieve top-k for each query
  for generator in G:
    generate answer
    score correctness/faithfulness
    record token+latency cost
build frontier and Pareto set
```

---

## E10 自适应 RAG 路由（系统级创新）

目标：

- 让路由器为每条 query 选择最合适的 RAG pipeline（而非只选数据集）。

受评测方法：

1. 固定策略（always sparse / always hybrid / always rerank）
2. Query-type router（query-only）
3. Query+retrieval-signal router（query + first-pass stats）
4. Cost-aware router（多目标优化）

指标：

- `End2End Quality`
- `Cost/query`
- `Quality under Budget`
- `Budgeted Utility`

算法思路：

```text
for q:
  compute routing features
  choose pipeline p in {sparse,dense,hybrid,rerank}
  run p to answer q
aggregate quality and cost
compare against static baselines
```

---

## E11 路由评测方法本身的调研与对比（evaluation-of-evaluators）

目标：

- 调研“现有评测方法”在我们路由数据集上的可靠性，而非只看其输出分数。

评测对象（评测器）：

1. 传统分类指标：Accuracy/Macro-F1
2. 校准指标：ECE/Brier
3. 成本敏感指标：Utility@Budget
4. LLM-as-a-judge 路由判定
5. RAG 评测框架指标（如 RAGAS/ARES/triad 风格）映射到路由场景

方法：

1. 构造人工标注子集（建议 500~1000 条），标注：
   - 正确路由目标
   - 可接受候选集合
   - 风险等级
2. 各评测器给出分数后，比较其与人工标注一致性。

指标：

- `Spearman/Pearson`（评测器分数 vs 人类评分）
- `Kendall τ`（排序一致性）
- `Evaluator Stability`（跨种子/跨域方差）
- `Evaluator Cost`

---

## E12 误差分析与可解释性评测

目标：

- 给论文提供“为什么失败”的可解释证据。

方法：

1. 按错误类型归档：
   - 语义近邻跨域误路由
   - 模态冲突误路由
   - 上下文依赖残留
   - 检索弱覆盖导致生成错误
2. 输出代表性案例库（每类 30~50 个）。

指标：

- `Error Taxonomy Coverage`
- `Top Failure Pattern Share`
- `Actionability Score`（是否能转化为规则/模型改进）

---

## 6. 推荐实验执行批次

1. Batch-A（先做）：E0, E1, E2, E3
2. Batch-B（创新核心）：E5, E6
3. Batch-C（RAG 子系统）：E7, E8, E9
4. Batch-D（系统级路由）：E10
5. Batch-E（方法调研与论文说服力）：E11, E12

---

## 7. 产物清单（建议目录）

建议输出根目录：`outputs/paper_eval_v1/`

固定结构：

1. `configs/`：每个实验的配置快照
2. `predictions/`：逐样本预测
3. `metrics/`：json + markdown 汇总
4. `analysis/`：错误分析、混淆矩阵、案例集
5. `figures/`：论文图表可直接复用

---

## 8. 与总纲文档的关系

1. 总纲（V1）回答“做哪些实验、为什么做”。
2. 本手册回答“具体怎么跑、比什么、怎么判”。
3. 论文撰写时，两份文档应一起引用，避免目标与方法脱节。

---

## 9. 现有方法调研落地方案（路由与RAG评测）

本节给出“调研现有方法在 mmRAG 路由数据集上的表现”的落地方式，重点不是复现全部论文细节，而是形成可比较基线。

## 9.1 路由方法族（Method Families）

纳入四类方法：

1. `Classifier-based Query Routing`
2. `LLM-based Router`
3. `Hierarchical/Tool Router`
4. `Cost-aware Adaptive Router`

统一输出：

- 路由准确率与校准
- 跨域/跨模态鲁棒性
- 成本与时延

## 9.2 RAG评测方法族（Evaluator Families）

纳入三类评测器：

1. 传统 reference-based 指标（EM/F1/ROUGE/IR 指标）
2. LLM judge 指标（correctness/faithfulness/relevance）
3. 参考-free 或弱参考框架（RAGAS/ARES/triad 风格）

统一输出：

- 与人工标注一致性（相关系数、排序一致性）
- 评测稳定性（跨种子/跨域方差）
- 评测成本（token + latency）

## 9.3 调研实验最小闭环

```text
Step 1: 在 mmRAG 子集上跑多类路由方法 -> 得到预测与置信度
Step 2: 在同一批结果上跑多类评测器 -> 得到方法打分
Step 3: 构建人工标注子集 -> 形成“相对可靠真值”
Step 4: 比较评测器与人工一致性 -> 评估评测方法有效性
Step 5: 输出推荐评测协议（主指标 + 辅指标 + 人审抽检比例）
```

## 9.4 预期交付

1. `routing_method_benchmark.md`：现有路由方法横评
2. `rag_evaluator_benchmark.md`：评测方法一致性横评
3. `recommended_eval_protocol_v1.md`：最终推荐评测协议

---

## 10. 启动入口检查与运行说明

## 10.1 检查结论

当前 E0-E12 已全部具备完整启动入口，并通过本地 smoke 产物检查：

1. 每个实验目录均包含 `config.yaml + run.sh + README.md`
2. 每个 `run.sh` 已设置可执行权限
3. 每个实验已有对应 `run_summary.json`（位于 `outputs/paper_eval_v1/<experiment>/`）

实验目录根路径：

- `experiments/paper_eval_v1/`

统一运行入口：

- `scripts/paper_eval_v1/run_experiment.py`

批量 smoke 脚本：

- `scripts/paper_eval_v1/smoke_test_all.sh`

## 10.2 每个实验目录与ID映射

1. `E0_data_audit` -> `E0`
2. `E1_stage1_routing_effectiveness` -> `E1`
3. `E2_stage2_context_independence` -> `E2`
4. `E3_router_benchmark` -> `E3`
5. `E4_hierarchical_risk_coverage` -> `E4`
6. `E5_cross_domain_mixed_routing` -> `E5`
7. `E6_cross_modal_mixed_routing` -> `E6`
8. `E7_retriever_benchmark` -> `E7`
9. `E8_generator_benchmark` -> `E8`
10. `E9_rag_matrix` -> `E9`
11. `E10_adaptive_rag` -> `E10`
12. `E11_evaluator_study` -> `E11`
13. `E12_error_analysis` -> `E12`

## 10.3 单实验运行方式

方式 A（推荐，使用实验目录脚本）：

```bash
./experiments/paper_eval_v1/E3_router_benchmark/run.sh
```

方式 B（统一入口）：

```bash
python scripts/paper_eval_v1/run_experiment.py \
  --config experiments/paper_eval_v1/E3_router_benchmark/config.yaml \
  --dry-run \
  --sample-per-source 80 \
  --max-sources 6
```

## 10.4 批量可用性检查方式

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

该命令会对 E0-E12 逐个执行小规模 dry-run，并输出每个实验的最小可运行验证结果。
