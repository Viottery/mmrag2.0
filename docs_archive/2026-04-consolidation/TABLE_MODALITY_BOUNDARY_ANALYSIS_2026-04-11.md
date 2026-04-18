# 表格相关数据集边界分析可行性评估（2026-04-11）

## 1. 范围

本次只看当前 registry 中带 `table` 模态、且本地至少能读取样本的数据集。

纳入检查的数据集：

- `wikitablequestions`
- `scidqa`
- `dochop_qa`
- `chartqa`
- `scigraphqa`
- `spiqa`
- `finragbench_v`

说明：

- `pdf_mvqa` 目前仍是 `repo_only`，不纳入可执行分析。

## 2. 总结结论

可以做边界分析，但不能一刀切。

当前应分成三类：

### A. 现在就可以做

- `wikitablequestions`
- `dochop_qa`
- `scidqa`

原因：

- 它们当前 unified 入口已经能给出稳定文本或结构化表格代理
- 即使不做视觉解析，也能先做“第一版边界观察”

### B. 可以做，但建议先做轻量预处理

- `spiqa`
- `finragbench_v`

原因：

- 样本里已经能看到表格相关标记、caption、category 或 archive reference
- 但真正的表格内容还没有被展开成稳定文本代理

### C. 不建议现在直接按 table 边界分析

- `chartqa`
- `scigraphqa`

原因：

- `chartqa` 当前主要暴露的是图像字节，没有结构化表格
- `scigraphqa` 当前更像“图 + caption + 对话 QA 包”，没有统一暴露表格主体

## 3. 具体抽样观察

### 3.1 `wikitablequestions`

样本观察：

- `native.table` 在前 `200` 条样本中出现 `200/200`
- `documents[0].metadata` 中 `header + rows` 出现 `200/200`

代表样本：

- 问题：`which country had the most cyclists finish within the top 10?`
- 答案：`Italy`
- 表格头：`Rank / Cyclist / Team / Time / UCI ProTour Points`

判断：

- 这是最适合直接做表格边界分析的 dataset
- 表格已经是干净的 `header + rows` 结构

建议预处理：

1. 保留列名顺序
2. 行按 TSV 或 `header: value` 形式展平
3. 限制最大行数，避免超长表主导 embedding

### 3.2 `scidqa`

样本观察：

- 当前前 `200` 条样本中没有显式 `native.table`
- 当前 unified 暴露的主要是：
  - `query`
  - `answer`
  - paper metadata 文本

代表样本：

- 问题：`What is the focus of this work?`
- 文档代理：`Venue / Year / Decision / RID / PID / Version`

判断：

- 它可以做边界分析
- 但目前更像“文本化 scientific QA”，不是“显式表格 QA”
- 如果现在直接做，边界会更多反映论文主题与问答类型，而不是表格结构本身

建议预处理：

1. 先用当前文本代理做第一版边界观察
2. 后续如果想做 table-aware 边界，需要在 converter 中把表格证据显式抽出来

### 3.3 `dochop_qa`

样本观察：

- 当前前 `200` 条样本也没有显式 `native.table`
- 但 unified 给出的 `documents` 已经是上下文片段文本
- metadata 中有 `section / subsection / type / Raw content`

代表样本：

- 问题是多跳科学文档推理问句
- 文档是正文片段，不是裸表格

判断：

- 现在可以做边界分析
- 但它更像“多跳 scientific document QA”，不是纯 table benchmark

建议预处理：

1. 用当前 `context_list` 文本化内容先做边界分析
2. 若后续要分辨“表格证据”与“正文证据”，可额外利用 metadata 中的 `type`

### 3.4 `chartqa`

样本观察：

- 前 `200` 条样本中 `native_image = 200`
- 没有显式 `native.table`
- 当前 unified 的 document 只是图像字节引用

代表样本：

- 问题：`How many food item is shown in the bar graph?`
- 答案：`14`
- 但没有结构化表格可直接拿来做文本边界

判断：

- 可以做“任务边界”分析
- 但不能直接做“表格语义边界”分析

建议预处理：

1. 先做 chart-to-table 或 OCR
2. 提取 chart title、axis labels、legend、series、value pairs
3. 再把图表转成稳定文本代理后做边界分析

### 3.5 `scigraphqa`

样本观察：

- 前 `200` 条样本中 `native_q_a_pairs = 200`
- 当前首层暴露的是：
  - abstract
  - caption
  - conversations
  - q_a_pairs
  - response
- 没有显式结构化 table

代表样本：

- 样本围绕图和图注做问答
- 更像 scientific graph reasoning

判断：

- 现在可以做“图文问答边界”分析
- 不适合作为 table-first dataset 直接处理

建议预处理：

1. 先按 `caption + q_a_pairs + response` 做图表任务边界分析
2. 如果要进一步区分表格/曲线图/柱状图，需增加 figure type 分类

### 3.6 `spiqa`

样本观察：

- 在前 `200` 条样本中：
  - `figure.content_type = figure`：`126`
  - `figure.content_type = table`：`74`
- 同时存在 `figure_type = plot / schematic / table / photograph(s) / other`

代表样本：

- `Table 4: Evaluation results on response selection`
- 表明该数据集内部混有表格、图、示意图、照片

判断：

- 可以做边界分析
- 但需要先决定“边界对象”是整个 SPIQA 还是其中表格子样本

建议预处理：

1. 先按 `figure.content_type` 分层
2. 表格样本优先使用 `caption + question + answer`
3. 若后续要更精细，再对 table image 做 OCR 或结构恢复

### 3.7 `finragbench_v`

样本观察：

- 前 `200` 条样本都通过 archive member 引用页面图像
- 前 `200` 条样本里：
  - `category: Table-Numerical Calculation`：`185`
  - `category: Chart-Numerical Calculation`：`11`
  - `category: Table-Multipage`：`4`

代表样本：

- 问题多数是年报中的数值计算问题
- 当前证据对象是 tar 包里的页面图像，不是结构化表格

判断：

- 非常适合做“任务边界”分析
- 目前也能做“表格任务边界”的第一版观察
- 但如果要做更精细的表格内容边界，需要先恢复页面中的表格文本/单元格结构

建议预处理：

1. 先直接利用 `category`
   - `Table-Numerical Calculation`
   - `Chart-Numerical Calculation`
   - `Table-Multipage`
2. 对表格类样本抽样做 OCR / page parsing
3. 把 `query + answer + category + page OCR/table text` 拼成边界分析输入

## 4. 对“要不要先做表格预处理”的直接回答

### 不需要先做复杂预处理，就能开始第一版边界分析

- `wikitablequestions`
- `dochop_qa`
- `scidqa`

### 建议先做轻量预处理，再做更稳

- `spiqa`
- `finragbench_v`

这里的轻量预处理主要是：

- 利用已有 `caption / content_type / category`
- 把表格样本与非表格样本先分开
- 必要时对少量样本做 OCR 或表格文本恢复

### 需要先做明显的模态转换

- `chartqa`
- `scigraphqa`

因为当前并没有直接可用的结构化 table 代理。

## 5. 推荐的推进顺序

建议按下面顺序推进：

1. `wikitablequestions`
2. `dochop_qa`
3. `scidqa`
4. `finragbench_v`
5. `spiqa`
6. `chartqa`
7. `scigraphqa`

原因：

- 前三者今天就能开始做
- 中间两者只差轻量预处理
- 最后两者本质上更像图表/视觉任务，需要额外模态转换
