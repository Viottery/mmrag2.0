# 数据集下载完整性与修复手册（2026-04-02）

## 1. 盘点依据

本次整理基于以下本地检查结果：

- `outputs/dataset_checks/sample_read_report.md`
- `outputs/dataset_checks/reference_content_report.md`
- `outputs/dataset_checks/repair_warning_report.json`
- `python3 scripts/mmrag_data.py audit --json` 的本地核查结果
- 各数据集 `README`、placeholder 文件和本地目录结构

截至 `2026-04-02`，当前仓库共核查 `34` 个 artifact：

- `ok`: `30`
- `skipped`: `4`
- completeness 分布：`raw 12 / standardized 14 / missing 1 / repo_only 4 / placeholder 3`

## 2. 总体结论

### 2.1 已完整且可直接使用

这部分数据已经具备可读取的主数据内容，且当前 unified access 可以正常打开：

- `barexam_qa`: `qa`, `passages`
- `bioasq`: `qa`, `corpus`
- `chartqa`: `qa`
- `dochop_qa`: `qa`
- `docvqa`: `qa`
- `housing_qa`: `questions`, `questions_aux`, `statutes`
- `lc_quad_2`: `qa`
- `mrag_bench`: `qa_and_corpus`
- `natural_questions`: `qa`
- `omnieval`: `qa`, `corpus`
- `open_australian_legal_qa`: `qa`, `corpus`
- `qald_9_plus`: `qa`
- `scidqa`: `qa`
- `scifact`: `corpus`, `claims`
- `scigraphqa`: `qa`
- `scirgen_geo`: `qa`
- `spiqa`: `dataset_repo`
- `finragbench_v`: `dataset_repo`
- `wikitablequestions`: `qa`

其中 `spiqa` 和 `finragbench_v` 虽然仍属于 raw bundle，但附件已经齐全，不再属于“缺图片/缺附属文件”的状态。

### 2.2 本地已有内容，但还没整理成统一 benchmark payload

这部分不属于“完全没数据”，但还没有完全进入当前统一化数据目录/标准访问流：

| 数据集 | 当前状态 | 结论 |
|---|---|---|
| `lexrag` | `repo_only`，但本地已有 `data/raw/lexrag/repo/data/dataset.json` 和 `data/raw/lexrag/repo/data/law_library.jsonl` | 数据基本在本地，问题是尚未注册成规范 artifact |
| `fintextqa` | 本地 repo 中有部分 PDF 和一个 Excel，但 placeholder 仍在 | 不是完整 benchmark payload，公开版缺 textbook 部分 |
| `legalbench_rag` | repo 在本地，但 benchmark/corpus 仍依赖外部下载 | 代码齐，数据未补齐 |
| `pdf_mvqa` | repo 在本地，但 README 指向外部 Google Drive 资源 | benchmark 主体数据未补齐 |

### 2.3 真正未备齐或上游还没锁定

| 数据集 | 缺失类型 | 当前问题 |
|---|---|---|
| `chemlit_qa` | `missing` | 只有 `upstream_placeholder`，没有任何本地上游数据 |
| `fintextqa` | `placeholder` | placeholder 明确说明完整数据受合规限制，需人工申请 |
| `legalbench_rag` | `placeholder` | placeholder 明确说明 benchmark/corpus 需人工下载并同意上游政策 |
| `pdf_mvqa` | `repo_only` | repo 存在，但 README 所需 `.pkl/.csv/图像/XML/PDF` 没有就位 |

## 3. 已确认“附件已补齐”的数据集

### 3.1 SPIQA

当前状态：

- 本地根目录：`data/raw/spiqa/dataset_repo`
- 修复报告：`outputs/dataset_checks/repair_warning_report.json`
- 已补齐文件：`train_val/SPIQA_train_val_Images.zip`
- 修复后 `missing_after_repair = []`

当前 bundle 结构已经完整，包含：

