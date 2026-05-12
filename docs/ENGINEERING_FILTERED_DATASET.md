# 工程化规范化数据集

这层导出建立在已经筛选完成的 `selected_queries.jsonl` 之上，目标是提供一个更适合工程消费的统一数据集包。

设计原则：

- 主记录只保留统一字段和文档引用
- 原始文档访问单独组织
- 不额外做 embedding、去格式化或内容改写
- 对于没有稳定外部路径的原始 payload，单独落盘到 `raw_documents/`
- 保留可追溯 id 和回源信息

默认输出目录：

- `data/processed/filtered_unified_dataset/formal_complete_current/engineering_normalized_v1/`

目录结构：

- `qads/all_qads.jsonl`
- `qads/datasets/*.jsonl`
- `documents/all_documents.jsonl`
- `documents/datasets/*.jsonl`
- `raw_documents/**`
- `manifest.json`

其中：

- `qads/*.jsonl` 是问答主记录
- `documents/*.jsonl` 是文档索引记录
- `raw_documents/**` 只存原始文档 payload

QAD 记录字段：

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

Document 记录字段：

- `document_uid`
- `document_id`
- `dataset`
- `artifact`
- `split`
- `source_name`
- `record_index`
- `document_index`
- `modality_hint`
- `access`
- `raw_storage`
- `linked_qad_ids`
- `linked_qad_count`

`raw_storage.kind` 目前有：

- `materialized_payload`
- `external_file`
- `archive_member`
- `programmatic_fallback`

说明：

- `materialized_payload` 会把原始 payload 写成 `payload.json`
- 如果 payload 内含原始字节串，会额外写到同目录 `blobs/*.bin`
- `external_file` / `archive_member` 保持原始访问方式，不复制内容

运行方式：

```bash
/home/cxu/anaconda3/envs/mmrag2/bin/python scripts/export_engineering_filtered_dataset.py
```
