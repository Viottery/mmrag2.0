# MMRAG V1 实验结果综合说明（截至 2026-05-13）

## 1. 文档目的与范围
本说明用于支撑论文写作，统一整理当前**已完成**实验的：
- 设计思路
- 方法与设置
- 指标定义
- 关键结果
- 结论与可写作叙事

说明范围基于 `outputs/paper_eval_v1_full/seed_42/` 当前落盘结果。

关于 LLM-as-Judge：
- 本文仅纳入**已完成**部分（`pending_items_this_run=0`）
- 未完成部分不参与结论

---

## 2. 总体实验框架

### 2.1 阶段化设计
- `E0` 数据审计：样本可追溯性、可用性检查。
- `E1-E4` 路由能力：
  - E1：全池 vs keep池路由效果
  - E2：上下文独立筛选前后对比
  - E3：路由基线横向比较
  - E4：风险-覆盖分析
- `E5-E6` 泛化与混合场景：跨域/跨模态混合路由。
- `E7-E10` RAG链路：
  - E7：检索器基准
  - E8：生成器基准（无检索上下文增强）
  - E9：检索×生成矩阵
  - E10：自适应RAG策略
- `E11-E12` 评估与误差：评估器一致性、错误分类学。
- 视觉补充实验（`VISUAL_API_*`）：视觉生成与视觉检索。

### 2.2 数据与切分
- 统一选集规模：`selected_rows = 1611`（E0）
- 多源均衡采样：多数来源 100 条，`mrag_bench` 为 11 条（源数据规模约束）
- 路由任务典型切分（示例 E3）：train/dev/test = 1146/151/314

### 2.3 主要方法族
- 路由器：`tfidf_logreg`, `tfidf_svm`, `tfidf_nb`, `hierarchical_tfidf`, 若干 API 路由器
- 检索器：`bm25`, `bm25_rerank_bge`, `dense_bge_base`, `dense_contriever`, `dense_e5_base`, `hybrid_rrf_bge`
- 生成器：`api_gen:GLM-4-FlashX`, `api_gen:DeepSeek-V3.1`, `api_gen:Kimi-K2.5`
- 视觉检索：
  - 早期 VLM rerank
  - 后续 CLIP embedding 相似度检索（`openai/clip-vit-base-patch32`）

---

## 3. 指标体系

### 3.1 路由任务
- `macro_f1`：主指标
- `accuracy`：辅指标
- `risk-coverage`：E4 以阈值 `tau` 控制覆盖率，观察风险下降

### 3.2 检索任务
- `hit@k`, `mrr@10`, `ndcg@10`

### 3.3 生成任务
- 词面指标：`EM`, `Token-F1`
- 语义代理指标：`answer_relevance`, `faithfulness`
- 代理成本：`proxy_token_cost`

### 3.4 LLM-as-Judge
- 输出 `score ∈ {0, 0.5, 1}`
- 统计：`llm_judge_mean_score`, `llm_judge_pass_rate_0_5`

---

## 4. 已完成实验结果

## 4.1 数据审计（E0）
- 选集规模：`1611`
- 可追溯率：`1.0`
- 文档可用率（document_usability_rate）：`0.317194`

解读：可追溯性充足，但文本可用率偏低，为后续检索/生成上限埋下约束。

## 4.2 路由能力（E1-E4）

### E1 Stage1
- all pool 最优：`tfidf_svm`，macro-F1=`0.746595`，acc=`0.747748`
- keep pool 最优：`tfidf_svm`，macro-F1=`0.863170`，acc=`0.868657`

### E2 上下文独立筛选影响
- keep 侧最优：`tfidf_svm`，macro-F1=`0.863170`
- selected 侧最优：`tfidf_svm`，macro-F1=`0.871732`，acc=`0.891720`

结论：上下文独立筛选后，路由任务可学性提升（F1 与准确率均提升）。

### E3 路由基准
- 最优：`tfidf_svm`，macro-F1=`0.871732`，acc=`0.891720`

### E4 风险覆盖
- 路由最优（此实验下）：`tfidf_logreg`，macro-F1=`0.834168`
- 风险-覆盖曲线：
  - `tau=0.0`：coverage=`1.0`, risk=`0.148089`
  - `tau=0.9`：coverage=`0.006369`, risk=`0.0`

