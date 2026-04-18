# Query Context-Independence 完整报告（2026-04-17）

## 1. 报告目的

这份报告完整整理当前 query context-independence 第二阶段筛选的：

- 方法
- 输入数据范围
- 当前正式运行配置
- 运行结果
- 结果解释
- 待讨论问题

这里的“第二阶段”指的是：

1. 第一阶段先用 query-routing filtering 把 query 候选池收缩到更“可分”的集合
2. 第二阶段再判断 query 是否在脱离原始 document / table / image / figure 后仍然独立成立

本报告覆盖的是当前“从头到现在、已经正式跑过的文本、表格、图表/视觉数据集”的统一正式结果。

## 2. 产物位置

### 2.1 代码与配置

- 入口脚本：`scripts/run_query_context_independence_filter.py`
- 核心实现：`src/mmrag/query_selection/context_independence.py`
- 本次正式配置：`configs/query_context_independent_filtering_formal_complete_current.yaml`
- 本次统一输入 manifest：`outputs/query_routing_filtering_complete_current/indices/manifest.json`

### 2.2 输出目录

- 本次正式输出根目录：
  `outputs/query_context_independent_filtering_formal_complete_current`
- 汇总文件：
  `outputs/query_context_independent_filtering_formal_complete_current/all_summaries.json`

每个数据集目录下当前会输出：

- `run_config.json`
- `prompt_preview.json`
- `representative_plan.jsonl`
- `cluster_summary.json`
- `selected_queries.jsonl`
- `selection_index.jsonl`
- `llm_judgments.jsonl`
- `summary.json`

## 3. 方法全流程

## 3.1 阶段 0：边界确定

在做 query 筛选之前，先对每个数据集确定边界定义：

- 数据集本体主要是什么
- 和相邻数据集的非重叠关系是什么
- 哪些 query / 样本明显应该排除

这一步的核心目的是避免第二阶段把“本来就不该进入这个数据集候选池”的 query 混进来。

### 3.1.1 方法设计

当前阶段 0 的方法设计重点不是“给每个数据集写一段描述”，而是先把数据集之间的主分界线固定下来，再让后续筛选围绕这个分界线工作。

核心设计原则是：

- 先确定数据集的主信号来自什么：
  - 文本语义
  - 表格操作
  - 文档字段抽取
  - 图表推理
  - 科学 figure / table 解读
  - 法律 case / procedure
  - 金融报告页与数值推理
- 再明确它与相邻数据集的非重叠关系
- 最后把这些差异落到 `boundary_spec.yaml` / `query_routing_spec.yaml`

这一步本质上是在回答：

- 哪些信号应该被视为正向定义
- 哪些信号应该被视为相邻边界侵入
- 哪些 query 即使“相关”，也不应该进入后续主线

### 3.1.2 为什么边界确定必须先于 query 筛选

如果没有阶段 0，阶段 1 和阶段 2 都会出现系统性混淆：

- 第一阶段会把“主题相关但不属于这个数据集主边界”的 query 也保进来
- 第二阶段会把本来属于别的模态或别的数据集的问题误判成“上下文相关”

所以当前流程里：

- 阶段 0 决定“什么样的问题应该进入候选池”
- 阶段 1 决定“只看 query 时，哪些问题已经足够可路由”
- 阶段 2 决定“这些可路由问题里，哪些还能脱离原始材料独立成立”

## 3.2 阶段 1：query-routing filtering

第一阶段只看 query，目标是筛出：

- routeable
- separable
- 更适合做 routing evaluation 的 query 候选池

这一步不是在问：

- “它是不是这个 benchmark 最典型的原题”

而是在问：

- “只看 query，本条样本是否已经比较清楚地暴露出应被路由到哪个数据集”

当前第一阶段结果使用的是：

- 文本/表格组：`outputs/query_routing_filtering_full_v1`
- 图表/视觉组：`outputs/visual_boundary_formal_runs/query_routing`

