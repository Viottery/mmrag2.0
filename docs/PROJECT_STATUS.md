# Project Status

This page summarizes where mmRAG2 stands as a benchmark artifact and what remains before public release.

## Status at a glance

As of the local audit on `2026-05-14`, mmRAG2 has moved from method exploration into a paper-companion artifact stage. The repository now contains a coherent benchmark story, executable data tooling, experiment suites, and result summaries.

| Area | Status |
|---|---|
| Dataset registry | 24 candidate datasets registered. |
| Boundary specs | 29 versioned boundary/routing YAML files retained. |
| Query filtering | Two-stage filtering complete for the current formal subset. |
| V1 experiments | E0-E12 main suite organized with configs and run entry points. |
| Open-world routing | E17-E20 and BGE-small V2 open-router documented. |
| RAG V2 | Text-only shard workflow documented and locally executed. |
| Documentation | Main overview, documentation hub, reproduction guide, and audit notes are in place. |

## What is complete

### Data and boundaries

- `configs/datasets.yaml` describes the current candidate dataset registry.
- `data/processed/boundaries/` stores small, versioned content-boundary specs.
- `DATASET_INVENTORY.md`, `BOUNDARY_METHOD_AND_WORKFLOW.md`, and `BOUNDARY_REVIEW.md` explain the benchmark data from a project perspective.

### Query selection

The benchmark uses a two-stage selection process:

1. **Query-routing filtering** keeps queries that expose enough information to identify the right source.
2. **Context-independence filtering** keeps queries that remain meaningful without the original document context.

The current formal output contains 17 sources, 448,974 candidates, 12,010 clusters, 9,435 selected queries, and 19,924 LLM judgments.

### Experiments

- V1 experiments E0-E12 cover audit, routing, retrieval, generation, RAG matrices, evaluator analysis, and error analysis.
- Open-world routing experiments E17-E20 test candidate-conditioned routing with unseen or growing label spaces.
- RAG V2 provides a stricter text-only retrieval/generation setup with forced-answer prompts and LLM judging.

### Documentation

The public reading path is now:

1. `../README.md`
2. `README.md`
3. `REPRODUCIBILITY.md`
4. `PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md`
5. `REPOSITORY_AUDIT_2026-05-14.md`

## Main result message

The current artifact supports the following claims:

1. Content-boundary-aware query filtering improves source routeability.
2. Strong lexical and classical ML routers remain competitive and should be included as serious baselines.
3. Cross-domain and cross-modal mixtures expose errors that single-domain RAG tests can hide.
4. Retrieval quality and document usability strongly shape end-to-end RAG outcomes.
5. LLM-as-Judge can recognize semantically valid answers missed by strict EM/F1.
6. Open-world source routing is still hard, but profile-aware bi-encoder routing is a promising direction.

## Release blockers

Before a public release, finish these items:

1. Add the final paper/thesis BibTeX to `../README.md`.
2. Add or confirm the repository-level code license.
3. Decide which small result summaries should be published as a release artifact.
4. Freeze or rerun final results if prompts, filters, model endpoints, or data versions change.
5. Verify that no `.env`, API tokens, gated raw datasets, checkpoints, or private logs are included.
6. Review whether `nju_thesis_template/` should remain in the public artifact or move to a thesis-only package.

## Bottom line

mmRAG2 is structurally ready as a paper-companion benchmark repository. Remaining work is release hygiene, final citation/license metadata, data redistribution review, and final result freezing rather than a redesign of the benchmark method.
