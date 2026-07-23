# mmRAG2 Data Preparation Guide

This guide explains how mmRAG2 organizes datasets, how to inspect local data, and how to prepare permitted upstream artifacts for benchmark runs. For the project overview, start with `README.md`; for end-to-end experiment reproduction, read `docs/REPRODUCIBILITY.md`.

## What this guide covers

| Need | Where to look |
|---|---|
| Dataset list and metadata | `configs/datasets.yaml` |
| CLI entry point | `scripts/mmrag_data.py` |
| Python data package | `src/mmrag/data/` |
| Data inventory | `docs/DATASET_INVENTORY.md` |
| Reproduction workflow | `docs/REPRODUCIBILITY.md` |

## Current audited snapshot

Local audit date: `2026-05-14`.

| Item | Value |
|---|---:|
| Registered candidate datasets | 24 |
| Local `data/raw/` size | ~342G |
| Local `data/processed/` size | ~5.9G |
| Boundary/routing YAML specs | 29 |
| Formal stage-2 selected sources | 17 |
| Formal selected queries | 9,435 |

Only small boundary/routing specs under `data/processed/boundaries/` are intended to be versioned. Raw datasets and most derived outputs are ignored because they are large and may have upstream license or access restrictions.

## Installation

Use a fresh virtual environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

Or use conda:

```bash
conda env create -f environment.yml
conda activate mmrag2
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

If you do not install the package, run scripts with `PYTHONPATH=src`.

## Common CLI commands

| Task | Command |
|---|---|
| Check optional dependencies | `python3 scripts/mmrag_data.py doctor` |
| List registered datasets | `python3 scripts/mmrag_data.py list` |
| Show local dataset status | `python3 scripts/mmrag_data.py status` |
| Run local completeness/access audit | `python3 scripts/mmrag_data.py audit` |
| Inspect one dataset spec | `python3 scripts/mmrag_data.py show housing_qa` |
| Inspect one artifact manifest | `python3 scripts/mmrag_data.py manifest natural_questions --artifact qa` |
| Preview a dataset | `python3 scripts/mmrag_data.py preview chartqa --limit 1` |
| Download one dataset | `python3 scripts/mmrag_data.py download housing_qa --allow-remote-code` |
| Download public non-gated/non-manual datasets | `python3 scripts/mmrag_data.py download --all --allow-remote-code --skip-gated --skip-manual` |

## Dataset groups

| Group | Examples | Notes |
|---|---|---|
| Wiki / open-domain | `natural_questions`, `wikitablequestions`, `lc_quad_2`, `qald_9_plus` | Text, table, and graph-style QA. |
| Science / biomedical | `bioasq`, `scifact`, `scirgen_geo`, `scidqa`, `chemlit_qa` | Scientific and biomedical sources. |
| Finance | `omnieval`, `finragbench_v`, `fintextqa` | Includes gated/manual and multimodal assets. |
| Legal | `open_australian_legal_qa`, `barexam_qa`, `housing_qa`, `lexrag`, `legalbench_rag` | Vertical-domain legal QA and retrieval. |
| PDF / multimodal | `spiqa`, `pdf_mvqa`, `scigraphqa`, `chartqa`, `docvqa`, `dochop_qa`, `mrag_bench` | PDFs, charts, document images, and mixed media. |

## Access modes

The registry can represent several artifact types:

1. Hugging Face saved datasets.
2. Hugging Face snapshots, including gated snapshots.
3. Local path-based raw bundles.
4. Git repository snapshots.
5. Manual placeholders for restricted or not-yet-pinned datasets.

A local directory is not automatically benchmark-ready. Use `audit`, `status`, and dataset-specific manifests to distinguish complete artifacts from placeholders, raw snapshots, or incomplete downloads.

## Manual and restricted datasets

Some sources require upstream approval, manual download, or an approved mirror. The downloader may create a marker such as:

```text
MANUAL_SETUP_REQUIRED.json
```

This is intentional: the marker keeps paths stable while making the access limitation explicit.

## Remote loader code

Some Hugging Face datasets require custom loader code. The CLI blocks remote code by default. After reviewing the upstream source, opt in with:

```bash
--allow-remote-code
```

## Python interface

```python
from mmrag.data import DatasetRegistry, DatasetDownloadManager, LocalDatasetCatalog

registry = DatasetRegistry()
downloader = DatasetDownloadManager(registry=registry)
catalog = LocalDatasetCatalog(registry=registry)

print(registry.list_dataset_ids())
print(catalog.status("natural_questions"))
```

## Data-use reminder

Respect upstream licenses and access terms. Do not redistribute gated, restricted, manually obtained, or private raw data unless the upstream license explicitly allows it.
