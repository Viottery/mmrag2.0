# 面向真实文档环境的多模态 / 模块化 RAG 评测集：相关工作、研究空白与创新点分析

---

# 1. 引言

近年来，Retrieval-Augmented Generation（RAG）逐渐从“文本增强生成”发展为一种面向真实知识环境的系统范式。

随着大模型能力提升，研究重点已经不再只是：

- 能否检索到正确文本
- 能否生成正确答案

而是逐步转向：

- 如何在复杂、多来源、多模态环境中组织知识
- 如何在多个候选知识源之间进行 routing
- 如何在真实文档环境中进行系统级评测
- 如何分析模型在不同信息世界中的行为差异

因此，RAG benchmark 本身也正在经历明显演化：

| 阶段 | 特征 |
|---|---|
| 第一阶段 | 文本检索与开放域 QA |
| 第二阶段 | 多跳、多文档推理 |
| 第三阶段 | 多模态 / 文档型 RAG |
| 当前趋势 | 多来源、多模块、routing-aware 的系统级评测 |

本工作（暂称 mmRAG2.0）正处于第四阶段语境下：

> 面向真实世界复杂文档环境，构建一个支持 routing → retrieval → generation 分层评测的多模态、多领域 RAG benchmark。

其核心特点在于：

- 不再以任务形式组织 benchmark
- 而是以“内容语义边界（content space）”组织 benchmark
- 将 routing 显式提升为可评测能力
- 强调真实世界中的多来源、多结构与异构知识分布

---

# 2. RAG Benchmark 的研究发展脉络

---

# 2.1 第一阶段：文本型开放域 RAG Benchmark

这一阶段的 benchmark 主要围绕：

- 开放域问答
- 信息检索
- 知识密集型 NLP

核心目标是：

> 测试模型是否能从大规模文本知识库中找到正确证据。

---

## 2.1.1 DPR（Dense Passage Retrieval）

### 特点

- Facebook 提出的 dense retrieval benchmark 与方法
- 使用 Wikipedia passage
- 强调双塔向量检索

### 贡献

- 奠定现代 dense retrieval 基础
- 推动 RAG 系统从 BM25 转向 embedding retrieval

### 局限

- 完全单模态（文本）
- 不涉及复杂知识源
- 不存在 routing 问题

---

## 2.1.2 Natural Questions（NQ）

### 特点

- Google 提出的开放域 QA benchmark
- 基于 Wikipedia
- 用户真实搜索 query

### 贡献

- 强调真实 query 分布
- 成为开放域 QA 标准 benchmark

### 局限

- 只有自然语言文本
- 无法区分不同知识形态
- 不支持系统级 routing 分析

---

## 2.1.3 TriviaQA / WebQuestions / SQuAD-open

### 共同特点

- 面向开放域 QA
- 基于文本 passage retrieval
- 测试 retrieval + reading comprehension

### 局限

问题类型仍然统一：

- 文本阅读
- 文本证据定位
- 文本生成

不存在：

- 表格
- 图像
- 图谱
- PDF layout
- 多结构知识源

---

# 2.2 第二阶段：多跳与复杂推理 Benchmark

这一阶段研究重点从：

“能否找到答案”

转向：

“能否组合多个证据”。

---

## 2.2.1 HotpotQA

### 特点

- 多跳 QA benchmark
- 需要跨 Wikipedia 页面组合证据
- 支持 supporting facts annotation

### 贡献

- 将 multi-hop reasoning 引入开放域 QA
- 强调 evidence chain

### 局限

虽然是 multi-hop：

但所有知识仍然来自：

- 自然语言文本

因此：

- 多跳 ≠ 多内容世界
- 仍然不是 routing benchmark

---

## 2.2.2 MuSiQue

### 特点

- 可控 multi-hop benchmark
- 通过 single-hop QA 组合生成复杂问题

### 贡献

- 更严格控制 reasoning complexity
- 避免 shortcut reasoning

### 局限

依然只研究：

- 文本中的 reasoning depth

不研究：

- 内容类型选择
- 模态路由
- 知识结构 routing

---

## 2.2.3 这一阶段的总体局限

虽然 multi-hop benchmark 提高了 reasoning 难度：

但 benchmark 的核心组织方式仍然是：

