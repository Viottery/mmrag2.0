# 已分析数据集第一版边界审查稿（按 wiki-based / 垂域重排，2026-04-11）

## 1. 本版口径

这版不再把已经分析过的数据集直接平铺比较，而是先按项目总设计里的一级赛道划分：

- `wiki-based`
- `vertical-domain`

然后再在各自赛道内部定义每个数据集的唯一边界。

这意味着：

- 第一层先回答“它属于 wiki-based 还是垂域”
- 第二层才回答“它在该赛道里的唯一边界是什么”
- `qa / corpus / claims / questions_aux / statutes` 仍然只是观察窗口，不是边界本身

## 2. 一级赛道定义

### 2.1 `wiki-based`

这里的 `wiki-based` 不是只指“文本来自 Wikipedia 页面”。

更准确地说，它指的是：

- 服务开放域世界知识
- 不依赖法律、金融、生医、地学等明确垂域训练背景
- 可以是多模态的
- 但它的核心身份仍然是“开放域 benchmark”

因此在这个赛道里，后续区分的重点通常不是专业领域，而是：

- 证据形态
- 任务形式
- 模态组织方式

例如：

- 开放域文本 QA
- 开放域表格 QA
- 开放域图像 QA
- 开放域图谱 QA

### 2.2 `vertical-domain`

`vertical-domain` 指的是：

- 数据集的核心语境已经稳定落入某个专业领域
- 使用者需要明显的领域知识或领域文档语境
- 其边界首先由“领域”或“领域任务”定义，而不是由开放域主题定义

目前已经分析过的垂域主要包括：

- 法律
- 科学 / 生医 / 地学
- 金融

### 2.3 边界判定顺序

今后统一采用下面的顺序：

1. 先定一级赛道：`wiki-based` 或 `vertical-domain`
2. 如果是 `wiki-based`，优先按开放域任务形态与证据模态区分
3. 如果是 `vertical-domain`，优先按专业领域，再按任务形态区分
4. 同一数据集内部的 cluster 只用于修正边界，不用于拆多个正式边界

## 3. 总表

| 一级赛道 | 数据集 | 第一版唯一边界 | 非重叠关键点 | 置信度 |
|---|---|---|---|---|
| `wiki-based` | `natural_questions` | 开放域百科式文本问答数据集，核心是 general open-domain QA。 | 它是开放域文本剩余池，不应吞并已经有明确垂域身份的数据集。 | 中 |
| `wiki-based` | `wikitablequestions` | 开放域结构化表格问答数据集，核心是对 Wikipedia 风格表格做查找、比较、排序、计数和简单聚合。 | 它是开放域表格 QA，不是开放域文本 QA，也不是垂域科学表格集。 | 高 |
| `vertical-domain / law` | `barexam_qa` | 美国 bar exam 场景下的 doctrinal legal reasoning 数据集。 | 它是美国 bar-style doctrinal law，不是住房驱逐专题法，也不是澳大利亚法。 | 高 |
| `vertical-domain / law` | `housing_qa` | 美国住宅 landlord-tenant / eviction 法律数据集。 | 它是美国住房驱逐与租赁法专题，不是一般 doctrinal law。 | 中高 |
| `vertical-domain / law` | `open_australian_legal_qa` | 澳大利亚法律问答数据集，核心是联邦和州级 case law + legislation 支撑的法律问答。 | 它先由法域定义，不和美国法律 benchmark 混用。 | 高 |
| `vertical-domain / science` | `bioasq` | 生物医学文献支撑的 QA 数据集。 | 它是 biomedical literature QA，不是 claim verification。 | 高 |
| `vertical-domain / science` | `scifact` | 科学 claim verification 数据集。 | 它的第一层区分点是任务，不是主题；与 `bioasq` 同属科学域但任务不同。 | 高 |
| `vertical-domain / science` | `scirgen_geo` | 地球科学 / 观测数据集理解的 QA 数据集。 | 它是 geoscience dataset-centric QA，不是开放域 geography QA。 | 高 |
| `vertical-domain / science` | `scidqa` | 科学论文语境下的 technical QA / rebuttal clarification QA。 | 它是论文审稿与作者澄清语境，不是开放域表格 QA，也不是多跳 scientific corpus QA。 | 中 |
| `vertical-domain / science` | `dochop_qa` | 多跳 scientific document QA 数据集。 | 它强调跨科学片段综合，不是单论文 rebuttal QA，也不是开放域表格 QA。 | 中高 |
| `vertical-domain / finance` | `omnieval` | 中文金融任务型数据集，核心是金融场景下的问答与支持文档。 | 它是中文金融 benchmark，不是开放域问答。 | 高 |

## 4. 一级赛道内部设置

### 4.1 `wiki-based`

当前已经分析过的 `wiki-based` 数据集，可以稳定分成两个边界：

- `natural_questions` = 开放域文本 QA
- `wikitablequestions` = 开放域表格 QA

这里的关键不是主题，而是证据形态。

也就是说：

- 题目再怎么涉及国家、人物、体育、影视，只要它依赖的是开放域自然文本，就更接近 `natural_questions`
- 题目再怎么涉及国家、奖牌榜、赛程、人口、选举，只要它依赖的是开放域结构化表格，就更接近 `wikitablequestions`

