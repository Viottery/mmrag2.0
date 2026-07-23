# E9 RAG Matrix

## Purpose

Evaluates retriever and generator combinations as end-to-end RAG pipelines.

## Files

| File | Role |
|---|---|
| `config.yaml` | Experiment configuration and defaults. |
| `run.sh` | Convenience launcher for this experiment. |
| `README.md` | This short user-facing guide. |

## Run

From the repository root:

```bash
sh experiments/paper_eval_v1/E9_rag_matrix/run.sh
```

Or call the shared runner directly:

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E9_rag_matrix/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```

For full-suite commands, see `experiments/paper_eval_v1/README.md` and `docs/REPRODUCIBILITY.md`.
