# Query 路由子集需求澄清稿（2026-04-11）

## 1. 这份文档要解决什么问题

当前项目里同时存在两件相关但不同的工作：

1. `数据集边界定义`
2. `query 路由评测子集筛选`

前一件事回答的是：

- 一个数据集在整个 benchmark 体系里代表什么语义功能
- 它属于 `wiki-based` 还是 `vertical-domain`
- 它与其他数据集如何做到尽可能不重叠

后一件事回答的是：

- 从该数据集已有 query 中，筛出一个更适合做 `routing evaluation` 的 query 子集
- 这个子集中的 query，应当仅凭 query 本身就能较好暴露其目标路由去向

这两件事不能混为一谈。

## 2. 明确区分：边界定义不是样本裁剪

边界定义的作用是：

- 定义数据集的唯一身份
- 解释它为什么属于该赛道和该子域
- 为后续 query 路由设计提供语义参照

边界定义**不是**：

- 把整个数据集进一步切成多个小边界
- 依据边界把原始数据集本体裁掉一部分
- 把 `corpus / qa / questions_aux / statutes` 当作新的正式边界

因此：

- 每个数据集本身不需要再被继续拆分成多个“子边界”
- 我们最终要筛的是 `query subset`，不是“数据集内部的合法样本全集”

## 3. Query 路由子集的正式目标

query 路由子集需要满足：

1. 只看 `query` 本身，就能较稳定推断出它更匹配哪个数据集边界。
2. 这个子集的 query 特征，应首先支持“与其他数据集可分”，而不是只保留最像 benchmark 原题模板的 query。
3. 允许保留一定灰区，但 `keep` 集合必须明显强于“依赖 document/title 才能判断”的样本。

这里的关键词是：

- `query-only`
- `routeability`
- `separability`

也就是说，我们不是在问：

- 这条样本整体是否属于这个数据集

而是在问：

- 这条 query 是否已经充分暴露出“应该被路由到这个数据集”的特征

这里需要特别澄清：

- `keep` 不等于“最典型”
- `keep` 也不等于“最中心”
- `keep` 更接近“仅看 query 就能与邻近数据集稳定区分”

因此，只要 query 的语境和需求已经足够把它与其他数据集拉开，就不必再额外要求它高度复刻原 benchmark 的标准问法。

## 4. 两类赛道的 query 判别重点

### 4.1 `wiki-based`

`wiki-based` 本身是开放域，因此领域语义不是主要分界线。

在 query 路由子集上，我们更强调：

- query 是否暴露了明确的模态需求
- query 是否显式表现出对应证据形态

例如：

- `natural_questions` 更偏开放域自然文本问答
- `wikitablequestions` 更偏开放域表格问答

因此对 `wiki-based` 的 query 筛选，原则上应优先看：

- query 是否表现出表格型需求、文本型需求、图像型需求等

而不能主要依赖：

- document 里是不是正好有表格
- title 里是不是正好带有某种结构化字段名

### 4.2 `vertical-domain`

`vertical-domain` 不同于 `wiki-based`。

在垂域 query 上：

- `领域语义特征`
- `模态 / 证据形态特征`

都应该是并列信号，而不是上下级关系。

也就是说，一个高质量的垂域路由 query，理想上应同时体现：

- 它属于哪个专业域
- 它更需要哪种证据或任务形态

例如：

- `housing_qa` 的 query 不仅应体现 housing / eviction / landlord-tenant 语义，还应体现 notice、service、hearing、judgment、writ 等法律程序或法律文书侧特征
- `bioasq` 的 query 不仅应体现 biomedical 语义，还应体现 literature-supported factoid / entity / mechanism / clinical-style QA 特征
- `scidqa` 的 query 不仅应体现 scientific / technical 语义，还应体现 rebuttal、experiment、table、figure、baseline、method clarification 这类论文交流形态

但在真正做 query 子集筛选时，不应机械地把“两个轴都必须强命中”当作唯一 keep 条件。

更稳妥的原则是：

- 如果两个轴同时强命中，优先保留
- 如果某一个轴本身已经足够区分相邻数据集，也可以进入 `keep`
- 是否放宽，取决于放宽后会不会明显侵入其他已分析数据集的边界

## 5. 对 filtering pipeline 的要求

后续 query 子集筛选逻辑，必须满足以下要求：

1. `keep` 的核心证据必须来自 `query`，不能主要依赖 `title` 或 `document` 补证。
2. 需要能区分不同类型的正向命中，而不是只统计“命中了几个正组”。
3. 对 `wiki-based` 数据集，应能强调 query 里的模态信号，但不要为了追求“最典型”而过度要求特定槽位词。
4. 对 `vertical-domain` 数据集，应同时建模领域语义和模态 / 证据形态，但 keep 条件可以按数据集实际可分性适度放宽。
5. `review` 应保留那些语义合理但 query 暴露不够充分的样本。
6. `drop` 应优先排除那些需要依赖 document/title 才能判断、或 query 本身辨识度不足的样本。
7. 放宽 keep 时，优先放宽：
   - 过窄的正向模板词
   - 不必要的角色硬约束
   - 明显误伤的负词
8. 放宽 keep 时，不要优先放宽：
   - 真正承担“防发散”作用的跨数据集负词
   - 能明确指向其他模态数据集的强证据需求词

## 6. 旧版 boundary filtering 结果的适用范围

2026-04-11 之前跑出的第一版 boundary filtering 结果，仍然有价值，但它们的适用范围需要重新解释。

这些结果更适合被理解为：

- “基于整条样本信息的边界内样本初筛实验”

而不是：

- “最终可直接用于 routing evaluation 的 query-only 子集”

原因是旧版逻辑会同时使用：

- `query`
- `template`
- `title`
- `document`
- `answer`

这会导致某些样本虽然整体上符合数据集边界，但 query 本身并没有足够强的路由信号。

## 7. 后续输出口径

后续凡是涉及 query 路由筛选，都统一按下面口径描述：

- `routing_keep`
- `routing_review`
- `routing_drop`

含义分别是：

- `routing_keep`：query 本身已经具备较强路由指向性
- `routing_review`：query 与目标边界相关，但路由指向性不够强
- `routing_drop`：query 本身不适合作为该数据集的路由评测样本

## 8. 当前结论

当前最重要的修正不是重新定义数据集边界，而是：

1. 保持现有数据集边界定义不变；
2. 把 query 路由子集筛选从“样本整体边界筛选”里独立出来；
3. 在 filtering 逻辑中显式支持 query-only、语义/模态分角色命中与并列约束；
4. 在具体筛选上以“可分”优先于“典型”，避免把第一版路由边界收缩成过窄的核心模板子集。