因此：

- `natural_questions` 和 `wikitablequestions` 不能因为都“开放域”就合并
- 也不能因为 `wikitablequestions` 有表格，就被错误并入垂域科学或金融表格数据集

### 4.2 `vertical-domain / law`

法律域内部当前最稳的设置是：

- `barexam_qa` = 美国 bar exam doctrinal law
- `housing_qa` = 美国住宅 landlord-tenant / eviction law
- `open_australian_legal_qa` = 澳大利亚法律

它们的非重叠顺序应当是：

1. 先按法域分
2. 在同一法域内再按专题或任务分

所以：

- 澳大利亚法先留在 `open_australian_legal_qa`
- 美国法内部再区分 `barexam_qa` 与 `housing_qa`
- `housing_qa` 的 `statutes` 污染不能反向扩张其边界

### 4.3 `vertical-domain / science`

科学域内部不能只按“是不是科学”来放在一起。

当前已经分析过的数据集，最合理的设置是：

- `bioasq` = biomedical literature QA
- `scifact` = scientific claim verification
- `scirgen_geo` = geoscience dataset-centric QA
- `scidqa` = scientific paper rebuttal / clarification QA
- `dochop_qa` = multi-hop scientific document QA

这里最重要的是，不要把 `scidqa`、`dochop_qa`、`wikitablequestions` 因为都带 `table` 或 `text+table` 就摆在同一层。

正确关系是：

- `wikitablequestions` 的第一层身份是 `wiki-based`
- `scidqa` 和 `dochop_qa` 的第一层身份是 `vertical-domain / science`

也就是说，一级赛道优先级高于模态标签。

### 4.4 `vertical-domain / finance`

目前已分析完成的金融数据集只有：

- `omnieval`

它的第一层身份应当稳定保持为：

- 中文金融 benchmark

因此：

- 不能因为它包含表格、年报、公告等文档，就把它误并到开放域文本或开放域表格赛道

## 5. 数据集级简要结论

### 5.1 `natural_questions`

- 一级赛道：`wiki-based`
- 唯一边界：开放域文本 QA
- 作用：作为开放域文本剩余池存在，不承接已经明确垂域化的数据

### 5.2 `wikitablequestions`

- 一级赛道：`wiki-based`
- 唯一边界：开放域结构化表格 QA
- 作用：承接开放域表格推理，而不是垂域论文表格或财务表格

### 5.3 `barexam_qa`

- 一级赛道：`vertical-domain / law`
- 唯一边界：美国 bar exam doctrinal legal reasoning

### 5.4 `housing_qa`

- 一级赛道：`vertical-domain / law`
- 唯一边界：美国住宅 landlord-tenant / eviction law

### 5.5 `open_australian_legal_qa`

- 一级赛道：`vertical-domain / law`
- 唯一边界：澳大利亚法律 QA

### 5.6 `bioasq`

- 一级赛道：`vertical-domain / science`
- 唯一边界：biomedical literature QA

### 5.7 `scifact`

- 一级赛道：`vertical-domain / science`
- 唯一边界：scientific claim verification

### 5.8 `scirgen_geo`

- 一级赛道：`vertical-domain / science`
- 唯一边界：geoscience dataset-centric QA

### 5.9 `scidqa`

- 一级赛道：`vertical-domain / science`
- 唯一边界：scientific paper rebuttal / clarification QA
- 备注：当前 metadata 污染较重，但一级赛道和大方向边界已经够稳定

### 5.10 `dochop_qa`

- 一级赛道：`vertical-domain / science`
- 唯一边界：multi-hop scientific document QA
- 备注：存在 XML / table-wrap 等格式噪声，但这属于清洗问题，不属于新边界

### 5.11 `omnieval`

- 一级赛道：`vertical-domain / finance`
- 唯一边界：中文金融任务型 QA 与支持文档

## 6. 当前最重要的修正

基于项目总设计，当前最重要的修正有三条：

1. `natural_questions` 和 `wikitablequestions` 应先共同归入 `wiki-based`，然后再按文本 QA / 表格 QA 分开。
2. `scidqa` 和 `dochop_qa` 虽然带 `table` 或 `text+table` 标签，但一级赛道应明确归入 `vertical-domain / science`，不能和 `wikitablequestions` 放在同一层。
3. 后续边界讨论里，模态只作为二级或三级区分信号，不能覆盖一级赛道判断。

## 7. 当前结论

到目前为止，已经做过边界分析的数据集，最稳妥的整体设置应是：

- 先分 `wiki-based` 与 `vertical-domain`
- `wiki-based` 里目前已确认：
  - `natural_questions`
  - `wikitablequestions`
- `vertical-domain` 里目前已确认：
  - 法律：`barexam_qa`、`housing_qa`、`open_australian_legal_qa`
  - 科学：`bioasq`、`scifact`、`scirgen_geo`、`scidqa`、`dochop_qa`
  - 金融：`omnieval`

这套设置比之前直接按文本、表格或主题平铺更符合项目总目标，也更适合后续继续补 `image / graph / pdf` 数据集时保持一致。
