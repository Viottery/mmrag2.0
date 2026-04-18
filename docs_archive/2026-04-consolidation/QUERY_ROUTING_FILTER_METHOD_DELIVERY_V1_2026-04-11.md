# Query Routing 过滤方法交付稿（2026-04-11）

## 1. 交付目标

本文交付的是一套面向 `routing evaluation` 的 `query-only` 过滤方法，而不是旧版的样本级边界筛选。

它回答的问题是：

- 如何从某个数据集已有 query 中，筛出更适合做路由评测的 query 子集？
- 如何确保 `keep` 里的 query 本身就有足够强的可分性，而不只是“最像原 benchmark 模板”？
- 如何让 `review` 和 `drop` 也保持可解释？

相关前提文档：

- [TEXT_BOUNDARY_REVIEW_V1_2026-04-02.md](/home/cxu/mmrag2/docs/TEXT_BOUNDARY_REVIEW_V1_2026-04-02.md)
- [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)
- [QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md](/home/cxu/mmrag2/docs/QUERY_FILTERING_DOCS_GUIDE_2026-04-16.md)

## 2. 文档定位

这篇文档描述的是：

- query-routing 的第一阶段过滤方法

它负责解决的是：

- 哪些 query 在只看 query 本身时，已经足够暴露出目标路由去向

它不负责解决的是：

- query 是否脱离原始文档后仍然成立

后者属于第二阶段：

- [QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md)

## 3. 方法名称

本次交付的方法可以统一称为：

- `Role-Aware Query Routing Filter`

中文可表述为：

- `基于角色约束的 Query Routing 过滤方法`

这里的 `role` 指的是 query 中不同类型的正向信号角色，例如：

- `semantic`
- `modality`

## 4. 和旧版 boundary filtering 的区别

旧版 boundary filtering 主要回答：

- 这条样本整体是否落在数据集边界内

因此它允许综合使用：

- `query`
- `template`
- `title`
- `document`
- `answer`

本次交付的方法改为回答：

- 这条 query 本身是否已经足够暴露出目标路由去向

因此：

- `keep` 的核心证据必须来自 `query`
- `title/document` 不能再作为 `keep` 的主证据
- `review` 用来容纳只暴露出单一轴信号的 query
- `drop` 用来排除 query 指向性不足或靠文档补证才能判断的样本

## 5. 核心设计

### 4.0 当前口径修正

经过后续抽样和全量复核，这套方法的实际目标需要明确修正为：

- `keep` 追求的是 `separable-for-routing`
- 不是 `most-prototypical-for-benchmark`

因此后续优化时，应优先修正三类问题：

1. 把某一类 benchmark 常见问法误当成 keep 的必要条件
2. 负词过宽，导致本来可分的 query 被误伤
3. 为了追求高纯度，把本应作为“剩余可分区”的集合收得过窄

相对地，真正不应轻易放松的是：

1. 能把 query 推向其他已分析数据集的强负信号
2. 明确指向图、表、页码、figure/table 等证据需求的模态词
3. 需要依赖 document/title 才能成立的补证逻辑

### 4.1 基本输入

每个数据集仍使用一份 YAML spec。

在 query routing 口径下，spec 需要显式声明：

- `positive_groups`
- `negative_groups`
- 每个正向 group 的 `role`
- `decision.mode: query_routing`
- `keep/review` 的 query 侧阈值

本次已交付的代表性 spec：

- [wikitablequestions query spec](/home/cxu/mmrag2/data/processed/boundaries/wikitablequestions/qa/query_routing_spec.yaml)
- [housing_qa query spec](/home/cxu/mmrag2/data/processed/boundaries/housing_qa/questions_aux/query_routing_spec.yaml)
- [bioasq query spec](/home/cxu/mmrag2/data/processed/boundaries/bioasq/qa/query_routing_spec.yaml)
- [scidqa query spec](/home/cxu/mmrag2/data/processed/boundaries/scidqa/qa/query_routing_spec.yaml)

### 4.2 两条主轴

#### `wiki-based`

`wiki-based` 的 query routing 主要强调：

- query 是否暴露模态需求

但在“可分优先”的口径下，应避免把开放域 query 收成只剩下最模板化的一小撮。更稳妥的做法是：

