# E9_rag_matrix

目标：端到端 RAG 系统矩阵评测

## 运行（默认小规模 dry-run）

```bash
./run.sh
```

## 直接命令

```bash
python scripts/paper_eval_v1/run_experiment.py --config experiments/paper_eval_v1/E9_rag_matrix/config.yaml --dry-run --sample-per-source 80 --max-sources 6
```
