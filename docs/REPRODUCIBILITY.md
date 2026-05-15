# Reproducibility Guide

This document explains how to reproduce the current mmRAG2 local artifact from the repository scripts. It is written for paper reviewers, future maintainers, and anyone trying to regenerate the main tables from a clean checkout plus permitted upstream data access.

## 1. Environment

The repository is developed with Python 3.10+ style code. Use a fresh virtual environment or a project-specific conda environment; the commands below avoid relying on author-specific paths.

Recommended setup:

```bash
cd mmrag2
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

Alternative conda setup:

```bash
conda env create -f environment.yml
conda activate mmrag2
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

If a script is run without editable installation, use `PYTHONPATH=src`:

```bash
PYTHONPATH=src python3 scripts/run_query_context_independence_filter.py --help
```

## 2. Secrets and API Configuration

API-backed runs read `.env` from the repository root. Start from the template:

```bash
cp .env.example .env
```

Required for LLM generation, judging, and context-independence filtering:

```text
OPENAI_API_KEY=...
OPENAI_BASE_URL=...
OPENAI_MODEL=...
```

The code uses OpenAI-compatible chat endpoints. Do not commit `.env`; it is ignored by `.gitignore`.

## 3. Data Registry and Local Access

The dataset registry is `configs/datasets.yaml`. It currently registers 24 candidate datasets across wiki/open-domain, science, finance, legal, and PDF/multimodal groups.

Basic checks:

```bash
python3 scripts/mmrag_data.py doctor
python3 scripts/mmrag_data.py list
python3 scripts/mmrag_data.py status
python3 scripts/mmrag_data.py audit
```

Preview one dataset:

```bash
python3 scripts/mmrag_data.py preview chartqa --limit 1
python3 scripts/mmrag_data.py manifest natural_questions --artifact qa
```

Download public datasets when needed:

```bash
python3 scripts/mmrag_data.py download --all --allow-remote-code --skip-gated --skip-manual
```

Important data-use note: raw datasets inherit upstream licenses and access restrictions. Gated or manual datasets should be obtained only through permitted channels.

## 4. Boundary Specs and Query Selection

Versioned boundary and query-routing specs live under:

```text
data/processed/boundaries/
```

The formal stage-2 output used by the current paper experiments is:

```text
outputs/query_context_independent_filtering_formal_complete_current/
```

Local audit summary for this output:

| Metric | Value |
|---|---:|
| Formal source count | 17 |
| Candidate queries | 448,974 |
| Clusters | 12,010 |
| Selected queries | 9,435 |
| LLM judgments | 19,924 |

To rerun or smoke-test stage-2 context-independence filtering:

```bash
PYTHONPATH=src python3 scripts/run_query_context_independence_filter.py \
  --config configs/query_context_independent_filtering_formal_complete_current.yaml \
  --prepare-only \
  --limit-per-dataset 100
```

For a real API-backed run, remove `--prepare-only` and ensure `.env` is configured.

## 5. Paper Evaluation V1

The V1 paper suite is organized under `experiments/paper_eval_v1/`.

Smoke test all core experiments:

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

Preflight check:

```bash
sh scripts/paper_eval_v1/preflight_check.sh
```

Full run with the paper seeds:

```bash
SEEDS="42 43 44" SAMPLE_PER_SOURCE=250 MAX_SOURCES=0 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full
```

Single-seed quick run:

```bash
SEEDS="42" SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_debug
```

Expected output layout:

```text
outputs/paper_eval_v1_full/seed_42/E0_data_audit/summary.json
outputs/paper_eval_v1_full/seed_42/E1_stage1_routing_effectiveness/summary.json
...
outputs/paper_eval_v1_full/seed_42/E12_error_analysis/summary.json
```

The current synthesis document is `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`.

## 6. Open-World Routing

Open-world routing experiments evaluate candidate-conditioned routing where some inference candidates may be unseen during training.

Run E17-E20:

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```

Train/evaluate the BGE-small open-router variants:

```bash
sh experiments/open_router_bge_small/run_v2.sh
sh experiments/open_router_bge_small/run_v2_ablation.sh
sh experiments/open_router_bge_small/run_v2_split_alt1.sh
sh experiments/open_router_bge_small/run_v2_split_alt2.sh
```

Primary output files:

```text
outputs/paper_eval_open/
outputs/open_router/bge_small_biencoder_eval/summary.json
outputs/open_router/bge_small_biencoder_v2_eval/summary.json
outputs/open_router/open_router_v2_summary_table.json
```

See `docs/OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md` for protocol and result interpretation.

## 7. RAG V2 Text-Only Evaluation

RAG V2 excludes visual sources and evaluates direct answering, oracle-document answering, and chunk-retrieval RAG. The configuration is:

```text
experiments/paper_eval_v2_rag/config.yaml
```

Shard commands:

```bash
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_1.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_2.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_3.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_4.sh
```

Shard mapping:

| Shard | Modes | Retrievers |
|---|---|---|
| `shard1` | `rag` | `bm25`, `dense_bge_base` |
| `shard2` | `rag` | `dense_e5_base`, `dense_contriever` |
| `shard3` | `rag` | `hybrid_rrf_bge`, `bm25_rerank_bge` |
| `shard4_baselines` | `direct`, `oracle` | none |

Expected outputs:

```text
outputs/paper_eval_v2_rag/seed_42/shard1/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard2/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard3/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard4_baselines/results/summary.json
```

See `docs/PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` for the detailed RAG V2 protocol.

## 8. LLM-as-Judge

V1 incremental judge script:

```bash
PYTHONPATH=src python3 scripts/paper_eval_v1/run_llm_judge_incremental.py --help
```

V2 judge scripts:

```bash
sh scripts/paper_eval_v2/run_llm_judge_v2_deepseek.sh
sh scripts/paper_eval_v2/run_llm_judge_v2_glm.sh
sh scripts/paper_eval_v2/run_llm_judge_v2_kimi.sh
```

Judge outputs are written under the corresponding `outputs/` experiment roots. The current V1 synthesis includes only completed judge branches.

## 9. Generated Paper/Thesis Assets

Experiment-derived LaTeX assets are generated by:

```bash
PYTHONPATH=src python3 scripts/paper_eval_v1/generate_thesis_experiment_assets.py
PYTHONPATH=src python3 scripts/paper_eval_v1/materialize_visual_assets.py
```

Generated thesis files live under `nju_thesis_template/`. The thesis directory is useful for local writing but should be reviewed carefully before a public artifact release because it includes generated binaries and institution-specific template files.

## 10. Known Caveats

1. API model names and hosted model behavior may change over time; rerun final tables before publication.
2. `outputs/` is generated and ignored by git, so a clean checkout will not contain local summaries unless they are separately packaged.
3. Some datasets are gated, restricted, or manual placeholders; public releases must not redistribute them without permission.
4. V1 E7 retrieval can appear artificially high because of the current self-document pairing setup; interpret it as a controlled diagnostic rather than a solved retrieval result.
5. RAG V2 currently reports seed-42 shard outputs in the local audit; multi-seed aggregation should be rerun before final publication claims.
