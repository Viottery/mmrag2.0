# Repository Audit 2026-05-14

This audit summarizes the local working copy at `/home/cxu/mmrag2` on `2026-05-14` (UTC). It is intended to help prepare the repository as a paper companion artifact.

## 1. High-Level State

The project is no longer only a data-preparation prototype. The current local repository contains:

1. Dataset registry and local access tooling.
2. Boundary specs and query filtering outputs.
3. Paper experiment definitions and generated outputs.
4. Open-world routing experiments and BGE-small open-router variants.
5. RAG V2 text-only evaluation scripts and outputs.
6. Thesis/paper writing assets.
7. Consolidated documentation and historical archives.

## 2. Top-Level Directory Inventory

| Path | Approx. Size | Role | Git/Release Notes |
|---|---:|---|---|
| `configs/` | 164K | Dataset and pipeline YAML configs | Should be versioned |
| `data/` | 643G | Local raw/processed datasets and derived assets | Mostly ignored; do not publish wholesale |
| `data/raw/` | 342G | Upstream raw datasets and snapshots | Ignored; governed by upstream licenses |
| `data/processed/` | 5.9G | Boundary specs, filtered datasets, visual/open-router assets | Boundary YAMLs are versioned; large outputs ignored |
| `docs/` | 972K | Current method, result, reproduction, and status docs | Should be curated before release |
| `docs_archive/` | 324K | Historical docs from earlier consolidation | Keep as archive or remove from minimal artifact |
| `experiments/` | 316K | Paper experiment configs and run scripts | Should be versioned |
| `outputs/` | 15G | Generated experiment outputs | Ignored; package only selected summaries if needed |
| `scripts/` | 1.1M | Data, filtering, experiment, open-router, and thesis scripts | Should be versioned after cleanup |
| `src/` | 1.3M | `mmrag` Python package | Should be versioned |
| `nju_thesis_template/` | 45M | Local thesis template, generated TeX/PDF/assets | Optional for public artifact; review binary/generated files |
| `resources/` | 24K | Stopword resources | Should be versioned |
| `backups/` | 25M | Local backups | Ignored; do not publish |
| `tempfiles/` | 606M | Temporary files | Ignored; do not publish |
| `.env` | small | Local API secrets | Ignored; never publish |
| `.env.example` | small | Public environment template | Should be versioned |

## 3. File and Asset Counts

| Category | Count |
|---|---:|
| Current Markdown docs under `docs/` | 25 |
| Archived Markdown docs under `docs_archive/` | 29 |
| Experiment README files | 18 |
| Experiment `config.yaml` files | 18 |
| Boundary/routing YAML specs | 29 |
| Python files in `src/` and `scripts/` | 59 |
| Shell scripts in `scripts/` and `experiments/` | 40 |
| Formal stage-2 source summaries | 17 |

## 4. Git Working Tree Snapshot

At audit time, the working tree already contained many local changes before this documentation cleanup. Notable groups:

1. Modified thesis files under `nju_thesis_template/`.
2. Modified `experiments/paper_eval_v1/README.md`.
3. Modified `src/mmrag/paper_eval/runner.py`.
4. Newly added paper-evaluation, open-world, RAG V2, prompt, and script files.
5. Newly added output-facing experiment directories under `experiments/` and `scripts/`.

Documentation files changed by this cleanup should be reviewed separately from thesis/code changes so the final commit can stay readable.

## 5. Dataset Registry State

The registry file is:

```text
configs/datasets.yaml
```

It currently lists 24 candidate datasets:

| Slug | Group | Domain | Modalities |
|---|---|---|---|
| `natural_questions` | wiki | open | text |
| `wikitablequestions` | wiki | open | table |
| `lc_quad_2` | wiki | graph | graph |
| `qald_9_plus` | wiki | graph | graph |
| `bioasq` | science | biomedical | text |
| `chemlit_qa` | science | chemistry | text |
| `scifact` | science | science | text |
| `scirgen_geo` | science | geoscience | text |
| `scidqa` | science | science | text, table |
| `fintextqa` | finance | finance | text |
| `omnieval` | finance | finance | text |
| `finragbench_v` | finance | finance | image, table, text, pdf |
| `open_australian_legal_qa` | legal | legal | text |
| `lexrag` | legal | legal | text |
| `legalbench_rag` | legal | legal | text |
| `barexam_qa` | legal | legal | text |
| `housing_qa` | legal | legal | text |
| `spiqa` | pdf_multimodal | science | image, table, text |
| `pdf_mvqa` | pdf_multimodal | science | pdf, text, image, table |
| `scigraphqa` | pdf_multimodal | science | image, table, text |
| `chartqa` | pdf_multimodal | open | image, table, text |
| `docvqa` | pdf_multimodal | document | image, text |
| `dochop_qa` | pdf_multimodal | science | text, table |
| `mrag_bench` | pdf_multimodal | multimodal | image, text |