并在本轮整理成一个统一 manifest：

- `outputs/query_routing_filtering_complete_current/indices/manifest.json`

### 3.2.1 方法设计

第一阶段的设计目标不是追求 benchmark 中心模板，而是追求：

- routeability
- separability
- query-only 可分性

因此它采用的是 role-aware query routing filter，而不是简单词表命中。

核心设计做法是：

1. 对正向信号按角色拆分：
   - `semantic`
   - `modality`
2. 为每个数据集定义：
   - positive groups
   - negative groups
3. 用 `keep / review / drop` 三段式决策，而不是二分法
4. 把“主题相关但路由指向不够强”的 query 暂时留在 `review`

这里最重要的设计取舍是：

- `keep` 的目标是 “只看 query 就足够暴露路由去向”
- 不是 “它是不是这个 benchmark 最中心的原题”

### 3.2.2 当前第一阶段的产物结构

每个数据集当前会产出：

- `kept.jsonl`
- `review.jsonl`
- `drop.jsonl`
- `summary.json`
- `report.md`

而为了方便第二阶段统一消费，又额外整理成：

- `indices/manifest.json`
- `indices/<dataset>/keep_index.jsonl`

第二阶段实际上读的是：

- manifest
- keep index

而不是直接读每个数据集目录下的 `kept.jsonl`。

### 3.2.3 特殊数据集的第一阶段特殊处理

虽然第一阶段的决策框架统一，但并不是所有数据集都走同一个 reader 或同一种记录视图。

#### `housing_qa`

`housing_qa` 走的是专门的 `housing_questions_aux` reader，而不是 generic unified reader。

原因是它的结构里：

- 问题
- 法条片段
- 州法程序信息

原本就带有更强的结构化法律辅助字段。

这使得第一阶段更容易稳定抓住：

- eviction
- service
- writ
- hearing
- procedure

这一类程序性法律信号。

#### `natural_questions`

`natural_questions` 走的是专门的 `natural_questions_qa` reader，并且 `document_mode = none`。

这意味着：

- 第一阶段尽量只使用 query 本身，不依赖正文内容补强
- 它更符合“开放域 query-only 路由”的设计目标

#### `scirgen_geo`

`scirgen_geo` 走的是 `scirgen_geo_queries` reader，并且优先英文 query。

原因是这个数据集更接近：

- dataset-centric geoscience QA

因此需要优先使用比较规范的 query 表达，而不是混合原始多种表达形态。

#### `chartqa`

`chartqa` 当前 `query_routing_spec` 已经改成直接读取：

- `outputs/chartqa_visual_pipeline/chartqa_boundary_records.json`

也就是消费 visual-proxy export 记录，而不是只靠原始 dataset 读取。

这一步的设计目的是让：

- visual proxy export
- boundary experiment
- query filtering

尽量对齐到同一份 chart 代理视图。

不过要保留一个历史备注：

- 当前正式落盘的一阶段结果里，仍然混有旧 reader 口径的产物
- 因此 `chartqa` 当前适合被理解为“可用的 V1 基线”，而不是已完全统一口径后的最终版

#### `docvqa` / `spiqa` / `scigraphqa` / `finragbench_v` / `mrag_bench`

这几个视觉数据集大量使用 `analysis_view` 作为中间视图，而不是直接让筛选逻辑面对原始样本。

这么做的原因是：

- 原始样本结构复杂
- 视觉字段、caption、page metadata、paper-level 记录展开方式并不统一
- 如果不先做 analysis view，中上层 filtering 逻辑很难共用

其中又有几个更具体的特殊点：

- `scigraphqa`
  - paper-level 样本先展开成 QA-pair level 记录
- `spiqa`
  - 只纳入 `train_val` 和 `test-A`
- `finragbench_v`
  - 当前采用 `query_routing_v2`，因为 `v1` 过窄