- hop 数量
- reasoning complexity
- QA 类型

而不是：

> 问题本质属于哪种信息世界。

---

# 2.3 第三阶段：多模态与真实文档环境 Benchmark

随着多模态 LLM 与 document AI 的发展，RAG benchmark 开始进入：

- PDF
- 图像
- 图表
- layout
- 多模态文档

环境。

这一阶段是当前最相关的工作群。

---

# 3. 多模态 / 文档型 RAG Benchmark 相关工作

---

# 3.1 MultiModalQA（ICLR 2021）

## 核心思想

同时使用：

- 文本
- 表格
- 图像

回答复杂问题。

---

## 贡献

是最早系统研究：

> cross-modal QA

的重要 benchmark 之一。

其核心贡献包括：

- 引入 text/table/image 联合 QA
- 强调跨模态 reasoning
- 推动 multimodal retrieval 研究

---

## 局限

其核心目标是：

> 一个问题跨多个模态。

而不是：

> 一个问题属于哪个内容世界。

因此：

- 不适合 routing evaluation
- query 天然混杂
- 无法分析“选错内容池”问题

这与 mmRAG2.0 的设计理念是正交的。

---

# 3.2 HybridQA

## 特点

- Wikipedia table + linked passages
- 问题需要结合表格与文本

---

## 贡献

推动：

- table-text hybrid reasoning
- retrieval over heterogeneous evidence

---

## 局限

问题依然天然混合：

- table
- text

因此无法作为：

- content routing benchmark

使用。

---

# 3.3 OTT-QA

## 特点

- Open Table-and-Text QA
- 开放域环境下的表格 + 文本检索

### 贡献

强调：

- retrieval over tables
- linked evidence reasoning

---

## 局限

仍然是：

- “混合证据” benchmark

而不是：

- “内容世界划分” benchmark

---

# 3.4 DocVQA 系列

## 包括

- DocVQA
- InfographicVQA
- ChartQA
- OCR-VQA
- TextVQA

---

## 特点

面向：

- 文档图像
- OCR
- layout
- 图表
- infographic

等视觉文档。

---

## 贡献

推动：

- document understanding
- layout-aware QA
- chart reasoning
- OCR-based retrieval

---

## 局限

这些 benchmark：

- 只覆盖单一信息载体
- 不是真实 heterogeneous environment
- 不涉及 routing
- 不涉及跨来源知识选择

---

# 3.5 ChartQA

## 特点

- 图表问答 benchmark
- 包括 bar / line / pie 等 chart

---

## 贡献

推动：

- chart reasoning
- visual numerical QA

---

## 局限

依然是：

- chart-only benchmark

因此：

- 不涉及 content routing
- 不涉及复杂文档环境

---

# 3.6 MRAG-Bench（ICLR 2025）

## 核心思想

研究：

> 什么情况下视觉知识比文本知识更重要。

---

## 特点

- 多场景视觉知识 benchmark
- 16k+ image
- 多领域 visual retrieval
- 面向 LVLM + RAG

---

## 贡献

是当前最重要的：

- vision-centric MRAG benchmark

之一。

强调：

- visual knowledge augmentation
- multimodal retrieval usefulness

---

## 局限

虽然强调：

- visual retrieval

但 benchmark 的组织方式仍然是：

- task/scenario-oriented

而不是：

- content-boundary-oriented

此外：

- 不强调 routing correctness
- 不支持系统级 routing analysis

---

# 3.7 REAL-MM-RAG（ACL 2025）

## 核心思想

强调：

> 真实世界 multimodal retrieval 的困难。

---

## 贡献

提出真实世界 retrieval benchmark 应具备：

- heterogeneous documents
- hard retrieval setup
- realistic queries
- robust evaluation

尤其强调：

- table-dense documents
- retrieval robustness
- query rephrasing

---

## 重要性

这是与 mmRAG2.0 最接近的工作之一。

因为其关注点已经开始从：

- QA correctness

转向：

- retrieval behavior under realistic environments

---

## 局限

但其主要焦点仍然是：

- retrieval robustness

而不是：

- routing between content worlds

此外：

- benchmark 内部仍缺乏明确的 content boundary definition

---

# 3.8 MMDocRAG（2025）

## 特点

面向：

