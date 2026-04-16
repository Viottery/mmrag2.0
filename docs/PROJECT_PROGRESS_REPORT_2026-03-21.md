# mmRAG2.0 项目阶段进度报告

更新时间：`2026-03-23`

## 1. 报告用途

本文档用于整理项目截至目前的阶段性进展，重点服务于两类目标：

- 作为当前工作状态的统一记录
- 作为后续 `2` 分钟进度汇报 PPT 的内容底稿

本报告聚焦以下五部分：

1. 数据集整理情况
2. 边界确定流程
3. 当前可运行的筛选 demo
4. 已经明确的正式科研版筛选方法
5. 若干测试案例的效果与当前结论

## 2. 当前阶段总览

截至目前，项目已经从“数据集本地化与统一访问”推进到“边界分析、筛选 demo 与科研版方法定型”阶段，形成了一条较完整的闭环：

1. 用统一注册表和访问接口管理本地 benchmark 数据
2. 对已落盘数据做 first-pass 分析，理解字段、文本结构与主题线索
3. 对代表性数据集执行边界分析实验，形成可解释的语义社群
4. 人工归纳数据集边界
5. 在边界确定后，构建低成本的 `keep / review / drop` 筛选 demo
6. 明确第一阶段正式科研版参数协议：`family-level calibration + dataset-level overlay`

当前的核心特点是：

- 数据访问逐步统一
- 边界定义流程已经跑通
- 筛选流程已有可运行 demo
- 第一阶段正式科研版方法已经明确
- 对中等规模和超大规模数据集都做了验证

## 3. 数据集整理进展

### 3.1 本地数据盘点

根据 [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)，当前 `data/raw/` 的整体情况如下：

- 本地数据总量约 `341G`
- 已登记 artifact 总数：`34`
- 状态统计：`ready 33 / manual 1`
- 完整性统计：`standardized 14 / raw 12 / repo_only 4 / placeholder 3 / missing 1`

这说明项目的数据侧已经从“零散下载”进入“有注册表、有审计、有访问分级”的状态。

### 3.2 统一访问与可直接使用的数据

当前项目已经具备一套统一的数据准备与访问框架，入口见：

- [README_data_prep.md](/home/cxu/mmrag2/README_data_prep.md)
- [DATA_ACCESS_INTERFACE.md](/home/cxu/mmrag2/docs/DATA_ACCESS_INTERFACE.md)
- [UNIFIED_DATASET_ACCESS.md](/home/cxu/mmrag2/docs/UNIFIED_DATASET_ACCESS.md)

其中，可直接结构化读取的 artifact 已包括：

- `bioasq/qa`
- `bioasq/corpus`
- `chartqa/qa`
- `dochop_qa/qa`
- `docvqa/qa`
- `open_australian_legal_qa/qa`
- `open_australian_legal_qa/corpus`
- `qald_9_plus/qa`
- `scidqa/qa`
- `scifact/corpus`
- `scifact/claims`
- `scigraphqa/qa`
- `scirgen_geo/qa`
- `wikitablequestions/qa`

此外，以下原始快照虽然还未统一标准化，但已经可以直接用于分析与实验：

- `housing_qa/questions_aux`
- `housing_qa/questions`
- `housing_qa/statutes`
- `natural_questions/qa`
- `mrag_bench/qa_and_corpus`
- `omnieval/qa`
- `omnieval/corpus`
- `spiqa/dataset_repo`
- `finragbench_v/dataset_repo`

当前真正仍未补齐的数据本体只剩：

- `chemlit_qa/upstream_placeholder`

### 3.3 First-pass 分析覆盖度

根据 [first_pass_analysis/INDEX.md](/home/cxu/mmrag2/outputs/first_pass_analysis/INDEX.md)，当前 first-pass 分析已经覆盖：

- `18` 个 dataset
- `24` 个 artifact

这意味着：

- 数据集不再只停留在“已经下载”
- 大部分重点数据已经有基础字段观察、词频线索和样例证据
- 后续边界定义与筛选不是凭直觉推进，而是建立在已有分析产物之上

## 4. 边界确定流程：当前已经跑通的方法

### 4.1 方法目标

边界确定流程的目标，不是简单做聚类展示，而是回答：

- 一个数据集主要在做什么
- 它的主干内容与边缘内容分别是什么
- 后续应该保留什么、排除什么、或进入复核什么

当前方法论与工程说明见：

