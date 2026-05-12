# E0_data_audit

目标：数据资产与可复现性审计

## 运行（默认小规模 dry-run）

```bash
./run.sh
```

## 直接命令

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E0_data_audit/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```
