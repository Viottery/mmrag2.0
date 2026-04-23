# 跨数据集相关性小规模 probe 说明（2026-04-18）

## 1. 这次 probe 在回答什么

这次不是正式结论实验，也不是标注启动会。

它回答的是一个更谨慎的问题：

> 在“selected queries 对应文档池”这个严格资产定义下，是否已经出现了足够明显的跨数据集相关性信号，以至于我们现在就应该启动大规模跨数据集相关性标注？

当前 probe 的重点是：

- 先验证实验链路能不能跑通
- 先看相邻域 pair 和负对照 pair 之间有没有初步差异
- 先判断是否已经值得进入正式标注阶段

## 2. 本次 probe 的限制

这次 probe 是非常小的初测，不能过度解读。

它有几个明确限制：

1. 文档池不是完整 corpus，而是 selected-doc pool。
2. 样本量很小，只做了极少量 query 和 document。
3. 验证层目前仍以 heuristic 为主，还不是小预算 LLM 精判。
4. 因此它更适合做“早停/继续”的工程判断，而不是最终研究结论。

## 3. 本次实际跑了什么

代码入口：

- [scripts/run_cross_dataset_relevance_experiment.py](/home/cxu/mmrag2/scripts/run_cross_dataset_relevance_experiment.py)

核心实现：

- [src/mmrag/cross_dataset/relevance.py](/home/cxu/mmrag2/src/mmrag/cross_dataset/relevance.py)

方法文档：

- [CROSS_DATASET_RELEVANCE_METHOD.md](/home/cxu/mmrag2/docs/CROSS_DATASET_RELEVANCE_METHOD.md)

本次主要看了两类小实验。

### A. 自对照 smoke

输出目录：

- [outputs/cross_dataset_relevance_smoke_v2/summary.md](/home/cxu/mmrag2/outputs/cross_dataset_relevance_smoke_v2/summary.md)

结果摘要：

- `housing_self_control`: weak positive query rate = `0.200`
- `scifact_self_control`: weak positive query rate = `0.800`

### B. 相邻域 vs 负对照 probe

输出目录：

- [outputs/cross_dataset_relevance_probe_v2/summary.md](/home/cxu/mmrag2/outputs/cross_dataset_relevance_probe_v2/summary.md)

结果摘要：

- `housing_to_openau`（相邻法律域）: weak positive query rate = `0.125`
- `scifact_to_bioasq`（科学/生医相邻域）: weak positive query rate = `0.375`
- `bioasq_to_housing_negative`（明显负对照）: weak positive query rate = `0.125`

## 4. 这些结果说明什么

### 4.1 当前还不能支持“立刻做大规模跨集标注”

最关键的观察是：

- 负对照不是接近 0
- 法律相邻域 pair 也没有明显高于负对照
- 自对照也不是全部都很强

这说明至少在当前 tiny probe 条件下：

- 仅靠 selected-doc pool
- 再加上当前这版 heuristic

还不足以形成“跨数据集相关性已经明显存在，值得马上做全量标注”的说服力。

### 4.2 科学相邻域有一点信号，但还不够硬

`scifact_to_bioasq` 的 weak positive rate 高于当前负对照：

- `0.375` vs `0.125`

这说明科学/生医邻近 pair 可能确实有更强的跨集证据重叠。

但这个结论目前仍然不够硬，因为：

- 样本很小
- 还是 heuristic
- strong positive 还没有建立起来

因此它更像：

> “值得进一步验证的局部信号”

而不是：

> “已经足以启动大规模跨集标注”

### 4.3 法律组当前证据偏弱

`housing_to_openau` 和负对照在当前 tiny probe 里几乎没有拉开差距。

这至少说明：

- 在当前 selected-doc pool 定义下
- 法律组的跨集相关性即使存在
- 也还没有在这版小实验里体现出足够稳定、足够明显的信号

## 5. 当前最合理的结论

如果只依据这次小规模 probe，我不建议现在就进入：

- 全局跨数据集相关性标注
- 或者大规模多路 pooling + 人工/LLM 批量精判

更稳妥的结论是：

> **当前证据还不足以支持“广泛做这类标注”的决策。**

但同时：

> **科学/生医相邻数据集之间可能存在局部信号，值得做一个更可信的小预算验证轮次。**

## 6. 推荐下一步

当前最合适的下一步不是直接做正式标注，而是做一个“更有说服力但仍然小预算”的二次验证。

建议只做以下几个 pairing：

1. `scifact -> bioasq`
2. `bioasq -> scifact`
3. `housing -> openau`
4. `housing -> housing` 或 `scifact -> scifact` 作为自对照
5. `bioasq -> housing` 作为负对照

并且只对：

- 每个 query 的 top 1-2 个候选
- 在总预算严格受控的前提下

做 LLM 精判。

如果这一步之后依然出现：

- 相邻域 pair 与负对照差异不明显
- 或 strong positive 仍然接近 0

那么就可以较有把握地写出最终结论：

> 在当前 benchmark 资产定义下，不建议推进跨数据集相关性标注。

如果这一步之后出现：

- 相邻域 pair 明显高于负对照
- 且有稳定 `direct_relevant` / `partial_relevant`

再进入正式的跨数据集相关性标注协议设计，才更合适。

## 7. 当前一句话判断

这次小规模 probe 更支持这样一个判断：

> **目前还没有足够证据证明“应该马上做大规模跨数据集相关性标注”；更合理的是先做一轮小预算、带对照的 LLM 精判验证。**
