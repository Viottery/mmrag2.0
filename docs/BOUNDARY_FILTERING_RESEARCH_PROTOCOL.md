# 数据集边界筛选：科研版参数校准协议

更新时间：`2026-03-21`

## 1. 文档目标

本文档回答的问题是：

- 在边界已经人工确定之后，第一阶段边界筛选的词表怎么确定？
- 各类分数参数和阈值应该如何设置？
- 是否需要对每个数据集都做完整标注？

本文档对应的是**科研版流程**，而不是当前已经落地的 demo 版工程实现。  
当前 demo 入口见：

- [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)

## 2. 核心立场

科研上更合理的做法，不是：

- 对每个数据集都从头重建词表
- 对每个数据集都单独调一套参数
- 对每个数据集都做完整标注

而是：

- 先按数据特征划分 `family`
- 在少数代表性数据集上做 `family-level calibration`
- 再用 `dataset-level overlay` 适配其他同类数据集
- 对新数据集只做小规模 spot check，而不是重做整套校准

## 3. 建议的数据家族划分

当前项目至少可以划分出下面三类：

1. `structured-domain QA`
2. `open-domain QA`
3. `document-centric / OCR-noisy QA`

当前推荐的代表性校准集为：

- `housing_qa/questions_aux`
- `natural_questions/qa`
- `docvqa/qa`

这样做的原因是：

- `housing` 代表主题收敛、结构稳定的数据
- `NQ` 代表开放域、大规模、主题混杂的数据
- `docvqa` 代表文档侧复杂、OCR/模板噪声重的数据

## 4. 不需要逐数据集完整标注

当前推荐的标注策略是“两层评估预算”：

### 第一层：family calibration

只在少数代表性数据集上做较认真标注，用于：

- 校准词表分层
- 校准字段权重
- 校准组权重
- 校准 `keep / review / drop` 阈值

### 第二层：dataset sanity check

新数据集迁移时，只做小规模 spot check，用于：

- 检查方法是否明显失效
- 识别 dataset-specific 噪声词
- 决定是否需要加 overlay，而不是重做全局参数

## 5. 词表不是一个大词袋，而是四层资产

建议把词表分成下面四类，而不是放在一个平铺列表里：

### 5.1 Anchor lexicon

强边界词。  
命中后说明样本大概率与目标边界直接相关。

作用：

- 作为 `keep` 的主证据来源
- 支撑 `query/title anchor` 规则

### 5.2 Support lexicon

辅助支持词。  
单独命中不能决定归属，但可以增强已有证据。

作用：

- 提供柔性加分
- 提高 recall

### 5.3 Exclusion lexicon

强排除词。  
命中后说明样本大概率不属于当前边界。

作用：

- 降分
- 支撑 `hard_drop`
- 支撑 `review/drop` 决策

### 5.4 Noise lexicon

模板词、OCR 噪声词、来源污染词、boilerplate 词。  
它们不表达边界语义，但会污染词频与打分。

作用：

- 在 first-pass 和 scoring 中忽略或降权
- 主要属于 `dataset overlay`，不建议进入全局 core lexicon

## 6. 词表候选池从哪里来

每个 family 的词表候选池，只建议来自以下证据：

1. 人工写出的边界定义文本
2. first-pass 高频词和 TF-IDF 代表词
3. cluster summary 关键词
4. 高置信正例和负例中的短语
5. metadata/source/template 中稳定出现的模式

不建议直接把：

- 所有高频词
- 所有 cluster 关键词
- 所有样例里的显眼词

无差别加入词表。

## 7. 词表正式入选的标准

一个词或短语进入正式词表，至少应满足以下多数条件：

1. 与边界定义有直接语义关系
2. 在代表性标注集上具有稳定区分力
3. 不是单一数据集偶然模板词
4. 在多个 split 或多个样例中重复出现
5. 人工可解释，不依赖“只有调参者才懂”的经验

以下类型的词，通常应删除或降级：

- boilerplate
- 来源字段残留
- OCR 错词
- 多个 family 都高频、但无区分力的通用词
- 只在单个数据集模板里成立的脆弱模式

## 8. 推荐的标注方案

不需要做大规模逐集标注，但建议做一个小型 family calibration set。

### 8.1 标注标签

建议三类：

- `in-boundary`
- `borderline`
- `out-of-boundary`

这里的 `borderline` 很重要，因为后续 `review` 区间应该尽量覆盖这类样本。

### 8.2 标注抽样

建议在代表性数据集上做分层抽样：

- 高分 keep 区
- 低分 drop 区
- 阈值附近的灰区
- 主要模板
- 长尾模板

这样标出来的样本，才真正能用来定参数，而不是只会支持头部模式。

## 9. 参数不是手拍，而是受约束校准

第一阶段筛选里，建议校准的参数包括：