- `train_val/SPIQA_train.json`
- `train_val/SPIQA_val.json`
- `train_val/SPIQA_train_val_Images.zip`
- `test-A/SPIQA_testA.json`
- `test-A/SPIQA_testA_Images.zip`
- `test-B/SPIQA_testB.json`
- `test-B/SPIQA_testB_Images.zip`
- `test-C/SPIQA_testC.json`
- `test-C/SPIQA_testC_Images.zip`
- `SPIQA_train_val_test-A_extracted_paragraphs.zip`
- `SPIQA_train_val_test-A_raw_tex.zip`

注意：

- `test-B` 和 `test-C` 当前 unified count 为 `0`，这是当前数据内容本身的结构结果，不是图片 zip 缺失导致。
- 因此 SPIQA 现在的后续动作不是“补下载”，而是“如果需要更快访问，再做解压或标准化镜像”。

### 3.2 FinRAGBench-V

当前状态：

- 本地根目录：`data/raw/finragbench_v/dataset_repo`
- 已验证附件完整，无缺失项

当前 bundle 结构已经包含：

- `queries/queries_ch.json`
- `queries/queries_en.json`
- `qrels/qrels_ch.tsv`
- `qrels/qrels_en.tsv`
- `pdfs_for_QA/pdf_ch.tar.gz`
- `pdfs_for_QA/pdf_en.tar.gz`
- `corpus/ch/part_*`
- `corpus/en/part_*`
- `citation_labels/citation_labels.zip`

当前 unified 记录会把图像定位为 tar 包内成员，例如：

- `archive_path = data/raw/finragbench_v/dataset_repo/pdfs_for_QA/pdf_ch.tar.gz`
- `archive_member = img/...png`

所以它不是“附件缺失”，而是“采用 archive member 引用”。

## 4. 需要修复的数据集与详细处理流程

### 4.1 FinTextQA

当前判断：

- `data/raw/fintextqa/repo/README.md` 明确写明：`textbook part` 因合规和法律限制未开源。
- placeholder 也明确提示需要联系作者或用内部镜像替代。
- 当前本地虽有部分文件，但不是完整 benchmark。

建议修复流程：

1. 先保留现有 repo 内容，不要删除当前 `policy document/` 和 `manual-qa-regulation policy.xlsx`。
2. 通过 `data/raw/fintextqa/repo/README.md` 中给出的邮箱 `jchen524@connect.hkust-gz.edu.cn` 联系作者，确认是否能获取缺失的 textbook 部分。
3. 如果作者提供原始数据，优先把全部原始文件放到 `data/raw/fintextqa/` 下的新 artifact 目录中，而不是覆盖 placeholder。
4. 补一份 `_mmrag_metadata.json`，明确列出：
   - 原始文件清单
   - 许可/限制说明
   - 哪些样本来自 policy，哪些来自 textbook
5. 在 `configs/datasets.yaml` 中把 placeholder 替换为真实 artifact，或新增一个真实 artifact 名称，避免和占位目录混淆。
6. 如果目标是纳入统一访问层，再新增对应 converter，把 QA、证据文档和附件整理成当前 unified schema 能稳定消费的形式。
7. 最后重新跑 audit，确认 placeholder 不再是主入口。

当前阻塞点：

- 上游公开版并不完整，必须人工补数据或明确放弃 textbook 部分。

### 4.2 LegalBench-RAG

当前判断：

- `data/raw/legalbench_rag/repo/README.md` 提供了外部 Dropbox 下载链接。
- README 明确要求本地最终应出现 `./data/corpus` 和 `./data/benchmarks`。
- placeholder 也说明 benchmark 和 corpus 仍需人工下载并确认上游政策。

建议修复流程：

1. 打开 `data/raw/legalbench_rag/repo/README.md`，使用其中给出的 Dropbox 链接下载官方 benchmark/corpus。
2. 将下载结果按 README 预期放入：
   - `data/raw/legalbench_rag/repo/data/corpus`
   - `data/raw/legalbench_rag/repo/data/benchmarks`
3. 确认 `benchmarks` 目录下是 benchmark json，`corpus` 目录下是原始文本文件。
4. 如果下载包缺目录层级，先在本地重排目录，再运行本仓库 audit，保证 artifact 不再是 `repo_only`。
5. 若不直接下载，也可按 README 说明用 repo 内生成脚本重新生成 benchmark，但要先确认所有上游子数据集的许可限制。
6. 下载或生成完成后，再决定是：
   - 保持 raw file-bundle 访问
   - 还是新增 standardized export 进入 unified access

