# Open-World Routing 实验设计与结果更新（2026-05-14）

## 1. 目标与协议
本组实验用于评估“开放候选条件下”的路由能力，严格采用：

1. 推理输入包含当前候选类别列表（candidate-conditioned routing）。
2. 训练阶段不覆盖全部推理候选类别（存在 unseen classes）。

对应任务定义：给定 `(query, candidate_class_list)`，输出一个类别；评估 seen 与 unseen 的分解准确率。

---

## 2. 实验与脚本入口

实验目录：

1. `experiments/paper_eval_v1/E17_open_candidate_routing`
2. `experiments/paper_eval_v1/E18_unseen_generalization`
3. `experiments/paper_eval_v1/E19_open_reject_risk`
4. `experiments/paper_eval_v1/E20_incremental_label_growth`

批量运行：

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```

统一评测脚本：

- `scripts/paper_eval_v1/open_routing_eval.py`

---

## 3. 数据切分与候选构造

### 3.1 类别级切分（seed=42）

1. `class_count=16`
2. `train_classes=9`
3. `seen_test_classes=3`
4. `unseen_test_classes=4`

### 3.2 样本量

1. `train=4129`
2. `dev=733`
3. `test_seen=2633`
4. `test_unseen=1929`

### 3.3 候选集构造

对每条测试样本构造 `C`，包含 gold + 负类，支持：

1. `easy`：随机负类
2. `medium`：同 group 优先
3. `hard`：profile TF-IDF 近邻负类
4. `unseen_heavy`：提升 unseen 负类占比

---

## 4. 方法设置

1. `tfidf_svm_projected`
2. `profile_tfidf`
3. `api_router:DeepSeek-V3.1`（在 E17/E18 中启用）

开放训练补充（新）：

4. `bge-small bi-encoder`（微调）
   - 数据准备：`scripts/open_router/prepare_biencoder_data.py`
   - 训练：`scripts/open_router/train_bge_biencoder.py`
   - 评测：`scripts/open_router/eval_biencoder_router.py`
   - 模型：`BAAI/bge-small-en-v1.5`

---

## 5. 指标

1. `accuracy`
2. `accuracy_seen`
3. `accuracy_unseen`
4. `gap_unseen = accuracy_seen - accuracy_unseen`
5. `macro_f1`
6. `risk_coverage`（E19）

---

## 6. 结果汇总（当前已跑）

## 6.1 E17 主实验（非 API 重点）

现象：

1. `tfidf_svm_projected` 在开放候选下退化明显，候选变大时接近失效。
2. `profile_tfidf` 显著强于 `tfidf_svm_projected`，但 unseen 仍偏低。

代表性结果：

1. `|C|=8, hard`
   - `tfidf_svm_projected`: `accuracy=0.031565`, `accuracy_unseen=0.007258`
   - `profile_tfidf`: `accuracy=0.133275`, `accuracy_unseen=0.018144`
2. `|C|=16, hard`
   - `tfidf_svm_projected`: `accuracy=0.0`
   - `profile_tfidf`: `accuracy=0.130206`

## 6.2 E18 unseen-heavy

`|C|=8, unseen_heavy`：

1. `tfidf_svm_projected`: `accuracy=0.056554`, `accuracy_unseen=0.020218`
2. `profile_tfidf`: `accuracy=0.181499`, `accuracy_unseen=0.016589`

说明：总体准确率可提升，但 unseen 命中仍是瓶颈。

## 6.3 E19 开放风险覆盖

`hard` 场景下：

1. `tfidf_svm_projected` 风险高且随候选增大快速崩溃。
2. `profile_tfidf` 更稳，但 unseen 仍低，风险覆盖曲线尚不足以支撑低风险高覆盖部署。

## 6.4 E20 增量标签规模

`known_class_count=4/6/8/10` 对应总体准确率：

1. `0.102003`
2. `0.105935`
3. `0.116876`
4. `0.158687`

说明：已知类增多有提升趋势，但开放泛化能力仍受限。

## 6.5 bge-small bi-encoder 微调结果（重点）

结果文件：`outputs/open_router/bge_small_biencoder_eval/summary.json`

1. `seen`: `accuracy=0.532852` (`count=2633`)
2. `unseen`: `accuracy=0.089165` (`count=1929`)
3. `overall`: `accuracy=0.345243` (`count=4562`)
4. `gap_unseen`: `0.443687`

与开放基线（E17/E19 常用对照）相比：

1. 对 `tfidf_svm_projected`：总体与 unseen 均为量级提升。
2. 对 `profile_tfidf`：总体约 2-3 倍提升，unseen 约 4-5 倍提升（按 `|C|=8, hard` 对照）。

---

## 7. 论文可写结论（开放路由）

1. 闭集训练式路由器在开放候选协议下显著退化，尤其在大候选与 hard 负类下。
2. 候选匹配式方法（profile-based）比闭集分类头更适配开放路由。
3. 小模型微调（`bge-small bi-encoder`）可在有限算力下显著提升开放路由效果。
4. 主要短板仍是 unseen 泛化差距（`gap_unseen` 仍较大），后续需继续优化类别表征与 hard negative 训练。

---

## 8. 当前局限与后续建议

1. 当前为单 seed 结果，论文终稿建议补 `seed=42/43/44` 并报告 `mean±std`。
2. 建议补 `top-3` 与随机基线（`1/|C|`）以增强可解释性。
3. `api_router` 结果需确保无 fallback 污染后再用于主对比。
4. 对 bi-encoder 建议继续做 hard negative curriculum 与轻量 reranker 二阶段验证。

---

## 9. BGE-small V2：完整开放路由训练实验

### 9.1 出发点

前述开放路由实验表明，闭集分类器无法自然处理训练未见类；简单 profile 匹配虽优于闭集投影，但 unseen 命中仍低。因此我们进一步尝试训练一个小型开放路由器，使其学习 `query` 与 `candidate class profile` 之间的语义匹配关系，而不是记忆固定标签集合。

该实验约束：

1. 输入仍为 `query + candidate class list`。
2. 训练阶段不包含全部候选类别。
3. 模型规模需适配约 20G 显存。

### 9.2 设计思路

采用 `BAAI/bge-small-en-v1.5` 作为 bi-encoder 基座。推理时分别编码 query 与候选类别 profile，并在候选列表内按相似度排序。

V2 相比 V1 的主要变化：

1. Richer class profile：加入 dataset metadata、group/domain/modality、query-routing boundary、positive/negative routing cues。
2. Profile support examples：每类保留 8 条代表 query，仅用于构造类别描述，不进入训练/评估样本。
3. Hard-negative triplet training：构造 `(query, positive_profile, hard_negative_profile)`，负类由 TF-IDF 近邻 profile 选取。
4. 更完整评估：报告 `accuracy`、`seen/unseen accuracy`、`gap_unseen`、`hit@3`、随机基线和 per-class breakdown。

脚本入口：

1. `scripts/open_router/prepare_biencoder_data_v2.py`
2. `scripts/open_router/train_bge_biencoder_v2.py`
3. `scripts/open_router/eval_biencoder_router_v2.py`
4. `scripts/open_router/summarize_v2_runs.py`

### 9.3 主结果与消融

汇总文件：`outputs/open_router/open_router_v2_summary_table.json`

| Run | Acc | Seen | Unseen | Gap | Hit@3 | Unseen Hit@3 |
|---|---:|---:|---:|---:|---:|---:|
| V2 full | 0.323347 | 0.206593 | 0.483922 | -0.277329 | 0.581003 | 0.674222 |
| V2 no_support | 0.237905 | 0.222307 | 0.259357 | -0.037049 | 0.570794 | 0.664734 |
| V2 no_cues | 0.232579 | 0.257187 | 0.198735 | 0.058452 | 0.629383 | 0.773326 |
| V2 metadata_only | 0.224589 | 0.253737 | 0.184502 | 0.069235 | 0.586329 | 0.688455 |
| Random | 0.124501 | 0.124952 | 0.123880 | 0.001072 | 0.369063 | 0.363732 |

结论：

1. 完整 profile 是最强设置，unseen accuracy 达到 `0.483922`，显著高于随机基线 `0.123880`。
2. 去掉 support examples 后 unseen accuracy 降到 `0.259357`，说明少量代表 query 是开放类可路由性的关键来源。
3. 去掉 routing cues 后 unseen accuracy 降到 `0.198735`，但 unseen hit@3 达到 `0.773326`，说明 cues 主要帮助 top-1 排序；无 cues 时模型仍能把正确类别召回到较高位置。
4. Metadata-only 明显弱于完整 profile，说明类别名、摘要、group/domain/modality 不足以支撑强 open-world routing。

### 9.4 替代 seen/unseen 切分

为检验结果是否依赖单一类别切分，增加两套显式切分：

| Split | Acc | Seen | Unseen | Gap | Hit@3 | Unseen Hit@3 |
|---|---:|---:|---:|---:|---:|---:|
| alt1 | 0.305507 | 0.427021 | 0.141579 | 0.285442 | 0.756148 | 0.930024 |
| alt2 | 0.207317 | 0.233049 | 0.185563 | 0.047486 | 0.365854 | 0.234395 |

alt1 持出 finance/legal/housing-style 类作为 unseen。其 Top-1 unseen 低，但 unseen hit@3 极高（`0.930024`），说明模型常能召回正确类，但排序第一仍困难。

alt2 持出 open/housing/OmniEval/DocHop 类作为 unseen。其 unseen accuracy 与 hit@3 均较低，说明该 split 的类别 profile 混淆更强，开放泛化难度更高。

### 9.5 Per-class 解释

主 split 中，seen 低于 unseen 并非说明模型天然更擅长 unseen，而是类别可分性造成：

1. `chartqa` accuracy 仅 `0.049043`，是主要 seen 短板。
2. `dochop_qa` accuracy 达 `0.802222`，是主要 unseen 贡献。
3. `scifact` accuracy 达 `0.566038`，也具备较强 profile 可分性。

替代 split 进一步证明：seen/unseen 高低会随持出类别组合变化。因此论文中应强调“类别 profile 可分性”而非简单宣称 unseen 总是更容易。

### 9.6 最终结论

这组实验支持三个核心主张：

1. MMRAG 的路由数据可以暴露真实 open-world routing 难点，而不仅是闭集多分类难度。
2. 小型 bi-encoder 在 20G 显存约束下能够学习候选类别条件下的开放路由能力。
3. Unseen 泛化的关键不是标签记忆，而是高质量 class profile；其中 support examples 与 routing cues 对 top-1 unseen accuracy 至关重要。

更谨慎地说，当前方法已经显著超过随机基线，并在部分切分上获得很高 unseen accuracy，但跨切分稳定性仍有限。下一步应重点研究 reranker、score fusion、多 seed 和更稳健的类别 profile 构建。
