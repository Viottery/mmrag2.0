# 多模态数据集组织与调用手册（2026-04-02）

## 1. 范围

本手册覆盖当前仓库中已经可读取的多模态数据集，重点整理：

- 涉及的模态
- 本地目录组织方式
- 如何通过统一接口调用
- 每个数据集一条样例

当前纳入本手册的数据集：

- `chartqa`
- `docvqa`
- `dochop_qa`
- `scidqa`
- `scigraphqa`
- `wikitablequestions`
- `mrag_bench`
- `spiqa`
- `finragbench_v`

说明：

- `lc_quad_2`、`qald_9_plus` 更偏图谱/结构化语义，不纳入这里的“图片/OCR/表格/PDF 多模态”清单。
- `pdf_mvqa` 因主数据仍未补齐，暂不纳入可调用样例。

## 2. 统一访问入口

当前推荐统一读取方式：

```python
from mmrag.data import open_unified

view = open_unified("docvqa", artifact_name="qa")
print(view.split_names())
record = view.get(0, split="test")
print(record.query)
print(record.answer)
print(record.documents[0])
print(record.native.keys())
```

使用建议：

- `record.documents` 适合拿统一后的证据对象
- `record.native` 适合拿原始模态字段，比如 `ocr_results`、`table`、`image`、`qrels`
- 对 raw bundle 数据集，统一层往往给的是“本地文件引用”或“archive member 引用”，不是预先解压后的图片文件

## 3. 多模态数据集总表

| 数据集 | 模态 | 本地组织方式 | 主调用方式 |
|---|---|---|---|
| `chartqa:qa` | `image + table + text` | `data/raw/chartqa/qa/hf_saved/{train,val,test}`，图片字节内嵌在 Arrow 中 | `open_unified("chartqa", "qa")` |
| `docvqa:qa` | `image + OCR + text` | `data/raw/docvqa/qa/hf_saved/{train,validation,test}`，页面图像和 OCR 都在样本内 | `open_unified("docvqa", "qa")` |
| `dochop_qa:qa` | `text + table` | `data/raw/dochop_qa/qa/hf_saved/...`，多跳上下文按文本片段组织 | `open_unified("dochop_qa", "qa")` |
| `scidqa:qa` | `text + table` | `data/raw/scidqa/qa/hf_saved/...`，当前 unified 暴露的是文本化后的记录和 metadata | `open_unified("scidqa", "qa")` |
| `scigraphqa:qa` | `image + table + text` | `data/raw/scigraphqa/qa/hf_saved/...`，图像名、caption、对话和 QA 成对保存 | `open_unified("scigraphqa", "qa")` |
| `wikitablequestions:qa` | `table` | `data/raw/wikitablequestions/qa/hf_saved/{train,validation,test}`，表头和表格行在样本里 | `open_unified("wikitablequestions", "qa")` |
| `mrag_bench:qa_and_corpus` | `image + text` | `data/raw/mrag_bench/qa_and_corpus/*.parquet` | `open_unified("mrag_bench", "qa_and_corpus")` |
| `spiqa:dataset_repo` | `image + table + text` | `json + image zip + tex/paragraph zip` 的 bundle | `open_unified("spiqa", "dataset_repo")` |
| `finragbench_v:dataset_repo` | `pdf + image + table + text` | `queries + qrels + tar.gz 图片成员 + corpus parts` | `open_unified("finragbench_v", "dataset_repo")` |

## 4. 按存储形态整理

### 4.1 `hf_saved`，图像字节直接内嵌

适用数据集：

- `chartqa`
- `docvqa`

本地组织：

- `data/raw/chartqa/qa/hf_saved/test`
- `data/raw/docvqa/qa/hf_saved/test`

调用要点：

- `record.documents[0]` 里通常只有 `metadata.path` 和 `metadata.byte_length`
- 真正的图像字节在 `record.native["image"]["bytes"]`
- 需要 OCR 时，直接读 `record.native["ocr_results"]`

### 4.2 `hf_saved`，表格/文本作为结构化字段保存在样本中

适用数据集：

- `dochop_qa`
- `scidqa`
- `scigraphqa`
- `wikitablequestions`

本地组织：

- `data/raw/<dataset>/<artifact>/hf_saved/<split>`

调用要点：

- `record.documents` 往往已经是文本化后的证据片段
- 更细的结构化字段通常保留在 `record.native`
- 典型字段包括 `table`、`header`、`rows`、`caption`、`q_a_pairs`

### 4.3 parquet snapshot

适用数据集：

- `mrag_bench`

本地组织：

- `data/raw/mrag_bench/qa_and_corpus`

调用要点：