- PDF
- 多模态文档
- quote selection
- multimodal evidence attribution

---

## 贡献

强调：

- multimodal evidence grounding
- citation-aware generation
- document-level QA

---

## 局限

其 benchmark 主要仍然围绕：

- 单一 document environment

并未系统研究：

- cross-domain routing
- content-type selection
- routing labels

---

# 3.9 Open RAG Benchmark（2025）

## 特点

- 基于 arXiv PDF
- 强调 PDF 原生信息
- 图表 / 图片 / layout 与文本并存

---

## 贡献

推动：

- PDF-native RAG evaluation
- document-grounded generation

---

## 局限

其重点是：

- 单一媒介（科研 PDF）

而非：

- heterogeneous content routing

---

# 3.10 VDocRAG（CVPR 2025）

## 特点

- visual-rich document RAG
- PDF / PPTX retrieval
- unified multimodal document representation

---

## 贡献

强调：

- visual document retrieval
- multimodal indexing
- document representation learning

---

## 局限

本质上仍然偏：

- retrieval framework

而不是：

- benchmark structure design

---

# 3.11 MAVIS（AAAI 2026）

## 特点

- multimodal source attribution
- long-form visual QA
- evidence grounding

---

## 贡献

推动：

- multimodal citation-aware generation
- fine-grained evidence attribution

---

## 局限

其重点在：

- source attribution
- evidence citation

而不是：

- routing between heterogeneous content worlds

---

# 3.12 M4-RAG（2025）

## 特点

- multilingual
- multicultural
- multimodal
- large-scale retrieval benchmark

---

## 贡献

是当前规模最大的 multimodal RAG benchmark 之一。

强调：

- realistic retrieval distribution
- multilingual knowledge retrieval
- multimodal augmentation

---

## 局限

其重点在：

- retrieval scaling
- multilingual robustness

并不强调：

- interpretable routing
- content boundary organization

---

# 4. Routing Benchmark 相关工作

Routing 是近两年增长最快的方向之一。

但现有 routing benchmark 的“routing”含义：

通常是：

- 选哪个模型
- 是否调用检索

而不是：

- 选哪个知识世界

---

# 4.1 Self-Routing RAG（SR-RAG）

## 核心思想

让模型决定：

- 使用参数知识
- 还是使用外部 retrieval

---

## 贡献

提出：

- source selection accuracy

作为可评测指标。

这说明：

> routing 本身是可度量能力。

---

## 局限

其 routing 粒度只有：

- retrieve / not retrieve

并不存在：

- 多内容世界 routing
- 多知识池 routing
- 多模态 routing

---

# 4.2 UniversalRAG

## 核心思想

不同模态维护不同 retrieval corpus。

模型动态决定：

- 去文本
- 去图像
- 去其他模态

---

## 贡献

是当前最接近：

- modality-aware routing

的工作之一。

---

## 局限

其重点在：

- retrieval framework
- retrieval architecture

而不是：

- benchmark structure
- routing evaluation protocol

---

# 4.3 RouterEval / LLMRouterBench

## 特点

面向：

- model routing
- multi-LLM selection

---

## 贡献

证明：

- routing 已经形成独立研究方向

---

## 局限

其 routing 对象是：

- model pool

而不是：

- knowledge world
- content space
- retrieval corpus

因此与本工作只有部分相关。

---

# 5. 当前研究的核心空白（Research Gap）

综合以上工作，可以发现：

---

# 5.1 现有 benchmark 主要按任务组织

包括：

- QA 类型
- reasoning complexity
- modality combination
- application scenario

但很少按：

> “问题在问什么信息”

组织 benchmark。

---

# 5.2 多模态 benchmark 多强调“融合”，不强调“区分”

现有多模态 benchmark 的主流逻辑是：

- 一个问题需要多个模态联合回答

但真实系统中的关键问题往往是：

> “这个问题到底应该去哪个内容世界找？”

这一点长期缺乏 benchmark 支撑。

---

# 5.3 Routing 缺乏显式 benchmark

当前 routing 大多：

- 是系统内部机制
- 是工程优化策略

但 benchmark 本身并未提供：

- routing label
- routing correctness
- routing evaluation protocol

因此：

- routing 很难被独立分析
- 不同系统难以公平比较

