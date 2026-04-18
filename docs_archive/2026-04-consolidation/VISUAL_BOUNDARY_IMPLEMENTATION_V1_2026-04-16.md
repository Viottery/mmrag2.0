# 视觉数据集边界发现与 Query 收缩实现说明（V1，2026-04-16）

## 1. 这版实现了什么

这次实现把前面文档里的“视觉数据集分层处理”先落成了一个可跑的第一版：

1. 新增共享 `analysis view` 导出层：
   - 代码位置：`src/mmrag/boundary/analysis_views.py`
   - 作用：把视觉数据集先整理成 boundary/filter 流程统一可消费的记录格式
   - 输出字段统一为：
     - `record_id`
     - `query`
     - `template`
     - `answer`
     - `title`
     - `document`
     - `metadata`

2. 接入现有两条入口：
   - `scripts/export_boundary_records.py`
   - `src/mmrag/boundary/filtering.py`

3. 补了首版 visual query routing spec：
   - `docvqa`
   - `mrag_bench`
   - `scigraphqa`
   - `spiqa`
   - `finragbench_v`
   - `chartqa`

4. 补了首版 visual content boundary spec：
   - `data/processed/boundaries/docvqa/qa/boundary_spec.yaml`
   - `data/processed/boundaries/chartqa/qa/boundary_spec.yaml`
   - `data/processed/boundaries/mrag_bench/qa_and_corpus/boundary_spec.yaml`
   - `data/processed/boundaries/scigraphqa/qa/boundary_spec.yaml`
   - `data/processed/boundaries/spiqa/dataset_repo/boundary_spec.yaml`
   - `data/processed/boundaries/finragbench_v/dataset_repo/boundary_spec.yaml`

5. 扩展了 boundary experiment 注册项：
   - `chartqa_qa`
   - `scigraphqa_qa`
   - `mrag_bench_qa_and_corpus`
   - `spiqa_dataset_repo`
   - `finragbench_v_dataset_repo`

6. 补跑并迭代了两份首轮优化结果：
   - `docvqa`
   - `chartqa`

## 1.1 当前优化后状态

截至 `2026-04-16` 这次更新，`docvqa` 和 `chartqa` 已经不再只是“接通流程”的状态，而是完成了一轮基于失败样本的 spec 调整。

当前可直接参考的口径是：

- `docvqa`
  - 在 `100` 条小样本 sanity check 上，当前结果约为：
    - `keep = 34`
    - `review = 16`
    - `drop = 50`
  - 当前判断：
    - **这是可继续推进的首版**
    - 比初版明显合理，能保住：
      - `heading`
      - `deadline`
      - `who is receiving`
      - `grant / award`
      - `field / number / page` 一类 document extraction 问法
    - 同时会把明显偏 `figure/scientific diagram` 的 query 压到 `drop`

- `chartqa`
  - 在 `100` 条小样本 sanity check 上，当前结果约为：
    - `keep = 79`
    - `review = 19`
    - `drop = 2`
  - 当前判断：
    - **这是可接受的 chart reasoning 首版**
    - 当前 spec 已能覆盖：
      - `sum`
      - `difference`
      - `average`
      - `peak`
      - `largest / smallest`
      - `percent / percentage`
      - `bar / line / segment / color`
    - 但这个结果仍然主要建立在 query-side cue 上，**不是完整视觉解析后的最终口径**

## 2. 各数据集当前怎么整理

### 2.1 不需要额外视觉模型

- `docvqa`
  - 直接取 `query + OCR snippet + answer`
- `mrag_bench`
  - 直接取 `query + image_type + scenario + source + answer`
- `finragbench_v`
  - 当前先走 `metadata-first`
  - 取 `query + category + from_pages + corpus ids + answer`

### 2.2 不需要完整视觉模型，但要改分析单元或补轻量代理

- `scigraphqa`
  - 从 paper-level 展开到 `QA-pair level`
  - 取 `question_from_q_a_pairs + caption + abstract + response`
- `spiqa`
  - 保留 `train_val / test-A`
  - 取 `query + caption + content_type + figure_type + explanation + answer`

### 2.3 需要视觉层，但这版先接了可选代理接口

- `chartqa`
  - 首版接入了可选的 `CLIP` 视觉文本对齐入口
  - 当前 analysis view 会输出：
    - query-side chart cues
    - 如果启用视觉代理，则额外输出 top-k visual labels
  - 这版还不是完整 chart parsing，只是先把接口和流程接通

补充说明：

