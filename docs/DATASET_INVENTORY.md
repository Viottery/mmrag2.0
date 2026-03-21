# Dataset Inventory

本文件记录当前工作区 `data/raw/` 的真实本地状态。这里的结论基于 `audit` 审计结果，而不是简单的“目录是否存在”。

更新时间：`2026-03-18`  
检查范围：`/home/cxu/mmrag2/data/raw`

## 概览

- `data/raw/` 当前总占用约 `173G`
- 已登记 artifact 总数：`33`
- 状态统计：`ready 29 / missing 3 / manual 1`
- 完整性统计：`standardized 9 / raw 8 / partial 5 / repo_only 4 / placeholder 3 / missing 4`

需要注意：

- `status = ready` 只表示本地目录存在
- 真正可不可以稳定读取，要看 `completeness` 与 `access_mode`
- 统一以 `python3 scripts/mmrag_data.py audit` 为准，不再以 `status` 作为“完整下载”的判断依据

## 完整性分级

- `standardized`：目录中存在 `hf_saved/`，可以直接用 Hugging Face `load_from_disk` 读取
- `raw`：数据本体已经在本地，但仍保留上游原始结构，如 parquet 快照、压缩包或文件集
- `partial`：目录存在，但仍有明显缺口，例如残留 `.incomplete/.lock` 标记，或只有脚本/元数据
- `repo_only`：只有代码仓库，不是 benchmark 数据本体
- `placeholder`：只有占位目录，真实数据尚未补齐
- `missing`：本地完全未提供，通常是 gated 或手工源

## 可直接结构化读取

这些 artifact 已经是 `standardized`，适合直接给外部程序消费。

| Dataset | Artifact | Size | Access | Load |
|---|---|---:|---|---|
| `chartqa` | `qa` | `1.3G` | `hf_saved` | `hf_saved` |
| `dochop_qa` | `qa` | `185M` | `hf_saved` | `hf_saved` |
| `docvqa` | `qa` | `34G` | `hf_saved` | `hf_saved` |
| `open_australian_legal_qa` | `qa` | `13M` | `hf_saved` | `hf_saved` |
| `open_australian_legal_qa` | `corpus` | `8.7G` | `hf_saved` | `hf_saved` |
| `qald_9_plus` | `qa` | `42M` | `hf_saved` | `hf_saved` |
| `scidqa` | `qa` | `2.1M` | `hf_saved` | `hf_saved` |
| `scigraphqa` | `qa` | `1.5G` | `hf_saved` | `hf_saved` |
| `scirgen_geo` | `qa` | `192M` | `hf_saved` | `hf_saved` |

## 已有数据本体，但仍是原始快照

这些 artifact 已经下载到了本地，但还没有被统一标准化。

| Dataset | Artifact | Size | Access | Load | Notes |
|---|---|---:|---|---|---|
| `barexam_qa` | `qa` | `1.4G` | `file_bundle` | `path` | CSV/zip/原始文件集 |
| `barexam_qa` | `passages` | `1.4G` | `file_bundle` | `path` | TSV/zip/原始文件集 |
| `housing_qa` | `questions` | `3.8G` | `file_bundle` | `tsv` | 可按 TSV 直接加载 |
| `housing_qa` | `questions_aux` | `3.8G` | `file_bundle` | `tsv` | 可按 TSV 直接加载 |
| `housing_qa` | `statutes` | `3.8G` | `file_bundle` | `tsv` | 可按 TSV 直接加载 |
| `lc_quad_2` | `qa` | `3.7M` | `archive_bundle` | `path` | 仍是上游压缩包 |
| `mrag_bench` | `qa_and_corpus` | `4.0G` | `structured_snapshot` | `parquet` | parquet 快照，可直接加载 |
| `natural_questions` | `qa` | `54G` | `structured_snapshot` | `parquet` | parquet 快照，可直接加载 |

## 部分不完整或需要复查

这些 artifact 需要额外确认后，才适合纳入统一 benchmark 入口。

| Dataset | Artifact | Size | Access | Load | 问题 |
|---|---|---:|---|---|---|
| `finragbench_v` | `dataset_repo` | `46G` | `archive_bundle` | `path` | 存在 `12` 个 `.incomplete/.lock` 标记 |
| `scifact` | `corpus` | `21K` | `repo_snapshot` | `path` | 只有脚本/元数据，没有真正 payload |
| `scifact` | `claims` | `21K` | `repo_snapshot` | `path` | 只有脚本/元数据，没有真正 payload |
| `spiqa` | `dataset_repo` | `7.4G` | `file_bundle` | `json` | 存在 `2` 个 `.incomplete/.lock` 标记 |
| `wikitablequestions` | `qa` | `18K` | `repo_snapshot` | `path` | 只有脚本/元数据，没有真正 payload |

## 仅仓库或占位，不是 benchmark 数据本体

| Dataset | Artifact | Size | Completeness | Notes |
|---|---|---:|---|---|
| `fintextqa` | `repo` | `16M` | `repo_only` | 本地只有代码仓库 |
| `fintextqa` | `dataset_placeholder` | `1.2K` | `placeholder` | 数据本体尚未补齐 |
| `legalbench_rag` | `repo` | `173K` | `repo_only` | 本地只有代码仓库 |
| `legalbench_rag` | `benchmark_placeholder` | `1.3K` | `placeholder` | benchmark 数据尚未补齐 |
| `lexrag` | `repo` | `52M` | `repo_only` | 本地只有项目仓库 |
| `pdf_mvqa` | `repo` | `34K` | `repo_only` | 本地只有项目仓库 |
| `wikipedia_image_qa` | `upstream_placeholder` | `1.3K` | `placeholder` | 上游数据源未最终确定 |

## 仍缺失的数据

| Dataset | Artifact | Status | 原因 |
|---|---|---|---|
| `omnieval` | `qa` | `missing` | gated，需要授权或 token |
| `omnieval` | `corpus` | `missing` | gated，需要授权或 token |
| `chemlit_qa` | `upstream_placeholder` | `manual` | 尚未提供正式本地数据源 |

## 当前结论

1. 适合直接统一读取的主力数据，应该优先从 `standardized` 和 `raw + 可结构化加载` 两组里选。
2. `natural_questions` 与 `mrag_bench` 已经有完整 parquet 快照，虽然还不是 `hf_saved`，但已经可以作为结构化数据使用。
3. `finragbench_v`、`spiqa`、`scifact`、`wikitablequestions` 还不适合直接进入下游流程，需要先补一次完整性复查。
4. `repo_only` 和 `placeholder` 这两组不能当作 benchmark 数据本体使用。

## 建议的下游接入策略

1. 先用 `audit` 过滤，只消费 `standardized` 或 `raw`。
2. 对 `structured_snapshot` 和 `hf_saved`，直接走统一 Python 接口读取。
3. 对 `file_bundle`、`archive_bundle`，先通过统一接口拿到本地路径和 manifest，再写专项标准化逻辑。
4. 对 `partial`、`repo_only`、`placeholder`、`missing`，下游程序默认跳过并记告警。

统一访问接口说明见：[DATA_ACCESS_INTERFACE.md](/home/cxu/mmrag2/docs/DATA_ACCESS_INTERFACE.md)
