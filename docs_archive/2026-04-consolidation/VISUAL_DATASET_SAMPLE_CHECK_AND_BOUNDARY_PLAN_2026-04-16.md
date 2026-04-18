# 视觉数据集样本检查与边界/Query 收缩方案（2026-04-16）

## 1. 目的

这份文档补充一层更实证的判断：

- 对每个当前涉及视觉模态的数据集，
- 抽取少量本地样本，
- 检查原始图像 / PDF / figure / page reference 是否齐全，
- 观察关键字段分布，
- 再判断当前是否可处理，
- 最后给出从“完整数据集边界确认”到“基于边界的 query 收缩”的方案。

这里仍然**只讨论当前阶段**：

1. 完整数据集上的边界发现 / 抽样 / 聚类 / 人工确认
2. 基于边界的 query-routing 收缩
3. 必要时补一句第二阶段 context-independence 的衔接

这里**不讨论**：

- 最终检索执行
- benchmark 交付形式
- 是否需要给待评测系统提供视觉模型

## 2. 检查方法

本轮本地检查采用如下方式：

1. 对每个可读数据集选一个代表 split
2. 抽取最多 `50` 条样本做字段覆盖检查
3. 额外查看 `1-3` 条具体样本，确认原始文档引用形态
4. 对 archive / zip / embedded bytes 做最小可用性核查

本轮纳入的数据集：

- `chartqa`
- `docvqa`
- `scigraphqa`
- `mrag_bench`
- `spiqa`
- `finragbench_v`

补充记录但不做样本检查：

- `pdf_mvqa`

## 3. 总表

| 数据集 | 本地原始文档状态 | 字段稳定性 | 当前能否做边界确认 | 当前能否做 query 收缩 | 是否必须先引入视觉模型 |
|---|---|---|---|---|---|
| `chartqa` | 图像字节在样本内，原始图完整 | `query/answer/image` 稳定，但无稳定 chart 文本代理 | 不建议直接做 | 不建议直接做 | 是 |
| `docvqa` | 图像字节和 OCR 都在样本内 | `query/answer/image/ocr_results` 稳定 | 可以 | 可以 | 否 |
| `scigraphqa` | 语义字段齐，但图像文件未独立落盘 | `abstract/caption/q_a_pairs/response` 稳定，顶层 `query/answer` 不稳定 | 可以，需先改分析单元 | 可以，需先展开 QA | 否 |
| `mrag_bench` | 图像字节在样本内，检索图也在字段里 | `query/answer/image/image_type` 稳定，但 document text 很薄 | 可以 | 可以 | 否 |
| `spiqa` | `train_val/test-A` 的 JSON 和图片 zip 齐；`test-B/C` 当前不可读 | `query/answer/caption/content_type` 稳定 | 可以，需先做轻量代理 | 可以，需先分层 | 否 |
| `finragbench_v` | bundle 级文件齐，但 unified 的页面引用目前不直接落到本地可读页图 | `query/answer/category/qrels/from_pages` 稳定，document text 缺失 | 可以，但应先做 metadata-first 边界确认 | 可以，但建议先补页级文本代理 | 否，至少第一版不是必须 |
| `pdf_mvqa` | 只有 repo，没有数据本体 | 无法检查 | 暂不能 | 暂不能 | 暂不能判断 |

## 4. 逐数据集样本检查与方案

### 4.1 `chartqa`

本地状态：

- `chartqa:qa`
- `standardized / hf_saved`
- split：`test 2500 / train 28299 / val 1920`

样本检查结果：

- 抽样：`test` split 前 `50` 条
- `query = 50/50`
- `answer = 50/50`
- `documents = 50/50`
- `native.image.bytes = 50/50`
- `document text = 0/50`
- 第一条样本：
  - `query = "How many food item is shown in the bar graph?"`
  - `answer = "14"`
  - `native.image.bytes` 非空
  - `documents[0]` 只有 `metadata.byte_length`

