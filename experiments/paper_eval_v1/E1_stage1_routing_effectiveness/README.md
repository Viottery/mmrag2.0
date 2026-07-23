# E1 Stage-1 Routing Effectiveness

## Purpose

Tests whether first-stage query-routing filtering improves source identifiability.

## Files

| File | Role |
|---|---|
| `config.yaml` | Experiment configuration and defaults. |
| `run.sh` | Convenience launcher for this experiment. |
| `README.md` | This short user-facing guide. |

## Run

From the repository root:

```bash
sh experiments/paper_eval_v1/E1_stage1_routing_effectiveness/run.sh
```

Or call the shared runner directly:

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E1_stage1_routing_effectiveness/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```

For full-suite commands, see `experiments/paper_eval_v1/README.md` and `docs/REPRODUCIBILITY.md`.
