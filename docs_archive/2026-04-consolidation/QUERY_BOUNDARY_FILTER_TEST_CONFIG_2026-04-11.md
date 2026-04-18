# Query 边界筛选测试配置记录（2026-04-11）

> 口径说明（2026-04-11 更新）：
> 本文记录的是第一版“整条样本边界内初筛”实验配置。
> 它不能直接等同于最终的 `query-only routing subset` 配置。
> 新的 routing 口径见 [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)。
> 当前文档导航见 [QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md)。

## 1. 目的

本次测试用于验证：在已经完成一级赛道与数据集边界定义之后，是否可以用当前第一阶段 boundary filtering pipeline，把满足该边界的样本候选初步筛出来。

本次只做第一阶段：

- `keep`
- `review`
- `drop`

不包含第二阶段的 `query independence` 判断。

补充说明：

- 这里的“query 候选”是沿用当时的简写
- 实际判定仍然会综合 `query / template / title / document / answer`
- 因此它更接近“样本级边界筛选”，而不是“query-only 路由子集筛选”

## 2. 本次测试数据集

本次先测试 4 个代表性数据集：

1. `wikitablequestions/qa`
2. `housing_qa/questions_aux`
3. `bioasq/qa`
4. `scidqa/qa`

选择原因：

- `wikitablequestions`：代表 `wiki-based` 的开放域表格 QA
- `housing_qa`：代表 `vertical-domain / law`
- `bioasq`：代表 `vertical-domain / science` 中的 biomedical literature QA
- `scidqa`：代表 `vertical-domain / science` 中的 scientific paper rebuttal / clarification QA

## 3. 配置文件

本次所有词表、权重、阈值、reader 选项都以对应 `boundary_spec.yaml` 为准：

- [wikitablequestions spec](/home/cxu/mmrag2/data/processed/boundaries/wikitablequestions/qa/boundary_spec.yaml)
- [housing dataset-level spec](/home/cxu/mmrag2/data/processed/boundaries/housing_qa/questions_aux/dataset_boundary_spec.yaml)
- [bioasq spec](/home/cxu/mmrag2/data/processed/boundaries/bioasq/qa/boundary_spec.yaml)
- [scidqa spec](/home/cxu/mmrag2/data/processed/boundaries/scidqa/qa/boundary_spec.yaml)

说明：

- 这些 spec 文件已经完整记录：
  - `reader`
  - `boundary.description`
  - `positive_groups`
  - `negative_groups`
  - `bonus / penalty`
  - `decision thresholds`

## 4. Reader 设置

### 4.1 通用 reader

本次新增：

- `generic_unified`

用途：

- 直接读取已经接入 unified access 的数据集
- 把记录统一整理成：
  - `query`
  - `template`
  - `answer`
  - `title`
  - `document`

### 4.2 各数据集 reader

- `wikitablequestions/qa`：`generic_unified`
- `bioasq/qa`：`generic_unified`
- `scidqa/qa`：`generic_unified`
- `housing_qa/questions_aux`：`housing_questions_aux`

## 5. 输出目录

本次测试输出目录约定为：

- `/home/cxu/mmrag2/outputs/boundary_filtering_test_v1`

每个 spec 对应一个子目录，包含：

- `kept.jsonl`
- `review.jsonl`
- `drop.jsonl`
- `summary.json`
- `report.md`

## 6. 运行命令

```bash
cd /home/cxu/mmrag2

/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/filter_by_boundary.py \
  data/processed/boundaries/wikitablequestions/qa/boundary_spec.yaml \
  data/processed/boundaries/housing_qa/questions_aux/dataset_boundary_spec.yaml \
  data/processed/boundaries/bioasq/qa/boundary_spec.yaml \
  data/processed/boundaries/scidqa/qa/boundary_spec.yaml \
  --output-root outputs/boundary_filtering_test_v1 \
  --example-limit 8
```

## 7. 审查重点

本次测试主要看四件事：

1. `keep` 中的样本是否明显符合边界定义
2. `drop` 中是否主要是越界内容或配置误判
3. `review` 是否集中在灰区而不是大面积主干样本
4. 不同一级赛道的数据集，是否能用统一方法但不同词表完成初筛

这里的“初筛”仍是样本级初筛，不是最终 query routing keep 集合。

## 8. 本轮调参记录

在第一次 spot check 之后，本次测试又做了一轮小幅词表修正，修正原则是：

- 只删除明显造成跨域误伤的歧义词
- 只补充明显属于边界主干、但第一轮漏召回的词组
- 不改变 reader 与总体 pipeline

本轮已记录到 spec 文件中的修正包括：

- `scidqa`：去掉 `rank / score / population` 这类容易误伤 technical QA 的开放域表格负词
- `wikitablequestions`：去掉 `court / authors / gene` 这类跨域歧义负词
- `bioasq`：补充更宽的 biomedical context 正词，并收窄 paper rebuttal 负词
- `housing_qa`：补充“residential evictions / eviction law”这类总纲型 query 的正词组
