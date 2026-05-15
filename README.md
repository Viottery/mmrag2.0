# mmRAG2: A Content-Boundary-Driven Benchmark for Multimodal RAG

This repository is the companion artifact for a paper/thesis project on **content-boundary-driven evaluation of Retrieval-Augmented Generation (RAG)**. The core idea is to evaluate a RAG system not only by final answer quality, but also by whether it can route a query to the right knowledge source, retrieve usable evidence, and generate a grounded answer across heterogeneous domains and modalities.

The repository contains:

1. A dataset registry and local access layer for 24 candidate source datasets.
2. Boundary specifications for the datasets used in the benchmark.
3. A two-stage query selection pipeline for building routeable and context-independent evaluation subsets.
4. Paper-oriented experiment suites for routing, retrieval, generation, RAG matrices, open-world routing, and RAG V2 text-only evaluation.
5. Consolidated documentation and local result summaries for paper writing and artifact review.

## Core Idea

Most RAG benchmarks are organized around task form, such as QA type or reasoning style. mmRAG2 instead treats each dataset as a **semantic content space** and asks whether a system can identify the right source of evidence before retrieval and generation.

The benchmark is built around three principles:

1. **Content boundary first**: a dataset is defined by what knowledge space it represents, not only by its question format.
2. **Query-only routeability**: selected queries should expose enough information to route without seeing the original document.
3. **Pipeline-level evaluation**: router, retriever, generator, and end-to-end RAG behavior are evaluated separately and jointly.

```text
Query -> Router -> Retriever -> Generator -> Answer
```

## Current Artifact Status

Local audit date: `2026-05-14`.

| Component | Current Status | Canonical Path |
|---|---|---|
| Dataset registry | 24 registered datasets across wiki, science, finance, legal, and PDF/multimodal groups | `configs/datasets.yaml` |
| Boundary specs | 29 YAML boundary/routing specs retained in git | `data/processed/boundaries/` |
| Formal query subset | 17 formal sources, 448,974 candidates, 12,010 clusters, 9,435 selected queries, 19,924 LLM judgments | `outputs/query_context_independent_filtering_formal_complete_current/` |
| Paper experiments V1 | E0-E12 closed/near-closed evaluation suite; E17-E20 open-world routing suite | `experiments/paper_eval_v1/` |
| RAG V2 | Text-only chunk retrieval + generation runs, split into four shards | `experiments/paper_eval_v2_rag/` |
| Results synthesis | Main paper-oriented result narrative and numeric summary | `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` |
| Reproducibility guide | Environment, data, experiment, and output instructions | `docs/REPRODUCIBILITY.md` |
| Repository audit | Local file inventory, generated artifacts, and release checklist | `docs/REPOSITORY_AUDIT_2026-05-14.md` |

Large local data and generated results are intentionally ignored by git. The local working copy currently contains approximately `342G` under `data/raw/`, `5.9G` under `data/processed/`, and `15G` under `outputs/`. Public redistribution should follow upstream dataset licenses and should not include secrets, raw gated datasets, local logs, or model checkpoints unless explicitly permitted.

## Repository Layout

```text
configs/                         Dataset and pipeline configuration files
data/processed/boundaries/        Versioned boundary and query-routing YAML specs
docs/                            Consolidated project, method, result, and reproduction docs
docs/prompts/                    Prompts used by RAG and judging runs
experiments/                     Paper experiment configs and run entry points
outputs/                         Local generated outputs, ignored by git
scripts/                         Dataset, filtering, routing, RAG, and result-generation scripts
src/mmrag/                       Python package for data access, boundary views, query selection, and evaluation
nju_thesis_template/             Local thesis writing assets and generated thesis files
README_data_prep.md              Data registry and local data preparation notes
```

## Quick Start

The existing scripts assume a Python environment with the local package installed or `PYTHONPATH=src` set.

```bash
cd mmrag2
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

For API-backed experiments, copy the template and fill in an OpenAI-compatible endpoint:

```bash
cp .env.example .env
# edit OPENAI_API_KEY, OPENAI_BASE_URL, and model-related variables as needed
```

Check the dataset registry and local access layer:

```bash
python3 scripts/mmrag_data.py doctor
python3 scripts/mmrag_data.py list
python3 scripts/mmrag_data.py audit
```

Run a lightweight paper-evaluation smoke test:

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

Run the full V1 paper suite:

```bash
sh scripts/paper_eval_v1/preflight_check.sh
SEEDS="42 43 44" SAMPLE_PER_SOURCE=250 MAX_SOURCES=0 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full
```

Run the open-world routing suite:

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```

Run the RAG V2 text-only shards:

```bash
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_1.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_2.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_3.sh
SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_4.sh
```

See `docs/REPRODUCIBILITY.md` for full setup, outputs, and caveats.

## Benchmark Data Scope

The registry currently covers 24 candidate datasets:

| Group | Examples | Modalities |
|---|---|---|
| Wiki/open-domain | `natural_questions`, `wikitablequestions`, `lc_quad_2`, `qald_9_plus` | text, table, graph |
| Science/biomedical | `bioasq`, `scifact`, `scirgen_geo`, `scidqa`, `chemlit_qa` | text, table |
| Finance | `omnieval`, `finragbench_v`, `fintextqa` | text, table, image, PDF |
| Legal | `open_australian_legal_qa`, `barexam_qa`, `housing_qa`, `lexrag`, `legalbench_rag` | text |
| PDF/multimodal | `spiqa`, `pdf_mvqa`, `scigraphqa`, `chartqa`, `docvqa`, `dochop_qa`, `mrag_bench` | text, table, image, PDF |

The formal paper subset currently uses 17 sources after boundary filtering and query context-independence filtering. See `docs/DATASET_INVENTORY.md` and `docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md` for the construction process.

## Experiment Suites

| Suite | Question Answered | Entry Point | Main Output |
|---|---|---|---|
| E0 | Are selected records traceable and usable? | `experiments/paper_eval_v1/E0_data_audit/` | `outputs/paper_eval_v1_full/seed_*/E0_data_audit/summary.json` |
| E1-E4 | Does two-stage filtering improve routing, and can routing risk be controlled? | `experiments/paper_eval_v1/E1_*` to `E4_*` | `outputs/paper_eval_v1_full/seed_*/E*/summary.json` |
| E5-E6 | How robust is routing under cross-domain and cross-modal mixtures? | `experiments/paper_eval_v1/E5_*`, `E6_*` | same as above |
| E7-E10 | How do retrievers, generators, and RAG pipelines behave? | `experiments/paper_eval_v1/E7_*` to `E10_*` | same as above |
| E11-E12 | How reliable are evaluators, and what are the dominant error types? | `experiments/paper_eval_v1/E11_*`, `E12_*` | same as above |
| E17-E20 | How does routing behave with candidate-conditioned open-world labels? | `experiments/paper_eval_v1/E17_*` to `E20_*` | `outputs/paper_eval_open/` and `outputs/open_router/` |
| RAG V2 | What happens in a stricter text-only RAG setting with forced-answer prompts? | `experiments/paper_eval_v2_rag/config.yaml` | `outputs/paper_eval_v2_rag/seed_42/` |

## Result Highlights

The current local result synthesis is in `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`. Key results from the audited local outputs include:

1. The formal selected set contains `1,611` rows in the V1 seed-42 audit subset, with traceability rate `1.0` and document usability rate `0.317194`.
2. Stage-2 context-independence filtering improves routeability: the best `tfidf_svm` result reaches macro-F1 `0.871732` and accuracy `0.891720` in the V1 routing benchmark.
3. Cross-domain and cross-modal mixtures expose measurable degradation, supporting the benchmark's stress-test design.
4. The strongest static V1 RAG matrix result is `bm25_rerank_bge + Kimi-K2.5` by token-F1 in the current synthesis.
5. LLM-as-Judge scores are consistently higher than strict lexical EM/F1, indicating that lexical metrics undercount semantically acceptable answers.
6. Open-world routing remains challenging, but the BGE-small V2 profile-aware bi-encoder improves unseen-class routing over random and simple profile baselines.
7. RAG V2 shard summaries currently report text-only retrieval hit@k_doc values ranging from approximately `0.742782` to `0.934383` across the configured retrievers.

These numbers are local artifact values and should be regenerated before final camera-ready release if any code, data filtering, or API model version changes.

## Documentation Map

Start here:

1. `docs/README.md`: curated documentation index and reading paths.
2. `docs/REPRODUCIBILITY.md`: how to rebuild data products and rerun experiments.
3. `docs/REPOSITORY_AUDIT_2026-05-14.md`: local file inventory and release-readiness checklist.
4. `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`: paper-oriented result synthesis.
5. `README_data_prep.md`: dataset registry, data download, and local access details.

Method references:

1. `docs/BOUNDARY_METHOD_AND_WORKFLOW.md`: content-boundary method.
2. `docs/QUERY_FILTERING_METHOD.md`: stage-1 query-routing filtering.
3. `docs/QUERY_CONTEXT_INDEPENDENT_FILTERING.md`: stage-2 context-independence filtering.
4. `docs/DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md`: experiment design.
5. `docs/DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md`: executable methods and baselines.
6. `docs/OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md`: open-world routing design and results.
7. `docs/PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md`: RAG V2 run instructions.

## Citation

If you use this repository, please cite the associated paper/thesis once the publication metadata is finalized. A BibTeX entry should be added here before public release.

```bibtex
@misc{mmrag2_2026,
  title        = {mmRAG2: A Content-Boundary-Driven Benchmark for Multimodal Retrieval-Augmented Generation},
  author       = {TBD},
  year         = {2026},
  note         = {Paper companion repository}
}
```

## License and Data Use

Code licensing should be finalized before public release. Dataset artifacts inherit their upstream licenses, terms of use, and access restrictions. Do not redistribute gated, restricted, or manually obtained raw datasets unless the upstream license explicitly permits it.