## 6. Versioned Data-Derived Specs

The publishable data-derived assets currently retained in git are boundary and query-routing specs under:

```text
data/processed/boundaries/
```

These YAML files are small enough to version and are central to reproducing the benchmark construction logic. Large derived JSONL, images, model checkpoints, and raw snapshots remain ignored.

## 7. Formal Query-Selection Output

The current formal stage-2 output root is:

```text
outputs/query_context_independent_filtering_formal_complete_current/
```

Audit summary:

| Metric | Value |
|---|---:|
| Source summaries | 17 |
| Candidate queries | 448,974 |
| Clusters | 12,010 |
| Selected queries | 9,435 |
| LLM judgments | 19,924 |
| Disk size | 44M |

This directory is ignored by git. For a public paper artifact, consider publishing a compact sanitized release package containing manifest, selected query metadata, and hashes/provenance rather than raw upstream content.

## 8. Experiment Inventory

### V1 Paper Experiments

Root:

```text
experiments/paper_eval_v1/
```

Core experiments:

| ID | Directory | Purpose |
|---|---|---|
| E0 | `E0_data_audit` | Data traceability and usability audit |
| E1 | `E1_stage1_routing_effectiveness` | Stage-1 routing filter effectiveness |
| E2 | `E2_stage2_context_independence` | Stage-2 context-independence effectiveness |
| E3 | `E3_router_benchmark` | Router baseline benchmark |
| E4 | `E4_hierarchical_risk_coverage` | Risk-coverage routing analysis |
| E5 | `E5_cross_domain_mixed_routing` | Cross-domain mixed routing |
| E6 | `E6_cross_modal_mixed_routing` | Cross-modal mixed routing |
| E7 | `E7_retriever_benchmark` | Retriever benchmark |
| E8 | `E8_generator_benchmark` | Generator benchmark |
| E9 | `E9_rag_matrix` | Retrieval-generation matrix |
| E10 | `E10_adaptive_rag` | Adaptive RAG |
| E11 | `E11_evaluator_study` | Evaluation-of-evaluators |
| E12 | `E12_error_analysis` | Error taxonomy |
| E17 | `E17_open_candidate_routing` | Open candidate routing |
| E18 | `E18_unseen_generalization` | Unseen-class generalization |
| E19 | `E19_open_reject_risk` | Open-world reject/risk analysis |
| E20 | `E20_incremental_label_growth` | Incremental known-label growth |

Current primary result root:

```text
outputs/paper_eval_v1_full/seed_42/
```

Local size: `106M`.

### Open Router

Roots:

```text
experiments/open_router_bge_small/
scripts/open_router/
outputs/open_router/
```

Current output size: `1.1G`.

Important summaries:

```text
outputs/open_router/bge_small_biencoder_eval/summary.json
outputs/open_router/bge_small_biencoder_v2_eval/summary.json
outputs/open_router/open_router_v2_summary_table.json
```

### RAG V2

Roots:

```text
experiments/paper_eval_v2_rag/
scripts/paper_eval_v2/
outputs/paper_eval_v2_rag/
```

Current output size: `54M`.

Important summaries:

```text
outputs/paper_eval_v2_rag/seed_42/shard1/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard2/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard3/results/summary.json
outputs/paper_eval_v2_rag/seed_42/shard4_baselines/results/summary.json
```

## 9. Documentation Consolidation

Current primary docs:

1. `README.md`
2. `docs/README.md`
3. `docs/REPRODUCIBILITY.md`
4. `docs/PROJECT_STATUS.md`
5. `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`
6. `docs/OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md`
7. `docs/PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md`
8. `README_data_prep.md`

Older detailed reports are retained in `docs/` or `docs_archive/` for traceability, but they should not be the first entry point for reviewers.

## 10. Public Release Checklist

Before publishing the repository as a paper companion artifact:

1. Replace the placeholder citation in `README.md` with the final BibTeX.
2. Add or confirm a root `LICENSE` for code.
3. Decide whether `nju_thesis_template/` should be included, slimmed down, or moved out of the public artifact.
4. Ensure `outputs/` summaries needed for paper tables are either reproducible from scripts or provided as a small sanitized artifact bundle.
5. Verify that no `.env`, tokens, gated raw datasets, local logs, or model checkpoints are included.
6. Run `sh scripts/paper_eval_v1/smoke_test_all.sh` after dependency setup.
7. Re-run or freeze final numeric results if API models changed.
8. Review all links in `README.md` and `docs/README.md` from a clean checkout.
9. Confirm dataset license notes for every upstream dataset used in the formal subset.
10. Keep the final documentation commit separate from code/model-result commits where possible.
