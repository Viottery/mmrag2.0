#!/usr/bin/env python3
"""Generate LaTeX tables and TikZ figures for the thesis experiment chapter."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT_DIR = ROOT / "outputs" / "paper_eval_v1_full" / "seed_42"
RAG_V2_DIR = ROOT / "outputs" / "paper_eval_v2_rag" / "seed_42"
OPEN_ROUTER_DIR = ROOT / "outputs" / "open_router"
OUT_DIR = ROOT / "nju_thesis_template" / "chapters" / "generated"


MODEL_NAME = {
    "tfidf_logreg": "TF-IDF+LR",
    "tfidf_svm": "TF-IDF+SVM",
    "tfidf_nb": "TF-IDF+NB",
    "hierarchical_tfidf": "层次TF-IDF",
    "api_router:GLM-4-FlashX": "GLM-4-FlashX",
    "api_router:DeepSeek-V3.1": "DeepSeek-V3.1",
    "api_router:Kimi-K2.5": "Kimi-K2.5",
    "api_gen:GLM-4-FlashX": "GLM-4-FlashX",
    "api_gen:DeepSeek-V3.1": "DeepSeek-V3.1",
    "api_gen:Kimi-K2.5": "Kimi-K2.5",
}

RETRIEVER_NAME = {
    "bm25": "BM25",
    "bm25_rerank_bge": "BM25+BGE重排",
    "dense_bge_base": "BGE稠密",
    "dense_contriever": "Contriever",
    "dense_e5_base": "E5向量检索",
    "hybrid_rrf_bge": "Hybrid RRF+BGE",
}

GENERATOR_ORDER = [
    "api_gen:GLM-4-FlashX",
    "api_gen:DeepSeek-V3.1",
    "api_gen:Kimi-K2.5",
]

RETRIEVER_ORDER = [
    "bm25",
    "bm25_rerank_bge",
    "hybrid_rrf_bge",
    "dense_e5_base",
    "dense_contriever",
    "dense_bge_base",
]


def load_summary(name: str) -> dict:
    return json.loads((RESULT_DIR / name / "summary.json").read_text(encoding="utf-8"))


def fmt(value: float | int | None, digits: int = 3) -> str:
    if value is None:
        return "--"
    return f"{value:.{digits}f}"


def best_model(models: list[dict]) -> dict:
    return max(models, key=lambda row: row.get("macro_f1", -1))


def write(name: str, content: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / name).write_text(content.rstrip() + "\n", encoding="utf-8")


def aggregate_weighted(rows: list[dict], group_keys: list[str], metric_keys: list[str]) -> list[dict]:
    grouped: dict[tuple, dict] = {}
    for row in rows:
        key = tuple(row[k] for k in group_keys)
        item = grouped.setdefault(
            key,
            {"count": 0, **{m: 0.0 for m in metric_keys}},
        )
        count = int(row.get("count", 0))
        item["count"] += count
        for metric in metric_keys:
            item[metric] += float(row.get(metric, 0.0)) * count
    out = []
    for key, item in grouped.items():
        count = item["count"]
        row = {group_keys[i]: key[i] for i in range(len(group_keys))}
        row["count"] = count
        for metric in metric_keys:
            row[metric] = item[metric] / count if count else 0.0
        out.append(row)
    return out


def load_rag_v2_aggregates() -> dict:
    summaries = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(RAG_V2_DIR.glob("shard*/results/summary.json"))]
    if not summaries:
        raise FileNotFoundError(f"No RAG V2 summaries found under {RAG_V2_DIR}")

    rag_rows: list[dict] = []
    retrieval_rows: list[dict] = []
    direct_rows: list[dict] = []
    oracle_rows: list[dict] = []
    for summary in summaries:
        rag_rows.extend(summary.get("rag_summary", []))
        retrieval_rows.extend(summary.get("retrieval_summary", []))
        direct_rows.extend(summary.get("direct_summary", []))
        oracle_rows.extend(summary.get("oracle_doc_summary", []))

    rag = aggregate_weighted(
        rag_rows,
        ["retriever", "generator", "top_k_docs"],
        ["exact_match", "token_f1", "gold_hit_rate", "hallucination_rate", "gold_hit_relaxed_rate", "hallucination_relaxed_rate"],
    )
    retrieval = aggregate_weighted(retrieval_rows, ["retriever"], ["hit@k_doc"])
    direct = aggregate_weighted(direct_rows, ["generator"], ["exact_match", "token_f1", "gold_hit_rate", "hallucination_rate"])
    oracle = aggregate_weighted(oracle_rows, ["generator"], ["exact_match", "token_f1", "gold_hit_rate", "hallucination_rate"])

    shard_ref = summaries[0]
    return {
        "rows_after_filter": shard_ref.get("rows_after_filter"),
        "chunk": shard_ref.get("chunk", {}),
        "prompt_path": shard_ref.get("prompt_path"),
        "rag": rag,
        "retrieval": retrieval,
        "direct": direct,
        "oracle": oracle,
    }


def table_experiment_overview() -> None:
    e0 = load_summary("E0_data_audit")
    e3 = load_summary("E3_router_benchmark")["router_results"]
    rag_v2 = load_rag_v2_aggregates()
    visual = load_summary("VISUAL_API_1of3_glm4vflash")
    rows = [
        ("统一选集", str(e0["selected_rows"]), "用于路由、检索、生成等实验的基础样本池"),
        ("可追溯率", fmt(e0["traceability_coverage"]), "样本来源和记录编号可回溯"),
        ("文档可用率", fmt(e0["document_usability_rate"]), "存在可直接使用文档内容的样本比例"),
        (
            "路由划分",
            f"{e3['train_size']}/{e3['dev_size']}/{e3['test_size']}",
            "训练集、验证集、测试集",
        ),
        (
            "文本RAG样本",
            str(rag_v2["rows_after_filter"]),
            "用于检索、生成和端到端RAG实验",
        ),
        (
            "视觉子集",
            str(visual["generation"][0]["row_count"]),
            "用于视觉生成与视觉检索实验",
        ),
    ]
    body = "\n".join(f"    {a} & {b} & {c} \\\\" for a, b, c in rows)
    write(
        "exp_overview_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{实验数据与设置概况}}
  \label{{tab:exp-overview}}
  \small
  \begin{{tabular}}{{lll}}
    \toprule
    项目 & 数值 & 说明 \\
    \midrule
{body}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def table_filter_effect() -> None:
    e1 = load_summary("E1_stage1_routing_effectiveness")
    e2 = load_summary("E2_stage2_context_independence")
    rows = [
        ("原始候选池", best_model(e1["all_results"]["models"]), e1["all_results"]["test_size"]),
        ("第一阶段保留池", best_model(e1["keep_results"]["models"]), e1["keep_results"]["test_size"]),
        ("第二阶段选集", best_model(e2["selected_results"]["models"]), e2["selected_results"]["test_size"]),
    ]
    body = "\n".join(
        "    "
        + " & ".join(
            [
                label,
                MODEL_NAME[row["model"]],
                str(test_size),
                fmt(row["accuracy"]),
                fmt(row["macro_f1"]),
                fmt(row["domain_accuracy"]),
                fmt(row["group_accuracy"]),
            ]
        )
        + r" \\"
        for label, row, test_size in rows
    )
    write(
        "exp_filter_effect_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{查询筛选前后的路由结果比较}}
  \label{{tab:exp-filter-effect}}
  \small
  \begin{{tabular}}{{llrrrrr}}
    \toprule
    数据范围 & 最优模型 & 测试数 & Acc & Macro-F1 & 领域Acc & 组别Acc \\
    \midrule
{body}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def table_router_benchmark() -> None:
    e3 = load_summary("E3_router_benchmark")["router_results"]
    models = sorted(e3["models"], key=lambda row: row["macro_f1"], reverse=True)
    body = "\n".join(
        "    "
        + " & ".join(
            [
                MODEL_NAME[row["model"]],
                fmt(row["accuracy"]),
                fmt(row["macro_f1"]),
                fmt(row["domain_accuracy"]),
                fmt(row["group_accuracy"]),
                fmt(row["ece"]),
                fmt(row["brier"]),
            ]
        )
        + r" \\"
        for row in models
    )
    write(
        "exp_router_benchmark_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{路由基线方法比较}}
  \label{{tab:exp-router-benchmark}}
  \small
  \begin{{tabular}}{{lrrrrrr}}
    \toprule
    方法 & Acc & Macro-F1 & 领域Acc & 组别Acc & ECE & Brier \\
    \midrule
{body}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def figure_risk_coverage() -> None:
    curve = load_summary("E4_hierarchical_risk_coverage")["risk_coverage_curve"]
    points = " -- ".join(
        f"({row['coverage'] * 8:.3f},{row['risk'] / 0.16 * 4.6:.3f})" for row in curve
    )
    dots = "\n".join(
        rf"    \fill[expblue] ({row['coverage'] * 8:.3f},{row['risk'] / 0.16 * 4.6:.3f}) circle (1.4pt);"
        for row in curve
    )
    write(
        "exp_risk_coverage_figure.tex",
        rf"""