- [BOUNDARY_THEORY_AND_METHODOLOGY.md](/home/cxu/mmrag2/docs/BOUNDARY_THEORY_AND_METHODOLOGY.md)
- [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)

### 4.2 当前边界确定流程

当前已经验证通过的边界确定流程如下：

1. 对数据集做 first-pass 分析，识别主字段、长度分布、主题线索词和噪声模式
2. 基于词频和文本长度做 lexical bucketing
3. 在每个 bucket 内均匀抽样，控制成本并覆盖头部与长尾
4. 将 `question + answer + document title + document snippet/excerpt` 拼成联合语义输入
5. 用本地 embedding 模型做编码、聚类与二维可视化
6. 结合 cluster 关键词、代表性 QA 和代表性 document，人工归纳数据集边界

当前实验设置见：

- [boundary_experiments/INDEX.md](/home/cxu/mmrag2/outputs/boundary_experiments/INDEX.md)

### 4.3 当前流程的意义

该流程已经证明：

- 在中等规模数据集上，可以较快恢复可解释的主题簇
- 在超大规模开放域数据集上，也能通过“先分桶、后抽样、再 embedding”的方式控制成本
- 边界最终仍由人工定义，但已有较充分的证据支撑

## 5. 边界筛选流程：当前 demo 与正式科研版

### 5.1 目标

在边界已经人工确定后，需要从全量数据中筛出满足边界约束的 `QAD` 候选。  
当前的设计目标是：

- 保留全量扫描
- 不滥用大模型
- 保持可解释性
- 产出 `keep / review / drop`

当前 demo 文档见：

- [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)
- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)

### 5.2 当前筛选逻辑

当前 demo 采用三段式判定：

1. `hard_drop / hard_keep`
2. `positive_groups / negative_groups` 组级加权打分
3. 可选 `prototype margin` 加分

最后根据阈值输出：

- `keep`
- `review`
- `drop`

代码入口：

- [boundary filtering module](/home/cxu/mmrag2/src/mmrag/boundary/filtering.py)
- [generic CLI](/home/cxu/mmrag2/scripts/filter_by_boundary.py)
- [demo CLI](/home/cxu/mmrag2/scripts/run_boundary_filter_demo.py)

### 5.3 当前 demo 的工程状态

当前 demo 已具备：

- 全量扫描能力
- streaming 落盘
- 运行时间统计
- 规则/原型计算量统计
- 语义摘要与样例输出
- `comparison_report.md` 汇总输出

同时，当前 demo 仍保留一个明确限制：

- `natural_questions` 的正式 demo 为了稳定全量吞吐，reader 当前配置为 `document_mode: none`，因此它更接近 `QA/title` 边界筛选，而不是最终科研版的完整 `QAD` 判定

### 5.4 已确定的正式科研版方法

当前项目已经接受的正式科研版口径是：

1. 第一阶段 `boundary filtering` 与第二阶段 `query independence` 必须分开。
2. 第一阶段不对每个数据集单独重做整套参数，而是采用 `family-level calibration + dataset-level overlay`。
3. 第二阶段只在第一阶段筛出的候选中做固定量分层抽样，再用大模型判断 query 是否独立成立。

当前正式科研版方法说明见：

- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)

### 5.5 第一阶段正式科研版参数流程

第一阶段正式方法建议按以下步骤推进：

1. 先按数据特征划分 `family`，例如：
   - `structured-domain QA`
   - `open-domain QA`
   - `document-centric / OCR-noisy QA`
2. 在每个 family 中选择少数代表性数据集做 calibration，例如：
   - `housing_qa/questions_aux`
   - `natural_questions/qa`
   - `docvqa/qa`
3. 从以下证据构建词表候选池：
   - 人工边界定义
   - first-pass 高频词与 TF-IDF 词
   - cluster 关键词
   - 高置信正负样例中的短语
   - metadata/source/template 中稳定模式
4. 把词表拆成四层资产：
   - `anchor lexicon`
   - `support lexicon`
   - `exclusion lexicon`
   - `noise lexicon`
5. 在 family 级建立 `base spec`，内容包括：
   - 默认字段权重
   - core group weights
   - core 阈值策略
6. 再为具体数据集补一个 `dataset overlay`，只放：
   - dataset-specific 同义词
   - source/template 噪声词
   - 少量 hard rules
7. 通过小规模 calibration set 校准以下参数：
   - `query / title / document` 字段权重
   - positive / negative group weight
   - bonus / penalty
   - `t_keep / t_drop`