原始文档是否齐全：

- **是，图像本体在样本内**
- 但当前 unified 只能拿到图像字节/长度，拿不到稳定的 chart 结构文本

当前能否处理：

- **边界确认：不建议直接做**
- **query 收缩：不建议直接做**

原因：

- query 多是 `how many / highest / value / compare` 这类数值问句
- 如果不恢复 chart title、axis、legend、series/value 结构，
- 完整数据集边界发现就会建立在过弱证据上
- 后续 query-routing 也很难和表格/数值类数据集稳定区分

方案：

1. 先补一个 `chart -> textual proxy` 层
2. 最低要求恢复：
   - chart type
   - title
   - axis labels
   - legend
   - series/value 对
3. 边界确认阶段：
   - 用 `query + chart textual proxy + answer`
   - 做第一轮代表词、抽样、聚类
   - 确认边界是否应定义为 `open-domain chart reasoning`
4. query 收缩阶段：
   - 在 spec 中明确 chart-specific modality groups
   - 负向排除普通表格数值问句与通用开放域数值问句
5. 第二阶段 context-independence：
   - 补 `this chart / the graph / the bar on the left` 之类视觉局部指代 fail case

结论：

- `chartqa` 是当前最明确**必须先引入视觉解析层**的数据集

补充更新（基于 2026-04-16 当天的首轮 spec 优化）：

- 当前已经补了一版 `chartqa` query routing spec，并做了两轮小样本 sanity check
- 在 `100` 条样本上，当前结果约为：
  - `keep = 79`
  - `review = 19`
  - `drop = 2`
- 这说明：
  - 作为 **query 收缩首版**，当前规则已经可用
  - 但这并**不改变**本节关于“完整边界确认仍然需要视觉层”的判断
- 也就是说：
  - `chartqa` 现在可以先做第一版 query routing filtering
  - 但如果要更稳地定义完整数据集边界，仍然应继续补 visual proxy / chart parsing

### 4.2 `docvqa`

本地状态：

- `docvqa:qa`
- `standardized / hf_saved`
- split：`test 5188 / train 39463 / validation 5349`

样本检查结果：

- 抽样：`test` split 前 `50` 条
- `query = 50/50`
- `answer = 50/50`
- `documents = 50/50`
- `doc_title = 50/50`
- `native.image.bytes = 50/50`
- `native.image.path = 50/50`
- `native.ocr_results = 50/50`
- 第一条样本 OCR 里有 `36` 条 line

原始文档是否齐全：

- **是**
- 图像本体在样本内
- OCR 也在样本内
- 不需要额外去外部目录找页图

当前能否处理：

- **边界确认：可以**
- **query 收缩：可以**

原因：

- 即使不跑视觉模型，`query + OCR + page metadata` 已经足够构造边界分析视图
- `document-centric / OCR-noisy QA` 的边界可以先从 query 和 OCR 噪声模式里观察出来

方案：

1. 边界确认阶段：
   - 构造 `text_for_analysis = query + OCR snippet + doc title + answer`
   - 先做词频、噪声词观察、抽样
   - 再做聚类确认主干边界
2. 边界定义建议：
   - `document-centric / OCR-noisy QA`
3. query 收缩阶段：
   - 保留 document/form/invoice/field-extraction 类正向组
   - 负向过滤纯开放域文本问句
4. 第二阶段 context-independence：
   - 补 `this page / this field / shown in the document` 这类 fail case
5. 额外工程修改：
   - 增加 OCR 噪声词清理
   - 避免 `source / https / n/a` 一类模板噪声污染

结论：

- `docvqa` **不需要额外视觉模型就可以进入当前主线**

补充更新（基于 2026-04-16 当天的首轮 spec 优化）：

- 当前已经补了一版 `docvqa` query routing spec，并做了失败样本修正
- 在 `100` 条样本上，当前结果约为：
  - `keep = 34`
  - `review = 16`
  - `drop = 50`