\begin{{figure}}[htbp]
  \centering
  \begin{{tikzpicture}}[font=\small]
    \definecolor{{expblue}}{{RGB}}{{42,92,156}}
    \draw[->] (0,0) -- (8.4,0) node[right] {{覆盖率}};
    \draw[->] (0,0) -- (0,4.9) node[above] {{风险}};
    \foreach \x/\lab in {{0/0,4/0.5,8/1.0}} {{
      \draw (\x,0) -- (\x,-0.06) node[below] {{\lab}};
      \draw[gray!25] (\x,0) -- (\x,4.6);
    }}
    \foreach \y/\lab in {{0/0,2.3/0.08,4.6/0.16}} {{
      \draw (0,\y) -- (-0.06,\y) node[left] {{\lab}};
      \draw[gray!25] (0,\y) -- (8,\y);
    }}
    \draw[expblue, very thick] {points};
{dots}
  \end{{tikzpicture}}
  \caption{{路由任务的风险--覆盖率曲线}}
  \label{{fig:exp-risk-coverage}}
\end{{figure}}
""",
    )


def table_mixed_routing() -> None:
    rows = []
    e5 = load_summary("E5_cross_domain_mixed_routing")["scenario_results"]
    for key, label in [
        ("D1_domain_pure", "D1 领域内基准"),
        ("D2_cross_group_light", "D2 轻量跨组"),
        ("D3_cross_group", "D3 跨组"),
        ("D4_cross_group_hard", "D4 困难跨组"),
    ]:
        row = best_model(e5[key]["models"])
        rows.append(("跨领域", label, MODEL_NAME[row["model"]], row))
    e6 = load_summary("E6_cross_modal_mixed_routing")["scenario_results"]
    for key, label in [
        ("Mx1_text_table", "Mx1 文本-表格"),
        ("Mx2_table_chart_doc", "Mx2 表格-图表-文档"),
        ("Mx3_cross_domain_modal", "Mx3 领域-模态混合"),
    ]:
        row = best_model(e6[key]["models"])
        rows.append(("跨模态", label, MODEL_NAME[row["model"]], row))
    body = "\n".join(
        f"    {kind} & {label} & {model} & {fmt(row['accuracy'])} & {fmt(row['macro_f1'])} & {fmt(row['domain_accuracy'])} \\\\"
        for kind, label, model, row in rows
    )
    write(
        "exp_mixed_routing_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{跨领域与跨模态混合场景下的路由结果}}
  \label{{tab:exp-mixed-routing}}
  \small
  \begin{{tabular}}{{lllrrr}}
    \toprule
    场景类型 & 场景 & 最优模型 & Acc & Macro-F1 & 领域Acc \\
    \midrule
{body}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def table_open_router() -> None:
    v1 = json.loads((OPEN_ROUTER_DIR / "bge_small_biencoder_eval" / "summary.json").read_text(encoding="utf-8"))[
        "overall"
    ]
    full_summary = json.loads(
        (OPEN_ROUTER_DIR / "bge_small_biencoder_v2_ablation_full_eval" / "summary.json").read_text(encoding="utf-8")
    )
    random = full_summary["random_baseline"]["overall"]
    v2_rows = {
        row["run"]: row
        for row in json.loads((OPEN_ROUTER_DIR / "open_router_v2_summary_table.json").read_text(encoding="utf-8"))
    }
    full = v2_rows["bge_small_biencoder_v2_ablation_full_eval"]

    main_rows = [
        (
            "随机候选",
            random["accuracy"],
            random["accuracy_seen"],
            random["accuracy_unseen"],
            random["hit_at_3"],
            random["hit_at_3_unseen"],
        ),
        (
            "朴素双编码器",
            v1["accuracy"],
            v1["accuracy_seen"],
            v1["accuracy_unseen"],
            None,
            None,
        ),
        (
            "仅元数据画像",
            v2_rows["bge_small_biencoder_v2_ablation_metadata_only_eval"]["accuracy"],
            v2_rows["bge_small_biencoder_v2_ablation_metadata_only_eval"]["accuracy_seen"],
            v2_rows["bge_small_biencoder_v2_ablation_metadata_only_eval"]["accuracy_unseen"],
            v2_rows["bge_small_biencoder_v2_ablation_metadata_only_eval"]["hit_at_3"],
            v2_rows["bge_small_biencoder_v2_ablation_metadata_only_eval"]["hit_at_3_unseen"],
        ),
        (
            "去除路由提示词",
            v2_rows["bge_small_biencoder_v2_ablation_no_cues_eval"]["accuracy"],
            v2_rows["bge_small_biencoder_v2_ablation_no_cues_eval"]["accuracy_seen"],
            v2_rows["bge_small_biencoder_v2_ablation_no_cues_eval"]["accuracy_unseen"],
            v2_rows["bge_small_biencoder_v2_ablation_no_cues_eval"]["hit_at_3"],
            v2_rows["bge_small_biencoder_v2_ablation_no_cues_eval"]["hit_at_3_unseen"],
        ),
        (
            "去除支持样例",
            v2_rows["bge_small_biencoder_v2_ablation_no_support_eval"]["accuracy"],
            v2_rows["bge_small_biencoder_v2_ablation_no_support_eval"]["accuracy_seen"],
            v2_rows["bge_small_biencoder_v2_ablation_no_support_eval"]["accuracy_unseen"],
            v2_rows["bge_small_biencoder_v2_ablation_no_support_eval"]["hit_at_3"],
            v2_rows["bge_small_biencoder_v2_ablation_no_support_eval"]["hit_at_3_unseen"],
        ),
        (
            "完整类别画像",
            full["accuracy"],
            full["accuracy_seen"],
            full["accuracy_unseen"],
            full["hit_at_3"],
            full["hit_at_3_unseen"],
        ),
    ]
    main_body = "\n".join(
        f"    {name} & {fmt(acc)} & {fmt(seen)} & {fmt(unseen)} & {fmt(hit3)} & {fmt(unseen_hit3)} \\\\"
        for name, acc, seen, unseen, hit3, unseen_hit3 in main_rows
    )
    split_rows = [
        ("主切分", full),
        ("替代切分一", v2_rows["bge_small_biencoder_v2_split_alt1_eval"]),
        ("替代切分二", v2_rows["bge_small_biencoder_v2_split_alt2_eval"]),
    ]
    split_body = "\n".join(
        f"    {name} & {fmt(row['accuracy'])} & {fmt(row['accuracy_seen'])} & {fmt(row['accuracy_unseen'])} & {fmt(row['hit_at_3'])} & {fmt(row['hit_at_3_unseen'])} \\\\"
        for name, row in split_rows
    )
    write(
        "exp_open_router_tables.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{开放路由主切分上的类别画像消融结果}}
  \label{{tab:exp-open-router-profile}}
  \small
  \begin{{tabular}}{{lrrrrr}}
    \toprule
    方法 & Acc & 已见Acc & 未见Acc & Hit@3 & 未见Hit@3 \\
    \midrule
{main_body}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\begin{{table}}[htbp]
  \centering
  \caption{{完整类别画像在不同开放切分上的结果}}
  \label{{tab:exp-open-router-split}}
  \small
  \begin{{tabular}}{{lrrrrr}}
    \toprule
    切分 & Acc & 已见Acc & 未见Acc & Hit@3 & 未见Hit@3 \\
    \midrule
{split_body}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def table_retrieval_generation() -> None:
    rag_v2 = load_rag_v2_aggregates()
    retrievers = sorted(rag_v2["retrieval"], key=lambda row: row["hit@k_doc"], reverse=True)
    rbody = "\n".join(
        f"    {RETRIEVER_NAME[row['retriever']]} & {row['count']} & {fmt(row['hit@k_doc'])} \\\\"
        for row in retrievers
    )
    generators = sorted(rag_v2["direct"], key=lambda row: row["token_f1"], reverse=True)
    gbody = "\n".join(
        f"    {MODEL_NAME[row['generator']]} & {row['count']} & {fmt(row['exact_match'])} & {fmt(row['token_f1'])} & {fmt(row['gold_hit_rate'])} & {fmt(row['hallucination_rate'])} \\\\"
        for row in generators
    )
    obody = "\n".join(
        f"    {MODEL_NAME[row['generator']]} & {row['count']} & {fmt(row['exact_match'])} & {fmt(row['token_f1'])} & {fmt(row['gold_hit_rate'])} & {fmt(row['hallucination_rate'])} \\\\"
        for row in sorted(rag_v2["oracle"], key=lambda row: row["token_f1"], reverse=True)
    )
    write(
        "exp_retrieval_generation_tables.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{文本RAG检索器的文档命中结果}}
  \label{{tab:exp-retriever-results}}
  \small
  \begin{{tabular}}{{lrr}}
    \toprule
    检索器 & 样本数 & 文档命中率 \\
    \midrule
{rbody}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\begin{{table}}[htbp]
  \centering
  \caption{{无检索上下文条件下的生成结果}}
  \label{{tab:exp-generator-results}}
  \small
  \begin{{tabular}}{{lrrrrr}}
    \toprule
    生成器 & 样本数 & EM & Token-F1 & 答案命中率 & 未命中率 \\
    \midrule
{gbody}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\begin{{table}}[htbp]
  \centering
  \caption{{给定标注文档条件下的生成结果}}
  \label{{tab:exp-oracle-results}}
  \small
  \begin{{tabular}}{{lrrrrr}}
    \toprule
    生成器 & 样本数 & EM & Token-F1 & 答案命中率 & 未命中率 \\
    \midrule
{obody}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def figure_rag_matrix() -> None:
    rag_v2 = load_rag_v2_aggregates()
    pipelines = [row for row in rag_v2["rag"] if int(row["top_k_docs"]) == 5]
    scores = {(p["retriever"], p["generator"]): p["token_f1"] for p in pipelines}
    values = list(scores.values())
    lo, hi = min(values), max(values)

    def color(v: float) -> str:
        ratio = (v - lo) / (hi - lo) if hi > lo else 0
        if ratio >= 0.80:
            return "heat5"
        if ratio >= 0.60:
            return "heat4"
        if ratio >= 0.40:
            return "heat3"
        if ratio >= 0.20:
            return "heat2"
        return "heat1"

    cells = []
    for r_idx, retriever in enumerate(RETRIEVER_ORDER):
        y = len(RETRIEVER_ORDER) - 1 - r_idx
        cells.append(rf"    \node[anchor=east] at (-0.15,{y + 0.35:.2f}) {{{RETRIEVER_NAME[retriever]}}};")
        for c_idx, generator in enumerate(GENERATOR_ORDER):
            v = scores[(retriever, generator)]
            x = c_idx * 1.85
            cells.append(
                rf"    \fill[{color(v)}] ({x:.2f},{y:.2f}) rectangle ({x + 1.75:.2f},{y + 0.70:.2f});"
            )
            cells.append(
                rf"    \node at ({x + 0.875:.3f},{y + 0.35:.2f}) {{{fmt(v)}}};"
            )
    header_y = len(RETRIEVER_ORDER) + 0.72
    headers = "\n".join(
        rf"    \node[anchor=north,font=\scriptsize,align=center,text width=1.70cm] at ({idx * 1.85 + 0.875:.3f},{header_y:.2f}) {{{MODEL_NAME[g]}}};"
        for idx, g in enumerate(GENERATOR_ORDER)
    )
    write(
        "exp_rag_matrix_figure.tex",
        rf"""