- `docvqa` 的 query routing spec 已经做过一轮失败样本修正
- `chartqa` 的 query routing spec 也已经做过一轮失败样本修正
- 因此这两个数据集现在不只是“技术可运行”，而是已经有一版可用于继续扩大实验的收缩规则

## 3. 默认视觉模型选择

对于需要视觉层但又不想直接上重型 VLM 的地方，这版默认选择：

- `openai/clip-vit-base-patch32`

选择理由：

1. 足够常用，生态稳定
2. 参数量和推理负担都相对轻
3. 天然支持 image-text alignment
4. 适合作为第一版的视觉代理层，而不是最终的高精细解析器

当前代码里，这个模型主要用于：

- `chartqa` 的首版 visual proxy

注意：

- 这不是 chart understanding 的最终方案
- 它更适合作为：
  - chart type / visual family 粗分类
  - visual boundary first-pass proxy

而不是：

- title / axis / legend / value pair 的完整恢复

## 4. 依赖说明

为了不把主环境直接拖重，这次把依赖拆成了可选 extras：

- `boundary`
- `vision`

见：

- `pyproject.toml`

其中：

- `boundary` 包含 `numpy / pyarrow / scikit-learn / sentence-transformers`
- `vision` 包含 `Pillow / torch / transformers`

## 5. 当前行为约定

如果视觉代理依赖不存在或模型无法加载：

- 不会把整个导出流程跑死
- 会在 `metadata.visual_proxy_status` 中写明状态
- 当前记录仍会导出，只是退化为 query-side 的轻量代理

这主要是为了保证：

- 先把工程链路接通
- 再按需要补齐 vision runtime

## 6. 基本命令

### 6.1 导出 boundary experiment 输入

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/export_boundary_records.py scigraphqa qa \
  --candidate-pool-target 5000 \
  --output-json /tmp/scigraphqa_boundary.json
```

### 6.2 跑 query routing filter

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/filter_by_boundary.py \
  data/processed/boundaries/scigraphqa/qa/query_routing_spec.yaml \
  data/processed/boundaries/spiqa/dataset_repo/query_routing_spec.yaml \
  --output-root /tmp/visual_query_filtering \
  --limit 200
```

### 6.3 为 ChartQA 显式打开视觉代理

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/export_boundary_records.py chartqa qa \
  --reader analysis_view \
  --enable-visual-proxy \
  --visual-proxy-model openai/clip-vit-base-patch32 \
  --output-json /tmp/chartqa_boundary.json
```

### 6.4 一键跑 ChartQA 视觉代理 + boundary + filtering

```bash
bash scripts/run_chartqa_visual_pipeline.sh
```

常用可配参数：

```bash
PYTHON_BIN=/home/cxu/anaconda3/envs/mmrag2/bin/python \
MMRAG_VISUAL_PROXY_MODEL=openai/clip-vit-base-patch32 \
EMBED_MODEL_PATH=/home/model/bge-base-en-v1.5 \
DEVICE=cpu \
CANDIDATE_POOL_TARGET=5000 \
FILTER_LIMIT=400 \
bash scripts/run_chartqa_visual_pipeline.sh
```

## 7. 当前边界

这版实现的定位是：

- **先把视觉数据集纳入统一的 boundary / query-filtering 工程链路**

不是：

- 一次性解决所有视觉理解问题

因此当前仍有两个明确限制：

1. `chartqa` 还只有轻量 visual proxy，不是完整 chart parsing
2. `chartqa` 当前 query filtering 虽然已经能跑出较稳的首版结果，但仍然缺少真正的图表结构恢复
3. `finragbench_v` 当前仍是 metadata-first，页级文本代理没有补全

## 8. 关于“内容边界定义”当前的口径

这次补进去的不只是 query routing spec，还把新视觉数据集放进了和文本数据集相同的 `boundary_spec.yaml` 体系。

这里的 `boundary_spec` 表示的是：

- 对“这个数据集主要在处理什么内容”的首版正式定义
- 可以直接进入当前 `filter_by_boundary.py` / boundary review 流程
- 可以和之前文本数据集的 boundary asset 放在同一层维护

但要注意：

- 这些视觉数据集的 `boundary_spec` 目前仍然是**首版内容边界**
- 对 `docvqa`、`mrag_bench`、`scigraphqa`，这个首版已经比较接近可持续迭代状态
- 对 `spiqa`、`finragbench_v`，当前仍然主要依赖文本代理或 metadata-first 视图
- 对 `chartqa`，当前 content boundary 已经可以入统一体系，但仍然不应被误解为“已经完成完整 chart parsing 后的最终边界定义”

本地用 `--limit 20` 做过一轮解析检查后，这批新增 content boundary spec 都已经能被当前流程正常读取。
