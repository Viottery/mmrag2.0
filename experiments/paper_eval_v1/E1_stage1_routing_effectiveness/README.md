# E1_stage1_routing_effectiveness

目标：一阶段 query-routing 有效性

## 运行（默认小规模 dry-run）

```bash
./run.sh
```

## 直接命令

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E1_stage1_routing_effectiveness/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```