- `mrag_bench`
  - 主要保留 image recognition / visual retrieval 风格 query

这些特殊处理的共同目标是：

- 让视觉数据集先被规整成“当前第一阶段能稳定读取和打分”的统一形态
- 再进入 role-aware query routing filter

## 3.3 阶段 2：query context-independence filtering

第二阶段只看 query，不向模型提供：

- `document`
- `title`
- `answer`
- 数据集身份信息

判定目标是：

- `context-independent`

通过条件：

- query 脱离原始材料后，问题本身仍成立

不通过条件：

- query 中的指代对象、图表元素、表项、文档局部章节或隐含主语，只能依赖当前上下文解释

### 3.3.1 方法设计

第二阶段不是逐条简单判别，而是一个“聚类后再判”的设计。

原因有两个：

1. 如果对第一阶段 `keep` 池逐条判定，LLM 成本会过高
2. 同一个高频模板可能在 keep 池里出现大量变体，逐条判定会浪费配额

所以第二阶段的核心设计是：

- 先聚类
- 再在 cluster 里找一个可以通过的代表 query

这意味着当前产物更像：

- 每个语义亚型 / 问法亚型的代表性 context-independent query 集

而不是：

- 所有通过 query 的穷尽式收集

### 3.3.2 为什么上限是每数据集 1000 条

当前 `max_clusters = 1000` 的设计有两个作用：

- 控制成本
- 控制输出集规模

因此对于超大数据集：

- `candidate_count` 可以非常大
- 但最终最多只会访问 `1000` 个 cluster

所以当前结果更适合用：

- `selected / cluster`

来理解，而不适合直接拿：

- `selected / candidate`

来评价方法成败。

## 3.4 当前实现步骤

当前正式实现流程如下：

1. 从第一阶段 manifest 读取每个数据集的 `keep` 池
2. 对 query 做规范化与可选去重
3. 生成 query embedding
4. 在单个数据集内部做 `K <= 1000` 聚类
5. 为每个 cluster 选代表 query 集合
6. 用 LLM 逐个判断代表 query，直到当前 cluster 找到第一个 `pass`
7. 每个 cluster 最多保留 1 条最终 query
8. 输出 cluster 计划、judgment log 和最终 selection index

### 3.4.1 当前判定输入与输出约束

为了尽量把判定约束在 query 本身，当前 prompt 设计明确要求模型：

- 只看 query
- 不假设隐藏 document / answer / title
- 用严格 JSON 返回

核心输出字段是：

- `cot`
- `pass`

同时记录：

- `context_dependency_type`

这使得第二阶段的价值不只是得到一份通过集，还能额外得到：

- 哪种类型的依赖最常出现
- 哪些任务更容易因为 document / figure / graph / page-local reference 被压掉

### 3.4.2 当前并行设计

本次正式运行中，第二阶段 LLM judgment 已经改成：

- cluster 级并行

也就是说：

- 单个 cluster 内仍按代表 query 顺序尝试
- 不同 cluster 之间可以并行发 API 请求

这样既保留了原有“找到第一个 pass 就停”的 cluster 逻辑，也能更好利用并行 API。

## 3.5 当前实现补充

截至本次正式运行，代码已补上：

- 终端进度显示
- LLM judgment 的 cluster 级并行调用

因此当前运行时，控制台能看到：

- 当前数据集
- embedding / clustering 进度
- judgment 完成进度

## 4. 本次正式运行配置

本次正式配置文件：

- `configs/query_context_independent_filtering_formal_complete_current.yaml`

关键参数如下：

- 输入 manifest：
  `outputs/query_routing_filtering_complete_current/indices/manifest.json`
- `selection.max_queries_per_dataset = 1000`
- `selection.max_candidates_per_cluster = 8`
- `clustering.max_clusters = 1000`
- embedding：
  `/home/model/bge-base-en-v1.5`
- clustering：
  `MiniBatchKMeans`
