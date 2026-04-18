# Data Access Interface

本文件描述当前仓库的数据访问约定。目标不是强行把所有数据都包成同一种物理格式，而是给外部程序一个稳定、统一、可审计的入口。

## 设计目标

- 先判断“这个 artifact 是否真的完整”，再决定是否读取
- 对结构化数据，统一暴露 `load`、`split_names`、`head`
- 对原始文件包，统一暴露 `manifest`、`local_files`、本地 `path`
- 让外部程序不需要知道每个数据集的具体落盘细节

## 核心对象

### `DatasetRegistry`

负责读取 [datasets.yaml](/home/cxu/mmrag2/configs/datasets.yaml)，提供数据集注册信息。

### `LocalDatasetCatalog`

统一入口，负责：

- 定位本地目录
- 审计完整性
- 打开某个 dataset/artifact
- 加载或预览数据

常用方法：

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()

catalog.audit_dataset("natural_questions")
catalog.audit_artifact("chartqa", "qa")
catalog.open("chartqa")
catalog.load("chartqa")
catalog.preview("chartqa", limit=1)
```

### `DatasetHandle`

`catalog.open(...)` 返回的对象，代表一个具体 artifact。

它暴露了统一方法：

- `manifest()`：返回访问元信息
- `split_names()`：返回可用 split
- `load()`：返回底层内容
- `head(split=None, limit=3, truncate_chars=240)`：轻量预览具体内容
- `preview(...)`：`head(...)` 的别名
- `local_files(limit=None)`：列出本地文件

## 完整性与访问模式

外部程序首先要看 `audit` 结果里的两个字段：

- `completeness`
- `access_mode`

### `completeness`

- `standardized`：已标准化，适合直接读
- `raw`：已有真实 payload，但仍是原始结构
- `partial`：目录有内容，但仍不完整
- `repo_only`：只有仓库
- `placeholder`：只有占位
- `missing`：本地没有数据

### `access_mode`

- `hf_saved`：本地是 Hugging Face `save_to_disk` 结果
- `structured_snapshot`：本地是 parquet/json/csv/tsv 等结构化快照
- `file_bundle`：本地是原始文件包
- `archive_bundle`：本地主要是压缩包
- `repo_snapshot`：本地只有脚本、元数据或缓存
- `git_repo`：本地是项目仓库
- `placeholder` / `missing`：占位或缺失

### 推荐判断逻辑

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
audit = catalog.audit_artifact("natural_questions", "qa")

if audit.completeness not in {"standardized", "raw"}:
    raise RuntimeError(f"Artifact not ready: {audit.completeness}")

handle = catalog.open("natural_questions", "qa")
```

## 统一访问方式

### 1. 读取审计信息

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
report = catalog.audit_artifact("mrag_bench", "qa_and_corpus")

print(report.completeness)
print(report.access_mode)
print(report.load_mode)
print(report.size_human)
print(report.issues)
```

说明：

- 对 `structured_snapshot` / `tsv` / `json` / `csv` 这类通过 `datasets.load_dataset(...)` 打开的内容，访问层会默认使用仓库内缓存目录 `data/.cache/huggingface/`
- 这样可以避免当前机器上用户主目录缓存不可写时的锁文件报错

### 2. 读取结构化数据

适用于：

- `hf_saved`
- `structured_snapshot`
- `file_bundle + tsv/json/csv`

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
handle = catalog.open("natural_questions", "qa")

print(handle.split_names())
sample = handle.head(split="validation", limit=1)
dataset = handle.load()
```

返回约定：

- `hf_saved`：返回 Hugging Face `Dataset` 或 `DatasetDict`
- `structured_snapshot`：返回通过 `datasets.load_dataset(...)` 打开的对象
- `file_bundle` 且存在结构化文件时：按对应格式加载

### 3. 处理原始文件包

适用于：

- `file_bundle`
- `archive_bundle`
- `git_repo`
- `repo_snapshot`

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
handle = catalog.open("barexam_qa", "passages")

manifest = handle.manifest()
path = handle.load()
files = handle.local_files(limit=20)
```

这里的约定是：

- `load()` 返回本地 `Path`
- `manifest()` 告诉你这是哪一种 payload
- `local_files()` 帮你稳定枚举文件，而不是让外部程序自己猜目录结构

## CLI 对应命令

完整性审计：

```bash
python3 scripts/mmrag_data.py audit
```

查看某个 artifact 的 manifest：

```bash
python3 scripts/mmrag_data.py manifest natural_questions --artifact qa
```

按 split 预览内容：

```bash
python3 scripts/mmrag_data.py preview natural_questions --artifact qa --split validation --limit 1 --truncate-chars 160
```

查看原始文件包的预览：

```bash
python3 scripts/mmrag_data.py preview barexam_qa --artifact passages --limit 10
```

## 推荐给外部程序的接入策略

1. 先调用 `audit_artifact`。
2. 只把 `standardized` 和 `raw` 纳入正常读取流程。
3. 如果 `access_mode` 是 `hf_saved` 或 `structured_snapshot`，直接走 `handle.load()`。
4. 如果 `access_mode` 是 `file_bundle` 或 `archive_bundle`，先用 `manifest + local_files + path` 决定专项解析逻辑。
5. 对 `partial`、`repo_only`、`placeholder`、`missing` 默认跳过，并把 `issues` 记入日志。

## 当前最适合接入的 artifact

优先级最高：

- `chartqa:qa`
- `dochop_qa:qa`
- `docvqa:qa`
- `open_australian_legal_qa:qa`
- `open_australian_legal_qa:corpus`
- `qald_9_plus:qa`
- `scidqa:qa`
- `scigraphqa:qa`
- `scirgen_geo:qa`

也可以纳入，但要按原始结构读取：

- `natural_questions:qa`
- `mrag_bench:qa_and_corpus`
- `housing_qa:*`
- `barexam_qa:*`

暂不建议直接接入：

- `finragbench_v:dataset_repo`
- `spiqa:dataset_repo`
- `scifact:*`
- `wikitablequestions:qa`

原因见 [DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)。