---

# 5.4 现有 benchmark 错误不可归因

当前 benchmark 中：

模型答错后，很难判断：

- 是 routing 错
- retrieval 错
- generation 错

因此：

- benchmark 缺乏系统诊断能力

---

# 6. mmRAG2.0 的核心设计思想

---

# 6.1 内容语义边界（Content Space）优先

本工作最核心的思想：

> benchmark 不按任务组织，而按内容世界组织。

例如：

| 内容世界 | 典型问题 |
|---|---|
| Text | 需要阅读解释性文本 |
| Table | 需要比较或计算数值 |
| Image | 不看图无法回答 |
| Graph | 多关系与约束查询 |
| Legal | 法律条文与案例 |
| Finance | 财报与金融事件 |
| Scientific PDF | 科研图表与论文内容 |

---

# 6.2 Routing 显式化

每个 query：

- 都对应一个“正确内容池”
- 都具有稳定的内容归属

因此 benchmark 天然支持：

- routing accuracy
- routing confusion matrix
- routing-aware retrieval evaluation

---

# 6.3 强混杂问题剔除

与现有 benchmark 不同：

本工作强调：

- query 不应天然跨多个内容世界

因此：

- 无法清晰归属的问题直接剔除
- 只保留 content-boundary clear 的 query

这一点是本工作与 MultiModalQA / HybridQA 等 benchmark 的根本区别。

---

# 6.4 Routing → Retrieval → Generation 的分层评测

由于 benchmark 的结构清晰：

因此系统错误可以被分解为：

## 第一层：routing error

模型是否去了正确知识世界。

## 第二层：retrieval error

在正确知识池中是否找到正确证据。

## 第三层：generation error

是否正确使用 retrieved evidence。

---

# 7. 创新点总结（Contribution Summary）

---

# 创新点 1

## 提出基于“内容语义边界”的 RAG benchmark 组织方式

不同于：

- task-oriented benchmark
- reasoning-oriented benchmark
- modality-combination benchmark

本工作：

- 以 content space 作为 benchmark 第一组织原则。

---

# 创新点 2

## 首次将 routing 作为 benchmark 内生变量显式评测

通过：

- 明确内容边界
- query-content alignment
- content-specific sub-pool

使 routing：

- 可标注
- 可量化
- 可分析

---

# 创新点 3

## 构建真实世界 heterogeneous document environment

统一覆盖：

- Wikipedia
- Tables
- Images
- Graphs
- PDFs
- Legal
- Finance
- Scientific Documents
- Visual Documents

形成：

- 多来源
- 多结构
- 多领域
- 多模态

的统一 RAG evaluation environment。

---

# 创新点 4

## 支持 routing → retrieval → generation 的系统级诊断

使 benchmark 不只是：

- accuracy leaderboard

而是：

- system behavior analysis benchmark

---

# 创新点 5

## 构建“可解释”的 benchmark 结构

通过：

- content-boundary filtering
- strong-overlap removal
- weak-overlap control

使 benchmark：

- 更适合系统分析
- 更适合 routing research
- 更适合 modular RAG evaluation

---

# 8. 与已有 mmRAG 工作的关系

既有 mmRAG 工作：

- 重点在于：
  - 多模态 retrieval augmentation 是否有效

而当前工作进一步研究：

> 在真实复杂环境中，
> 系统是否知道“该去哪找答案”。

因此：

本工作可视为：

- 面向 router-aware RAG 的 benchmark extension
- 面向 modular RAG system 的 evaluation framework
- 面向 heterogeneous knowledge environment 的 system-level benchmark

---

# 9. 总结

当前 RAG benchmark 正在从：

- 文本 QA
- 多跳推理
- 多模态 document QA

逐步演化为：

> 面向真实世界 heterogeneous knowledge environment 的系统级评测。

但现有 benchmark 仍然普遍缺少：

- 明确 content boundary
- routing-aware evaluation
- interpretable benchmark structure
- routing/retrieval/generation disentanglement

本工作提出：

- 以内容语义边界组织 benchmark
- 显式构建 routing label
- 在多模态、多领域、多来源环境中进行系统级评测

从而推动：

- modular RAG
- router-aware RAG
- heterogeneous retrieval systems

的进一步研究。
