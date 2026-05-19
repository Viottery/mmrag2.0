# RAG V2 + LLM-as-Judge Final Integration (2026-05-15)

## Data Completeness
- Generation rows total: 15950 (direct=1143, oracle=1142, rag=13665)
- Judge rows (DeepSeek-V3_1): 15768
- Judge rows (GLM-4-FlashX): 15768
- Judge rows (Kimi-K2_5): 15768
- Common aligned items across 3 judges: 15768

## Original Metrics (String-based)
- direct: n=1143, EM=0.0945, F1=0.1568, gold_hit=0.1032, gold_hit_relaxed=0.1304
- oracle_doc: n=1142, EM=0.2145, F1=0.3386, gold_hit=0.2391, gold_hit_relaxed=0.3511
- rag_doc_topk: n=13665, EM=0.1825, F1=0.2900, gold_hit=0.2126, gold_hit_relaxed=0.2755

## Judge Ensemble (3-model mean on aligned common items)
- overall: n=15768, judge_score_mean=0.5721, evidence_mean=0.4299, vote>=0.5 rate=0.6615

### By Mode (ensemble)
- direct: n=1143, judge_score_mean=0.3883, evidence_mean=0.3109, vote>=0.5 rate=0.4576
- oracle_doc: n=960, judge_score_mean=0.6786, evidence_mean=0.4972, vote>=0.5 rate=0.7990
- rag_doc_topk: n=13665, judge_score_mean=0.5799, evidence_mean=0.4351, vote>=0.5 rate=0.6689

### RAG Detail (ensemble by retriever/top-k)
- bm25 k=3: n=1140, score=0.5724, evidence=0.4386, vote>=0.5=0.6667
- bm25 k=5: n=1136, score=0.5720, evidence=0.4492, vote>=0.5=0.6690
- bm25_rerank_bge k=3: n=1132, score=0.5827, evidence=0.4229, vote>=0.5=0.6811
- bm25_rerank_bge k=5: n=1124, score=0.5810, evidence=0.4124, vote>=0.5=0.6868
- dense_bge_base k=3: n=1142, score=0.5865, evidence=0.4558, vote>=0.5=0.6716
- dense_bge_base k=5: n=1140, score=0.5952, evidence=0.4586, vote>=0.5=0.6781
- dense_contriever k=3: n=1142, score=0.5584, evidence=0.4148, vote>=0.5=0.6340
- dense_contriever k=5: n=1141, score=0.5621, evidence=0.4126, vote>=0.5=0.6407
- dense_e5_base k=3: n=1143, score=0.5790, evidence=0.4357, vote>=0.5=0.6562
- dense_e5_base k=5: n=1142, score=0.5968, evidence=0.4559, vote>=0.5=0.6848
- hybrid_rrf_bge k=3: n=1142, score=0.5807, evidence=0.4311, vote>=0.5=0.6699
- hybrid_rrf_bge k=5: n=1141, score=0.5926, evidence=0.4331, vote>=0.5=0.6880

## Per-Judge Snapshot (single judge, non-ensemble)
- DeepSeek-V3_1: n=15768, score=0.5587, evidence=0.3207
- GLM-4-FlashX: n=15768, score=0.6551, evidence=0.7844
- Kimi-K2_5: n=15768, score=0.5025, evidence=0.1844

## Notes
- Ensemble results are recommended headline numbers for the thesis to reduce single-judge bias.
- Original EM/F1 are lexical-conservative; judge scores capture semantic correctness better.