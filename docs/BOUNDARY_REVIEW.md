# 当前边界审查结果

## 1. 文档目标

这份文档汇总当前已经完成的边界审查结论，覆盖：

- 文本主导数据集
- 表格相关数据集
- 已能纳入主线的结构化/半结构化数据集

视觉与图谱数据集的接入策略单独见：

- [VISUAL_AND_GRAPH_BOUNDARY_PLAN.md](/home/cxu/mmrag2/docs/VISUAL_AND_GRAPH_BOUNDARY_PLAN.md)

## 2. 当前一级赛道

### 2.1 `wiki-based`

特点：

- 开放域
- 更强调模态或证据形态
- 领域语义不是主分界线

### 2.2 `vertical-domain`

特点：

- 专业域更强
- 语义特征和模态/任务形态特征都重要
- 更强调和相邻专业数据集的非重叠

## 3. 当前主要边界结论

### 3.1 `wiki-based`

- `natural_questions`
  开放域自然文本问答
- `wikitablequestions`
  开放域表格问答，核心是表格操作与结构化比较

### 3.2 `vertical-domain / law`

- `barexam_qa`
  法律考试与 doctrinal QA
- `housing_qa`
  住房驱逐法与程序性法律问答
- `open_australian_legal_qa`
  澳大利亚法律语境下的开放法律问答

### 3.3 `vertical-domain / science`

- `bioasq`
  生医文献问答
- `scifact`
  科学主张核验
- `scirgen_geo`
  科学地理相关生成/说明任务
- `scidqa`
  论文 rebuttal / clarification / experiment 风格问答
- `dochop_qa`
  当前更适合作为“科学开放域剩余可分区”看待

### 3.4 `vertical-domain / finance`

- `omnieval`
  金融语义主导，同时可容纳一部分非强图表导向但仍明显属于金融需求的 query

## 4. 表格与表文混合数据集补充结论

### 4.1 `wikitablequestions`

核心是：

- query 自身显露表格计算、比较、计数、排序需求

### 4.2 `scidqa`

核心是：

- scientific paper 语境
- 常带 table / experiment / result / rebuttal 风格

### 4.3 `dochop_qa`

核心是：

- 科学开放域问题
- 常涉及跨片段、跨局部证据整合

## 5. 当前最重要的非重叠关系

1. `wikitablequestions` 主要由开放域表格需求定义，不靠主题域定义。
2. `scidqa` 主要由 scientific paper interaction 定义，不是一般表格问答。
3. `dochop_qa` 不宜简单并入 `scidqa`，更像科学开放域中的剩余可分区。

## 6. 当前仍需特别注意的点

### 6.1 不再继续拆分数据集本体

边界定义用于说明数据集身份，不用于继续切分数据集本体。

### 6.2 `wiki-based` 更看模态

对 `wiki-based`，领域语义应弱化，模态需求应强调。

### 6.3 `vertical-domain` 的语义与模态并列

在垂域里，语义和模态都应视为并列信号，而不是上下级关系。

## 7. 当前结论

当前边界审查结果已经足以支持后续 query-routing 工作。

最重要的共识是：

- `wiki-based` 与 `vertical-domain` 必须分开建模
- `wikitablequestions`、`scidqa`、`dochop_qa` 的关系不能混为一谈
- query 筛选应建立在“边界已定”的前提上