- LLM：
  OpenAI-compatible API
- `response_format = json_object`
- `llm.max_concurrency = 8`

需要说明：

- 当前 embedding 仍优先走本地 `sentence-transformers`
- 真正的上下文无关判定是通过 `.env` 中的 OpenAI-compatible API 完成

## 4.1 图谱数据集为什么没有纳入本次正式运行

本次正式运行明确没有纳入图谱数据集，主要原因不是“概念上不重要”，而是它们目前还没有满足这条统一主线的工程前提。

当前涉及的图谱数据集主要是：

- `lc_quad_2`
- `qald_9_plus`

它们当前存在三类问题。

### 4.1.1 本地状态不一致，尚未完全统一到同一套 graph-QA schema

现有整理显示：

- `lc_quad_2`
  - 仍更接近原始 `data.zip`
  - 本地状态偏 `raw / archive_bundle`
- `qald_9_plus`
  - 已有 `hf_saved`
  - 但字段仍存在多语混合、答案表示不统一的问题

这意味着它们虽然已经开始进入标准化流程，但还没有像当前文本 / 视觉数据集那样，稳定落到同一套第一阶段 manifest 体系里。

### 4.1.2 当前 benchmark 手上更多是“任务定义”，不是“知识载体本体”

图谱数据集当前本地已有的更多是：

- `question`
- `sparql`
- `answer/template`

但没有与之配套的完整知识图谱本体。

也就是说，目前更像是：

- 有 graph QA 任务定义

而不是：

- 已有可以被统一 retrieval / routing / execution 的 graph modality 资源

### 4.1.3 如果要把图谱数据集作为原生模态正式纳入 benchmark，还需要 dump 或等价后端

当前项目原则是不向待评测系统提供预处理后的 graph documents。

在这个前提下，如果要把 `lc_quad_2` 和 `qald_9_plus` 作为原生图谱模态正式纳入 benchmark，就会出现一个额外问题：

- 待评测系统实际访问什么知识源？

当前形成的 open question 是：

- 是否必须配套提供 `Wikidata` / `DBpedia` dump
- 或至少提供等价图谱后端 / 局部子图 / endpoint

因此图谱数据集现在的状态是：

- 可做 question + sparql 层面的标准化
- 可做后续 graph boundary / graph query-routing 的准备工作
- 但还没有和本轮二阶段主线一起进入正式统一运行

## 5. 本次输入数据范围

本轮总共纳入 17 个数据集。

### 5.1 文本 / 表格组（11 个）

- `barexam_qa`
- `bioasq`
- `dochop_qa`
- `housing_qa`
- `natural_questions`
- `omnieval`
- `open_australian_legal_qa`
- `scidqa`
- `scifact`
- `scirgen_geo`
- `wikitablequestions`

### 5.2 图表 / 视觉组（6 个）

- `chartqa`
- `docvqa`
- `finragbench_v`
- `mrag_bench`
- `scigraphqa`
- `spiqa`

### 5.3 当前采用的视觉版本

视觉组里，本轮统一采用的第一阶段版本是：

- `chartqa_qa_query_routing_v1`
- `docvqa_qa_query_routing_v1`
- `mrag_bench_qa_and_corpus_query_routing_v1`
- `finragbench_v_dataset_repo_query_routing_v2`
- `scigraphqa_qa_query_routing_v2`
- `spiqa_dataset_repo_query_routing_v2`

这代表本次已经默认吸收了视觉组中更稳定的 `v2` query-routing 修正版。

### 5.4 本轮未纳入的图谱数据集

本轮未纳入：

- `lc_quad_2`
- `qald_9_plus`

主要原因不是“query 上没有分析价值”，而是：

- 第一阶段统一收缩结果尚未像文本 / 视觉组那样进入正式 manifest
- graph-QA 标准化仍在整理
- graph modality 所需的知识载体交付形态仍未最终拍板

## 6. 总体结果

