# 数据集边界筛选 Demo Pipeline

更新时间：`2026-03-21`

## 1. 目标

本文档描述“在已经确定数据集边界之后，如何以低成本做全量筛选”的当前 demo 版本。

如果你要看的不是当前 demo，而是“科研上更合理的参数校准和迁移方案”，请看：

- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)

这里的 demo 只覆盖第一阶段：

- 输入：已人工确定的边界说明和 `boundary_spec.yaml`
- 输出：`keep / review / drop` 三类 `QAD` 候选

这里**不**包含第二阶段的 `query independence` 过滤。  
后续如果要做“query 是否脱离 document 仍可独立成立”的判断，应在本 demo 之后单独执行。

## 2. 当前 demo 的定位

当前版本的目标不是给出最终科研定稿，而是沉淀一套：

- 可以全量扫描
- 不滥用大模型
- 可解释
- 可复现
- 可以直接产出对比报告

的稳定工程闭环。

当前 demo 已验证的两个数据集是：

- `housing_qa/questions_aux`
- `natural_questions/qa`

其中：

- `housing` 作为正向案例，用于验证规则型边界筛选是否能收敛到驱逐程序法核心题型
- `NQ` 作为 trick 边界案例，用于验证方法是否会错误泛化开放域数据

## 3. 当前 pipeline

### 3.1 输入

每个数据集需要一份 `boundary_spec.yaml`，位置建议为：

- `data/processed/boundaries/<dataset>/<artifact>/boundary_spec.yaml`

当前 demo 使用：

- [housing spec](/home/cxu/mmrag2/data/processed/boundaries/housing_qa/questions_aux/boundary_spec.yaml)
- [NQ spec](/home/cxu/mmrag2/data/processed/boundaries/natural_questions/qa/boundary_spec.yaml)

### 3.2 判定流程

当前实现采用三段式规则：

1. `hard_drop / hard_keep`
2. `positive_groups / negative_groups` 组级加权打分
3. 可选 `prototype margin` 加分

然后依据阈值输出：

- `keep`
- `review`
- `drop`

通用入口代码：

- [boundary filtering module](/home/cxu/mmrag2/src/mmrag/boundary/filtering.py)
- [generic CLI](/home/cxu/mmrag2/scripts/filter_by_boundary.py)

### 3.3 Reader 说明

当前 demo 的 reader 会把数据统一整理成：

- `query`
- `template`
- `answer`
- `title`
- `document`

但不同数据集的 `document` 使用策略不同：

- `housing`：直接使用法规 excerpt，`document` 参与打分
- `NQ`：当前 demo 为了稳定全量吞吐，reader 默认使用 `document_mode: none`，即正式 demo 主要依赖 `query + title + answer/prototype`

这意味着：

- 当前 demo 对 `housing` 更接近真正的 `QAD` 筛选
- 当前 demo 对 `NQ` 更准确地说是一个低成本 `QA/title` 边界筛选器

这个限制是当前 demo 版刻意保留的工程权衡，不应直接当作最终科研结论。

## 4. 如何运行

### 4.1 单个 spec

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python scripts/filter_by_boundary.py \
  data/processed/boundaries/housing_qa/questions_aux/boundary_spec.yaml \
  --output-root outputs/boundary_filtering_demo_v1
```

### 4.2 运行当前稳定 demo

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python scripts/run_boundary_filter_demo.py \
  --output-root outputs/boundary_filtering_demo_v1
```

这个脚本会默认跑：

- `housing_qa/questions_aux`
- `natural_questions/qa`

并额外生成：

- `comparison_report.md`

对应脚本：

- [run_boundary_filter_demo.py](/home/cxu/mmrag2/scripts/run_boundary_filter_demo.py)

## 5. 产物约定

每个 spec 会输出：

- `kept.jsonl`
- `review.jsonl`
- `drop.jsonl`
- `summary.json`
- `report.md`

如果使用 demo 脚本，还会在输出根目录生成：

- `comparison_report.md`

## 6. 当前 demo 的已验证结果

当前已经验证通过的完整全量结果见：

- [demo comparison report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/comparison_report.md)
- [housing demo report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/housing_qa_questions_aux_eviction_procedure/report.md)
- [NQ demo report](/home/cxu/mmrag2/outputs/boundary_filtering_demo_v1/natural_questions_qa_actor_screen_boundary/report.md)

从当前结果看：

- `housing` 的 `keep` 语义集中在 eviction / service / hearing / writ / court
- `housing` 的 `drop` 主要是 landlord taxonomy、sale、foreclosure、records access
- `NQ` 的 `keep` 收敛到 film / movie / played / cast / episode / actor
- `NQ` 的 `drop` 明显由 music / sports / geography / politics 等开放域内容主导

这说明当前 demo 作为“边界确定后的低成本筛选闭环”是可用的。

## 7. 当前限制

当前 demo 明确存在以下限制：

1. `NQ` 的正式 demo 结果没有把 `document snippet` 作为主要判定证据。
2. 分数和阈值仍然主要来自人工设定，而不是标注校准后的科研版流程。
3. `keep / review / drop` 是边界归属判断，不等于后续的 query 独立性判断。
4. 第二阶段的 `query independence` LLM 过滤尚未接入当前 demo。

## 8. 下一步建议

如果后续从科研角度继续推进，建议按下面顺序升级：

1. 按 `family-level calibration + dataset overlay` 重构第一阶段参数流程。
2. 让 `document` 在大数据集上以较低权重正式参与判定。
3. 在 `keep` 结果上做分层抽样。
4. 对固定量样本执行第二阶段 `query independence` 判断。
5. 报告最终的 `boundary pass rate`、`independence pass rate` 和 `effective usable yield`。

科研版参数流程的完整说明见：

- [BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_RESEARCH_PROTOCOL.md)