- 模态信号主导
- 语义槽位信号只做辅助收紧
- 只要 query 已明显指向文本型或表格型开放域需求，就不必额外追求非常强的数据集中心感

以 `wikitablequestions` 为例：

- `modality`：`how many / total / highest / most / rank / attendance`
- `semantic`：`country / nation / medals / season / team / hospital beds`

只有两者都出现时，query 才进入更稳定的 `keep`。

#### `vertical-domain`

垂域数据集仍然需要同时建模两类信号：

- `semantic`：领域语义
- `modality`：任务形态 / 证据形态 / 问法形态

但 `keep` 不应机械地总是要求这两轴同时强命中。更合理的规则是：

- 如果 `semantic + modality` 都强，优先进入 `keep`
- 如果某一轴本身已经足够把该 query 与邻近数据集分开，也可以进入 `keep`
- 是否允许这种放宽，应由该数据集与相邻边界的实际重叠风险决定

如果只暴露一轴，则优先进入 `review`。

### 4.3 当前决策逻辑

当前实现已支持以下约束：

1. `keep_min_query_positive_groups`
2. `review_min_query_positive_groups`
3. `keep_min_query_positive_groups_by_role`
4. `review_min_query_positive_groups_by_role`

当前代码入口：

- [filtering.py](/home/cxu/mmrag2/src/mmrag/boundary/filtering.py)
- [filter_by_boundary.py](/home/cxu/mmrag2/scripts/filter_by_boundary.py)

本次实现还新增了以下输出信息，便于复核：

- `query_positive_groups`
- `query_positive_group_counts_by_role`
- `analysis.decision_mode`
- `analysis.semantic_view_fields`
- `mean_query_positive_groups_by_decision`

## 6. 分步设计流程

本次方法设计不是直接拍 spec，而是按下面顺序推进。

### 第一步：澄清目标

先把“数据集边界定义”和“query routing subset”彻底拆开。

对应文档：

- [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)

### 第二步：检查 query 是否真的存在稳定信号轴

先看代表性数据集的 query 样本是否具备可抽取的 query 侧信号。

本轮确认到：

- `wikitablequestions` 有稳定的表格操作词和开放域结构化槽位词
- `housing_qa` 有稳定的住房驱逐语义词和法律程序/规则词
- `bioasq` 有稳定的生医实体/疾病词和生医问答任务词
- `scidqa` 有稳定的技术语义词和论文实验/结果/澄清词

### 第三步：按 role 组织词组

不是再做一个大词袋，而是把词组拆成：

- `semantic`
- `modality`
- `negative`

这样后续审查时可以直接回答：

- 这个 query 为什么只是 `review`？
- 是少了语义，还是少了模态？

### 第四步：先做小规模 pilot

本次统一用 `400` 条样本做 pilot，检查：

1. `keep` 是否明显更“像路由 query”
2. `review` 是否主要是单轴信号
3. `drop` 是否主要是 query 指向性不足

### 第五步：点名检查失败模式

本轮至少做了两类失败检查：

1. 旧版 `wikitablequestions` 中那些靠 `document/title` 才进 `keep` 的样本是否被压下去
2. 新版 `bioasq` 是否存在词表误伤

### 第六步：做一轮必要修正

本轮已完成一处明确修正：

- 从 `bioasq` 的 `legal_context` 负组中移除 `eviction`

原因：

- 它会误伤生物学里的 `nucleosome eviction`

这是一个典型例子，说明 query routing 过滤必须做失败样本复核，而不能只看总表。

后续复核中又进一步确认：

- 过窄的问句模板会把本来可分的 query 压进 `review`
- 过宽的负词会把本来同域的 query 误打成 `drop`
- 某些数据集适合保留为“剩余可分区”，而不适合再强行收成 benchmark 中心模板

## 7. 最终 pilot 设置

最终 pilot 命令为：

```bash
cd /home/cxu/mmrag2

/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/filter_by_boundary.py \
  data/processed/boundaries/wikitablequestions/qa/query_routing_spec.yaml \
  data/processed/boundaries/housing_qa/questions_aux/query_routing_spec.yaml \
  data/processed/boundaries/bioasq/qa/query_routing_spec.yaml \
  data/processed/boundaries/scidqa/qa/query_routing_spec.yaml \
  --output-root outputs/query_routing_filtering_pilot_final \
  --limit 400 \
  --example-limit 6
```