- 这版结果比初版更合理，已经能覆盖：
  - `heading`
  - `deadline`
  - `field / number`
  - `who is receiving`
  - `grant / award`
  - `page-local extraction`
- 同时会把偏 `scientific figure` 的问法压到 `drop`
- 当前判断：
  - **这已经是可继续扩大实验的首版**
  - 后续还可以继续微调，但不再属于“方法不可用”的状态

### 4.3 `scigraphqa`

本地状态：

- `scigraphqa:qa`
- `standardized / hf_saved`
- split：`train 295602`

样本检查结果：

- 抽样：`train` 前 `50` 条
- 顶层 `query = 0/50`
- 顶层 `answer = 0/50`
- `documents = 50/50`
- `doc_text = 50/50`
- `doc_title = 50/50`
- `abstract = 50/50`
- `caption = 50/50`
- `q_a_pairs = 50/50`
- `response = 50/50`
- `image_file = 50/50`
- `conversations = 50/50`
- 前 `50` 条样本里 `q_a_pairs` 长度范围：`1 - 6`

原始文档是否齐全：

- **语义字段齐**
- 但**图像文件没有作为独立 PNG/JPG 落盘在 artifact tree 中**
- 本地目录里主要是 `hf_saved` Arrow 文件，没有看到独立 figure 文件

这意味着：

- 语义代理是够的
- 但如果后面要回到原始 figure 本体，目前还缺显式落盘路径

当前能否处理：

- **边界确认：可以，但必须先改分析单元**
- **query 收缩：可以，但必须先把 `q_a_pairs` 展开成 QA 级记录**

原因：

- 现在它更像“论文图 + caption + 对话问答包”
- 如果直接拿顶层 unified 记录做 query 收缩，会因为没有稳定顶层 `query/answer` 而失真

方案：

1. 先把分析单元从“paper-level”改成“QA-pair level”
2. 边界确认阶段：
   - 构造 `text_for_analysis = question_from_q_a_pairs + caption + abstract + response`
   - 做代表词和聚类，确认是否形成稳定的 `scientific figure QA` 边界
3. query 收缩阶段：
   - 对展开后的 question 建 spec
   - 使用 figure/caption/plot/result 相关正向组
   - 负向排除纯 scientific text QA
4. 第二阶段 context-independence：
   - 补 `Figure 4 / this graph / the curve in the figure` 这类视觉局部引用
5. 额外工程修改：
   - 新增 `scigraphqa` 专用 exporter，不能继续只依赖 generic unified 顶层字段

结论：

- `scigraphqa` **不需要先上视觉模型**
- 但**必须先改分析单元和导出层**

### 4.4 `mrag_bench`

本地状态：

- `mrag_bench:qa_and_corpus`
- `raw / structured_snapshot / parquet`
- split：`data 1353`

样本检查结果：

- 抽样：`data` 前 `50` 条
- `query = 50/50`
- `answer = 50/50`
- `documents = 50/50`
- `doc_text = 50/50`
- `native.image = 50/50`
- `gt_images = 50/50`
- `retrieved_images = 50/50`
- `image_type = 50/50`
- `source = 50/50`
- `scenario = 50/50`
- 样本里 `image_type` 前几类：
   - `Animal 18`
   - `Car 14`
   - `Cats 4`
   - `Fruit 4`
   - `Building 3`
- 但 `documents[0].text` 很薄，前几条主要是：
   - `Imagenet`
   - `Web`

原始文档是否齐全：

- **是**
- 原始图像和候选图像都在样本字段里
- 不依赖额外目录引用

当前能否处理：

- **边界确认：可以**
- **query 收缩：可以**

原因：

- 这个数据集的关键边界信号更多来自：
   - `query`
   - `image_type`
   - `scenario`
   - `source`
- 不是来自当前 document text

方案：

1. 边界确认阶段：
   - 构造 `text_for_analysis = query + answer + image_type + scenario + source`
   - 不把 `documents[0].text` 当主证据
