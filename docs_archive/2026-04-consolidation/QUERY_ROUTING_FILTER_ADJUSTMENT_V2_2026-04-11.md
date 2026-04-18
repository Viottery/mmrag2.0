# Query Routing 方法调整交付（V2，2026-04-11）

## 1. 本轮调整目标

这轮调整不再追求：

- 只保留“最典型的 benchmark query”

而是改为追求：

- `仅看 query 就能与其他数据集边界拉开`

也就是说，本轮 keep 的定义是：

- `separable-for-routing`

而不是：

- `most-prototypical`

## 2. 本轮方法修正

### 2.1 总原则

本轮统一采用下面的放宽顺序：

1. 先修明显误伤的负词
2. 再放宽不必要的角色硬约束
3. 最后才扩正向词表

不轻易放松的部分：

- 跨数据集负词
- 明确指向图/表证据需求的词
- 依赖 document/title 才成立的补证逻辑

### 2.2 这轮实际做了什么

- `omnieval`
  - 不再把“分析/比较型问法”当 keep 的必要条件
  - 扩展了金融与财务报告相关语义词
  - 修复了 CJK 子串下 `表中 / 图中` 对 `资产负债表中 / 财务报表中` 的误伤
- `natural_questions`
  - 扩展了开放域问句模板词
  - 去掉了把 `population` 直接当作表格信号的过宽负词
  - 不再强制 keep 必须同时命中 semantic 和 modality
- `wikitablequestions`
  - 改为“表格操作倾向主导，开放域槽位词辅助收紧”
  - keep 只保留 `modality: 1` 的硬要求，不再强制 `semantic: 1`
- `scidqa`
  - 改为“论文实验/结果/澄清语境”优先
  - 去掉了 `city` 这种会误伤 `city-scale LiDAR` 的负词
- `scifact`
  - 去掉了把生物学 `ablation` 误判成 paper rebuttal 的负词
  - 不再强制 keep 必须同时命中 semantic 和 modality
- `dochop_qa`
  - 从 `multi-hop scientific document QA` 改写为 `science comparative-synthesis residual`
  - 不再把“跨文档”当作主边界
  - 保留科学语义 + 比较/综合需求的路由定义

## 3. 涉及文件

- 方法文档：
  - [QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_SUBSET_REQUIREMENTS_V1_2026-04-11.md)
  - [QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md)
- 调整后的 spec：
  - [omnieval spec](/home/cxu/mmrag2/data/processed/boundaries/omnieval/qa/query_routing_spec.yaml)
  - [natural_questions spec](/home/cxu/mmrag2/data/processed/boundaries/natural_questions/qa/query_routing_spec.yaml)
  - [wikitablequestions spec](/home/cxu/mmrag2/data/processed/boundaries/wikitablequestions/qa/query_routing_spec.yaml)
  - [scidqa spec](/home/cxu/mmrag2/data/processed/boundaries/scidqa/qa/query_routing_spec.yaml)
  - [scifact spec](/home/cxu/mmrag2/data/processed/boundaries/scifact/claims/query_routing_spec.yaml)
  - [dochop_qa spec](/home/cxu/mmrag2/data/processed/boundaries/dochop_qa/qa/query_routing_spec.yaml)

## 4. 全量输出

- 新版全量输出根目录：
  - [query_routing_filtering_adjusted_full_v2](/home/cxu/mmrag2/outputs/query_routing_filtering_adjusted_full_v2)
- 新版索引目录：
  - [indices](/home/cxu/mmrag2/outputs/query_routing_filtering_adjusted_full_v2/indices)
- 索引清单：
  - [manifest.json](/home/cxu/mmrag2/outputs/query_routing_filtering_adjusted_full_v2/indices/manifest.json)

索引规模：

- 全部行数：`369,257`
- `keep` 行数：`61,540`

## 5. 新旧结果对照

| 数据集 | 旧 keep 占比 | 新 keep 占比 | 变化 |
|---|---:|---:|---:|
| `omnieval` | `8.84%` | `21.37%` | `+12.53%` |
| `natural_questions` | `7.21%` | `15.63%` | `+8.43%` |
| `wikitablequestions` | `14.33%` | `22.03%` | `+7.69%` |
| `scidqa` | `10.01%` | `10.96%` | `+0.95%` |
| `scifact` | `11.74%` | `16.36%` | `+4.62%` |
| `dochop_qa` | `17.58%` | `34.05%` | `+16.47%` |

## 6. 我对这轮结果的判断

### 6.1 方向明显正确的

- `omnieval`
  - 之前明显被“分析/比较词”绑得过紧
  - 现在更像“金融语境剩余区”，和项目目标更一致
- `natural_questions`
  - 现在更像开放域文本剩余池
  - 仍然保留了法律、生医、金融、表格方向的负约束
- `wikitablequestions`
  - 现在保留了更多明显表格导向 query
  - 但仍没有把纯开放域实体问句直接吞进 keep

### 6.2 小幅改善、仍可继续优化的

- `scidqa`
  - 目前仍偏保守
  - 但已经把“只要论文交流语境很强就可以进 keep”的方向打开了一点
- `scifact`
  - 误伤性的负词已修
  - 但仍有不少 declarative scientific claim 因词表覆盖不足落在 `review/drop`

### 6.3 需要后续继续观察的

- `dochop_qa`
  - 这轮结果支持把它当成 `science comparative-synthesis residual`
  - keep 明显变大，说明以前确实收缩过度
  - 但它现在是 6 个数据集中放宽幅度最大的，后续仍建议继续抽样审查

## 7. 当前结论

这轮调整后的方法更接近我们的最终目标：

- 不是找“最典型”
- 而是找“可分”

而且目前看没有出现明显的整体性发散：

- `omnieval / natural_questions / wikitablequestions` 的扩张都仍被负词表约束住
- `scifact / scidqa` 只是小幅放宽
- `dochop_qa` 虽然放宽较多，但已经被改写为一个更合理的剩余 science 子区

如果下一步继续细化，我建议优先看两件事：

1. `scifact` 是否还要再补一小轮 declarative scientific claim 词表
2. `dochop_qa` 的 keep 池里是否还存在不希望进入 residual science synthesis 的 query