本次正式运行总体统计如下：

- 数据集数：`17`
- 第一阶段去重后的候选 query 总数：`448974`
- 聚类总数：`12010`
- 第二阶段最终保留 query 总数：`9435`
- LLM judgment 总次数：`19924`

### 6.1 按模态分组汇总

| 分组 | 数据集数 | candidate_count | cluster_count | selected_count | selected/cluster | judgments | judgments/selected |
|---|---:|---:|---:|---:|---:|---:|---:|
| 文本 / 表格 | 11 | 43108 | 7375 | 6156 | 0.835 | 8096 | 1.32 |
| 图表 / 视觉 | 6 | 405866 | 4635 | 3279 | 0.707 | 11828 | 3.61 |
| 总计 | 17 | 448974 | 12010 | 9435 | 0.785 | 19924 | 2.11 |

这里最重要的不是 `selected / candidate`，而是：

- `selected / cluster`

因为当前方法对每个数据集最多访问 `1000` 个 cluster，并且每个 cluster 最多只保留 1 条 query。

换句话说：

- `selected / cluster` 更能反映“当前数据集的一阶段 keep 池里，有多少语义亚型能够在严格定义下找到一个独立成立的问题”

## 7. 分数据集结果

| 数据集 | candidates | clusters | selected | selected/cluster | judgments | judgments/selected | 当前判断 |
|---|---:|---:|---:|---:|---:|---:|---|
| `barexam_qa` | 621 | 480 | 140 | 0.292 | 557 | 3.98 | 可保留，但需要重点复核 |
| `bioasq` | 1594 | 949 | 931 | 0.981 | 959 | 1.03 | 稳定，可直接采用 |
| `dochop_qa` | 1974 | 960 | 908 | 0.946 | 976 | 1.07 | 稳定，可直接采用 |
| `housing_qa` | 145 | 112 | 112 | 1.000 | 112 | 1.00 | 极稳，可直接采用 |
| `natural_questions` | 22717 | 1000 | 971 | 0.971 | 1321 | 1.36 | 稳定，可直接采用 |
| `omnieval` | 972 | 749 | 396 | 0.529 | 851 | 2.15 | 可采用，但要保留备注 |
| `open_australian_legal_qa` | 975 | 795 | 636 | 0.800 | 815 | 1.28 | 稳定，可直接采用 |
| `scidqa` | 294 | 226 | 159 | 0.704 | 237 | 1.49 | 可采用 |
| `scifact` | 155 | 121 | 114 | 0.942 | 123 | 1.08 | 稳定，可直接采用 |
| `scirgen_geo` | 11035 | 1000 | 996 | 0.996 | 1020 | 1.02 | 极稳，可直接采用 |
| `wikitablequestions` | 2626 | 983 | 793 | 0.807 | 1125 | 1.42 | 稳定，可直接采用 |
| `chartqa` | 12380 | 1000 | 844 | 0.844 | 1869 | 2.21 | 可保留，作为严格基线 |
| `docvqa` | 10006 | 1000 | 767 | 0.767 | 2398 | 3.13 | 可保留，作为严格基线 |
| `finragbench_v` | 773 | 581 | 117 | 0.201 | 722 | 6.17 | 需要重点讨论 |
| `mrag_bench` | 69 | 54 | 11 | 0.204 | 68 | 6.18 | 需要重点讨论 |
| `scigraphqa` | 216963 | 1000 | 615 | 0.615 | 4934 | 8.02 | 可保留，但需要保留强备注 |
| `spiqa` | 165675 | 1000 | 925 | 0.925 | 1837 | 1.99 | 可保留，结果相对健康 |

## 8. 结果解读

## 8.1 文本 / 表格组整体较稳

文本 / 表格组最明显的信号是：

- 多数数据集的 `selected/cluster` 很高
- `judgments/selected` 接近 `1.0 ~ 1.5`

这说明：