- unified 接口能直接读样本
- 原始图像、候选图像、检索图像等字段仍保留在 `record.native`

### 4.4 `json + zip` 的论文图文 bundle

适用数据集：

- `spiqa`

本地组织：

- `data/raw/spiqa/dataset_repo/train_val/*.json`
- `data/raw/spiqa/dataset_repo/test-A/*.json`
- `data/raw/spiqa/dataset_repo/test-B/*.json`
- `data/raw/spiqa/dataset_repo/test-C/*.json`
- `data/raw/spiqa/dataset_repo/*Images.zip`
- `data/raw/spiqa/dataset_repo/SPIQA_train_val_test-A_extracted_paragraphs.zip`
- `data/raw/spiqa/dataset_repo/SPIQA_train_val_test-A_raw_tex.zip`

调用要点：

- `train_val` 和 `test-A` 当前有可读 QA
- `test-B`、`test-C` 当前 unified count 为 `0`
- 图像对象通常通过 figure 元数据关联，不一定先解压成独立图片文件

### 4.5 `queries + qrels + archive member`

适用数据集：

- `finragbench_v`

本地组织：

- `data/raw/finragbench_v/dataset_repo/queries/*.json`
- `data/raw/finragbench_v/dataset_repo/qrels/*.tsv`
- `data/raw/finragbench_v/dataset_repo/pdfs_for_QA/*.tar.gz`
- `data/raw/finragbench_v/dataset_repo/corpus/{ch,en}/part_*`

调用要点：

- `record.documents[0]` 通常不是解压后的文件，而是 archive member 引用
- 关键定位字段在 `record.documents[0]["metadata"]`：
  - `archive_path`
  - `archive_member`
  - `bundle_dir`
  - `from_pages`

## 5. 各数据集样例

### 5.1 ChartQA

- 模态：`image + table + text`
- 本地根目录：`data/raw/chartqa/qa/hf_saved`
- 调用：`view = open_unified("chartqa", artifact_name="qa")`
- 示例：
  - `split = "test"`
  - `query = "How many food item is shown in the bar graph?"`
  - `answer = "14"`
  - `record.native` 里可见字段：`image`, `query`, `label`, `human_or_machine`
  - `record.documents[0]["metadata"]` 含 `path` 和 `byte_length`

### 5.2 DocVQA

- 模态：`image + OCR + text`
- 本地根目录：`data/raw/docvqa/qa/hf_saved`
- 调用：`view = open_unified("docvqa", artifact_name="qa")`
- 示例：
  - `split = "test"`
  - `query = "Routing#?"`
  - `answer = "N/A"`
  - `record.documents[0]["title"] = "ffdh0224_1.png"`
  - `record.native["ocr_results"]` 中包含页面尺寸、行框、单词框和 OCR 文本
  - `record.native["other_metadata"]` 中包含 `ucsf_document_id`、页号等字段

### 5.3 DocHOP-QA

- 模态：`text + table`
- 本地根目录：`data/raw/dochop_qa/qa/hf_saved`
- 调用：`view = open_unified("dochop_qa", artifact_name="qa")`
- 示例：
  - `split = "train"`
  - `query = "How do the health disparities among Arab-Americans and the epigenetic regulation of DNA methyltransferase (DNMT) in lung cancer differ in addressing their respective issues, and which approach is more effective?"`
  - 当前首条样本 `answer = None`
  - `record.documents[0]["metadata"]` 含 `pmc_id`, `section`, `subsection`, `type`, `Raw content`

### 5.4 SciDQA

- 模态：`text + table`
- 本地根目录：`data/raw/scidqa/qa/hf_saved`
- 调用：`view = open_unified("scidqa", artifact_name="qa")`
- 示例：
  - `split = "test"`
  - `query = "What is the focus of this work?"`
  - `answer = "A: The proposed focus is on making a significant step on learning high-performing generalist agents."`
  - `record.documents[0]["title"] = "0gouO5saq6K"`
  - `record.documents[0]["metadata"]` 含 `venue`, `year`, `decision`, `pid`, `rid`

说明：

- 该数据集 registry 标为 `text + table`，但当前 unified 首层暴露的主要是文本化证据和元数据。
- 如果后续要做精细表格利用，建议继续沿 `native` 或 converter 扩展。

### 5.5 SciGraphQA

- 模态：`image + table + text`
- 本地根目录：`data/raw/scigraphqa/qa/hf_saved`
- 调用：`view = open_unified("scigraphqa", artifact_name="qa")`
- 示例：
  - `split = "train"`
  - 当前首条 unified 记录 `query = None`, `answer = None`
  - `record.documents[0]["title"] = "Deep Models for Engagement Assessment With Scarce Label Information"`
  - `record.native["image_file"] = "1610.06815v1-Figure4-1.png"`
  - `record.native["q_a_pairs"]` 中包含图像相关问答对，例如：
    - 问：`How does the graph in Figure 4 illustrate this relationship?`
    - 答：解释不同 learning rate 下误差收敛情况