2. 边界定义建议：
   - `general visual retrieval / recognition`
3. query 收缩阶段：
   - 正向组围绕 `identify / locate / recognize / visual lookup`
   - 再叠加 `image_type` 语义辅助约束
4. 第二阶段 context-independence：
   - 大多 query 本身独立，但仍需排除 `in this image` 这类局部绑定问法
5. 额外工程修改：
   - 新增 `mrag_bench` 专用 exporter，不再把 `document_text='Imagenet/Web'` 当主分析文本

结论：

- `mrag_bench` **不需要额外视觉模型**
- 但**需要 metadata-aware 的分析视图**

### 4.5 `spiqa`

本地状态：

- `spiqa:dataset_repo`
- `raw / file_bundle / json`
- split：
  - `train_val 264609`
  - `test-A 666`
  - `test-B 0`
  - `test-C 0`

样本检查结果：

- 抽样：`test-A` 前 `50` 条、`train_val` 前 `50` 条
- 两个 split 里都稳定存在：
   - `query = 50/50`
   - `answer = 50/50`
   - `doc_text = 50/50`
   - `doc_title = 50/50`
   - `reference = 50/50`
   - `paper_id = 50/50`
   - `figure = 50/50`
   - `caption = 50/50`
   - `content_type = 50/50`
- `figure_type`：
   - `test-A = 50/50`
   - `train_val = 49/50`
- `test-A` 抽样中 `content_type` 分布：
   - `figure 29`
   - `table 21`
- `train_val` 抽样中 `content_type` 分布：
   - `figure 39`
   - `table 11`
- 另外，样本引用 `1611.04684v1-Table1-1.png` 已在本地图片 zip 中成功对上：
   - [SPIQA_testA_Images.zip](/home/cxu/mmrag2/data/raw/spiqa/dataset_repo/test-A/SPIQA_testA_Images.zip:1)

原始文档是否齐全：

- **`train_val` 与 `test-A` 基本齐**
- JSON 和图片 zip 都在
- 至少样本级引用可以在 zip 中对上
- `test-B/C` 当前 unified count 为 `0`，不建议纳入当前主线

当前能否处理：

- **边界确认：可以，但应先分层**
- **query 收缩：可以，但应按 `content_type` 或 figure family 做**

原因：

- SPIQA 内部混有 `figure / table / schematic / photo`
- 如果不分层，边界会混在一起

方案：

1. 先限定可用 split：
   - `train_val`
   - `test-A`
2. 边界确认阶段：
   - 先按 `content_type` 分层
   - 构造 `text_for_analysis = query + answer + caption + content_type + figure_type`
   - 必要时把 table 样本和 figure 样本分开确认边界
3. query 收缩阶段：
   - 分别为 `table-like` 与 `figure-like` 子集建 spec
   - 或者至少在 spec 中把两类 modality signal 区分开
4. 第二阶段 context-independence：
   - 补 `this figure / this table / according to the image above` 之类 fail case
5. 额外工程修改：
   - 增加 `content_type` 归一化
   - 处理 `figure_type` 中的大小写和格式噪声

结论：

- `spiqa` **不需要完整视觉模型**
- 但**必须先做 split 过滤和 content-type 分层**

### 4.6 `finragbench_v`

本地状态：

- `finragbench_v:dataset_repo`
- `raw / file_bundle / path`
- split：`queries 1394`
- 本地 bundle 文件存在：
   - [queries](/home/cxu/mmrag2/data/raw/finragbench_v/dataset_repo/queries:1)
   - [qrels](/home/cxu/mmrag2/data/raw/finragbench_v/dataset_repo/qrels:1)
   - [pdfs_for_QA](/home/cxu/mmrag2/data/raw/finragbench_v/dataset_repo/pdfs_for_QA:1)
   - [corpus](/home/cxu/mmrag2/data/raw/finragbench_v/dataset_repo/corpus:1)

样本检查结果：

