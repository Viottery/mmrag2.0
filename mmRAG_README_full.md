# mmRAG2.0 Benchmark

## 一、项目概述

mmRAG2.0 的目标是构建一个**贴近真实知识环境的RAG评测基准**，覆盖：

- 多领域（科学 / 金融 / 法律 / 开放域）
- 多模态（文本 / 表格 / 图像 / 图谱 / PDF）
- 多信息结构（单文档 / 多文档 / 结构化 / 非结构化）

核心评测对象：

> **RAG系统在“路由（Router）+ 检索（Retriever）+ 生成（Generator）”三个阶段的整体能力**

---

## 二、为什么要做这个项目

### 2.1 现有RAG评测的问题

当前主流RAG benchmark存在以下缺陷：

1. **任务导向而非内容导向**
   - 按“multi-hop / reasoning / QA类型”划分
   - 忽略真实知识来源差异

2. **语义空间混杂**
   - 一个问题可以来自多个数据源
   - 无法评估“选对数据源”的能力

3. **缺乏多模态统一评测框架**
   - 图像 / 表格 / 文本割裂评测
   - 不符合真实RAG系统输入分布

---

### 2.2 本项目的核心创新

> **提出 Content-Boundary-Driven RAG Benchmark**

核心思想：

- 数据集 = 语义空间
- Query 必须可定位
- 模态与内容强绑定

---

## 三、核心设计原则

### 3.1 内容优先（最关键）

不按以下划分：

- ❌ 推理能力
- ❌ 问题形式

只看：

> ✅ 问题“在问什么内容”

---

### 3.2 Query驱动边界

- 不拆数据集
- 不重构数据
- 仅筛选问题

---

### 3.3 语义纯度约束

- 可接受：弱重叠（1–2个候选数据集）
- 不可接受：强混杂（跨多个领域）

---

## 四、数据集整体结构

---

# Part I：Wiki-based（对照组）

> 用于构建“语义纯净环境” fileciteturn1file1

---

## 4.1 Text（长文本）

- Natural Questions（筛选）

特点：

- 描述性知识
- 背景信息
- 概念解释

---

## 4.2 Table（表格）

- WikiTableQuestions

特点：

- 数值计算
- 比较排序
- 条件筛选

---

## 4.3 Image（图像）

- Wikipedia Image QA（筛选）

特点：

- 必须依赖视觉信息

---

## 4.4 Graph（图谱）

- LC-QuAD 2.0
- QALD

特点：

- 多跳关系
- 逻辑约束

---

## ✅ Wiki总结

| 类型 | 本质 |
|------|------|
| Text | 语言理解 |
| Table | 数值结构 |
| Image | 视觉 |
| Graph | 关系 |

---

# Part II：真实世界数据集

> 模拟真实复杂知识环境 fileciteturn1file0

---

## 5. Science / Biomedical

- BioASQ
- ChemLit-QA
- SciFact
- ScIRGen
- SciDQA

核心：

- 学科知识强依赖
- 语义边界需严格控制

---

## 6. Finance

- FinTextQA
- OmniEval
- FinRAGBench-V

特点：

- 单文档 vs 多文档
- 图表 vs 文本

---

## 7. Legal（最稳定）

- Open Australian Legal QA
- LexRAG
- LegalBench-RAG
- Bar Exam QA
- HousingQA

特点：

- 天然语义分区
- 边界清晰

---

## 8. PDF / 多模态

- SPIQA
- PDF-MVQA
- SciGraphQA
- ChartQA
- DocVQA
- DocHop-QA
- MRAG-Bench

特点：

- 按信息载体划分
- 几乎正交

---

## 五、数据构建流程（核心工程）

---

### Step 1：数据获取

```
data/raw/
```

---

### Step 2：Query筛选（最关键）

规则：

- 3秒可定位数据集
- 不跨领域
- 模态明确

---

### Step 3：标注

```json
{
  "query": "...",
  "dataset": "...",
  "modality": "...",
  "domain": "...",
  "hop": "...",
  "doc_type": "..."
}
```

---

### Step 4：构建评测集

目标规模：

> ~10,000 queries

---

## 六、RAG评测框架

---

### Pipeline

```
Query → Router → Retriever → Generator → Answer
```

---

### 6.1 Router评测

- 是否选对数据源
- 是否选对模态

---

### 6.2 Retriever评测

- Recall@k
- MRR

---

### 6.3 Generator评测

- EM / F1
- LLM Judge

---

## 七、代码结构（建议实现）

```
mmRAG-benchmark/
├── data/
├── src/
├── scripts/
├── configs/
├── outputs/
└── README.md
```

---

## 八、实验问题（论文核心）

1. RAG是否具备内容感知能力？
2. 模态差异如何影响性能？
3. 多文档 vs 单文档差异？
4. Wiki vs 真实世界差异？

---

## 九、开发计划

### Phase 1
- 搭建框架
- 下载数据

### Phase 2
- Query筛选

### Phase 3
- Retriever baseline

### Phase 4
- Router

### Phase 5
- 完整评测

---

## 十、关键风险

1. Query质量不足
2. 数据边界混乱
3. 多模态未真正利用

---

## 十一、总结

本项目的本质是：

> **定义一种新的RAG评测范式（Content-Boundary Driven）**

而不仅仅是构建一个数据集。
