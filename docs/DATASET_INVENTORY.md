# Dataset Inventory

This page explains the dataset side of mmRAG2 in user-facing terms: what kinds of sources are registered, which ones are ready for benchmark use, and how they should be interpreted.

## Purpose

mmRAG2 evaluates whether a RAG system can route a query to the right knowledge source before retrieval and answer generation. The dataset inventory therefore tracks more than “downloaded or not downloaded”: it tracks domain, modality, local access mode, boundary readiness, and suitability for query selection.

## Dataset groups

| Group | Role in the benchmark | Examples |
|---|---|---|
| Wiki / open-domain | General-domain routing and retrieval baseline sources. | `natural_questions`, `wikitablequestions`, `lc_quad_2`, `qald_9_plus` |
| Science / biomedical | Domain-specific scientific evidence and paper-like QA. | `bioasq`, `scifact`, `scirgen_geo`, `scidqa`, `chemlit_qa` |
| Finance | Financial reports, structured facts, charts, and PDF-style evidence. | `omnieval`, `finragbench_v`, `fintextqa` |
| Legal | Legal statutes, cases, bar-exam style questions, and domain QA. | `open_australian_legal_qa`, `barexam_qa`, `housing_qa`, `lexrag`, `legalbench_rag` |
| PDF / multimodal | Document images, charts, tables, scientific PDFs, and mixed media. | `spiqa`, `pdf_mvqa`, `scigraphqa`, `chartqa`, `docvqa`, `dochop_qa`, `mrag_bench` |

## Readiness levels

| Level | Meaning | How to use it |
|---|---|---|
| Ready | Local artifacts are complete enough for unified access and downstream analysis. | Safe for boundary analysis, query filtering, and experiments. |
| Needs standardization | Data exists locally but still has raw snapshot or dataset-specific structure. | Normalize before including in formal benchmark runs. |
| Placeholder / snapshot only | A repository, pointer, or marker exists, but not a usable benchmark payload. | Do not count as usable evidence until completed. |
| Missing / restricted | Data requires upstream permission, manual access, or final source locking. | Track separately and avoid redistribution. |

## Modalities

### Text-first sources

Text-first datasets currently form the most stable routeability and RAG evaluation backbone. They are easiest to normalize and easiest to compare across retrievers and generators.

### Tables and table-text sources

Table-aware datasets such as `wikitablequestions`, `scidqa`, and `dochop_qa` are important because they test whether content boundaries survive when evidence is structured rather than plain prose.

### Visual and PDF sources

Visual, chart, document-image, and PDF datasets require additional handling for image extraction, page-level evidence, and modality-specific prompts. See `VISUAL_AND_GRAPH_BOUNDARY_PLAN.md` for the integration strategy.

### Graph-oriented sources

Graph-style QA sources are tracked separately because their evidence may require graph dumps, entity/relation normalization, or query-to-graph mapping rather than only text retrieval.

## Unified access layer

The data package and CLI provide a common way to:

- inspect registered datasets;
- audit local availability;
- read manifests;
- preview samples;
- distinguish complete artifacts from placeholders;
- support downstream boundary analysis and query filtering without duplicating dataset-specific loaders.

Start with:

```bash
python3 scripts/mmrag_data.py doctor
python3 scripts/mmrag_data.py list
python3 scripts/mmrag_data.py audit
```

## Practical interpretation

When reading local data status, keep these distinctions clear:

1. A Git repository is not the same as a benchmark-ready dataset.
2. A local directory is not proof of completeness.
3. A raw snapshot may still require schema normalization.
4. Gated or manual datasets must not be redistributed without permission.
5. Formal experiments should prefer sources with stable local access, clear boundaries, and reproducible sample extraction.

## Recommended next steps

- Use ready text-first and table-text sources for the current main benchmark.
- Standardize raw snapshots before adding them to formal experiments.
- Keep restricted or missing sources visible in the registry, but exclude them from publishable artifacts until access and licensing are clear.