1. 第一阶段 keep 池本身质量较高
2. 第二阶段严格定义和文本/表格任务的 query 形态总体相容
3. 对很多 cluster，代表 query 的第一条或前两条就能过

最稳定的几类：

- `housing_qa`
- `bioasq`
- `dochop_qa`
- `natural_questions`
- `scifact`
- `scirgen_geo`

## 8.2 视觉 / 图表组呈现出更明显的“标准张力”

视觉 / 图表组不是“完全不能做第二阶段”，但它们更清楚地暴露出一个方法学问题：

- 很多视觉任务的 query，本来就天然依赖 image / page / figure / graph 的局部对象

因此，当第二阶段使用的是严格标准：

- “离开原始材料，问题本身仍应成立”

就会自然压掉大量 query。

这在以下数据集上表现尤其明显：

- `finragbench_v`
- `mrag_bench`
- `scigraphqa`
- `docvqa`

## 8.3 `selected/candidate` 对大数据集并不公平

像：

- `scigraphqa`
- `spiqa`
- `natural_questions`
- `scirgen_geo`

它们的候选 query 非常大，但 cluster 数被限制在 `1000`。

所以更合理的看法是：

- `selected/candidate` 很低，不代表方法失效
- 更重要的是 `selected/cluster`

例如：

- `spiqa` 的 `selected/candidate` 只有 `0.0056`
- 但 `selected/cluster = 0.925`

这说明：

- 它不是“几乎没有上下文无关 query”
- 而是“海量候选里，当前方法最多只在 1000 个 cluster 里各取 1 个代表”

## 9. 失败类型分布

失败类型统计来自各数据集的 `llm_judgments.jsonl`。

## 9.1 文本 / 表格组常见失败类型

文本 / 表格组里最常见的是：

- `deictic_reference`
- `implicit_subject`
- `specific_entity`
- `case_reference`
- `event_reference`

这说明第二阶段对以下情况会比较严格：

- “它们 / 该公司 / 这一项” 之类的隐含主语
- 未说明具体对象的专名引用
- 明显依赖个案或局部场景的问法

代表例子：

- `open_australian_legal_qa`
  失败几乎都来自 `case_reference`
- `omnieval`
  失败主要来自 `implicit_subject`
- `barexam_qa`
  失败中有不少 `document_specific` / `specific_event`

## 9.2 视觉 / 图表组常见失败类型

视觉 / 图表组的失败类型更集中，主要是：

- `document_reference`
- `graph_reference`
- `figure_reference`
- `image_reference`
- `dataset_reference`
- `chart_reference`

这表明：

- 当前严格标准对视觉任务天然更苛刻
- 很多 query 明显表达了模态意图，但仍被判成“必须依赖当前图/页/图表对象”

几个最明显的数据集：

- `chartqa`
  失败以 `deictic_reference / chart_reference / graph_reference` 为主
- `docvqa`
  失败以 `implicit_subject / document_reference` 为主
- `scigraphqa`
  失败以 `graph_reference / figure_reference` 为主
- `spiqa`
  失败以 `dataset_reference / figure_reference / metric_reference` 为主
- `finragbench_v`
  失败以 `document_reference / document_specific` 为主
- `mrag_bench`
  失败以 `anaphoric_reference / deictic_reference / image_reference` 为主

## 10. Spot Check 观察

为了避免只看统计数字，本轮对部分数据集做了 spot check。

## 10.1 文本组 spot check

`natural_questions` 的通过样本大多符合预期，例如：

- `when does the new season start on television`
- `where is the love what is this song about`
- `who sings the song what do i stand for`

这些问题都能脱离原始材料成立。

失败样本也符合预期，例如：

- `where did they film the movie forever my girl`

这里的 `they` 需要额外上下文或被模型视为指代不明。

## 10.2 图表 / 视觉组 spot check

`chartqa` 中一部分通过样本是合理的，例如：

