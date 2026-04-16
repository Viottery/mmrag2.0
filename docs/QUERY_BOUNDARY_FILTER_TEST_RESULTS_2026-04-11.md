# Query 边界筛选测试结果（2026-04-11）

> 口径说明（2026-04-11 更新）：
> 本文结果属于第一版“样本级边界内初筛”实验结果，不应直接视为最终 `query-only routing subset`。
> 新口径见 [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)。
> 当前文档导航见 [QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md)。

## 1. 相关文档

- 配置记录：[QUERY_BOUNDARY_FILTER_TEST_CONFIG_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_BOUNDARY_FILTER_TEST_CONFIG_2026-04-11.md)
- 总边界稿：[TEXT_BOUNDARY_REVIEW_V1_2026-04-02.md](/home/cxu/mmrag2/docs/TEXT_BOUNDARY_REVIEW_V1_2026-04-02.md)

## 2. 本次测试数据集

1. `wikitablequestions/qa`
2. `housing_qa/questions_aux`
3. `bioasq/qa`
4. `scidqa/qa`

输出根目录：

- `/home/cxu/mmrag2/outputs/boundary_filtering_test_v1`

## 3. 总表

| 数据集 | keep | review | drop | keep 占比 | 备注 |
|---|---:|---:|---:|---:|---|
| `wikitablequestions/qa` | 11794 | 6654 | 48 | 63.77% | 主干 query 基本正确，少量生物医学表格题被压到 review/drop |
| `housing_qa/questions_aux` | 8569 | 248 | 480 | 92.17% | 驱逐流程主干召回很好，但仍有少量边界内法律题被压到 drop |
| `bioasq/qa` | 4432 | 80 | 207 | 93.92% | 生医主干召回很好，剩余 drop 多为定义型或词表覆盖不足 |
| `scidqa/qa` | 2041 | 896 | 0 | 69.49% | 没有 drop，review 主要是证据不够强或术语偏灰区 |

## 4. 各数据集结果

### 4.1 `wikitablequestions/qa`

产物：

- [report.md](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/wikitablequestions_qa_open_domain_table_boundary/report.md)
- [summary.json](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/wikitablequestions_qa_open_domain_table_boundary/summary.json)
- [kept.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/wikitablequestions_qa_open_domain_table_boundary/kept.jsonl)
- [review.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/wikitablequestions_qa_open_domain_table_boundary/review.jsonl)
- [drop.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/wikitablequestions_qa_open_domain_table_boundary/drop.jsonl)

代表性 keep query：

- `which country had the most cyclists finish within the top 10?`
- `what is the number of 1st place finishes across all events?`
- `how long did it take for the new york americans to win the national cup after 1936?`

当前判断：

- keep 的语义非常稳定，已经能代表开放域结构化表格 QA 主干
- review 和 drop 里主要是“碰巧落到生物医学表格内容”的开放域边缘表
- 这说明当前 spec 更像是在筛“开放域通用表格主干”，而不是保留所有可能主题的表格记录

### 4.2 `housing_qa/questions_aux`

产物：

- [report.md](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/housing_qa_questions_aux_housing_eviction_boundary/report.md)
- [summary.json](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/housing_qa_questions_aux_housing_eviction_boundary/summary.json)
- [kept.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/housing_qa_questions_aux_housing_eviction_boundary/kept.jsonl)
- [review.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/housing_qa_questions_aux_housing_eviction_boundary/review.jsonl)
- [drop.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/housing_qa_questions_aux_housing_eviction_boundary/drop.jsonl)

代表性 keep query：

- `Is there a state/territory law regulating residential evictions?`
- `For what cause may a landlord evict a tenant?`
- `What are the secondary methods of service that are permitted for an eviction action?`

当前判断：

- 驱逐、送达、法院、writ、tenant/landlord 主干收得很稳
- `boundary_presence` 词组补上之后，总纲型 query 已经能进入 keep
- 但 `attempt to cure`、`unlawfully evicted remedies` 这类题还有部分落到 drop，说明当前 spec 仍稍偏“程序中心”，还没有完全覆盖全部住房驱逐法边界

### 4.3 `bioasq/qa`

产物：

- [report.md](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/bioasq_qa_biomedical_literature_boundary/report.md)
- [summary.json](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/bioasq_qa_biomedical_literature_boundary/summary.json)
- [kept.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/bioasq_qa_biomedical_literature_boundary/kept.jsonl)
- [review.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/bioasq_qa_biomedical_literature_boundary/review.jsonl)
- [drop.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/bioasq_qa_biomedical_literature_boundary/drop.jsonl)

代表性 keep query：

- `Is Hirschsprung disease a mendelian or a multifactorial disorder?`
- `Are long non coding RNAs spliced?`
- `Has Denosumab (Prolia) been approved by FDA?`

当前判断：

- 生医文献问答主干召回很好
- 剩余 drop 中不少仍是边界内生医 query，但偏“定义型 / 数据库型 / 方法型”表达，当前正词覆盖还不够
- 所以 `bioasq` 现在更像“高精度 keep + 少量保守漏召回”

### 4.4 `scidqa/qa`

产物：

- [report.md](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/scidqa_qa_paper_rebuttal_boundary/report.md)
- [summary.json](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/scidqa_qa_paper_rebuttal_boundary/summary.json)
- [kept.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/scidqa_qa_paper_rebuttal_boundary/kept.jsonl)
- [review.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/scidqa_qa_paper_rebuttal_boundary/review.jsonl)
- [drop.jsonl](/home/cxu/mmrag2/outputs/boundary_filtering_test_v1/scidqa_qa_paper_rebuttal_boundary/drop.jsonl)

代表性 keep query：

- `What happens when using BC on the training data?`
- `How would the results in Table 1 and Table 2 look like if ...`
- `In the experiments, a nearest-neighbor type of graph is used ...`

当前判断：

- 第二轮修正后已经没有 drop
- keep 明显集中在论文 rebuttal / clarification 主干
- review 主要是“只有 metadata 命中，问题表面信号不够强”的灰区

## 5. 当前阶段结论

这轮测试说明：

1. 用当时的第一阶段 boundary filtering pipeline，已经可以把“满足数据集边界的样本”初步筛出来。
2. `wikitablequestions`、`bioasq`、`scidqa` 的第一版 spec 已具备样本级边界初筛可用性，其中 `scidqa` 的表现最稳定。
3. `housing_qa` 也基本可用，但如果要更贴合“整个住房驱逐法边界”，还需要再补一轮词表，把 `cure / remedy / waiver / mediation` 这类边界内法律题更稳地纳入。

但需要明确：

- 这些结论针对的是“整条样本是否落在该数据集边界内”
- 它们并不能自动推出“query 本身已经足够适合作为 routing evaluation 样本”
- 尤其是 `wikitablequestions`，如果 `keep` 主要依赖 `document/title` 的表格结构信息，那么它对 query routing 的价值会弱于样本级边界判断

## 6. 下一步建议

如果继续沿旧口径推进，下一步建议二选一：

1. 继续修 `housing_qa` 和 `bioasq` 的词表，把明显边界内的 false drop 再压下去。
2. 先固定这轮 spec，不再调参，直接从 `kept.jsonl` 里做下一阶段 spot check 或 query independence 抽样。

如果改按新的 query routing 口径推进，下一步则应优先做：

1. 把 filtering 逻辑改成 query-only 主证据模式。
2. 给正向 group 增加 `semantic / modality` 角色。
3. 在 `keep` 判定中显式要求 query 侧命中满足对应角色约束。