说明：

- 该数据集更多像“图文语境 + QA 对话包”，不要假设每条 unified 记录都有单独的 `query/answer` 顶层字段。

### 5.6 WikiTableQuestions

- 模态：`table`
- 本地根目录：`data/raw/wikitablequestions/qa/hf_saved`
- 调用：`view = open_unified("wikitablequestions", artifact_name="qa")`
- 示例：
  - `split = "test"`
  - `query = "which country had the most cyclists finish within the top 10?"`
  - `answer = "Italy"`
  - `record.documents[0]["title"] = "csv/203-csv/733.tsv"`
  - `record.native["table"]` 内部直接给出 `header` 和 `rows`

### 5.7 MRAG-Bench

- 模态：`image + text`
- 本地根目录：`data/raw/mrag_bench/qa_and_corpus`
- 调用：`view = open_unified("mrag_bench", artifact_name="qa_and_corpus")`
- 示例：
  - `split = "data"`
  - `query = "Can you identify this animal?"`
  - `answer = "silky_terrier"`
  - 当前 unified 首个 document 是文本化后的证据入口
  - 原始图像字段和检索字段建议从 `record.native` 中继续取

### 5.8 SPIQA

- 模态：`image + table + text`
- 本地根目录：`data/raw/spiqa/dataset_repo`
- 调用：`view = open_unified("spiqa", artifact_name="dataset_repo")`
- 示例 1：
  - `split = "train_val"`
  - `query = "Which method converges faster, joint or separate assignment and update steps?"`
  - `answer = "The joint method converges faster than the separate method."`
  - `record.documents[0]["title"] = "1612.01810v3-Figure6-1.png"`
  - `record.documents[0]["metadata"]["figure"]` 中包含 `content_type = "figure"` 和 `figure_type = "plot"`
- 示例 2：
  - `split = "test-A"`
  - `query = "What are the main differences between the educational philosophies of the Bonaparte and Voltaire schools?"`
  - `record.documents[0]["title"] = "1611.04684v1-Table1-1.png"`
  - `record.documents[0]["metadata"]["figure"]["content_type"] = "table"`

### 5.9 FinRAGBench-V

- 模态：`pdf + image + table + text`
- 本地根目录：`data/raw/finragbench_v/dataset_repo`
- 调用：`view = open_unified("finragbench_v", artifact_name="dataset_repo")`
- 示例：
  - `split = "queries"`
  - `query = "根据江苏科达科技股份有限公司2020年度报告，请计算其他流动资产中'留抵进项税'在期末和期初余额中的变化率是多少？"`
  - `answer = "15.58%"`
  - `record.documents[0]["title"] = "2021-03-23__苏州科达科技股份有限公司__603660__苏州科达__2020年__年度报告_116.png"`
  - `record.documents[0]["metadata"]` 中包含：
    - `archive_path = data/raw/finragbench_v/dataset_repo/pdfs_for_QA/pdf_ch.tar.gz`
    - `archive_member = img/...png`
    - `from_pages = "116"`

## 6. 实际调用建议

### 6.1 如果你只想做统一检索/抽样

优先走：

```python
from mmrag.data import open_unified

view = open_unified("wikitablequestions", artifact_name="qa")
record = view.get(0, split="test")
```

这样可以屏蔽底层是 Arrow、parquet、json 还是压缩包。

### 6.2 如果你要用 OCR、表格结构或原始图片字节

优先读：

```python
record.native
```

典型字段：

- `docvqa`: `ocr_results`, `other_metadata`, `image`
- `chartqa`: `image`, `label`
- `wikitablequestions`: `table`
- `scigraphqa`: `q_a_pairs`, `response`, `image_file`
- `spiqa`: `figure`
- `finragbench_v`: `qrels`, `from_pages`

### 6.3 如果你要定位本地附件文件

需要区分两类情况：

- 内嵌型：
  - `chartqa`, `docvqa`
  - 图片字节直接在样本里，不依赖独立图片路径
- 引用型：
  - `spiqa`, `finragbench_v`
  - 需要根据 zip/tar member 或 bundle metadata 再定位原始附件

## 7. 当前空缺

以下数据集与多模态相关，但还没到“可稳定调用”的状态：

- `pdf_mvqa`：repo 在本地，但主数据未补齐
它们补齐后，建议直接沿本手册的结构补入新章节。