输出根目录：

- [query_routing_filtering_pilot_final](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final)

各数据集报告：

- [wikitablequestions report](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final/wikitablequestions_qa_query_routing_v1/report.md)
- [housing_qa report](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final/housing_qa_questions_aux_query_routing_v1/report.md)
- [bioasq report](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final/bioasq_qa_query_routing_v1/report.md)
- [scidqa report](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final/scidqa_qa_query_routing_v1/report.md)

## 8. pilot 结果总表

| 数据集 | keep | review | drop | keep 占比 | 当前解释 |
|---|---:|---:|---:|---:|---|
| `wikitablequestions` | 59 | 203 | 138 | 14.75% | 过滤后只保留最强的表格导向 query，明显比旧版更严格。 |
| `housing_qa` | 254 | 97 | 49 | 63.50% | 该集 query 天然模板化且 query 本身就强带法律框架，因此高 keep 是合理现象。 |
| `bioasq` | 165 | 66 | 169 | 41.25% | 标准生医 factoid/list/clinical query 保留较好，但泛化问法仍偏保守。 |
| `scidqa` | 56 | 148 | 196 | 14.00% | 只保留最强的 paper rebuttal / experiment / result 型 query，筛得最严格。 |

额外可解释性指标：

- `wikitablequestions`：`keep` 平均 query 正向组数 `2.49`，`drop` 仅 `0.01`
- `housing_qa`：`keep` 平均 query 正向组数 `2.10`
- `bioasq`：`keep` 平均 query 正向组数 `2.27`
- `scidqa`：`keep` 平均 query 正向组数 `2.11`，`drop` 为 `0.0`

## 8. 代表性验证结论

### 8.1 `wikitablequestions`

正向样本：

- `who won the most gold medals?` -> `keep`
- `how many gold medals did australia and switzerland total?` -> `keep`

这类 query 同时具备：

- 表格操作导向
- 开放域结构化槽位

边缘样本：

- `does pat or john have the highest total?` -> `review`
- `what is the only hospital to have 6 hospital beds?` -> `review`

这类样本后续应谨慎复核：

- 如果它已经明显表现出表格操作倾向，就不应仅仅因为缺少某些开放域槽位词而被长期压在 `review`

## 9. 当前优化方向

基于全量运行和人工抽样，后续优化应优先遵循下面的顺序：

1. 先修明显错误：
   - 误伤性的负词
   - 过窄的 query 模板词
2. 再放宽不必要的角色硬约束：
   - 只在确实防止与邻近数据集混淆时，才保留强制 `semantic + modality`
3. 最后才扩大领域词表：
   - 词表扩张应服务于“可分”，而不是为了追求 recall 盲目增大

一句话总结就是：

- 先修错杀
- 再放宽过窄的 keep 条件
- 最后才考虑扩边

前者主要只有模态信号，后者主要只有语义信号，因此落到 `review` 是符合方法目标的。

负向样本：

- `alfie's birthday party aired on january 19. what was the airdate of the next episode?` -> `drop`

这说明新方法已经成功压掉了旧版那类“主要靠 document/title 才看出表格感”的 query。

### 8.2 `housing_qa`

正向样本：

- `Is there a state/territory law regulating residential evictions?` -> `keep`
- `Does the law require the tenant to respond to an eviction action before a hearing?` -> `keep`

这类 query 同时具备：

- 住房驱逐语义
- 法律规则/程序形态

边界外样本：

- `Does the law regulating residential evictions specify the type(s) of landlord(s) regulated?` -> `review`
- `With regards to eviction law, does the jurisdiction have separate legal provisions for different types of landlords?` -> `drop`

这说明负向组已经能把 `landlord taxonomy` 这类与核心驱逐程序边界不一致的问题压下去。

### 8.3 `bioasq`

正向样本：

- `Which miRNAs could be used as potential biomarkers for epithelial ovarian cancer?` -> `keep`
- `Which currently known mitochondrial diseases have been attributed to POLG mutations?` -> `keep`
- `Are there any urine biomarkers for chronic kidney disease?` -> `keep`

这些 query 同时具备：

