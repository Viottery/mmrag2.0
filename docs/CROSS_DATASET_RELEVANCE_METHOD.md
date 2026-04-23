# 跨数据集相关性存在性实验方法

## 1. 目标

当前阶段的核心任务不是直接启动“跨数据集相关性标注工程”，而是先回答一个更基础的问题：

> **在我们当前已经保留下来的 benchmark 资产里，是否真实存在值得标注的跨数据集 query-document 相关性？**

这里的“相关性”指的是：

- 数据集 `A` 中某条已保留 query
- 与数据集 `B` 中某条已保留样本所携带的文档内容
- 之间存在足以支撑回答、部分支撑回答、或明显共享证据主题的关系

如果这种现象在当前资产里几乎不存在，或者只在极少数偶然样本中出现，那么大规模跨数据集相关性标注就不值得优先推进。

如果这种现象在若干相邻数据集之间稳定存在，并且正例比例明显高于噪声底线，那么才值得进入下一阶段的标注方法设计。

## 2. 当前实验对象的严格定义

这一步必须先说清楚，否则实验结论会被误读。

本实验的文档池：

- **不是原始数据集的完整 corpus**
- **而是当前已通过 query filtering / context-independence filtering 后，最终保留下来的 query 所对应的文档集合**

因此本实验估计的是：

> **当前 benchmark 资产内部的跨数据集相关性下界**

它不是在回答：

- “原始完整数据宇宙里是否存在跨集相关性上限”

而是在回答：

- “以我们现在真正会拿来做 benchmark 的资产为准，这种跨集相关性是否已经明显到值得进一步标注”

这一定义更保守，但也更贴近后续真正的工程决策。

## 3. 为什么这个实验要做得“有说服力”

如果只做下面这种弱实验，结论是不够有说服力的：

- 随便抽几条 query
- 用一个单路召回
- 找到几个“看起来有点像”的例子
- 就宣布跨数据集相关性存在

这样的问题有三个：

1. 很可能只是检索器的表面词重合噪声。
2. 没有负对照，无法知道噪声底线。
3. 没有自对照，无法知道实验链路本身是否正常。

因此，本实验必须同时满足：

- 有**自对照**：确认重建出来的 selected-doc pool 和召回链路本身能工作
- 有**负对照**：确认明显跨域 pair 不会也大量“检出正例”
- 有**相邻域 pair**：让我们真正看到是否存在值得关心的跨集重叠
- 有**低成本验证层**：不能只看召回分数，要有一层相关性判断
- 有**明确的停止/继续条件**：实验结果要能直接服务于“是否值得做标注”的决策

## 4. 实验问题

本实验要回答三个层次的问题。

### 4.1 是否存在

对于相邻或相似数据集 pair，例如：

- `housing_qa -> open_australian_legal_qa`
- `scifact -> bioasq`
- `omnieval -> finragbench_v`

是否能稳定找到：

- source query
- 在 target selected-doc pool 中
- 至少一条“有实质帮助”的文档

### 4.2 存在多少

不是只看是否能找到几个例子，而是看：

- 在 sampled source queries 中
- 有多少比例能找到 `direct_relevant` 或 `partial_relevant` 的 target document

### 4.3 是否值得做标注

我们最终关心的是：

- 这些正例比例是否明显高于负对照噪声
- 是否集中在少数数据集 pair
- 是否足以支撑进入下一阶段的跨数据集相关性标注

## 5. 实验设计

## 5.1 Query 集合

source query 不再从原始数据集中取，而是从当前正式第二阶段产物中取：

- `outputs/query_context_independent_filtering_formal_complete_current/<source_name>/selected_queries.jsonl`

这样做的理由是：

- 与当前 benchmark 实际会使用的 query 资产一致
- 避免把已经被判为不稳定或上下文依赖的 query 再混进实验

## 5.2 文档池重建

target document pool 也不使用完整 corpus，而是按以下方式重建：

1. 从 target 数据集对应的 `selected_queries.jsonl` 读出保留样本的 `record_id`
2. 通过 `query_routing manifest -> query_routing_spec.yaml`
3. 找回该数据集当时使用的 boundary reader
4. 用同一 reader 重新生成 boundary rows
5. 只保留 `record_id` 命中的 rows
6. 从这些 rows 的 `title/document` 字段重建 target document pool

这样能保证：

- 文档池与当前 selected query 资产完全对齐
- 不会偷偷引入完整 corpus 的额外信息
- 对多模态/特殊 reader 数据集也能尽量保持和现有流程一致

## 5.3 对照设计

实验里至少保留三类 pair。

### A. 自对照

例如：

- `housing_qa -> housing_qa`
- `scifact -> scifact`
- `omnieval -> omnieval`

用途：

- 验证 selected-doc pool 重建是否正确
- 验证召回链路是否能把 query 找回它自己的相关文档

如果自对照都很弱，就不能直接拿跨集结果下结论。

### B. 相邻域对照

例如：

- `housing_qa -> open_australian_legal_qa`
- `scifact -> bioasq`
- `bioasq -> scifact`
- `omnieval -> finragbench_v`

用途：

- 观察真正值得关心的跨集相关性是否存在

### C. 负对照

例如：

- `bioasq -> housing_qa`

用途：

- 估计检索和验证噪声底线
- 防止“任何 pair 都能检出几个伪正例”

## 5.4 多路召回

为了避免单一召回器的偏差，实验采用：

1. `BM25` 词频召回
2. 可选 dense 召回
   当前默认实现先用轻量 `lexical_hash` 作为 CPU 安全版 dense proxy
   后续可切换到本地 embedding 模型
3. `RRF` 融合排序

这样做的理由：

- `BM25` 对显式术语重合敏感
- dense 召回对语义近邻更敏感
- 融合后更适合做“是否存在相关性”的发现型实验