结论：置信阈值可有效降低风险，体现“可控覆盖-风险折中”。

## 4.3 跨域/跨模态泛化（E5-E6）

### E5 跨域混合
- `D1_domain_pure`：最佳 macro-F1=`0.871732`
- `D2/3/4`（跨组增强）：最佳 macro-F1≈`0.816794`

结论：跨域混合下有明显退化，但仍保持可用。

### E6 跨模态混合
- `Mx1_text_table`：最佳 macro-F1=`0.871732`
- `Mx2/Mx3`：最佳 macro-F1=`0.845572`

结论：跨模态混合有退化，但小于重度跨域场景，说明模型对模态扰动相对稳健。

## 4.4 检索器基准（E7）
- query/doc: `511 / 511`
- `bm25` 在 `hit@1/3/5`, `mrr@10`, `ndcg@10` 均为 `1.0`

注意：该结果过高，需结合任务构造解释（存在“自文档配对”设定，检索任务相对简化）。

## 4.5 生成器基准（E8）
每个生成器 `511` 条：
- `Kimi-K2.5`：EM=`0.0939`，F1=`0.2713`（词面最优）
- `DeepSeek-V3.1`：EM=`0.0861`，F1=`0.2605`
- `GLM-4-FlashX`：EM=`0.0450`，F1=`0.2373`

共同特征：EM/F1 偏低，符合“开放式表达 + 视觉/跨域噪声 + 严格词面匹配”条件下的已知现象。

## 4.6 RAG矩阵（E9）
- 总 pipeline 数：`18`（6 检索 × 3 生成）
- Top-1 F1：`bm25_rerank_bge + Kimi-K2.5`，F1=`0.2343`, EM=`0.0861`
- Bottom（F1最低）集中在 `dense_bge_base + *`，最低约 F1=`0.1647`

结论：
- 检索器对下游生成影响显著；
- 轻量 rerank/hybrid 明显优于单一 dense 基线；
- 最优组合仍受整体数据可用率与跨域噪声约束。

## 4.7 自适应RAG（E10）
- 样本数：`511`
- EM=`0.0626`，F1=`0.1968`
- faithfulness=`0.5006`

结论：当前自适应策略在该批次未超过 E9 最优静态组合，提示“策略收益依赖高质量候选与更强路由信号”。

## 4.8 评估器研究（E11）
- 与“human_source=proxy_macro_f1”的相关性：
  - `correlation_macro_f1 = 1.0`
  - `correlation_calibration_1_minus_brier = 0.95807`
  - `correlation_calibration_1_minus_ece = -0.672622`

结论：宏观排序一致性高；ECE 维度存在不一致，提示校准指标的解释需谨慎。

## 4.9 错误分析（E12）
- best model：`tfidf_svm`
- 错误数：`34`
- 分类：
  - `modality_conflict`: 20
  - `cross_domain_semantic_confusion`: 7
  - `other`: 7

结论：错误主因是模态冲突，其次是跨域语义混淆。

---

## 5. 视觉实验（补充）

## 5.1 视觉生成（GLM-4V-Flash, 1/3 规模）
- 样本：`537`
- EM=`0.437616`
- Token-F1=`0.558152`

结论：视觉生成明显优于文本侧 E8/E9 的词面表现，说明视觉模型在图像问答上有有效信息增益。

## 5.2 视觉检索

### 早期 VLM rerank
- hit@1=`0.001862`

### CLIP 检索（当前）
- 模型：`openai/clip-vit-base-patch32`
- device：`cuda`
- query/doc：`537/1611`
- hit@1=`0.031657`
- hit@5=`0.074488`

结论：CLIP 相对早期方案显著提升（hit@1 提升约 17 倍），但绝对值仍低，属于“有信号但任务难度高”的阶段性结果。

---

## 6. LLM-as-Judge（仅纳入已完成部分）

已完成纳入项：
- E8：`DeepSeek-V4-Pro`, `GLM-5.1`, `Qwen3.5-Plus`（均完成）
- E9：`DeepSeek-V4-Pro`（完成）
- 其余未完成部分：本说明忽略