当前阻塞点：

- 需要人工执行一次外部数据下载或重建流程。

### 4.3 PDF-MVQA

当前判断：

- `data/raw/pdf_mvqa/repo/README.md` 提供的是外部 Google Drive 资源。
- 当前 repo 里没有 README 所要求的训练/验证 `.pkl`、QA `.csv`、图像文件夹、原始 XML/PDF。

建议修复流程：

1. 打开 `data/raw/pdf_mvqa/repo/README.md`，逐项整理外部资源链接。
2. 下载 README 中列出的几类文件：
   - 训练/验证样本 `.pkl`
   - QA 标注 `.csv`
   - 页面或裁切图像文件夹
   - 原始 XML
   - 原始 PDF
3. 保持 README 推荐的原始命名方式，先全部放在 `data/raw/pdf_mvqa/repo/` 下，不要先改名。
4. 下载完成后，补一份本地文件清单，确认每一类资源都至少有对应文件。
5. 在 `configs/datasets.yaml` 里新增真实数据 artifact，或者把 `repo` 从单纯 git repo 升级为可 audit 的数据 artifact。
6. 再决定是否需要做一个标准化转换，把页面图像、OCR/结构化信息和 QA 对齐成 unified record。

当前阻塞点：

- 需要从 README 外链手工取回 benchmark 主体资源。

### 4.4 ChemLit-QA

当前判断：

- 当前属于 `missing`
- 本地没有可用数据，只有占位状态

建议修复流程：

1. 先回到该数据集的论文、项目页或既有内部记录，确认唯一上游来源。
2. 把原始文件下载到 `data/raw/chemlit_qa/` 下的新 artifact 目录。
3. 在 `configs/datasets.yaml` 中为该 artifact 补齐：
   - `source_kind`
   - `loader`
   - `data_globs`
   - `notes`
4. 如果上游是压缩包或多文件集合，补 `_mmrag_metadata.json` 记录原始来源和校验方式。
5. 补齐后再跑 audit 和统一访问测试，确认它从 `missing` 变为 `raw` 或 `standardized`。

当前阻塞点：

- 需要先找到确切上游。

### 4.5 LexRAG

当前判断：

- 虽然 registry 里现在还是 `repo_only`，但本地已经有：
  - `data/raw/lexrag/repo/data/dataset.json`
  - `data/raw/lexrag/repo/data/law_library.jsonl`
- `law_library.jsonl` 本地行数为 `17228`

这说明 LexRAG 更像是“待接入”而不是“待下载”。

建议修复流程：

1. 保持当前 repo 目录不动。
2. 在 `configs/datasets.yaml` 中新增真实 artifact 描述，不再只把它当作 `repo`。
3. 把 `data/dataset.json` 识别为 QA/对话源，把 `data/law_library.jsonl` 识别为 corpus。
4. 给该数据集补 unified builder 或最小 file-bundle 访问逻辑。
5. 跑一次 sample read，确认它能从 `repo_only` 进入 `raw` 或 `standardized`。

当前阻塞点：

- 主要是工程接入工作，不是下载问题。

## 5. 建议的修复优先级

建议按下面顺序推进：

1. `lexrag`：本地数据已在，接入成本最低，收益最高。
2. `legalbench_rag`：路径和结构要求明确，补下载后很快能进入 raw 访问。
3. `pdf_mvqa`：外链资源明确，但下载量可能较大。
4. `fintextqa`：受许可限制，是否能补齐取决于作者回复。
5. `chemlit_qa`：先找上游。

## 6. 修复后统一验收建议

每补完一个数据集，建议至少做三步验收：

1. 运行 `python3 scripts/mmrag_data.py audit`
2. 确认对应 artifact 不再是 `missing / placeholder / repo_only`
3. 用 `from mmrag.data import open_unified` 打开目标 artifact，至少抽一条记录验证 query、documents、answer 是否可读
