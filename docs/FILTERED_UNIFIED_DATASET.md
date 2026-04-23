# 筛选后 Query 统一数据集

当前统一数据集导出不再面向全量原始 QA，而是面向第二阶段筛选后的 `selected_queries.jsonl`。

目标：

- 统一字段固定
- 文档访问口径尽量统一
- 文档原始 payload 尽量保留
- 每个 QAD 对拥有唯一编号
- 同时保留可溯源标识

当前导出脚本：

- [export_filtered_unified_dataset.py](/home/cxu/mmrag2/scripts/export_filtered_unified_dataset.py)

默认输入：

- `outputs/query_context_independent_filtering_formal_complete_current/*/selected_queries.jsonl`

默认输出：

- `data/processed/filtered_unified_dataset/formal_complete_current/`

统一记录字段：

- `qad_id`
- `qa_id`
- `dataset`
- `artifact`
- `split`
- `query`
- `answer`
- `documents`
- `selection`
- `provenance`
- `native_record`

其中 `documents[*]` 固定包含：

- `document_uid`
- `document_id`
- `document_index`
- `modality_hint`
- `normalized`
- `original`
- `access`

说明：

- `normalized` 用于跨数据集统一消费
- `original` 尽量保留原始文档格式和内容
- `access` 提供统一访问描述；只有无法直接嵌入时才退化到程序化入口
- `provenance.trace_ids` 保留原始样本中的可追溯 id

运行方式：

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/export_filtered_unified_dataset.py
```