\begin{{figure}}[htbp]
  \centering
  \resizebox{{0.6\textwidth}}{{!}}{{%
  \begin{{tikzpicture}}[font=\footnotesize]
    \definecolor{{heat1}}{{RGB}}{{238,244,248}}
    \definecolor{{heat2}}{{RGB}}{{202,224,238}}
    \definecolor{{heat3}}{{RGB}}{{154,196,219}}
    \definecolor{{heat4}}{{RGB}}{{99,158,196}}
    \definecolor{{heat5}}{{RGB}}{{42,104,160}}
{headers}
{chr(10).join(cells)}
  \end{{tikzpicture}}%
  }}
  \caption{{不同检索器与生成器组合的 Token-F1 热力图}}
  \label{{fig:exp-rag-matrix}}
\end{{figure}}
""",
    )


def table_rag_and_visual() -> None:
    rag_v2 = load_rag_v2_aggregates()
    rag_topk5 = [row for row in rag_v2["rag"] if int(row["top_k_docs"]) == 5]
    top = sorted(rag_topk5, key=lambda row: row["token_f1"], reverse=True)[:6]
    tbody = "\n".join(
        f"    {RETRIEVER_NAME[row['retriever']]} & {MODEL_NAME[row['generator']]} & {fmt(row['exact_match'])} & {fmt(row['token_f1'])} & {fmt(row['gold_hit_rate'])} \\\\"
        for row in top
    )
    best_oracle = max(rag_v2["oracle"], key=lambda row: row["token_f1"])
    visual_gen = load_summary("VISUAL_API_1of3_glm4vflash")
    visual_clip = load_summary("VISUAL_API_1of3_clip_retrieval")
    vgen = visual_gen["generation"][0]
    vret_old = visual_gen["retrieval"]
    vret_clip = visual_clip["retrieval"]
    vbody = "\n".join(
        [
            f"    视觉生成 & GLM-4V-Flash & {vgen['row_count']} & EM={fmt(vgen['exact_match'])}, Token-F1={fmt(vgen['token_f1'])} \\\\",
            f"    视觉检索 & GLM-4V重排 & {vret_old['query_count']} & Hit@1={fmt(vret_old['hit@1'])} \\\\",
            f"    视觉检索 & CLIP相似度 & {vret_clip['query_count']} & Hit@1={fmt(vret_clip['hit@1'])}, Hit@5={fmt(vret_clip['hit@5'])} \\\\",
        ]
    )
    write(
        "exp_rag_top_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{端到端RAG组合中 Token-F1 排名前六的结果}}
  \label{{tab:exp-rag-top}}
  \small
  \begin{{tabular}}{{llrrr}}
    \toprule
    检索器 & 生成器 & EM & Token-F1 & 答案命中率 \\
    \midrule
{tbody}
    标注文档条件 & {MODEL_NAME[best_oracle['generator']]} & {fmt(best_oracle['exact_match'])} & {fmt(best_oracle['token_f1'])} & {fmt(best_oracle['gold_hit_rate'])} \\
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )

    write(
        "exp_visual_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{视觉实验结果}}
  \label{{tab:exp-visual}}
  \small
  \begin{{tabular}}{{llrl}}
    \toprule
    任务 & 方法 & 样本数 & 结果 \\
    \midrule
{vbody}
    \bottomrule
  \end{{tabular}}
\end{{table}}
""",
    )


