# mmRAG2 Data Preparation

This document describes the dataset registry, local download/audit commands, and unified access layer used by mmRAG2. For the paper-facing repository overview, start with `README.md`; for full reproduction, see `docs/REPRODUCIBILITY.md`.

Local audit date: `2026-05-14`.

## Current Local Snapshot

| Item | Value |
|---|---:|
| Registered candidate datasets | 24 |
| Local `data/raw/` size | ~342G |
| Local `data/processed/` size | ~5.9G |
| Boundary/routing YAML specs | 29 |
| Formal stage-2 selected sources | 17 |
| Formal selected queries | 9,435 |

Large raw and processed dataset artifacts are ignored by git. Only small boundary/routing YAML specs under `data/processed/boundaries/` are intended to be versioned.

## Key Files

```text
configs/datasets.yaml              Dataset and artifact registry
src/mmrag/data/registry.py         Registry loader
src/mmrag/data/downloader.py       Dataset download helpers
src/mmrag/data/access.py           Local artifact access layer
src/mmrag/data/cli.py              CLI implementation
scripts/mmrag_data.py              CLI entry point
data/raw/                          Local raw upstream datasets, ignored by git
data/processed/                    Local derived assets, mostly ignored by git
```

Related docs:

1. `docs/DATASET_INVENTORY.md`: current dataset inventory and access status.
2. `docs/REPOSITORY_AUDIT_2026-05-14.md`: local file and release-readiness audit.
3. `docs/REPRODUCIBILITY.md`: end-to-end reproduction guide.
4. `docs/QUERY_FILTERING_METHOD.md`: stage-1 query-routing filtering.
5. `docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md`: stage-2 context-independence filtering.

## Installation

Recommended generic setup:

```bash
cd mmrag2
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

Conda alternative:

```bash
conda env create -f environment.yml
conda activate mmrag2
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

Some local scripts also work with `PYTHONPATH=src` instead of editable install:

```bash
PYTHONPATH=src python3 scripts/mmrag_data.py list
```

## Common Commands

List registered datasets:

```bash
python3 scripts/mmrag_data.py list
```

Check optional dependencies:

```bash
python3 scripts/mmrag_data.py doctor
```

Show local dataset status:

```bash
python3 scripts/mmrag_data.py status
```

Run a local completeness/access audit:

```bash
python3 scripts/mmrag_data.py audit
```

Inspect one dataset spec:

```bash
python3 scripts/mmrag_data.py show housing_qa
```

Inspect an artifact manifest:

```bash
python3 scripts/mmrag_data.py manifest natural_questions --artifact qa
```

Preview a downloaded artifact:

```bash
python3 scripts/mmrag_data.py preview chartqa --limit 1
python3 scripts/mmrag_data.py preview natural_questions --artifact qa --split validation --limit 1 --truncate-chars 160
```

Download one dataset:

```bash
python3 scripts/mmrag_data.py download housing_qa --allow-remote-code
```

Download public non-gated/non-manual datasets:

```bash
python3 scripts/mmrag_data.py download --all --allow-remote-code --skip-gated --skip-manual
```

## Dataset Groups

| Group | Registered Examples | Notes |
|---|---|---|
| Wiki/open-domain | `natural_questions`, `wikitablequestions`, `lc_quad_2`, `qald_9_plus` | Text, table, and graph baselines |
| Science/biomedical | `bioasq`, `scifact`, `scirgen_geo`, `scidqa`, `chemlit_qa` | Scientific and biomedical knowledge sources |
| Finance | `omnieval`, `finragbench_v`, `fintextqa` | Includes gated/manual and multimodal financial assets |
| Legal | `open_australian_legal_qa`, `barexam_qa`, `housing_qa`, `lexrag`, `legalbench_rag` | Strong vertical-domain text sources |
| PDF/multimodal | `spiqa`, `pdf_mvqa`, `scigraphqa`, `chartqa`, `docvqa`, `dochop_qa`, `mrag_bench` | PDF, table, chart, document-image, and multimodal QA |

## Access Modes

The registry supports multiple artifact forms:

1. Hugging Face saved datasets (`hf_saved`).
2. Hugging Face snapshots or gated snapshots.
3. Local path-based raw bundles.
4. Git repository snapshots.
5. Manual placeholders for restricted or not-yet-pinned datasets.

A directory existing locally does not necessarily mean the artifact is benchmark-ready. Use `audit` and dataset-specific manifests to distinguish complete artifacts from placeholders or raw snapshots.

## Manual or Restricted Datasets

Some datasets require manual setup, upstream approval, or replacement by an approved mirror. The CLI may create a marker file such as:

```text
MANUAL_SETUP_REQUIRED.json
```

This keeps the directory structure stable while making the missing/manual status explicit.

## `trust_remote_code`

Some Hugging Face datasets require custom loader code, for example:

1. `wikitablequestions`
2. `scifact`
3. `housing_qa`

The download CLI blocks this by default. If you have reviewed the upstream source and accept the risk, pass:

```bash
--allow-remote-code
```

## Python Interface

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

For raw snapshots or file bundles:

```python
from mmrag.data import LocalDatasetCatalog

catalog = LocalDatasetCatalog()
handle = catalog.open("barexam_qa", "passages")

manifest = handle.manifest()
path = handle.load()
files = handle.local_files(limit=20)
```

## Validation Helpers

Validate sampled dataset access:

```bash
python3 scripts/validate_dataset_samples.py
python3 scripts/validate_dataset_samples.py chartqa natural_questions housing_qa
```

Check whether returned documents contain usable text or only references:

```bash
python3 scripts/check_reference_only_documents.py
```

Default outputs:

```text
outputs/dataset_checks/sample_read_report.json
outputs/dataset_checks/sample_read_report.md
outputs/dataset_checks/reference_content_report.json
outputs/dataset_checks/reference_content_report.md
```

## BioASQ Notes

BioASQ is normalized from `bigbio/bioasq_task_b` plus local official/source files. Example preparation flow:

```bash
conda create -y -n bioasq_dl python=3.10
conda activate bioasq_dl
pip install "datasets==2.19.2" "huggingface_hub<1.0" pyarrow
mkdir -p data/raw/bioasq/source_files

python scripts/prepare_bioasq_task_b.py \
  --source-json data/raw/bioasq/source_files/training11b.json \
  --force
```

Fetch PubMed metadata/abstracts for the BioASQ corpus:

```bash
conda activate mmrag2
python scripts/fetch_bioasq_documents.py \
  --batch-size 100 \
  --sleep-seconds 0.4
```

Then audit:

```bash
python scripts/mmrag_data.py audit bioasq
python scripts/test_unified_access.py bioasq:qa bioasq:corpus
```

## Current Scope Boundary

This data-preparation layer is not the whole benchmark. It provides the registry and local access substrate. The benchmark construction continues through:

1. Boundary review and query-routing specs.
2. Stage-1 query-routing filtering.
3. Stage-2 context-independence filtering.
4. Paper experiment suites under `experiments/`.

For those steps, use `docs/REPRODUCIBILITY.md` as the canonical entry point.
