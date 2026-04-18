# 临时文档：视觉模态数据集在“边界确定 + Query 收缩”阶段的可用性判断（2026-04-16）

## 1. 文档目的

这份文档只回答一个当前阶段的问题：

- 对于余下涉及视觉模态的数据集，
- 在**边界确定**和**query 收缩**这两个阶段，
- 我们原有的方法还能不能继续用？

这里**不讨论**：

- 最终检索执行
- 最终生成
- 是否需要给待评测系统提供视觉解析能力
- 是否需要为 benchmark 交付完整 OCR / chart parsing / page parsing 结果

这里只讨论：

1. 能不能先用现有的 query-routing / context-independence 主流程
2. 如果能，需要补哪些改动
3. 哪些数据集在当前阶段不需要引入视觉解析层
4. 哪些数据集如果不引入视觉模型，当前阶段的边界确定和 query 收缩就不稳

这里还需要明确一件事：

- 这份文档里的“边界确定”不是只指后面的 query 收缩判断
- 还包括**从原始完整数据集出发，先做第一轮聚类/观察/抽样，发现边界并确认边界**这一步

也就是说，当前应讨论的是完整三步链条：

1. 从完整数据集发现边界
2. 基于边界做 query-routing 收缩
3. 再做 query context-independence 收缩

## 2. 当前原有方法到底是什么

当前项目里的“原有方法”在这个问题下，实际上应理解为三段流程：

### 2.1 前置阶段：从完整数据集发现边界

这一步在前一版文档里漏掉了，但它其实是 query 收缩之前的前提。

目标是：

- 从原始完整数据集里先观察主干分布
- 通过抽样、词频、代表词、必要时 embedding 聚类，识别主要内容簇
- 再人工确认数据集边界

这一步的正式工作流已经在仓库里写过：

- [FIRST_PASS_BOUNDARY_GUIDE.md](/home/cxu/mmrag2/docs/FIRST_PASS_BOUNDARY_GUIDE.md)

这一阶段的输入不应只看 query，而通常要综合当前可用字段，例如：

- `query`
- `answer`
- `document`
- `caption`
- `OCR`
- `table/header/rows`
- `content_type`
- `category`
- `q_a_pairs`
- `response`
- 其他元数据

换句话说：

- query 收缩是建立在“边界已经先被大致看清楚”的基础上的
- 不是跳过完整数据集观察，直接拍 query spec

### 2.2 第一阶段：Query Routing Filter

核心特点：

- 只看 `query`
- 目标是收缩出更适合 routing evaluation 的 query 子集
- `keep` 的主证据必须来自 query 本身

对应文档：

- [QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_ROUTING_FILTER_METHOD_DELIVERY_V1_2026-04-11.md)

### 2.3 第二阶段：Query Context-Independence Filter

核心特点：

- 仍然只看 `query`
- 目标是筛掉“必须依赖当前 document / table / image / page 才成立”的问题

对应文档：

- [QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md](/home/cxu/mmrag2/docs/QUERY_CONTEXT_INDEPENDENT_FILTERING_PIPELINE_V1_2026-04-11.md)

### 2.4 这套方法原本是围绕文本主导数据设计的

因此它有两个隐含前提：

1. query 里本身能暴露足够强的路由信号
2. 即使不看原始 document，query 也能单独判断是否依赖局部上下文

视觉模态的问题就在于：

- 很多 query 的真正区分信号来自图、页、caption、OCR、图表结构
- 很多 query 是否独立成立，也取决于它是不是在引用本页、本图、本表的局部对象

所以这套方法**不是完全失效**，但也**不能原样照搬**。

## 3. 漏掉的关键点：完整数据集上的边界发现，不等于 query-only

如果只讨论 query-routing 和 context-independence，会很容易误以为：

- 视觉模态是否可用，只取决于 query 能不能单独判断

这其实不完整。

在当前项目里，边界工作至少包含两种不同判定对象：

### 3.1 完整数据集边界发现阶段

判定对象是：

- 完整样本集合
- 数据集内部的内容簇
- 不同类型记录之间的分布差异

这一阶段通常**不能只看 query**。

对视觉模态来说，往往还要看：

- `caption`
- `OCR`
- `content_type`
- `category`
- `q_a_pairs`
- `response`
- `page metadata`
- `table/header/rows`

### 3.2 query 收缩阶段

判定对象才是：

- `query`

因此，视觉模态能否纳入当前方法，应该先问两个问题：

1. 在完整数据集层面，我们能不能先看出边界？
2. 在 query 层面，我们能不能再做稳定收缩？

只有这两步都成立，当前方法才算“可继续用”。

## 4. 我们在这个阶段真正需要什么

在“边界确定 + query 收缩”阶段，我们并不一定需要完整视觉理解。

我们真正需要的是：

