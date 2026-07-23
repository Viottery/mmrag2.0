# Reproducibility Guide

This guide explains how to rebuild the current mmRAG2 artifact from a clean checkout plus permitted upstream data access. It is written for reviewers and future maintainers who want clear commands rather than a chronological engineering log.

## Before you start

You need:

1. Python 3.10+.
2. Disk space for selected datasets and generated outputs.
3. Permission to access any gated or manual datasets you plan to use.
4. Optional OpenAI-compatible API credentials for LLM filtering, generation, and judging.

Large raw data and generated outputs are not versioned in git.

## 1. Environment setup

```bash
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

If you do not install the package, prefix script commands with `PYTHONPATH=src`.

## 2. API configuration

Copy the template and fill in your own OpenAI-compatible endpoint settings:

```bash
cp .env.example .env
```

Typical required variables are:

```text
OPENAI_API_KEY=...
OPENAI_BASE_URL=...
OPENAI_MODEL=...
```

Do not commit `.env`.

## 3. Dataset registry and local audit

The dataset registry is `configs/datasets.yaml`. Use the CLI to inspect and audit local availability:

```bash
python3 scripts/mmrag_data.py doctor
python3 scripts/mmrag_data.py list
python3 scripts/mmrag_data.py status
python3 scripts/mmrag_data.py audit
```

Preview examples:

```bash
python3 scripts/mmrag_data.py preview chartqa --limit 1
python3 scripts/mmrag_data.py manifest natural_questions --artifact qa
```

Download public non-gated/non-manual datasets when needed:

```bash
python3 scripts/mmrag_data.py download --all --allow-remote-code --skip-gated --skip-manual
```

Respect all upstream licenses and access controls.

## 4. Boundary specs and query selection

Versioned boundary specs live in:

```text
data/processed/boundaries/
```

The audited formal stage-2 output used by current paper experiments is:

```text
outputs/query_context_independent_filtering_formal_complete_current/
```

Snapshot:

| Metric | Value |
|---|---:|
| Formal source count | 17 |
| Candidate queries | 448,974 |
| Clusters | 12,010 |
| Selected queries | 9,435 |
| LLM judgments | 19,924 |

Smoke-test stage-2 preparation without API calls:

```bash
PYTHONPATH=src python3 scripts/run_query_context_independence_filter.py \
  --config configs/query_context_independent_filtering_formal_complete_current.yaml \
  --prepare-only \
  --limit-per-dataset 100
```

For a real run, remove `--prepare-only` and configure `.env`.

## 5. Paper evaluation V1

The main V1 suite lives under `experiments/paper_eval_v1/`.

Run the lightweight smoke test:

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

Run preflight checks:

```bash
sh scripts/paper_eval_v1/preflight_check.sh
```

Run the full suite with paper seeds:

```bash
SEEDS="42 43 44" SAMPLE_PER_SOURCE=250 MAX_SOURCES=0 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full
```

Run a smaller debug suite:

```bash
SEEDS="42" SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_debug
```

Expected outputs follow this pattern:

```text
outputs/paper_eval_v1_full/seed_42/E0_data_audit/summary.json
outputs/paper_eval_v1_full/seed_42/E1_stage1_routing_effectiveness/summary.json
...
outputs/paper_eval_v1_full/seed_42/E12_error_analysis/summary.json
```

## 6. Open-world routing

Open-world routing evaluates candidate-conditioned source selection with unseen or growing label spaces.

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```

BGE-small open-router variants:

```bash
sh experiments/open_router_bge_small/run_v2.sh
sh experiments/open_router_bge_small/run_v2_ablation.sh
sh experiments/open_router_bge_small/run_v2_split_alt1.sh
sh experiments/open_router_bge_small/run_v2_split_alt2.sh
```

Primary outputs include:

```text
outputs/paper_eval_open/
outputs/open_router/
```

## 7. RAG V2 text-only runs

RAG V2 uses stricter text-only retrieval and generation shards.

```bash
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_1.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_2.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_3.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_4.sh
```

See `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` for shard details and judging workflow.

## 8. Result synthesis

After rerunning experiments, compare or update:

- `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`
- `OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md`
- `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md`
- any small summary JSON files selected for release

If prompts, APIs, model versions, filters, or datasets change, treat old numeric results as historical rather than final.

## 9. Release hygiene checklist

Before publishing:

1. Confirm there is no `.env`, token, private key, gated raw data, checkpoint, or private log in git.
2. Confirm the repository-level license.
3. Add final citation metadata.
4. Publish only redistributable data summaries or scripts.
5. Document the exact model endpoints and dates used for final LLM-backed runs.