- 抽样：`queries` 前 `50` 条
- `query = 50/50`
- `answer = 50/50`
- `documents = 50/50`
- `doc_title = 50/50`
- `category = 50/50`
- `from_pages = 50/50`
- `qrels = 50/50`
- `language = 50/50`
- `answer_type = 50/50`
- `qrel_has_corpus_id = 50/50`
- `archive_path = 50/50`
- `archive_member = 50/50`
- 抽样里类别几乎全是：
   - `Table-Numerical Calculation 49`
   - `Table-Multipage 1`

重要发现：

- 当前 unified 给出的 `archive_path` 指向的是 PDF tar：
  - [pdf_ch.tar.gz](/home/cxu/mmrag2/data/raw/finragbench_v/dataset_repo/pdfs_for_QA/pdf_ch.tar.gz:1)
- 但样本里的 `archive_member` 形态是：
  - `img/<corpus-id>.png`
- 对至少一个抽样样本，按这个成员名去 tar 中查找，**没有直接命中**

这意味着：

- bundle 级资源是齐的
- 但当前 unified 暴露的“页图引用”还不是一个能立即直接落到本地页图文件的稳定接口

原始文档是否齐全：

- **bundle 级看是齐的**
- 但**页级引用当前并不稳定可直接消费**

当前能否处理：

- **边界确认：可以，但应先走 metadata-first**
- **query 收缩：可以，但建议先补页级文本代理**

原因：

- query、category、from_pages、qrels 已经足够先做任务边界判断
- 但当前 document text 实际为空，不能把 unified 文档引用直接当正文证据

方案：

1. 边界确认阶段：
   - 第一版先用 `query + answer + category + from_pages + language`
   - 以任务类别边界为主，不以页图内容为主
2. 需要更稳的第二版时：
   - 对抽样页做 PDF text extraction / OCR
   - 构造 `page textual proxy`
3. query 收缩阶段：
   - 用 `category` 先把 table/chart/page-level 子区隔开
   - 针对 `Table-Numerical Calculation` 建 table-finance query spec
4. 第二阶段 context-independence：
   - 补 `this page / according to page 116 / the value in the report` 这类 fail case
5. 额外工程修改：
   - 修正或重建 `archive_member -> local page asset` 的映射
   - 不要把当前 unified 的 archive reference 直接当 document text 使用

结论：

- `finragbench_v` **当前不要求先上完整视觉模型**
- 但**必须把“bundle 完整”和“页级代理可用”区分开看**
- 第一版可以先做 metadata-first 边界确认；更稳的版本建议补 PDF/OCR 文本代理

### 4.7 `pdf_mvqa`

本地状态：

- `pdf_mvqa:repo`
- `repo_only / git_repo`

检查结果：

- 当前只有仓库，没有数据本体

结论：

- 当前无法做样本检查
- 当前无法进入边界确认或 query 收缩主线

## 5. 最终建议顺序

基于这轮样本检查，推荐顺序如下：

1. `docvqa`
   - 最完整、最适合做视觉 family 基线
2. `mrag_bench`
   - 可快速验证 image-type metadata 驱动的边界流程
3. `spiqa`
   - 可验证 content-type 分层方案
4. `scigraphqa`
   - 可验证 QA-level 展开方案
5. `finragbench_v`
   - 适合进入 metadata-first 边界确认，但要同步处理页级代理问题
6. `chartqa`
   - 在补完 chart textual proxy 后再进
7. `pdf_mvqa`

## 6. 一句话总结

这轮样本检查后的结论是：

- `docvqa`、`mrag_bench` 已经具备“不上视觉模型先做边界确认和 query 收缩”的条件
- `spiqa`、`scigraphqa`、`finragbench_v` 不是不能做，而是必须先补轻量代理或改分析单元
- `chartqa` 虽然原始图像是齐的，但当前没有稳定 chart 结构代理，因此在当前阶段仍然应视为**必须先补视觉解析层**
