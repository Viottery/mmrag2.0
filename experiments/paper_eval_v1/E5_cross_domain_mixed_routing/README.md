# E5 Cross-Domain Mixed Routing

## Purpose

Stress-tests routing when datasets from different domains are mixed.

## Files

| File | Role |
|---|---|
| `config.yaml` | Experiment configuration and defaults. |
| `run.sh` | Convenience launcher for this experiment. |
| `README.md` | This short user-facing guide. |

## Run

From the repository root:

```bash
sh experiments/paper_eval_v1/E5_cross_domain_mixed_routing/run.sh
```

Or call the shared runner directly:

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E5_cross_domain_mixed_routing/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```

For full-suite commands, see `experiments/paper_eval_v1/README.md` and `docs/REPRODUCIBILITY.md`.