### 4.1 对边界确定来说

我们要判断：

- 这个数据集完整样本的主干内容在问什么、围绕什么证据类型
- 它和相邻数据集的边界是否清晰
- 当前可用字段是否足够暴露稳定的模态/任务信号
- 是否需要用聚类或抽样进一步确认边界

### 4.2 对 query 收缩来说

我们要判断：

- query 本身是否足够暴露目标路由去向
- query 是否脱离原始 document / image / page 后仍然成立

因此，在这个阶段，数据集能否“跑起来”的关键并不是有没有完整视觉模型，而是：

## 判断标准

**当前 query 加上已有可用字段，是否已经足够让我们先判断边界，再做 query 收缩。**

如果足够，就可以先跑。

如果不够，就要看：

- 能不能用轻量代理字段补上
- 还是必须引入视觉解析层

## 5. 总体结论

当前余下视觉相关数据集，不应一刀切。

应该分成三类：

### A. 不需要加入视觉解析层，就可以先跑

- `docvqa`
- `mrag_bench`
- `dochop_qa`
- `scidqa`
- `wikitablequestions`

### B. 不需要完整视觉模型，但需要轻量视觉代理层

- `spiqa`
- `finragbench_v`
- `scigraphqa`

### C. 当前如果不引入明显的视觉解析层，就不建议直接跑

- `chartqa`

### D. 当前还不能进入分析范围

- `pdf_mvqa`

原因不是方法问题，而是数据本体还未补齐。

## 6. 为什么有些可以直接用

这里的“可以直接用”不是指完全不改，而是指：

- 不需要额外引入 OCR / chart parser / VLM
- 在当前 unified 访问层和已有字段基础上，
- 已经足够做第一版完整数据集边界发现
- 也已经足够进入后续 query 收缩

### 5.1 `docvqa`

为什么可以跑：

1. `query` 本身就有比较稳定的 document QA / OCR / field extraction 风格
2. 当前样本中已经有 OCR 文本和页面元数据
3. 即使不做视觉模型，完整数据集层也已经能构造出稳定分析视图
4. query 层也能识别不少局部依赖问题

当前本地情况：

- 图像在样本内
- OCR 也在样本内
- unified 已经能访问 `ocr_results`

参考：

- [MULTIMODAL_DATASET_GUIDE_2026-04-02.md](/home/cxu/mmrag2/docs/MULTIMODAL_DATASET_GUIDE_2026-04-02.md:177)
- [PROJECT_PROGRESS_REPORT_2026-03-21.md](/home/cxu/mmrag2/docs/PROJECT_PROGRESS_REPORT_2026-03-21.md:374)

为什么不需要先上视觉模型：

- 这个阶段我们不需要真正“看懂图像”
- 只需要判断完整数据集是否存在稳定边界、以及 query 是否依赖本页局部指代
- OCR 文本和 query 已经足够暴露大量信号

当前需要的修改：

1. 增加 document-OCR 类的模态词组
2. 在 context-independence prompt 里补 page-local / form-local / OCR-local 依赖样例
3. 做 OCR 噪声词清理

补充更新（2026-04-16）：

- 以上修改已经落成首版实现，并完成一轮失败样本修正
- 当前 `docvqa` 的 query routing 小样本结果显示：
  - 在 `100` 条样本上，约为 `keep=34 / review=16 / drop=50`
- 这说明当前 `docvqa` 已经不只是“理论上可跑”，而是已经有一版可继续放大的收缩规则

### 5.2 `mrag_bench`

为什么可以跑：

1. 它虽然有图像，但 query 本身往往已经表现出视觉检索或识别意图
2. unified 当前已经能输出 query、answer 和基础 document 代理
3. 第一版完整数据集边界发现主要依赖 query 风格和任务意图，不一定需要图像内容完全展开

为什么当前阶段不一定要视觉模型：

- 我们要做的是 query 子集筛选，不是图像识别准确率评测
- 很多 query 会直接暴露“identify / recognize / image-centric retrieval”这类任务信号

当前需要的修改：

1. 增加 image-centric retrieval / recognition 类正向组
2. 把与纯文本开放域 QA 相混淆的 query 作为负向对照

### 5.3 `dochop_qa`

虽然 registry 带 `text + table`，但在当前阶段它其实更偏 scientific document QA。

为什么可以跑：

1. query 本身有稳定的 scientific synthesis / comparison / multi-document 风格
2. unified 当前已经能给出正文片段文本代理
3. 即使不显式解析表格，也足够先做边界判断

为什么不需要视觉解析：

- 当前这一步主要不是做 table-aware content recovery
- 也不是做跨图表实体对齐
- query 本身已经能暴露 scientific document QA 的边界

### 5.4 `scidqa`

为什么可以跑：

