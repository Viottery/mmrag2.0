# E8_generator_benchmark

目标：生成器横向评测

## 运行（默认小规模 dry-run）

```bash
./run.sh
```

## 直接命令

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E8_generator_benchmark/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```
