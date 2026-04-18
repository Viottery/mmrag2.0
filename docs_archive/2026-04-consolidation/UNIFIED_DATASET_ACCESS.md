# Unified Dataset Access

本文件描述仓库中“统一数据访问入口”的现状、能力边界，以及推荐给外部程序的接入方式。

目标：

- 外部程序用同一套 Python 接口访问不同数据集
- 统一返回核心字段：`query`、`documents`、`answer`
- 支持按索引访问和顺序迭代
- 提供基本信息函数：总量、split、原生结构、完整性状态
- 尽量采用内存友好的访问方式

## 结论

### 现有入口原本已经具备的能力

已有入口在 [access.py](/home/cxu/mmrag2/src/mmrag/data/access.py) 中：

- `LocalDatasetCatalog.audit_artifact(...)`
- `LocalDatasetCatalog.open(...)`
- `DatasetHandle.manifest()`
- `DatasetHandle.split_names()`
- `DatasetHandle.load()`
- `DatasetHandle.head() / preview()`
- `DatasetHandle.local_files()`

这些能力足够做：

- 完整性审计
- 原始 artifact 打开
- 结构化数据预览
- 本地文件列表获取

### 现有入口原本缺失的能力

在本次补充之前，入口层还没有：

- 一个真正统一到 `query / documents / answer` 的访问对象
- 明确的按索引读取接口
- 明确的顺序迭代接口
- 明确的总量 / split 计数 / 原生 schema 入口
- 对 `spiqa` 这类带连字符 split 名的稳定结构化访问
- 对图片列数据的无 `Pillow` 轻量读取策略

### 这次补上的统一接口

新增文件：

- [unified.py](/home/cxu/mmrag2/src/mmrag/data/unified.py)

新增导出：

- `UnifiedRecord`
- `UnifiedDatasetInfo`
- `UnifiedDatasetView`
- `open_unified(...)`

并且 [access.py](/home/cxu/mmrag2/src/mmrag/data/access.py) 里增加了：

- `LocalDatasetCatalog.open_unified(...)`

### 现状检查结论

现在仓库里可以分成两层入口来看：

- 原始入口 `open(...)` 仍然适合做审计、manifest、原始文件访问、结构化预览
- 新入口 `open_unified(...)` 负责统一成 `query / documents / answer`

如果外部程序要稳定接入 benchmark 内容，推荐直接使用：

```python
view = catalog.open_unified(dataset_slug, artifact_name)
```

而不是直接依赖不同数据集原生字段名。

## 推荐入口

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("natural_questions", "qa")
```

这个 `view` 就是统一访问对象。

## 统一对象能力

### 1. 获取基本信息

```python
info = view.info()
print(info.total_count)
print(info.available_splits)
print(info.split_counts)
print(info.native_structure)
print(info.completeness)
```

返回的是 `UnifiedDatasetInfo`，包含：

- `dataset`
- `artifact`
- `completeness`
- `access_mode`
- `load_mode`
- `available_splits`
- `split_counts`
- `total_count`
- `native_structure`
- `issues`

说明：

- `count()` 和 `native_schema()` 优先走本地元信息，不优先整库载入
- 对 `hf_saved` 数据，会优先读取 `dataset_info.json`
- 对 `parquet/csv/tsv` 快照，会优先读取文件级元信息或表头
- 对 `spiqa`、`finragbench_v` 这类特殊资源，会走专门的轻量适配

### 2. 按索引访问

```python
record = view.get(0, split="validation")
print(record.query)
print(record.documents)
print(record.answer)
```

也支持默认 split 的简写：

```python
record = view[0]
```

### 3. 顺序访问

```python
for record in view.iter_records(split="validation", start=0, stop=5):
    print(record.query)
```

默认也可以直接迭代：

```python
for record in view:
    print(record.query)
    break