1. query 主要体现 scientific / technical / rebuttal / experiment 语义
2. 当前 unified 已经能给出 paper metadata 文本代理
3. 第一版边界分析已经可以围绕 query 和 scientific role 进行

为什么不需要视觉解析：

- 当前 query 收缩关注的是 query 是否足够指向这一赛道
- 不需要先恢复每一个表格内容

### 5.5 `wikitablequestions`

虽然它是表格模态，但在当前阶段其实属于“最容易处理”的一类。

为什么可以跑：

1. query 里有非常稳定的表格操作词
2. 表格本体已经是结构化 `header + rows`
3. unified 层给出的证据代理已经足够稳定

参考：

- [TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md](/home/cxu/mmrag2/docs/TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md:60)

为什么不需要视觉模型：

- 它不是图片里的表格
- 本地已经是结构化表格

## 7. 为什么有些不能直接用，但还不需要完整视觉模型

这一类的特点是：

- query 侧仍然有可用信号
- 数据里也有 caption、category、content_type、qrels、page reference 等辅助信息
- 但在完整数据集边界发现阶段，unified 还没有把视觉证据展开成稳定文本代理

因此：

- 不需要直接上完整 VLM
- 但至少要加一层轻量视觉代理构造

### 7.1 `spiqa`

为什么不能完全原样跑：

1. 数据内部混有 `figure / table / schematic / photo`
2. 如果在完整数据集层不先分层，边界会被混合模态干扰
3. 当前 unified 能读到 figure 元数据，但没有自动展开成统一稳定文本代理

为什么还不需要完整视觉模型：

- 当前已有 `figure.content_type`
- 当前已有 `caption`
- 当前已有 `question + answer`

这意味着只要做轻量代理，就足够支撑当前阶段的两步：

- 按 `content_type` 分层
- 优先用 `caption + question + answer`
- 必要时只对小样本做 OCR

参考：

- [MULTIMODAL_DATASET_GUIDE_2026-04-02.md](/home/cxu/mmrag2/docs/MULTIMODAL_DATASET_GUIDE_2026-04-02.md:260)
- [TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md](/home/cxu/mmrag2/docs/TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md:186)

所以结论：

- `spiqa` 不适合“零修改直接跑”
- 但不需要先引入完整视觉模型
- 需要的是 `caption/content_type` 驱动的轻量视觉代理层

### 7.2 `finragbench_v`

为什么不能完全原样跑：

1. 当前证据对象很多只是 archive member / page image 引用
2. 在完整数据集边界发现阶段，query 的真实区别往往依赖页内表格/图表类型
3. 如果只保留路径引用，边界分析会太弱

为什么还不一定要完整视觉模型：

- 当前已有 `category`
  - `Table-Numerical Calculation`
  - `Chart-Numerical Calculation`
  - `Table-Multipage`
- 当前已有 `qrels`
- 当前已有 `from_pages`

这意味着第一版完整数据集边界确定和 query 收缩可以先靠：

- `query`
- `category`
- `from_pages`
- page reference

必要时再对少量样本做 OCR / page parsing。

参考：

- [MULTIMODAL_DATASET_GUIDE_2026-04-02.md](/home/cxu/mmrag2/docs/MULTIMODAL_DATASET_GUIDE_2026-04-02.md:279)
- [TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md](/home/cxu/mmrag2/docs/TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md:211)

所以结论：

- `finragbench_v` 需要轻量预处理
- 但还不是“必须先上完整视觉模型”那一类

### 7.3 `scigraphqa`

为什么不能完全原样跑：

1. 当前 unified 顶层并不总有稳定的 `query/answer`
2. 它更像“图 + caption + 对话 QA 包”
3. 如果只走 generic unified，完整数据集边界分析对象会不稳定

为什么还不一定要完整视觉模型：

- 当前已有 `caption`
- 当前已有 `q_a_pairs`
- 当前已有 `response`
- 当前已有图像文件名与对话上下文

所以在当前阶段，更合理的做法是：

- 把 `caption + q_a_pairs + response` 作为轻量文本代理
- 先做“scientific figure QA”边界观察

参考：

- [MULTIMODAL_DATASET_GUIDE_2026-04-02.md](/home/cxu/mmrag2/docs/MULTIMODAL_DATASET_GUIDE_2026-04-02.md:218)
- [TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md](/home/cxu/mmrag2/docs/TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md:158)

所以结论：

- `scigraphqa` 现在不适合零修改直接跑
- 但还不要求先上视觉模型
- 需要先补一个 conversation/caption 代理导出层

## 8. 为什么有些一定要引入视觉模型

这一类的关键特征是：

- query 的区分信号强依赖视觉内容本身
- 当前已有结构里又没有足够稳定的文本代理
- 如果不做视觉解析，边界和 query 收缩都会建立在过弱甚至错误的证据上

### 8.1 `chartqa`

