# Paper Evaluation V1

This directory contains the main mmRAG2 experiment suite. Each experiment asks one project-level question about the RAG pipeline rather than only running an isolated script.

## How to read this suite

```text
E0          data traceability and usability
E1-E4       query filtering, source routing, and risk control
E5-E6       cross-domain and cross-modal stress tests
E7-E10      retrieval, generation, and end-to-end RAG behavior
E11-E12     evaluator reliability and error analysis
E17-E20     candidate-conditioned open-world routing
```

Every experiment directory contains:

1. `config.yaml` — reproducible parameters.
2. `run.sh` — convenient entry point.
3. `README.md` — short purpose and command reference.

## Quick smoke test

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

## Full V1 run

```bash
sh scripts/paper_eval_v1/preflight_check.sh
SEEDS="42 43 44" SAMPLE_PER_SOURCE=250 MAX_SOURCES=0 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full
```

## Small debug run

```bash
SEEDS="42" SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_debug
```

## Open-world routing run

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```

## Experiment map

| ID | Directory | Question |
|---|---|---|
| E0 | `E0_data_audit` | Are selected records traceable and usable? |
| E1 | `E1_stage1_routing_effectiveness` | Does stage-1 filtering improve source routing? |
| E2 | `E2_stage2_context_independence` | Does stage-2 filtering keep standalone questions? |
| E3 | `E3_router_benchmark` | Which routers are strongest under closed labels? |
| E4 | `E4_hierarchical_risk_coverage` | Can routing risk be controlled by abstention or hierarchy? |
| E5 | `E5_cross_domain_mixed_routing` | What breaks when domains are mixed? |
| E6 | `E6_cross_modal_mixed_routing` | What breaks when modalities are mixed? |
| E7 | `E7_retriever_benchmark` | Which retrievers find usable evidence? |
| E8 | `E8_generator_benchmark` | How do generators behave given evidence? |
| E9 | `E9_rag_matrix` | Which retriever/generator combinations work best? |
| E10 | `E10_adaptive_rag` | Can adaptive strategies improve pipeline behavior? |
| E11 | `E11_evaluator_study` | How reliable are automatic evaluators? |
| E12 | `E12_error_analysis` | What error types dominate? |
| E17 | `E17_open_candidate_routing` | Can routers choose among candidate labels at inference time? |
| E18 | `E18_unseen_generalization` | Can routers generalize to unseen sources? |
| E19 | `E19_open_reject_risk` | Can routers reject unsuitable candidates? |
| E20 | `E20_incremental_label_growth` | How does routing change as the label space grows? |