8. 约束原则是：
   - `query > title > document`
   - `document` 必须参与，但权重低于 `query`
   - `document` 不能单独把样本推入 `keep`
   - `review` 作为 `t_drop` 和 `t_keep` 之间的灰区

### 5.6 为什么不逐数据集完整标注

正式方法不要求对每个数据集都做完整标注。更合理的策略是：

- 在代表性数据类型上做 calibration
- 对新数据集只做小规模 spot check

也就是说：

- 标注的是“方法在某类数据上的有效性”
- 而不是“每个数据集都要单独训练一套筛选器”

这既控制了科研成本，也更符合多数据集 benchmark 场景。

### 5.7 当前状态：demo 已落地，正式方法已明确

截至目前：

- demo 版已经能运行并产出结果
- 正式科研版方法已经在文档层面明确
- 但 family base、dataset overlay、校准集与第二阶段 independence 还没有完全编码落地

## 6. 三个代表性测试案例

## 6.1 Case A: `housing_qa/questions_aux`

### 数据特点

- 中等规模
- 结构清晰
- 文本高度围绕租赁驱逐法律程序
- 很适合作为方法验证的正向案例

### 边界分析实验结果

见：[housing boundary experiment report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)

关键结果：

- 输入记录：`9297`
- 抽样记录：`1200`
- lexical buckets：`18`
- 聚类后可恢复 eviction procedure、service of process、writ of possession、court forum 等可解释主题

### 初步筛选 demo 结果

见：

- [housing demo report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/housing_qa_questions_aux_eviction_procedure/report.md)
- [housing demo summary](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/housing_qa_questions_aux_eviction_procedure/summary.json)

关键结果：

- 全量记录：`9297`
- 运行时间：`25.815s`
- 吞吐：`360.265 rows/s`
- `keep = 8013`
- `review = 699`
- `drop = 585`

语义上：

- `keep` 集中在 eviction / service / court / writ / tenant removal
- `drop` 主要落在 landlord type、sale、foreclosure、records access

当前结论：

- 方法能够保留驱逐程序法核心内容
- 也能把与主题相邻但不属于目标边界的题型排出去

## 6.2 Case B: `natural_questions/qa`

### 数据特点

- 超大规模开放域数据
- 主题高度混杂
- 很适合用于验证边界分析和边界筛选是否真正有效

### 边界分析实验结果

见：[natural_questions boundary experiment report](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/report.md)

关键结果：

- 构建候选池：`24679`
- 抽样记录：`2400`
- lexical buckets：`175`
- 聚类能够恢复 entertainment、science & nature、politics、India-related topics、football、music、language、tax-law-regulation 等主题

这说明：

- 开放域超大数据集也可以通过“粗分桶 + 抽样 + embedding”得到可解释结构
- 方法不仅能看出一个主题，还能看出多个稳定语义簇

### 初步筛选 demo 结果

当前人为设置的 trick 边界为：`演员影视领域相关问答`

见：

- [NQ demo report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/natural_questions_qa_actor_screen_boundary/report.md)
- [NQ demo summary](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/natural_questions_qa_actor_screen_boundary/summary.json)

关键结果：

- 全量记录：`323033`
- 运行时间：`131.079s`
- 吞吐：`2464.603 rows/s`
- `keep = 6934`
- `review = 30227`
- `drop = 285872`
- `neural_model_calls = 0`

语义上：

- `keep` 收敛到 film / played / movie / cast / episode / actor
- `drop` 主要被 song / geography / sports / politics 等开放域主题占据

当前结论：

- 这个 trick 边界对方法是有区分力的
- 方法没有把开放域问答泛化为“影视都算”
- 说明当前 demo 具有一定的边界收缩能力

## 6.3 Case C: `docvqa/qa`

### 数据特点

- 文档问答场景
- OCR 噪声、模板噪声、来源字段污染较明显
- 适合作为“困难案例”观察边界分析流程的鲁棒性

### 边界分析实验结果

见：[docvqa boundary experiment report](/home/cxu/mmrag2/outputs/boundary_experiments/docvqa_qa/report.md)

关键结果：

- 输入记录：`50000`
- 抽样记录：`2200`
- lexical buckets：`175`
- 高频词明显受到 `source / https / industrydocuments / n/a` 等模板和 OCR 噪声影响

当前观察到的主要问题：