```

### 4. 取原生记录

```python
native = view.get_native(0, split="validation")
```

更推荐在业务代码里优先使用：

- `record.query`
- `record.documents`
- `record.answer`

因为某些原生样本会包含较大的 blob 字段，例如图片或复杂嵌套对象。

### 5. 取原生结构

```python
schema = view.native_schema(split="validation")
count = view.count(split="validation")
```

## 统一返回格式

统一记录是 `UnifiedRecord`，核心字段固定：

```python
{
  "dataset": "...",
  "artifact": "...",
  "split": "...",
  "index": 0,
  "query": "...",
  "documents": [...],
  "answer": ...,
  "native": {...}
}
```

说明：

- `query`：统一后的问题文本，尽量从 `query / question / claim` 等字段提取
- `documents`：统一后的文档列表
- `answer`：统一后的答案字段
- `native`：原始行，保底保真

### `documents` 的约定

`documents` 统一为列表，每项尽量包含：

```python
{
  "text": "...",
  "title": "...",
  "doc_id": "...",
  "metadata": {...}
}
```

如果原始数据没有完整文档文本，也会尽量保留：

- `caption`
- `table`
- `source`
- `document html`
- `corpus-id`
- 页码或引用信息

## 内存友好策略

统一接口按以下原则设计：

- 不把所有数据先转成统一大表再读
- 优先按 split 懒加载
- 按索引访问时只取当前样本
- 顺序访问时逐条生成 `UnifiedRecord`
- 结构化数据优先复用 Hugging Face Arrow / 本地 `hf_saved`
- 原始 JSON 特殊结构只在对应 split 上做局部展开
- `count()` / `native_schema()` 优先读元数据，不为了问“总量和结构”把整份数据完整加载

### 当前内存行为

- `hf_saved` 和普通结构化快照：基本是惰性 / Arrow 风格访问，较友好
- `spiqa`：由于原始结构是 `paper -> qa list` 的嵌套 JSON，当前会按 split 展开
- `finragbench_v`：当前统一接口走 `queries + qrels` 的轻量 join，不会去全量读巨大 corpus 文件

推荐用法：

```python
view = catalog.open_unified("spiqa", "dataset_repo")

info = view.info()                  # 先看 split 和规模
record = view.get(0, "train_val")  # 单条索引访问

for record in view.iter_records(split="train_val", stop=10):
    ...
```

不推荐一上来：

```python
records = list(view.iter_records())
```

这会把统一记录一次性全部物化，失去内存友好优势。

## 当前支持情况

### 支持良好的情况

这些类型最适合用统一接口：

- `hf_saved`
- `structured_snapshot`
- `file_bundle` 但内部有明确 `json/csv/tsv/parquet`

例如：

- `chartqa:qa`
- `dochop_qa:qa`
- `docvqa:qa`
- `natural_questions:qa`
- `mrag_bench:qa_and_corpus`
- `open_australian_legal_qa:qa`
- `qald_9_plus:qa`
- `scifact:*`
- `wikitablequestions:qa`
- `spiqa:dataset_repo`
- `finragbench_v:dataset_repo`

这些数据集里已经确认可工作的典型能力包括：

- `chartqa:qa`：统一抽取 `query / image-document / answer`
- `wikitablequestions:qa`：统一抽取 `query / table-document / answer`
- `spiqa:dataset_repo`：支持 `train_val`、`test-A/B/C` 等 split，并支持索引访问
- `finragbench_v:dataset_repo`：支持从 `queries + qrels` 统一得到 `query / referenced-documents / answer`

### 当前仍不适合作为统一 Q/D/A 行接口的情况

以下 artifact 更适合继续走 `manifest + local_files + path`：

- 纯 repo 型资源
- placeholder
- 只有原始压缩包、没有稳定行结构的 artifact

例如：

- `fintextqa:repo`
- `legalbench_rag:repo`
- `lexrag:repo`
- `pdf_mvqa:repo`
- `barexam_qa:*`

## 示例

### Natural Questions

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("natural_questions", "qa")

info = view.info()
record = view.get(0, split="validation")

print(info.total_count)
print(record.query)
print(record.answer)
print(record.documents[0]["title"])
```

### WikiTableQuestions

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("wikitablequestions", "qa")

record = view.get(0, split="validation")
print(record.query)
print(record.answer)
print(record.documents[0]["metadata"]["rows"][:2])
```

### SPIQA

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("spiqa", "dataset_repo")

record = view.get(0, split="train_val")
print(record.query)
print(record.answer)
print(record.documents[0]["text"])
```

### FinRAGBench-V

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
view = catalog.open_unified("finragbench_v", "dataset_repo")

record = view.get(0, split="queries")
print(record.query)
print(record.answer)
print(record.documents)
```

## 与旧入口的关系

建议这样分工：

- `audit/open/manifest/local_files/path`
  用于“这个 artifact 在哪、是否完整、原始结构是什么”
- `open_unified/info/get/iter_records`
  用于“把它当成统一 Q/D/A 样本读取”

## 当前结论

现在的数据入口已经具备两层能力：

1. `LocalDatasetCatalog`  
   负责统一审计、打开、本地结构感知

2. `LocalDatasetCatalog.open_unified(...)`  
   负责统一的 `query/documents/answer` 访问、索引访问、顺序访问和基本信息读取

如果外部程序要做 benchmark 构建、样本检查、抽样评测，优先接 `open_unified(...)`。
