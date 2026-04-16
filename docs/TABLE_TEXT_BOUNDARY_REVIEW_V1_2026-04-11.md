# 表格与表文混合数据集第一版边界审查稿（2026-04-11）

## 1. 范围

本稿只覆盖当前已经完成 boundary experiment、且不属于图表视觉优先任务的三个数据集：

- `wikitablequestions`
- `scidqa`
- `dochop_qa`

对应实验产物：

- `outputs/boundary_experiments/wikitablequestions_qa/`
- `outputs/boundary_experiments/scidqa_qa/`
- `outputs/boundary_experiments/dochop_qa_qa/`

本稿继续沿用当前已经明确的口径：

- 每个数据集只定义一个正式边界
- cluster 只是证据，不是多个正式子边界
- 如果 cluster 反映的是模板、字段污染或格式噪声，应标记为噪声，而不是上升为新边界

同时，本稿现在服从总审查稿中的一级赛道设置：

- `wikitablequestions` 属于 `wiki-based`
- `scidqa` 和 `dochop_qa` 属于 `vertical-domain / science`

因此这里的比较只用于补充它们在各自赛道内部的唯一边界，不表示三者处在同一层级。

## 2. 总表

| 一级赛道 | 数据集 | 第一版唯一边界 | 与其他数据集的主要区分点 | 当前置信度 |
|---|---|---|---|---|
| `wiki-based` | `wikitablequestions` | 开放域 Wikipedia 表格问答数据集，核心是围绕结构化表格做检索、比较、排序、计数、聚合与单元格定位。 | 它的证据中心是开放域结构化表，不是自然段文本，也不是垂域论文表格。 | 高 |
| `vertical-domain / science` | `scidqa` | 科学论文审稿问答数据集，当前本地可分析形态更接近“基于论文与作者回复语境的 scientific QA / rebuttal clarification QA”。 | 它不是开放域表格 QA，也不是通用 scientific corpus QA；当前边界主要由审稿问答语境定义。 | 中 |
| `vertical-domain / science` | `dochop_qa` | 多跳 scientific document QA 数据集，核心是跨科学文档片段做比较、综合、差异分析和机制归纳。 | 它强调多文档、多证据片段的综合，不是单表查值，也不是单篇论文局部审稿问答。 | 中高 |

## 3. 按数据集展开

### 3.1 `wikitablequestions`

第一版边界：

- 一个开放域的表格问答数据集。
- 核心任务是对 Wikipedia 风格的结构化表格做查找、比较、排序、计数、筛选和简单聚合。

为什么这样定：

- 当前 experiment 只分出 `3` 个 lexical buckets，说明词面结构高度集中。
- 虽然聚类后出现体育、政治、音乐、人口、比赛记录等多个主题社群，但它们共享的不是主题，而是统一的“表格操作范式”。
- 几乎所有 cluster 的中心词都稳定包含 `tsv`，并且代表样本都以表头和行值为主要证据。

从实验里看到的内部社群包括：

- 奖牌榜、排名表、国家统计
- 赛事结果、赛程、车手/球队记录
- 人口、城市、建筑、选举、专辑榜单

这些都不应被拆成多个边界，因为：

- 它们只是开放域题材差异
- 真正稳定不变的是“以半结构化表格为证据进行 QA”

这套边界和其他数据集如何区分：

- 与 `natural_questions` 的区别在于，`natural_questions` 是开放域百科文本 QA；`wikitablequestions` 是开放域表格 QA。
- 与 `chartqa` 的区别在于，`chartqa` 需要图表视觉解析；`wikitablequestions` 的证据已经是可直接消费的结构化表。
- 与 `dochop_qa` 的区别在于，`dochop_qa` 依赖长文本和多跳综合，而 `wikitablequestions` 主要依赖单表内部操作。

当前需要特别注意的点：

- `Cluster -1` 占比不小，但从代表样本看仍然是正常表格记录，并不是越界内容。
- 它更像是“主题较杂但操作范式一致”的开放域主干，而不是噪声簇。

结论：

- `wikitablequestions` 不需要再做内部边界拆分。
- 它的唯一边界应定义为“开放域结构化表格 QA”。

### 3.2 `scidqa`

第一版边界：

- 一个科学论文语境下的问答数据集。
- 在当前本地 unified 可分析形态中，它更准确地说是“围绕论文内容、实验设计、审稿质疑与作者澄清的 scientific QA / rebuttal-style QA”。

为什么这样定：

- 全部 cluster 都被 `venue / decision / pid / rid / version` 这组字段强烈主导。
- 代表问题大量是：
  - 要求作者澄清实验设置
  - 解释方法假设
  - 比较 baseline
  - 追问表格、图、附录中的实验结果
- 因此当前可观察到的主干，不是“论文表格本身的结构化推理”，而是“围绕论文内容展开的高密度 technical QA”。

这里最重要的判断是：

- `scidqa` 现在可以做边界分析
- 但不能把它定义成“纯表格数据集”
- 也不适合把内部 cluster 拆成“理论论文”“实验论文”“优化器论文”等多个边界

原因：

