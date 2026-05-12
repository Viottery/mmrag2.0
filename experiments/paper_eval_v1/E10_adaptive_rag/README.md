# E10_adaptive_rag

目标：自适应 RAG 路由

## 运行（默认小规模 dry-run）

```bash
./run.sh
```

## 直接命令

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E10_adaptive_rag/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```