def table_judge_and_error_figure() -> None:
    def read_jsonl(path: Path) -> list[dict]:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    e8_files = [
        RESULT_DIR / "E8_generator_benchmark" / "llm_judge_rows__DeepSeek-V4-Pro.jsonl",
        RESULT_DIR / "E8_generator_benchmark" / "llm_judge_rows__Qwen3_5-Plus.jsonl",
    ]
    rows = []
    for path in e8_files:
        data = read_jsonl(path)
        judge = data[0]["judge_model"]
        by_gen = defaultdict(list)
        for row in data:
            by_gen[row["generator"]].append(row["llm_judge_score"])
        for generator in GENERATOR_ORDER:
            vals = by_gen[generator]
            rows.append(
                (
                    "无检索生成",
                    judge,
                    MODEL_NAME[generator],
                    len(vals),
                    sum(vals) / len(vals),
                    sum(v >= 0.5 for v in vals) / len(vals),
                )
            )
    e9_file = RESULT_DIR / "E9_rag_matrix" / "llm_judge_rows__DeepSeek-V4-Pro.jsonl"
    data = read_jsonl(e9_file)
    by_pipe = defaultdict(list)
    for row in data:
        by_pipe[(row["retriever"], row["generator"])].append(row["llm_judge_score"])
    best_pipe, vals = max(by_pipe.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
    rows.append(
        (
            "端到端RAG",
            "DeepSeek-V4-Pro",
            f"{RETRIEVER_NAME[best_pipe[0]]}+{MODEL_NAME[best_pipe[1]]}",
            len(vals),
            sum(vals) / len(vals),
            sum(v >= 0.5 for v in vals) / len(vals),
        )
    )
    body = "\n".join(
        f"    {exp} & {judge} & {target} & {n} & {fmt(mean)} & {fmt(pass_rate)} \\\\"
        for exp, judge, target, n, mean, pass_rate in rows
    )
    write(
        "exp_judge_table.tex",
        rf"""
\begin{{table}}[htbp]
  \centering
  \caption{{模型辅助评估结果摘要}}
  \label{{tab:exp-llm-judge}}
  \small
  \resizebox{{\textwidth}}{{!}}{{%
  \begin{{tabular}}{{llllrr}}
    \toprule
    实验 & 评估器 & 对象 & 样本数 & 平均分 & Pass@0.5 \\
    \midrule
{body}
    \bottomrule
  \end{{tabular}}
  }}
\end{{table}}
""",
    )

    taxonomy = load_summary("E12_error_analysis")["error_analysis"]["taxonomy"]
    labels = [
        ("模态冲突", taxonomy["modality_conflict"]),
        ("跨领域语义混淆", taxonomy["cross_domain_semantic_confusion"]),
        ("其他", taxonomy["other"]),
    ]
    max_v = max(v for _, v in labels)
    bars = []
    for idx, (label, value) in enumerate(labels):
        y = 2.2 - idx * 0.9
        width = value / max_v * 6.2
        bars.append(rf"    \node[anchor=east] at (0,{y + 0.18:.2f}) {{{label}}};")
        bars.append(rf"    \fill[errbar] (0.2,{y:.2f}) rectangle ({0.2 + width:.2f},{y + 0.36:.2f});")
        bars.append(rf"    \node[anchor=west] at ({0.35 + width:.2f},{y + 0.18:.2f}) {{{value}}};")
    write(
        "exp_error_taxonomy_figure.tex",
        rf"""
\begin{{figure}}[htbp]
  \centering
  \begin{{tikzpicture}}[font=\small]
    \definecolor{{errbar}}{{RGB}}{{82,135,183}}
{chr(10).join(bars)}
  \end{{tikzpicture}}
  \caption{{最优路由模型的错误类型分布}}
  \label{{fig:exp-error-taxonomy}}
\end{{figure}}
""",
    )


def main() -> None:
    table_experiment_overview()
    table_filter_effect()
    table_router_benchmark()
    figure_risk_coverage()
    table_mixed_routing()
    table_open_router()
    table_retrieval_generation()
    figure_rag_matrix()
    table_rag_and_visual()
    table_judge_and_error_figure()


if __name__ == "__main__":
    main()
