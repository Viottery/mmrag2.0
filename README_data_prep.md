# mmRAG2.0 Data Prep

这个仓库现在补上了一套“数据注册表 + 下载器 + 本地访问接口”，目标是先把 README 里提到的 benchmark 数据源统一管理起来，而不是靠零散脚本逐个下载。

截至 `2026-03-22`，当前本地数据状态已经从“准备下载”推进到“多数数据已落盘并可统一访问”：

- 已登记 artifact 总数：`34`
- 状态统计：`ready 33 / manual 1`
- 完整性统计：`standardized 14 / raw 12 / repo_only 4 / placeholder 3 / missing 1`
- `data/raw/` 总占用约：`341G`

当前只有 `chemlit_qa` 仍然是纯手工缺口；`OmniEval` 和 `BioASQ` 都已经落盘并接入统一入口。

## 目录

```text
configs/datasets.yaml       # 所有数据集与 artifact 的统一注册表
src/mmrag/data/registry.py  # 读取配置
src/mmrag/data/downloader.py
src/mmrag/data/access.py
src/mmrag/data/cli.py
scripts/mmrag_data.py       # CLI 入口
data/raw/                   # 下载后的原始数据
data/processed/             # 预留给后续清洗/过滤
```

当前本地数据盘点文档见：

- [docs/DATASET_INVENTORY.md](/home/cxu/mmrag2/docs/DATASET_INVENTORY.md)
- [docs/DATA_ACCESS_INTERFACE.md](/home/cxu/mmrag2/docs/DATA_ACCESS_INTERFACE.md)
- [docs/UNIFIED_DATASET_ACCESS.md](/home/cxu/mmrag2/docs/UNIFIED_DATASET_ACCESS.md)
- [docs/TODO_PENDING_DATASETS.md](/home/cxu/mmrag2/docs/TODO_PENDING_DATASETS.md)

## 当前本地快照

当前已经可直接结构化读取的 `standardized` artifact 包括：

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

当前已经落到本地、可通过统一入口访问，但仍保留上游原始结构的 `raw` artifact 包括：

- `barexam_qa/qa`
- `barexam_qa/passages`
- `finragbench_v/dataset_repo`
- `housing_qa/questions`
- `housing_qa/questions_aux`
- `housing_qa/statutes`
- `lc_quad_2/qa`
- `mrag_bench/qa_and_corpus`
- `natural_questions/qa`
- `omnieval/qa`
- `omnieval/corpus`
- `spiqa/dataset_repo`

## 安装

推荐直接用 Anaconda：

```bash
/home/cxu/anaconda3/bin/conda env create -f environment.yml
source /home/cxu/anaconda3/bin/activate mmrag2
```

如果环境已经存在，也可以直接更新：

```bash
/home/cxu/anaconda3/bin/conda env update -f environment.yml --prune
```

或者继续使用 `pip` 方式：

```bash
python3 -m pip install -e .
```

如果你只想先看注册表，不装依赖也可以；`list` 和 `status` 之类命令不依赖 `datasets`。

## 常用命令

列出所有数据集：

```bash
python3 scripts/mmrag_data.py list
```

查看依赖是否齐：

```bash
python3 scripts/mmrag_data.py doctor
```

查看本地状态：

```bash
python3 scripts/mmrag_data.py status
```

做一次真实完整性审计：

```bash
python3 scripts/mmrag_data.py audit
```

查看某个数据集的配置：

```bash
python3 scripts/mmrag_data.py show housing_qa
```

查看某个 artifact 的访问 manifest：

```bash
python3 scripts/mmrag_data.py manifest natural_questions --artifact qa
```

下载单个数据集：

```bash
python3 scripts/mmrag_data.py download housing_qa --allow-remote-code
```

下载所有已登记数据集：

```bash
python3 scripts/mmrag_data.py download --all --allow-remote-code
```

只下载公开可直接获取的部分，先跳过 gated 和纯人工项：

```bash
python3 scripts/mmrag_data.py download --all --allow-remote-code --skip-gated --skip-manual
```

预览已下载数据：

```bash
python3 scripts/mmrag_data.py preview chartqa --limit 1
```

按 split 预览结构化数据，并截断超长字段：

```bash
python3 scripts/mmrag_data.py preview natural_questions --artifact qa --split validation --limit 1 --truncate-chars 160
```

对于原始文件包，`preview` 会返回文件列表和 manifest：

```bash
python3 scripts/mmrag_data.py preview barexam_qa --artifact passages --limit 10
```

做一次“逐数据集抽样读取”验证，并把结果写文件：

```bash
python3 scripts/validate_dataset_samples.py
```

演示旧入口和统一入口的访问方式，并直接打印控制台样本：

```bash
python3 scripts/test_unified_access.py
```

检查统一入口里返回的 `documents` 到底是正文、本地文件，还是只有 URL/文件名引用：

```bash
python3 scripts/check_reference_only_documents.py
```

默认输出：