- `Which country has the highest sales revenue?`
- `How much of the total revenue was attributed to sales of vinyl?`

但失败样本也显示出标准确实比较严格，例如：

- `What's the average sales number for the last two years?`

它会因为隐含主语不明确而失败。

`docvqa` 和 `mrag_bench` 的 spot check 还提示出另一个问题：

- 存在少量边界通过样本，直观上仍然带有明显 document/image-local 指向

例如：

- `What is the date given?`
- `Can you identify the exact make and model of this car?`

这说明当前 prompt 虽然整体可用，但对一部分视觉 / 文档局部问题仍可能略偏宽。

当前更合理的理解是：

- 这不否定本次基线结果
- 但如果后续要求更高精度，还应在视觉组上继续收紧 prompt 或加规则层

## 11. 当前结论

当前这版第二阶段结果，我建议这样使用。

## 11.1 可以直接作为当前严格基线保留

- `bioasq`
- `dochop_qa`
- `housing_qa`
- `natural_questions`
- `open_australian_legal_qa`
- `scidqa`
- `scifact`
- `scirgen_geo`
- `wikitablequestions`

这些数据集的结果可以直接作为：

- 当前严格版 context-independent 子集

## 11.2 可以保留，但需要保留备注

- `omnieval`
- `chartqa`
- `docvqa`
- `spiqa`
- `scigraphqa`

保留备注的原因包括：

- 视觉任务和严格定义之间天然存在张力
- 或失败压力较高
- 或通过样本里存在少量边界例子

## 11.3 需要重点讨论后再决定是否直接采用

- `barexam_qa`
- `finragbench_v`
- `mrag_bench`

原因：

- 通过率相对偏低
- judgment 压力高
- 任务本体和当前严格标准的兼容性值得再确认

## 12. 当前最重要的待讨论问题

### 12.1 是否要给视觉组单独定义更宽的第二阶段标准

当前最关键的问题不是代码，而是标准：

- 文本 / 表格组和视觉组是否应共享完全相同的 `context-independent` 判据？

如果继续坚持当前严格定义：

- 本次结果完全合理，可直接保留为 strict baseline

如果后续目标是：

- 做 query-only routing，但允许 query 保留明确的 image / page / figure 指向

那么视觉组应考虑单独定义更宽的第二阶段标准。

### 12.2 是否要给视觉 / 文档任务加更强的规则层

当前 `docvqa`、`mrag_bench` 的少量通过样本表明：

- 纯 prompt 仍会放过一部分边界问题

后续如果需要提高 precision，可考虑增加：

- image / page / figure / graph / table 局部指代规则
- `this / here / given / shown` 等更强 hard-drop 规则

### 12.3 是否需要把“严格版”和“模态意图保留版”并行维护

当前最现实的工程方案可能不是二选一，而是同时维护两套二阶段子集：

1. strict context-independent
2. modality-intent-retained

这样：

- 文本组仍可用严格版
- 视觉组则能保留更多对 routing 仍有意义的 query

## 13. 当前推荐动作

1. 保留本次结果，作为当前严格版二阶段正式基线。
2. 下游实验若优先看文本/表格任务，可直接使用当前 `selected_queries.jsonl`。
3. 对视觉组，先不要急着推翻结果，而是把它解释成：
   - “严格 context-independent 标准下的保守子集”
4. 优先抽查以下数据集的 `llm_judgments.jsonl`：
   - `mrag_bench`
   - `finragbench_v`
   - `docvqa`
   - `scigraphqa`
5. 如果后续希望视觉组保留更多样本，再讨论是否单独定义更宽的第二阶段标准。

## 14. 一句话结论

本次第二阶段已经成功产出一版完整、统一、可复现的 strict context-independent query 子集。

对文本 / 表格组，这版结果已经足够稳定；
对图表 / 视觉组，这版结果同样有价值，但更适合被理解为：

- 一个严格保守的基线
- 而不一定是最终唯一采用的标准。
