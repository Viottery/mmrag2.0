# 图谱数据集统一标准化方法（2026-04-16）

## 1. 为什么先做这一步

当前两个知识图谱数据集的本地状态并不一致：

- `lc_quad_2:qa`
  - 仍是原始 `data.zip`
  - `audit` 结果为 `raw / archive_bundle`
- `qald_9_plus:qa`
  - 已有 `hf_saved`
  - 但原始字段是多语混合、答案表示不统一

如果后续要把它们接到同一套 `open_unified(...) -> boundary export -> filtering` 流水线上，最好先把它们都变成同一套 graph-QA 标准化 schema。

## 2. 当前采用的方法

统一思路是：

1. 保留每个数据集的原始字段，方便追溯
2. 同时补一组跨数据集共用字段，方便统一访问
3. 把最终结果都写到各自 artifact 目录下的 `hf_saved/`

共用字段如下：

| 字段 | 作用 |
|---|---|
| `id` | 统一主键 |
| `question` | 主问题文本 |
| `question_variants` | 改写/模板化问题变体 |
| `language` | 语言标记 |
| `answers` | 统一后的答案列表 |
| `answer_available` | 是否已有可直接使用的答案 |
| `answer_source` | 答案来自哪个原始字段 |
| `sparql` | 主 SPARQL |
| `kg_source` | `dbpedia` / `wikidata` / `dbpedia+wikidata` |
| `source_dataset` | 原始数据集标识 |

## 3. 两个数据集分别怎么生成

### 3.1 `lc_quad_2`

来源：

- `data/raw/lc_quad_2/qa/data.zip`

生成步骤：

1. 读取 `data/train.json` 和 `data/test.json`
2. 保留原始字段：
   - `uid`
   - `question`
   - `paraphrased_question`
   - `NNQT_question`
   - `sparql_wikidata`
   - `sparql_dbpedia18`
   - `template`
   - `template_id`
   - `template_index`
   - `subgraph`
3. 生成统一字段：
   - `id = str(uid)`
   - `question_variants = [question, paraphrased_question, NNQT_question]` 去空去重
   - `sparql = sparql_wikidata or sparql_dbpedia18`
   - `answers = raw answer` 解析后的字符串列表
   - `answer_available = bool(answers)`
   - `answer_source = raw_answer_field / missing`
   - `language = "en"`
   - `kg_source` 由 SPARQL URI 模式推断
4. 写回 `data/raw/lc_quad_2/qa/hf_saved`

说明：

- 当前本地 `LC-QuAD 2.0` 样本里的 `answer` 基本为空，所以标准化后大概率还是 `answers=[]`
- 这不影响后续做 query-routing / boundary filtering，因为这一阶段主要依赖 `question + sparql`

### 3.2 `qald_9_plus`

来源：

- 当前本地已有 `data/raw/qald_9_plus/qa/hf_saved`

生成步骤：

1. 从现有 `hf_saved` 读取原始样本
2. 可选做语言白名单过滤
   - 当前默认建议：`en`
   - 因为 benchmark 主线目前不是多语路由
3. 解析答案来源：
   - 优先 `link`
   - 其次 `boolean`
   - 最后 `result.query`
4. 统一写成：
   - `answers`
   - `answer_available`
   - `answer_source`
5. 同时保留追溯字段：
   - `result_query`
   - `result_boolean`
   - `result_links`
   - `types`
6. 写回 `data/raw/qald_9_plus/qa/hf_saved`

说明：

- 为避免误覆盖，脚本要求已有 `hf_saved` 时显式传 `--force-rebuild`
- 第一次重建时会自动备份到：
  - `data/raw/qald_9_plus/qa/hf_saved.pre_graph_normalization_backup`

## 4. 命令

在项目环境里执行：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python scripts/repair_warning_datasets.py lc_quad_2
python scripts/repair_warning_datasets.py qald_9_plus --force-rebuild --qald-languages en
```

如果希望保留 `qald_9_plus` 的所有语言：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python scripts/repair_warning_datasets.py qald_9_plus --force-rebuild --qald-languages '*'
```

## 5. 标准化后的统一访问

标准化后继续沿用现有入口：

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("lc_quad_2", "qa")
record = view.get(0, split="train")
print(record.query)
print(record.documents[0]["text"])
print(record.answer)
```

`open_unified(...)` 现在会优先读取：

- `answers`
- `sparql`
- `kg_source`
- `answer_available`
- `answer_source`

这样两个 KG 数据集就可以共用一套下游处理逻辑。

## 6. 适合接下来的下游工作

标准化完成后，两个图谱数据集可以直接复用现有流程：

1. `open_unified(...)`
2. `scripts/export_boundary_records.py`
3. `src/mmrag/boundary/filtering.py`

也就是说，后续如果你要继续做：

- graph query-routing 子集筛选
- graph boundary 定义
- 和表格 / PDF 数据集做统一对比

这一步会是最省事的起点。
