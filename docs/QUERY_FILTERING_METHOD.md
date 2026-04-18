# Query Filtering 第一阶段方法

## 1. 文档目标

这份文档统一整理当前 query-routing 第一阶段过滤方法。

它解决的问题是：

- 从一个数据集已有 query 中，筛出更适合做 routing evaluation 的 query 候选池

这一步的目标不是：

- 找“最典型 benchmark 原题”

而是：

- 找“只看 query 就具有较强可分性”的 query

## 2. 方法定位

当前 query 相关主线分两步：

1. 第一阶段：
   query-routing filtering
2. 第二阶段：
   query context-independence filtering

本文只讨论第一阶段。

第二阶段见：

- [QUERY_CONTEXT_INDEPENDENT_FILTERING.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md)

## 3. 第一阶段的正式目标

第一阶段关注的是：

- query-only
- routeability
- separability

不是在问：

- 整条样本是否属于这个数据集

而是在问：

- 只看 query，本条样本是否已经较稳定地暴露出目标路由去向

## 4. 两类赛道的判别重点

### 4.1 `wiki-based`

`wiki-based` 更强调：

- query 是否暴露了明确模态需求

### 4.2 `vertical-domain`

`vertical-domain` 中：

- 领域语义
- 模态 / 证据形态 / 问法形态

应当视为并列信号。

## 5. 当前核心方法

当前采用的是：

- role-aware query routing filter

核心做法是把正向信号拆成不同角色，例如：

- `semantic`
- `modality`

再配合：

- positive groups
- negative groups
- keep / review / drop 阈值

## 6. keep / review / drop 的当前理解

### 6.1 `keep`

含义：

- query 本身已经足够暴露路由去向

### 6.2 `review`

含义：

- query 与目标数据集相关
- 但路由指向性还不够强

### 6.3 `drop`

含义：

- query 本身辨识度不足
- 或主要依赖 document/title 才能补足判断
- 或容易侵入其他已分析数据集边界

## 7. 当前方法修正后的关键共识

最重要的修正是：

- `keep` 追求的是 `separable-for-routing`
- 不是 `most-prototypical-for-benchmark`

因此在实际调节时，应优先修正：

1. 过窄的模板化正词
2. 不必要的角色硬约束
3. 明显误伤的负词

而不应轻易放松：

1. 能把 query 推向别的数据集的强负信号
2. 明确指向其他模态数据集的证据需求词
3. 需要 document/title 才能成立的补证逻辑

## 8. 当前阶段产物

第一阶段已经产出：

- query-routing spec
- 全量 keep/review/drop 输出
- pilot 抽样结果
- 调整版结果

这些产物的作用是：

- 为第二阶段上下文独立性过滤提供输入候选池

## 9. 当前阶段结论

这一步最重要的结论是：

- query-routing 第一阶段应该先把候选池收缩到“可分”
- 但不要把边界收得只剩极少数 benchmark 中心模板

## 10. 与旧版样本级边界筛选的关系

旧版 boundary filtering 仍有价值，但要明确：

- 它更适合作为样本级初筛实验
- 不能直接等于最终 query-only routing subset

## 11. 当前推荐使用方式

理解第一阶段时，先看本文。

如果要继续看第二阶段，就接着看：

- [QUERY_CONTEXT_INDEPENDENT_FILTERING.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md)