这是当前最典型的一类。

为什么现在不能只用原方法：

1. query 往往在问图表中的数值关系、柱高、趋势、比较
2. 当前 unified 暴露的主要是图像字节或图像引用
3. 没有稳定结构化 chart 文本代理

当前文档里已经有明确结论：

- `chartqa` 当前主要暴露的是图像字节，没有结构化表格
- 如果要做更稳的边界分析，建议先做 chart-to-table 或 OCR

参考：

- [TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md](/home/cxu/mmrag2/docs/TABLE_MODALITY_BOUNDARY_ANALYSIS_2026-04-11.md:133)

为什么这里不能只靠 query：

- 很多 query 形式本身很泛，例如：
  - `How many ...`
  - `Which is the highest ...`
  - `What is the value of ...`
- 这些问法既可能出现在表格，也可能出现在 chart，也可能出现在普通文本数值问答
- 如果没有 chart 结构代理：
  - 在完整数据集边界发现阶段，很难确认这个数据集内部的主干图表任务边界
  - 在 query 收缩阶段，query 层也很难稳定把它和其他数值/表格数据集分开

为什么这里需要视觉模型：

至少需要能恢复以下之一：

- chart title
- axis labels
- legend
- series names
- value pairs
- chart type

无论是通过：

- OCR + heuristic parser
- chart-to-table
- 还是更完整的视觉模型

本质上都已经属于“必须引入视觉解析层”。

所以结论：

- `chartqa` 是当前阶段最明确需要视觉模型的一类

补充更新（2026-04-16）：

- 当前已经接入了一个**可选的轻量视觉代理入口**
  - 默认模型：`openai/clip-vit-base-patch32`
- 同时也补了一版 `chartqa` 的 query routing spec
- 在 `100` 条样本上，当前 query routing 结果约为：
  - `keep = 79`
  - `review = 19`
  - `drop = 2`

因此需要明确区分两层结论：

1. 对 **query 收缩首版** 来说：
   - 当前已经可以跑
   - 而且结果基本可接受
2. 对 **完整数据集边界确认** 来说：
   - 仍然不能把当前 query-side cue 当成最终依据
   - 仍应继续补 chart visual proxy / chart parsing

## 9. 哪些当前还不能讨论“要不要视觉模型”

### 9.1 `pdf_mvqa`

当前问题不是方法适不适用，而是：

- 主数据还没补齐

因此当前不能严肃判断：

- 是不是需要视觉模型
- 需要什么级别的代理层

## 10. 从工程角度怎么划线

为了后续执行方便，当前建议把视觉数据集分成下面三种工程处理策略。

### 10.1 策略 A：直接进入当前主流程

适用：

- `docvqa`
- `mrag_bench`
- `dochop_qa`
- `scidqa`
- `wikitablequestions`

要求：

- 能直接做完整数据集边界发现
- 只需要补 spec 和 prompt
- 不需要新增视觉模型推理链路

### 10.2 策略 B：先做轻量代理，再进入当前主流程

适用：

- `spiqa`
- `finragbench_v`
- `scigraphqa`

要求：

- 先让完整数据集边界发现有稳定分析视图
- 新增 dataset-specific export 逻辑
- 构造 `caption / category / content_type / q_a_pairs / page metadata` 代理字段
- 不要求完整 VLM

### 10.3 策略 C：必须先有视觉解析层

适用：

- `chartqa`

要求：

- 否则完整数据集边界发现本身就不稳
- 先恢复图表文本代理或结构代理
- 再做边界确定和 query 收缩

## 11. 当前推荐执行顺序

为了减少不必要的工程分散，推荐顺序如下：

1. `docvqa`
   - 作为视觉 family 的基线
2. `finragbench_v`
   - 作为 PDF/page/table/chart 混合族的第一站
3. `spiqa`
   - 作为 scientific figure/table bundle 的第二站
4. `scigraphqa`
   - 作为 figure QA 代理化验证样本
5. `chartqa`
   - query 收缩首版已可跑；更稳的完整边界确认仍建议在补好 chart 解析后进入
6. `pdf_mvqa`

## 12. 一句话总结

在“完整数据集边界发现 + query 收缩”阶段，原有方法仍然可以作为主框架继续使用，但不能把所有视觉数据集都当成文本数据来处理。

当前应当这样理解：

- 有些视觉数据集，完整数据集层面的字段和 query 已经足够，**不需要视觉解析层就能先跑**
- 有些视觉数据集，现有信号还不够，但通过 `caption / category / content_type / q_a_pairs` 等轻量代理，**在边界发现和 query 收缩阶段都不需要完整视觉模型也能跑**
- 还有一类数据集，像 `chartqa`，如果不先恢复视觉结构信息，**连完整数据集边界发现本身都不稳，因此必须引入视觉解析层**