## 5.5 低成本验证层

只看 top-k 召回还不够，因为词面近似不等于真正相关。

因此验证层分成两级。

### 级别 1：heuristic 预判

对 top 候选对计算：

- token overlap
- number overlap
- 召回 rank

并给出弱标签：

- `direct_relevant`
- `partial_relevant`
- `background_related`
- `not_relevant`

这一层的作用不是给最终学术结论，而是：

- 快速筛出是否存在明显信号
- 控制初测成本

### 级别 2：小预算 LLM 精判

只有当 phase-1 结果显示某些 pair 可能存在真实跨集信号时，才对：

- 每个 query 的 top 1-2 candidates
- 且总预算受控

使用 LLM 做严格 JSON 判断。

这一步不是全量标注，只是：

- 对 heuristic 结果做更可信的 spot verification
- 帮助判断是否值得进入正式标注阶段

## 5.6 指标

当前最重要的不是传统 IR 指标，而是决策型指标。

### 1. 文档池覆盖率

- selected rows 数
- boundary reader 成功重建数
- 可用 document 数
- 去重后的 document pool 大小

如果这一步覆盖率太低，后续结论要打折。

### 2. Query-level weak positive rate

在 sampled source queries 中，有多少 query 至少找到一个：

- `direct_relevant` 或 `partial_relevant`

的 target document。

### 3. Query-level strong positive rate

在 sampled source queries 中，有多少 query 至少找到一个：

- `direct_relevant`

的 target document。

### 4. 与负对照的差距

相邻域 pair 的 weak/strong positive rate

是否明显高于：

- 负对照 pair

这比单独看绝对比例更有说服力。

## 6. 决策规则

为了让实验直接服务下一步决策，需要预先写清楚分叉条件。

### 情况 A：不建议做跨数据集相关性标注

如果出现以下现象：

- 自对照很弱，说明实验链路本身还不可靠
- 或者自对照正常，但相邻域 pair 与负对照差异很小
- 或者只有极少数零散正例，且多数只是 `background_related`

则当前结论应当是：

> **在当前 selected-doc pool 资产定义下，跨数据集相关性不足以支撑单独的标注工程。**

这时应输出一份最终解释文档，说明：

- 为什么做了这个实验
- 实验如何设计
- 为什么结论倾向于“不需要”
- 这个结论只针对当前 benchmark 资产定义，而不是原始数据全集

### 情况 B：建议进入下一阶段标注设计

如果出现以下现象：

- 自对照正常
- 相邻域 pair 明显高于负对照
- 并且有一批样本被验证为 `direct_relevant` / `partial_relevant`

则当前结论应当是：

> **当前 selected-doc pool 中确实存在值得系统标注的跨数据集相关性。**

这时再进入第二阶段设计：

- 多路混合召回 pooling
- 候选去重与分层采样
- LLM 精判
- 必要时人工复核
- 最终形成跨数据集相关性标注协议

## 7. 可能的问题

## 7.1 这是下界，不是上界

因为文档池只来自 selected queries 对应的文档，而不是完整 corpus，所以：

- 找不到，不等于原始数据宇宙里绝对不存在
- 只能说明“在当前 benchmark 资产里没有明显值得标注的量级”

## 7.2 文档往往是 query-conditioned 片段

很多文档并不是完整原文，而是：

- gold passage
- OCR snippet
- analysis view 中的压缩代理

这会带来两个方向的偏差：

- 有些真实相关性会被低估
- 有些 query-conditioned 片段会让自对照显得偏高

因此必须同时看：

- 自对照
- 负对照
- 相邻域 pair

不能只看单一数值。

## 7.3 不同数据集的“文档粒度”不一致

有的是：

- abstract
- legal excerpt
- report page proxy
- OCR page snippet

这意味着跨集结果并不完全可直接比较，因此更适合先做：

- existence test
- pairing-level decision

而不是一上来就做统一全局标注。

## 7.4 heuristic 只能做早筛

heuristic overlap 不能直接当最终真值。

它只能用于：

- 初测
- 选 pair
- 控成本

真正决定是否值得进入下一阶段时，仍应结合：

- LLM 小预算精判
- 人工抽样复核

## 8. 当前已落实的初步代码

当前仓库里已补了一套初步 pilot 代码：

- 入口脚本：
  [scripts/run_cross_dataset_relevance_experiment.py](/home/cxu/mmrag2/scripts/run_cross_dataset_relevance_experiment.py)
- 核心实现：
  [src/mmrag/cross_dataset/relevance.py](/home/cxu/mmrag2/src/mmrag/cross_dataset/relevance.py)
- pilot 配置：
  [configs/cross_dataset_relevance_pilot_v1.yaml](/home/cxu/mmrag2/configs/cross_dataset_relevance_pilot_v1.yaml)

这套代码当前支持：

- 从 `selected_queries.jsonl` 读取 source query 集合
- 通过 `query_routing_spec` 重建 selected-doc pools
- `BM25 + dense proxy + RRF` 召回
- 低成本 heuristic 验证
- 小预算 LLM 精判接口
- 输出 per-pair 检索结果、验证样本和汇总报告

## 9. 当前推荐执行方式

建议按这个顺序推进：

1. 先运行小规模 pilot。
2. 先看：
   - 自对照是否正常
   - 相邻域 pair 是否高于负对照
3. 如果没有明显信号，就形成“当前不建议做跨集标注”的最终说明文档。
4. 如果有明显信号，再进入下一阶段的跨数据集相关性标注协议设计。

## 10. 当前一句话结论

当前最合理的路线不是马上做大规模跨数据集标注，而是先用一个有对照、有低成本验证层、并且严格遵守 selected-doc pool 定义的存在性实验，判断这件事是否真的值得做。
