# paper_eval_v1 Experiments

该目录为 E0-E12 的独立实验入口，每个子目录包含：

1. `config.yaml`
2. `run.sh`
3. `README.md`

统一轻量约束（适配单卡 4090 24G，且不预下载大模型）：

1. 默认 `dry_run: true`
2. 默认 `sample_per_source: 80`
3. 默认 `max_sources: 6`
4. 默认仅启用可本地快速运行的轻量基线

批量 smoke test：

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

正式全量运行（非 dry-run，默认 42/43/44 三种子）：

```bash
sh scripts/paper_eval_v1/preflight_check.sh
sh scripts/paper_eval_v1/run_full_all.sh
```

可选：指定输出目录、只跑部分 seed：

```bash
SEEDS="42" sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full
```

入口完整性检查：

```bash
for d in experiments/paper_eval_v1/E*; do
  [ -d "$d" ] || continue
  base=$(basename "$d")
  ok=1
  [ -f "$d/config.yaml" ] || ok=0
  [ -f "$d/run.sh" ] || ok=0
  [ -f "$d/README.md" ] || ok=0
  [ -x "$d/run.sh" ] || ok=0
  if [ $ok -eq 1 ]; then
    echo "PASS $base"
  else
    echo "FAIL $base"
  fi
done
```

实验目录与ID映射：

1. `E0_data_audit` -> `E0`
2. `E1_stage1_routing_effectiveness` -> `E1`
3. `E2_stage2_context_independence` -> `E2`
4. `E3_router_benchmark` -> `E3`
5. `E4_hierarchical_risk_coverage` -> `E4`
6. `E5_cross_domain_mixed_routing` -> `E5`
7. `E6_cross_modal_mixed_routing` -> `E6`
8. `E7_retriever_benchmark` -> `E7`
9. `E8_generator_benchmark` -> `E8`
10. `E9_rag_matrix` -> `E9`
11. `E10_adaptive_rag` -> `E10`
12. `E11_evaluator_study` -> `E11`
13. `E12_error_analysis` -> `E12`

开放式路由实验包（2026-05-13，candidate-conditioned open-world）：

1. `E17_open_candidate_routing`
2. `E18_unseen_generalization`
3. `E19_open_reject_risk`
4. `E20_incremental_label_growth`

批量入口：

```bash
sh scripts/paper_eval_v1/run_open_world_all.sh
```