1. 字段权重
2. 组权重
3. bonus / penalty
4. prototype 权重
5. `t_keep / t_drop`

### 9.1 字段权重

建议默认遵守：

- `query > title > document`

初始可从相对值开始，例如：

- `query = 1.0`
- `title = 0.6`
- `document = 0.3`

然后在 family calibration set 上微调。

科研上更重要的是“顺序关系稳定”，而不是小数点后一位最优。

### 9.2 组权重

建议按 group 学，而不是按单词学。

原因：

- 可解释性更强
- 更不容易过拟合
- 更适合迁移到新数据集

建议做法：

- 先按语义把词表组成 `groups`
- 再用受约束线性模型或 log-odds 估计 group 权重
- 最后把结果 round 成稳定值，写回 spec

约束建议为：

- positive group weight `>= 0`
- negative group weight `<= 0`
- 同一 group 的字段贡献满足 `query >= title >= document`

### 9.3 Bonus / penalty

建议保留小幅 bonus / penalty，而不是过大。

它们的作用应该是：

- 奖励多组证据一致命中
- 惩罚正负证据冲突

它们不应该替代主权重本身。

### 9.4 Prototype 权重

prototype 只建议作为辅助项，而不是主体。

保留它的条件应是：

- 在 ablation 中确实提升了 `keep` 精度或灰区区分能力

如果它只是让分数更复杂、但收益不稳定，就不建议强行保留。

## 10. 更合理的打分公式

科研上更推荐把当前分数写成“字段加权的组级分数”，例如：

```text
score =
Σ positive_group_weight_g * (1.0*I_query + 0.6*I_title + 0.3*I_document)
- Σ negative_group_weight_g * (1.0*I_query + 0.6*I_title + 0.3*I_document)
+ corroboration_bonus
- contradiction_penalty
+ prototype_weight * prototype_margin
```

其中：

- `I_query / I_title / I_document` 表示该 group 是否在对应字段命中
- `document` 参与，但权重低于 `query`

最关键的额外约束是：

- `document` 不能单独把样本推入 `keep`
- 进入 `keep` 必须至少有 `query/title anchor`

这样更符合“query 定义任务意图，document 提供辅助证据”的科研口径。

## 11. 阈值怎么定

阈值不建议靠人工观察“看起来顺眼”来设。  
更合理的是用约束目标来选：

### 11.1 `t_keep`

选择满足高 precision 约束下 recall 尽可能高的阈值。

### 11.2 `t_drop`

选择满足低 false accept 风险或较高排除精度的阈值。

### 11.3 `review`

自然就是 `t_drop` 和 `t_keep` 之间的灰区。

也就是说，`review` 不是手工凑出来的，而是阈值间隔带来的不确定区。

## 12. 不建议逐数据集调阈值

更合理的做法是：

- 对每个 family 固定一套阈值策略
- 新数据集默认继承该 family 的参数
- 只允许补 `dataset overlay`

只有在新数据集 spot check 明显失败时，才考虑：

- 调整 overlay
- 或把该数据集升级成新的 calibration case

## 13. Family base + dataset overlay

建议把最终配置拆成两层：

### 13.1 family base

包含：

- core anchor lexicon
- support lexicon
- exclusion lexicon
- 默认字段权重
- 默认 group weight
- 默认阈值策略

### 13.2 dataset overlay

只包含：

- dataset-specific 同义词
- metadata/source/template 噪声词
- 少量 hard rules
- 少量必须补充的领域短语

这样才能做到：

- 不逐数据集重做方法
- 同时允许有限适配

## 14. 新数据集接入流程

一个新数据集进入时，建议这样做：

1. 先判定它属于哪个 family
2. 继承该 family 的 base spec
3. 做一次 first-pass 分析
4. 只补一个 dataset overlay
5. 抽 `30-50` 条做 sanity check
6. 若表现正常，直接使用
7. 若明显失效，再考虑升级成新的 calibration dataset

## 15. 当前项目的最小可行科研版

对当前项目，我推荐的最小可行科研版是：

### Family calibration

- `housing_qa/questions_aux`
- `natural_questions/qa`
- `docvqa/qa`

### Family base

- `structured-domain QA base`
- `open-domain QA base`
- `document-centric QA base`

### Dataset adaptation

- 新数据集只补 `dataset overlay`
- 默认不单独重调全局参数

### 第二阶段

第一阶段边界筛选完成后，再单独做：

- 固定量分层抽样
- `query independence` 判断

## 16. 本文档对应的当前共识

当前项目已经接受的口径是：

1. 不对每个数据集做完整标注
2. 只对代表性数据类型做 calibration
3. 参数以 family 为主、dataset overlay 为辅
4. `document` 必须纳入，但权重低于 `query`
5. `boundary filtering` 与 `query independence` 是两个独立流程