- 当前 cluster 之间的差异主要来自问题具体主题和问题长度
- 其真正稳定的一致性来自同一种任务场景：科学论文审稿与答辩式问答

这套边界和其他数据集如何区分：

- 与 `dochop_qa` 的区别在于，`dochop_qa` 强调多文档多证据综合；`scidqa` 当前更像单论文上下文中的技术澄清与答辩。
- 与 `wikitablequestions` 的区别在于，`wikitablequestions` 的核心操作对象是结构化表；`scidqa` 当前核心是 scientific discourse。
- 与 `scifact` 的区别在于，`scifact` 是 claim verification；`scidqa` 是开放式 scientific QA。

当前需要特别注意的点：

- 当前 unified 的文档侧只暴露了很薄的 paper metadata，导致 experiment 里的 top terms 被 `venue / decision / pid / rid` 强烈污染。
- 所以这次边界定义是“基于当前可分析形态”的第一版结论，不代表它已经充分暴露了 table evidence。
- 后续如果把论文正文、表格证据、作者回复正文显式抽出，边界表述还可以更精准，但大方向大概率不会改。

结论：

- `scidqa` 当前的唯一边界应先定义为“科学论文语境下的 technical QA / rebuttal clarification QA”。
- 暂时不应把它写成“表格推理数据集”。

### 3.3 `dochop_qa`

第一版边界：

- 一个多跳 scientific document QA 数据集。
- 核心是跨论文片段或跨文档片段做比较、综合、归纳、机制解释和差异分析。

为什么这样定：

- 相比 `wikitablequestions` 和 `scidqa`，它的 lexical buckets 多达 `54` 个，说明内容面更宽。
- 但这些 cluster 并没有形成多个互斥边界，而是稳定收敛到同一种任务形式：
  - 比较两类方法或两类现象
  - 总结影响、差异、相似性、机制
  - 结合多个科学文本片段给出综合回答
- 内部主题虽然分散在感染、临床、公共卫生、基因表达、癌症、环境暴露等多个方向，但这些都仍然服务于同一个多跳 scientific QA 核心。

当前 experiment 里最需要单独标记的是两个现象：

1. `Cluster 7` 明显是格式噪声。

- 关键词被 `table / table-wrap / frame / rules / label / referenced / topic / hsides` 主导。
- 这不是新边界，而是文档 XML/版式标记泄漏。

2. `Cluster 10` 占比较大，集中在 `genetic / linkage / analysis / workshop / markers`。

- 它说明数据内部有一个很强的 genetics / linkage 分布。
- 但这仍然是 scientific document QA 的内部主题社群，不足以单独升格为第二边界。

这套边界和其他数据集如何区分：

- 与 `scidqa` 的区别在于，`scidqa` 当前更像单论文审稿问答；`dochop_qa` 更像多文档或多片段综合问答。
- 与 `wikitablequestions` 的区别在于，`dochop_qa` 的主证据是长文本科学片段，而不是结构化表。
- 与 `bioasq` 的区别在于，`bioasq` 更接近生物医学文献问答；`dochop_qa` 的任务模式更强调多跳比较和跨文段综合，而且主题比纯生物医学更宽。

结论：

- `dochop_qa` 不应拆成“感染学边界”“基因边界”“公共卫生边界”等多个正式边界。
- 它的唯一边界应定义为“多跳 scientific document QA”。
- 但后续 filtering 或 review 时，需要单独把 XML/表格标签噪声列入待清理对象。

## 4. 三者之间的非重叠关系

当前更稳妥的非重叠关系应分两层写：

第一层先按一级赛道：

- `wikitablequestions` = `wiki-based`
- `scidqa` = `vertical-domain / science`
- `dochop_qa` = `vertical-domain / science`

第二层再按各自赛道内部边界：

- `wikitablequestions` = 开放域结构化表格 QA
- `scidqa` = 科学论文语境 technical QA / rebuttal clarification QA
- `dochop_qa` = 多跳 scientific document QA

## 5. 当前最需要记下的风险

### 5.1 `wikitablequestions`

- 主题高度开放，内部 cluster 会很多，但这不意味着要拆边界。
- 审查时要始终抓住“表格操作范式”这个真正主轴。

### 5.2 `scidqa`

- 当前文档侧 metadata 污染很重，可能让 cluster 过度围绕 `venue / decision / pid / rid` 聚合。
- 后续如果要继续做更细边界或过滤规则，建议先增强 unified 中的正文与表格证据暴露。

### 5.3 `dochop_qa`

- 有明显格式噪声簇，后续应纳入清洗或过滤。
- 有强 genetics 子社群，但目前仍应视为同一数据集内部主题，不单列边界。

## 6. 当前结论

本轮可以正式补充三个第一版边界：

1. `wikitablequestions`：开放域结构化表格 QA
2. `scidqa`：科学论文语境 technical QA / rebuttal clarification QA
3. `dochop_qa`：多跳 scientific document QA

其中：

- `wikitablequestions` 的边界最稳定，置信度最高
- `dochop_qa` 的任务边界也相对稳定，但要警惕格式噪声
- `scidqa` 的边界可以先定下来，但后续最好在增强文本/表格证据后再做一次复核