## 6.1 E8（完成）
跨 judge 的一致趋势：
- `Kimi-K2.5` 与 `DeepSeek-V3.1` 通常高于 `GLM-4-FlashX`
- 分数显著高于词面 EM/F1，说明存在“语义正确但表述不一致”样本

示例（Qwen3.5-Plus judge）
- `Kimi-K2.5`: mean=`0.4335`, pass@0.5=`0.4795`
- `DeepSeek-V3.1`: mean=`0.4266`, pass@0.5=`0.4853`
- `GLM-4-FlashX`: mean=`0.3796`, pass@0.5=`0.4462`

## 6.2 E9（DeepSeek-V4-Pro judge，完成）
- 最优组（mean score）：`bm25_rerank_bge + DeepSeek-V3.1`，`0.2710`
- 次优集中于 `bm25/bm25_rerank_bge + Kimi/GLM`
- `dense_bge_base + *` 组整体较弱

结论：LLM-as-Judge 与 E9 词面结果方向基本一致，支持“检索器选择显著影响最终回答质量”。

---

## 7. 论文写作可用主结论（建议）

1. **数据筛选有效**：上下文独立筛选后，路由性能从 keep 到 selected 稳定提升。
2. **传统稀疏路由基线强**：`tfidf_svm` 在多设置下保持最优/次优，是可靠强基线。
3. **风险可控**：E4 展示阈值化可显著降低风险，支持“可控部署”叙事。
4. **跨域/跨模态挑战真实存在**：混合场景下性能退化，且 E12 以模态冲突为主导错误。
5. **RAG收益受检索质量约束**：E9 显示检索器选择决定上限；dense 基线并非总优。
6. **词面低分不代表完全失败**：LLM-as-Judge 对 E8/E9 给出更高语义分，证明 EM/F1低估了语义正确性。
7. **视觉链路初步成立**：视觉生成表现可观；视觉检索由近乎失效提升到可用信号（CLIP hit@1/5），但仍有显著优化空间。

---

## 8. 当前限制与后续优先事项

1. 文档可用率仅 `0.317`，是系统瓶颈之一。
2. E7 检索结果过高，论文中需解释任务构造与难度设定，避免“虚高”误读。
3. LLM-as-Judge 尚有未完成分支，最终论文表格应明确“完成/未完成”标记。
4. 视觉检索建议继续报告 `hit@5/hit@10` 与分源指标（chartqa/docvqa分开），避免单一 `hit@1` 失真。

---

## 9. 结果文件索引（便于复核）
- 主实验：`outputs/paper_eval_v1_full/seed_42/E*/summary.json`
- LLM Judge：`outputs/paper_eval_v1_full/seed_42/E*/llm_judge_summary__*.json`
- 视觉（GLM4V）：`outputs/paper_eval_v1_full/seed_42/VISUAL_API_1of3_glm4vflash/summary.json`
- 视觉（CLIP）：`outputs/paper_eval_v1_full/seed_42/VISUAL_API_1of3_clip_retrieval/summary.json`

---

## 10. 论文导向结论（可直接写入摘要/讨论）

### 10.1 主要结论（面向论文）
1. 数据筛选方法有效：上下文独立筛选后，路由性能稳定提升（E2/E3 相对 keep 基线提升）。
2. 强基线成立：`tfidf_svm` 在多路由实验中表现最稳，说明对比设置合理。
3. 风险可控：E4 给出清晰的风险-覆盖权衡曲线，支持“可部署”叙事。
4. 跨域与跨模态挑战真实存在：E5/E6 性能退化与 E12 错误分类（模态冲突主导）相互印证。
5. RAG收益受检索质量约束：E9 显示检索器选择显著影响最终回答质量。
6. 词面指标低估语义正确性：已完成 LLM-as-Judge 结果整体高于 EM/F1，支持语义评估必要性。
7. 视觉链路初步打通：视觉生成有效，视觉检索由近乎失效提升到可用信号（CLIP hit@1/hit@5 有提升），但绝对性能仍待增强。

### 10.2 对论文是否有利（总体判断）
总体判断：**有利**。