- 词频和 cluster 解释中存在较强 boilerplate 污染
- 文档来源字段和 OCR 残留文本会影响语义边界判断

当前结论：

- 这说明边界分析流程本身是有用的，因为它能够暴露出数据清洗问题
- 但 `docvqa` 在进入正式边界筛选前，需要更强的 document 清洗或字段裁剪

## 7. 当前阶段的综合结论

截至目前，可以给出以下阶段性判断：

1. 数据准备阶段已经有统一入口和清晰的本地状态审计。
2. 边界确定阶段已经形成一套可复用流程，并在中等规模与超大规模数据上验证通过。
3. 边界筛选阶段已经形成稳定 demo，可全量运行、可解释、可统计。
4. 第一阶段正式科研版参数协议已经明确，不再要求逐数据集完整标注。
5. `housing` 证明该方法对收敛主题数据有效。
6. `NQ trick boundary` 证明该方法具有一定外域排除能力。
7. `docvqa` 说明当前流程也能发现困难数据集中的噪声与风险点。

## 8. 当前仍未完成的问题

目前还没有完成的关键点包括：

1. 正式科研版参数流程虽然已明确，但还没有完整编码落地为 `family base + dataset overlay`。
2. 第一阶段筛选分数与阈值尚未在代表性 calibration datasets 上完成正式校准。
3. `document` 在超大数据集上的低权重正式纳入仍需进一步实现。
4. 第二阶段的 `query independence` 过滤尚未接入。
5. 当前 demo 还不能直接当作最终科研结论，只能视为稳定的 pipeline demo。

目前已经接受的科研升级方向是：

- 不对每个数据集逐一重做完整标注
- 改用 `family-level calibration + dataset overlay`
- 在代表性数据集上校准词表、字段权重、group weight 和阈值
- 对新数据集只做小规模 sanity check

## 9. 下一步建议

建议下一阶段按以下顺序推进：

1. 按数据家族建立 `family base spec`，并在 `housing / NQ / docvqa` 上做 calibration。
2. 为新数据集引入 `dataset overlay`，而不是重调全局参数。
3. 让 `document` 在大数据集上以较低权重正式参与边界判定。
4. 对第一阶段正式方法做一次 ablation，对比：
   - rules only
   - rules + prototype
   - with document
   - without document
5. 对 `keep` 结果做分层均匀抽样，形成固定规模候选集，例如 `1000` 条。
6. 对抽样候选执行第二阶段 `query independence` 判断。
7. 在最终报告中同时给出：
   - `boundary pass rate`
   - `independence pass rate`
   - `effective usable yield`

## 10. 2 分钟 PPT 建议结构

如果要基于本文档做一个 `2` 分钟进度汇报，建议压缩成 `4` 页：

### 第 1 页：项目推进到哪里了

- 已完成数据注册表、下载器、本地访问接口
- 本地 `341G` 数据，`34` 个 artifact 已登记审计
- `18` 个 dataset、`24` 个 artifact 已完成 first-pass 分析

### 第 2 页：边界确定流程

- first-pass 分析
- lexical bucketing + 抽样
- joint QA+document embedding
- 聚类与人工归纳边界

可强调：

- `housing` 和 `NQ` 已验证流程可跑通

### 第 3 页：边界筛选 demo

- 已实现 `hard rules + group scoring + prototype + keep/review/drop`
- 支持全量扫描
- 不调用大模型
- 已有运行时间、计算量和语义摘要统计
- 正式科研版方法已明确为 `family-level calibration + dataset overlay`

### 第 4 页：案例效果与下一步

- `housing`：筛选结果与人工边界高度一致
- `NQ` trick boundary：能显著压掉开放域无关内容
- `docvqa`：暴露出 OCR/模板污染问题
- 下一步：实现 formal family spec + 低权重 document + query independence 第二阶段

## 11. 本报告相关文档与产物入口

核心文档：

- [BOUNDARY_DETERMINATION_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_DETERMINATION_WORKFLOW.md)
- [BOUNDARY_ENGINEERING_WORKFLOW.md](/home/cxu/mmrag2/docs/BOUNDARY_ENGINEERING_WORKFLOW.md)
- [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)
- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)
- [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)

核心产物：

- [first pass analysis index](/home/cxu/mmrag2/outputs/first_pass_analysis/INDEX.md)
- [boundary experiments index](/home/cxu/mmrag2/outputs/boundary_experiments/INDEX.md)
- [boundary filtering demo comparison](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/comparison_report.md)