- `outputs/dataset_checks/reference_content_report.json`
- `outputs/dataset_checks/reference_content_report.md`

准备 `bigbio/bioasq_task_b` 并接入现有入口：

```bash
conda create -y -n bioasq_dl python=3.10
conda activate bioasq_dl
pip install "datasets==2.19.2" "huggingface_hub<1.0" pyarrow
mkdir -p /home/cxu/mmrag2/data/raw/bioasq/source_files
# 如果你已经有 training11b.json，直接这样准备：
python /home/cxu/mmrag2/scripts/prepare_bioasq_task_b.py \
  --source-json /home/cxu/mmrag2/data/raw/bioasq/source_files/training11b.json \
  --force

# 如果你后面补齐了官方 zip，再走 data_dir 模式：
#   BioASQ-training11b.zip
#   Task11BGoldenEnriched.zip
python /home/cxu/mmrag2/scripts/prepare_bioasq_task_b.py \
  --config-name bioasq_11b_source \
  --data-dir /home/cxu/mmrag2/data/raw/bioasq/source_files \
  --force
```

准备完成后回到项目环境检查：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python /home/cxu/mmrag2/scripts/mmrag_data.py audit bioasq
python /home/cxu/mmrag2/scripts/test_unified_access.py bioasq:qa
```

获取 `BioASQ` 文档语料并写回统一入口：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python /home/cxu/mmrag2/scripts/fetch_bioasq_documents.py \
  --batch-size 100 \
  --sleep-seconds 0.4
```

这一步会产出：

- `/home/cxu/mmrag2/data/raw/bioasq/corpus/hf_saved`
- `/home/cxu/mmrag2/data/raw/bioasq/qa/derived/pubmed_fetch_cache.jsonl`
- `/home/cxu/mmrag2/data/raw/bioasq/qa/hf_saved` 中的 `retrieved_documents`

再次检查：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python /home/cxu/mmrag2/scripts/mmrag_data.py audit bioasq
python /home/cxu/mmrag2/scripts/test_unified_access.py bioasq:qa bioasq:corpus
```

`OmniEval` 当前已经在本地接入完成，可以直接检查：

```bash
source /home/cxu/anaconda3/bin/activate mmrag2
python /home/cxu/mmrag2/scripts/mmrag_data.py audit omnieval
python /home/cxu/mmrag2/scripts/test_unified_access.py omnieval:qa omnieval:corpus:data
```

说明：

- 当前自动获取的是 `PubMed` 元数据和摘要，不保证每篇都能得到出版社全文
- 对 `BioASQ QA` 来说，统一入口会优先使用 `retrieved_documents`
- 抓取脚本支持断点续跑，缓存文件是 `qa/derived/pubmed_fetch_cache.jsonl`

默认输出：

- `outputs/dataset_checks/sample_read_report.json`
- `outputs/dataset_checks/sample_read_report.md`

只验证部分数据集：

```bash
python3 scripts/validate_dataset_samples.py chartqa natural_questions housing_qa
```

## 关于 `trust_remote_code`

部分 Hugging Face 数据集仓库依赖自定义加载脚本，比如：

- `wikitablequestions`
- `scifact`
- `housing_qa`

这些默认会被阻止，避免我们无意识执行远端代码。确认来源可信后，加上：

```bash
--allow-remote-code
```

## 关于人工占位数据集

如果某个数据集暂时无法自动下载，工具不会直接失败，而是会在对应目录里创建：

```text
MANUAL_SETUP_REQUIRED.json
```

这样我们后续仍然可以：

- 保持统一目录结构
- 继续写过滤/标注/访问代码
- 在补齐数据源后无缝接回同一套接口

## Python 接口

```python
from mmrag.data import DatasetRegistry, DatasetDownloadManager, LocalDatasetCatalog

registry = DatasetRegistry()
downloader = DatasetDownloadManager(registry=registry)
catalog = LocalDatasetCatalog(registry=registry)

downloader.download_dataset("chartqa")

report = catalog.audit_artifact("chartqa", "qa")
handle = catalog.open("chartqa", "qa")

manifest = handle.manifest()
splits = handle.split_names()
preview = handle.head(limit=1)
dataset = handle.load()
```

对于原始快照或文件包：

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
handle = catalog.open("barexam_qa", "passages")

manifest = handle.manifest()
path = handle.load()
files = handle.local_files(limit=20)
```

## 当前实现边界

- 这是“数据准备系统”的第一版，不是最终 benchmark 构建脚本
- README 里提到的“筛 query”逻辑还没开始做
- 对于极大数据集，`download --all` 可能占用很多磁盘；当前 `data/raw/` 已约 `173G`
- 某些 benchmark 公开的是“repo/脚本”而不是直接可下载数据，本工具会明确标成 `manual`
- `status` 只表示目录存在；是否真正完整要看 `audit`

下一步最自然的工作是：

1. 真正安装依赖并跑一次公开数据下载
2. 为每个数据集补统一字段映射
3. 在 `data/processed/` 下生成 mmRAG 的标准化 schema