有利点：
1. 从“数据构建→路由→RAG→评估→误差分析”形成闭环证据链。
2. 既有正向结果（筛选提升、强基线、可控风险、视觉生成有效），也有负向结果解释（跨域/跨模态退化、视觉检索偏弱），研究叙事更可信。
3. LLM-as-Judge 的已完成部分为“EM/F1 偏低但语义可接受”提供了实证支撑。

需要谨慎表述的点：
1. E7 检索结果过高，需在正文解释任务构造与评估设定，避免被误读为“检索已完全解决”。
2. 视觉检索当前绝对值仍低，应定位为“阶段性可行 + 明确后续优化方向”。
3. 论文终稿表格需显式标注 LLM-as-Judge 的完成范围，避免把未完成分支混入最终结论。

---

## 11. 开放路由补充（更新于 2026-05-14）

说明：本节补充 `candidate-conditioned open-world routing` 新实验，和 E1-E12 闭集/近闭集评测互补。
详细设计与全量结果见：`docs/OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md`。

### 11.1 协议与切分

1. 推理输入为 `query + candidate class list`。
2. 训练不覆盖全部推理候选类别（存在 unseen classes）。
3. 当前主跑切分（seed=42）：
   - `class_count=16`
   - `train/seen_test/unseen_test classes = 9/3/4`
   - `train/dev/test_seen/test_unseen rows = 4129/733/2633/1929`

### 11.2 开放基线结论（E17-E20）

1. 闭集风格 `tfidf_svm_projected` 在开放候选下退化明显；候选变大和 hard 负类下接近失效。
2. `profile_tfidf` 显著强于 `tfidf_svm_projected`，但 unseen 命中仍偏低。
3. E20 显示随已知类增长，准确率有上升趋势，但开放泛化差距仍在。

### 11.3 bge-small bi-encoder 微调结果（重点）

V1 结果文件：`outputs/open_router/bge_small_biencoder_eval/summary.json`

1. `seen accuracy = 0.532852`
2. `unseen accuracy = 0.089165`
3. `overall accuracy = 0.345243`
4. `gap_unseen = 0.443687`

V1 说明：小型 bi-encoder 相对开放基线已有明显提升，但 unseen 泛化仍弱。

### 11.4 BGE-small V2：profile-aware 开放路由

V2 进一步引入 richer class profile、每类 8 条 support examples、routing cues 与 hard-negative triplet training。
结果汇总文件：`outputs/open_router/open_router_v2_summary_table.json`

主 split 与消融：

| Run | Acc | Seen | Unseen | Hit@3 | Unseen Hit@3 |
|---|---:|---:|---:|---:|---:|
| V2 full | 0.323347 | 0.206593 | 0.483922 | 0.581003 | 0.674222 |
| no_support | 0.237905 | 0.222307 | 0.259357 | 0.570794 | 0.664734 |
| no_cues | 0.232579 | 0.257187 | 0.198735 | 0.629383 | 0.773326 |
| metadata_only | 0.224589 | 0.253737 | 0.184502 | 0.586329 | 0.688455 |
| random | 0.124501 | ~0.125 | ~0.124 | 0.369063 | ~0.364 |

替代切分：

| Split | Acc | Seen | Unseen | Hit@3 | Unseen Hit@3 |
|---|---:|---:|---:|---:|---:|
| alt1 | 0.305507 | 0.427021 | 0.141579 | 0.756148 | 0.930024 |
| alt2 | 0.207317 | 0.233049 | 0.185563 | 0.365854 | 0.234395 |

结论：

1. 完整 profile 是当前最强开放路由设置，主 split unseen accuracy 达到 `0.483922`，明显超过随机基线。
2. `support examples` 和 `routing cues` 是 unseen top-1 的关键因素；去掉任一部分都会显著降低 unseen accuracy。
3. `no_cues` 的 unseen hit@3 很高但 top-1 较低，提示后续可用 reranker 或 score fusion 改善排序。
4. 替代 split 结果显示 unseen 表现受持出类别组合影响明显，因此论文中应强调“开放路由受类别 profile 可分性影响”，避免过度宣称单一 split 的数值。
5. 总体判断：在 20G 显存约束下，`BAAI/bge-small-en-v1.5` bi-encoder 结合丰富类别描述，是当前最有价值的开放路由方向。