- 明确生医实体/疾病语义
- 明确的生医 factoid/list/clinical-style 任务形态

边缘样本：

- `Is RET the major gene involved in Hirschsprung disease?` -> `review`
- `Is the monoclonal antibody Trastuzumab (Herceptin) of potential use in the treatment of prostate cancer?` -> `review`

这类 query 语义强，但任务形态暴露较弱，因此进入 `review`。

保守 drop：

- `Does metformin interfere thyroxine absorption?` -> `drop`
- `What is the effect of ivabradine in heart failure after myocardial infarction?` -> `drop`

当前解释是：

- 方法对“简短但仍明显属于生医”的 query 还偏保守
- 这类样本并非错域，而是 query 自身暴露出的第二轴信号不足

### 8.4 `scidqa`

正向样本：

- `How would the results in Table 1 and Table 2 look like ...` -> `keep`
- `Discuss the computational complexity of the proposed method.` -> `keep`
- `In the experiments, a nearest-neighbor type of graph is used ...` -> `keep`

这类 query 同时具备：

- 技术语义
- 论文 rebuttal / experiment / result / clarification 形态

边缘样本：

- `What happens when using BC on the training data?` -> `review`

这类 query 主要暴露了实验/澄清形态，但技术语义轴不够强。

负向样本：

- `What is the focus of this work?` -> `drop`
- `How does fixed weight sharing work?` -> `drop`

当前解释是：

- 它们虽然仍属于数据集内部问题
- 但 query 本身的路由诊断价值偏弱，不适合作为高质量 routing keep

## 9. 当前方法的正确性判断

基于本轮设计与 pilot，我认为当前方法已经满足以下正确性要求：

1. `keep` 不再依赖 `document/title` 才成立。
2. `review` 对“只暴露单轴信号”的样本有稳定承接能力。
3. `drop` 不再只是“边界外”，还明确承接“query 指向性不足”的样本。
4. 输出具备可解释性，因为每条结果都保留了 `query_positive_groups` 和 `role`。

## 10. 当前方法的可行性判断

当前方法已经具备工程可行性，原因有三点：

1. 它不依赖模型推断，纯规则即可全量跑通。
2. spec 结构统一，跨数据集迁移成本低。
3. 运行速度足够快，`400` 条 pilot 基本都在秒级完成。

但它也有明确边界：

1. 对短 query、弱显式 query、公式型 query，会偏保守。
2. 对 `bioasq` 这种语义很强但问法较平的集合，`drop` 里仍会有一部分“边界内但不够诊断”的样本。
3. 对 `scidqa` 这种高度 technical 的集合，如果 query 不出现足够强的 paper-style 词，方法会主动降到 `review/drop`。

这不是 bug，而是当前方法为了保证路由评测子集质量所做的精度优先取舍。

## 11. 建议的使用方式

后续建议统一按下面顺序推进：

1. 先完成数据集边界定义。
2. 再写 `query_routing_spec.yaml`。
3. 先跑 `400` 条左右的 pilot。
4. 点名检查 `keep / review / drop`。
5. 如果发现词表误伤或单轴误判，再做一轮小修。
6. 冻结 spec 后再跑全量。

## 12. 当前交付内容

本次已经交付：

1. query routing 需求澄清文档
2. 支持 `query-only + role-aware` 的 filtering 实现
3. 四个代表数据集的 query routing spec
4. 一组最终 pilot 结果
5. 本交付说明文档

对应核心文件：

- [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)
- [filtering.py](/home/cxu/mmrag2/src/mmrag/boundary/filtering.py)
- [wikitablequestions query spec](/home/cxu/mmrag2/data/processed/boundaries/wikitablequestions/qa/query_routing_spec.yaml)
- [housing_qa query spec](/home/cxu/mmrag2/data/processed/boundaries/housing_qa/questions_aux/query_routing_spec.yaml)
- [bioasq query spec](/home/cxu/mmrag2/data/processed/boundaries/bioasq/qa/query_routing_spec.yaml)
- [scidqa query spec](/home/cxu/mmrag2/data/processed/boundaries/scidqa/qa/query_routing_spec.yaml)
- [pilot output root](/home/cxu/mmrag2/outputs/query_routing_filtering_pilot_final)
