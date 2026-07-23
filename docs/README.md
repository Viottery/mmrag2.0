# mmRAG2 Documentation Hub

Welcome to the mmRAG2 documentation. This folder is organized as a **project guide**, not as an engineering diary: start from the documents that explain the benchmark, then open detailed method or experiment notes only when you need evidence or reproduction details.

## Recommended paths

| If you want to... | Read these documents |
|---|---|
| Understand the project in 10 minutes | `../README.md` → `PROJECT_STATUS.md` → `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` |
| Reproduce the artifact | `REPRODUCIBILITY.md` → `../README_data_prep.md` → `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` |
| Understand the benchmark data | `DATASET_INVENTORY.md` → `BOUNDARY_METHOD_AND_WORKFLOW.md` → `QUERY_CONTEXT_INDEPENDENT_FILTERING.md` |
| Write or review the method section | `DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md` → `DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md` |
| Review current results | `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` → `OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md` |
| Prepare a public release | `PROJECT_STATUS.md` → `REPOSITORY_AUDIT_2026-05-14.md` → `REPRODUCIBILITY.md` |

## Main project documents

| Document | Purpose |
|---|---|
| `PROJECT_STATUS.md` | Current state, completed work, main conclusions, and release blockers. |
| `REPRODUCIBILITY.md` | Clean setup, data access, experiment commands, output locations, and caveats. |
| `REPOSITORY_AUDIT_2026-05-14.md` | Local inventory of code, data, generated outputs, and release hygiene notes. |
| `DATASET_INVENTORY.md` | Human-readable map of registered datasets, modalities, readiness, and access modes. |
| `BOUNDARY_METHOD_AND_WORKFLOW.md` | The content-boundary idea and how boundaries become routing/evaluation specs. |
| `BOUNDARY_REVIEW.md` | Review conclusions for the current boundary definitions. |
| `QUERY_FILTERING_METHOD.md` | Stage-1 query-routing filtering: how routeable queries are identified. |
| `QUERY_CONTEXT_INDEPENDENT_FILTERING.md` | Stage-2 context-independence filtering: how standalone benchmark queries are selected. |
| `VISUAL_AND_GRAPH_BOUNDARY_PLAN.md` | Strategy for visual, PDF, table, and graph-oriented sources. |

## Experiment and result documents

| Document | Purpose |
|---|---|
| `DATASET_PAPER_EVALUATION_EXPERIMENT_DESIGN_V1.md` | Research questions, claims, experiment groups, and expected evidence. |
| `DATASET_PAPER_EVALUATION_METHODS_AND_BASELINES_V1.md` | Baselines, metrics, run protocol, and executable method definitions. |
| `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` | Current paper-style result synthesis and numeric summary. |
| `OPEN_WORLD_ROUTING_EXPERIMENTS_2026-05-13.md` | Candidate-conditioned open-world routing experiments E17-E20. |
| `OPEN_ROUTER_BGE_SMALL_V2_PLAN.md` | BGE-small open-router V2 plan, training variants, and ablations. |
| `PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` | Text-only RAG V2 shard execution and judging workflow. |

## Supporting evidence documents

These files preserve decisions, probe runs, and detailed audits. They are useful for traceability, but they are not the first reading path.

| Document | Use it when... |
|---|---|
| `CROSS_DATASET_RELEVANCE_METHOD.md` | You need the cross-dataset relevance experiment method. |
| `CROSS_DATASET_RELEVANCE_FINAL_REPORT_2026-04-18.md` | You need the final decision about not turning cross-dataset relevance into the main annotation task. |
| `CROSS_DATASET_RELEVANCE_DECISION_2026-04-18.md` | You need the short decision record. |
| `CROSS_DATASET_RELEVANCE_PROBE_NOTE_2026-04-18.md` | You need early probe observations and limitations. |
| `QUERY_CONTEXT_INDEPENDENCE_FULL_REPORT_2026-04-17.md` | You need detailed stage-2 per-dataset run evidence. |
| `QUERY_CONTEXT_INDEPENDENCE_BRIEF_2026-04-17.md` | You need the short stage-2 conclusion. |
| `QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_2026-04-18.md` | You need manual sample-review evidence. |
| `QUERY_CONTEXT_INDEPENDENCE_SAMPLE_REVIEW_SUMMARY_2026-04-18.svg` | You need the sample-review visualization. |
| `VISUAL_DATASET_FORMAL_RUN_STATUS_2026-04-16.md` | You need the historical visual-dataset run status. |

## Data schema and export notes

| Document | Purpose |
|---|---|
| `ENGINEERING_FILTERED_DATASET.md` | Engineering-filtered dataset schema and export notes. |
| `FILTERED_UNIFIED_DATASET.md` | Filtered unified query dataset schema. |
| `../README_data_prep.md` | Dataset registry, download, audit, and local access guide. |

## Maintenance rules

1. Keep `../README.md` and this file as the only general entry points.
2. Add a short purpose statement to every new public-facing document.
3. Prefer user-facing explanations over chronological process logs.
4. Keep temporary notes outside this folder, or archive them explicitly.
5. Use relative links and avoid machine-specific absolute paths.
6. When prompts, models, output paths, or configs change, update the relevant reproduction and result documents in the same change.
