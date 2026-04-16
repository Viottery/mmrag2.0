# 数据集边界定义：工程流程与实践方法

更新时间：`2026-03-21`

## 1. 文档目标

本文档只回答“具体怎么做”，不展开理论争论。  
目标是沉淀当前已经在仓库里跑通、可复用、可交付的边界定义工程流程。

如果你要看的不是“边界怎么定”，而是“边界定完之后如何做低成本筛选 demo”，请直接看：

- [BOUNDARY_FILTERING_PIPELINE_DEMO.md](/home/cxu/mmrag2/docs/BOUNDARY_FILTERING_PIPELINE_DEMO.md)

## 2. 当前已经验证通过的完整流程

当前仓库里已经实际跑通并验证过的流程如下：

1. 对已完整落盘的数据集做第一阶段信息整理
2. 观察 metadata、字段结构、文本主字段、主题线索词、抽样样例
3. 下载并加载中英文 stopwords，去除明显功能词
4. 选择一个中等规模数据集和一个超大数据集做流程验证
5. 用词频主导的粗分桶对数据做均匀抽样
6. 将 `question + answer + document title + document snippet/excerpt` 拼成联合语义输入
7. 使用本地 embedding 模型编码
8. 做聚类与二维可视化
9. 为每个 cluster 生成关键词、代表性 QA、代表性 document
10. 人工根据这些主要语义社群，归纳出该数据集唯一的功能边界

这条流程已经在以下数据集上验证：

- 中等规模：`housing_qa/questions_aux`
- 超大规模：`natural_questions/qa`

对应结果见：

- [boundary experiments index](/home/cxu/mmrag2/outputs/boundary_experiments/INDEX.md)
- [housing report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)
- [natural_questions report](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/report.md)

## 3. 工程流程分解

### 3.1 第一阶段：数据初步分析观察

目标是先弄清楚“这个数据集到底是什么”，而不是马上聚类。

这一阶段需要整理：

- 数据集 metadata
- 落盘形态和数据结构
- split / subset / artifact 关系
- 可用文本字段
- 高频词和主题线索词
- 抽样样例

当前相关脚本与产物：

- 脚本：[analyze_first_pass_datasets.py](/home/cxu/mmrag2/scripts/analyze_first_pass_datasets.py)
- 结果总览：[INDEX.md](/home/cxu/mmrag2/outputs/first_pass_analysis/INDEX.md)

这一阶段的判断目标是：

- 数据是否结构清晰
- 主文本字段是什么
- 是否存在明显格式噪声
- 是否适合直接进入词频分桶
- 是否需要先清洗再进入后续流程

### 3.2 第二阶段：停用词与噪声词清理

词频统计必须先做基础清洗，否则看到的只是功能词和模板词。

当前已做的处理包括：

- 中英文 stopwords
- 通用模板噪声词
- 一部分格式词和 boilerplate 词

当前词表位置：

- [en.txt](/home/cxu/mmrag2/resources/stopwords/en.txt)
- [zh.txt](/home/cxu/mmrag2/resources/stopwords/zh.txt)

注意：

- stopwords 只能解决功能词问题
- 模板词、字段包装词、HTML/OCR 噪声词，通常要单独追加规则
- 对开放域数据集，document snippet 的格式清洗往往比问句清洗更重要

### 3.3 第三阶段：词频分桶与均匀抽样

这是整个流程里最关键的“控成本”和“保覆盖”步骤。

目的不是做完美分桶，而是：

- 避免全局随机抽样只抽到头部分布
- 保留长尾主题和边缘类型
- 给 embedding 聚类准备一个更均匀、更有代表性的样本池

当前实现思路：

1. 在分析文本上做分词和停用词过滤
2. 统计高频词，选择一批 top terms
3. 对每条记录找 dominant term
4. 再与长度分箱组合，得到粗分桶标签
5. 对每个桶做均匀抽样，而不是按原始占比线性抽样

当前脚本中实际使用的桶示意为：

- `dominant_term | short`
- `dominant_term | medium`
- `dominant_term | long`
- `dominant_term | xlong`

这样做的价值是：

- 头部桶不会吞掉全部样本预算
- 小桶能被保留下来
- 后续聚类更容易恢复主要语义社群

### 3.4 第四阶段：QA 与文档联合语义表示

边界分析时不能只看 question，也不能只看 document。  
应当同时考虑 QA 和文档证据，才能更准确捕捉主题。

当前联合输入形式为：

- `question`
- `answer`
- `document title`
- `document snippet/excerpt`

拼接后的联合文本作为 embedding 输入。

这样做的好处：

- question 给出任务意图
- answer 给出答案类型
- document title 给出主题标签
- document snippet 提供真正的语义上下文

### 3.5 第五阶段：embedding、聚类与二维可视化

当前验证流程使用了本地模型目录 `/home/model` 中的 embedding 模型，最终选用：

- [bge-base-en-v1.5](/home/model/bge-base-en-v1.5)

原因：

- 本地已存在
- 可直接在现有环境中加载
- 对英语为主的数据集足够稳定
- 推理成本相对可控

当前脚本：

- [run_embedding_boundary_experiment.py](/home/cxu/mmrag2/scripts/run_embedding_boundary_experiment.py)

当前策略：

- embedding：`SentenceTransformer`
- 聚类：`DBSCAN`，必要时回退到 `AgglomerativeClustering`
- 可视化：高维 embedding 经过降维后输出 `cluster_scatter.svg`

关于 GPU：

- 已做安全检查
- 当前运行环境下 `CUDA/NVML` 不可安全访问
- 因此本轮实验全部在 CPU 上完成
- 原则是：只有在设备状态明确、安全、可见时才切到 GPU

### 3.6 第六阶段：cluster 解释与数据集边界归纳

聚类结束后，不能直接把 cluster id 当成边界。

正确做法是先对每个 cluster 生成：

- size
- keywords
- representative QA
- representative document
- 人工总结的语义主题

当前已经在 `housing_qa` 中做了这一步，且追加了总表：

- [housing report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)

但这一步的产物仍然只是“语义社群画像”，还不是最终结论。  
真正的下一步是把这些社群重新汇总为该数据集的一个总体边界说明。

建议最终写成下面这种结构：

- 数据集主要功能是什么
- 支撑这个功能定义的主要语义社群有哪些
- 哪些 cluster 属于功能核心
- 哪些 cluster 属于边缘、噪声或模板层
- 如果后续要过滤或分层，依据是什么

人工归纳这个唯一边界时建议使用以下标准：

1. 语义上是否稳定
2. 是否能用一两句话解释清楚该数据集“主要是干什么的”
3. 主要语义社群是否共同支撑这一功能定位
4. 边缘社群是否不会推翻这一总体定位
5. 是否对应后续处理动作

如果一个 cluster 只是：

- 少量脏样本
- 纯模板格式
- 解释不稳定的混合簇

则不建议把它上升为数据集功能边界的一部分核心定义，可以标为：

- 噪声
- 待复核
- 需继续拆分

## 4. 当前已验证出的经验结论

### 4.1 中等规模数据集很适合先验证流程闭环

`housing_qa/questions_aux` 的经验说明：

- 数据结构清晰时，词频分桶 + embedding 聚类很快就能恢复可解释主题
- cluster 级别已经能区分主要语义社群，例如：
  - landlord-tenant notice / rental obligations
  - service of process
  - writ of possession / restitution
  - court forum / jurisdiction
  - late fee / nonpayment waiver

这说明流程在“结构化、主题相对收敛”的数据集上，足以先恢复主要语义社群，再归纳出数据集整体功能边界。

### 4.2 超大开放域数据集也能跑通，但更依赖文档清洗

`natural_questions/qa` 的经验说明：

- 不能做无差别全量 embedding
- 必须先建候选池，再分桶抽样
- QA 与文档联合表示能够恢复娱乐、政治、体育、音乐、语言、法规等大类
- 但开放域文档中常有百科 boilerplate，会污染关键词解释

这说明流程在“大而杂”的数据集上也成立，但最终要把这些社群收束成一个稳定的功能边界，仍高度依赖 snippet 清洗和人工归纳。

### 4.3 可视化图只用于看结构，不直接用于下结论

`cluster_scatter.svg` 的作用是帮助观察：

- 是否存在明显团块
- 哪些 cluster 混在一起
- 哪些样本是长尾或边缘点

不能把坐标轴本身当成业务语义。  
真正的解释仍然要回到 report 中的关键词和代表样本。

## 5. 当前仓库中的关键脚本和产物

脚本：

- [analyze_first_pass_datasets.py](/home/cxu/mmrag2/scripts/analyze_first_pass_datasets.py)
- [run_embedding_boundary_experiment.py](/home/cxu/mmrag2/scripts/run_embedding_boundary_experiment.py)

第一阶段分析：

- [INDEX.md](/home/cxu/mmrag2/outputs/first_pass_analysis/INDEX.md)

边界实验总览：

- [INDEX.md](/home/cxu/mmrag2/outputs/boundary_experiments/INDEX.md)

代表性实验结果：

- [housing report](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/report.md)
- [housing scatter](/home/cxu/mmrag2/outputs/boundary_experiments/housing_qa_questions_aux/cluster_scatter.svg)
- [natural_questions report](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/report.md)
- [natural_questions scatter](/home/cxu/mmrag2/outputs/boundary_experiments/natural_questions_qa/cluster_scatter.svg)

## 6. 推荐的标准执行清单

以后对一个新数据集做边界确定时，建议按下面的顺序执行：

1. 确认 artifact 与分析单元
2. 整理 metadata、结构、字段、样例
3. 做 stopwords 和基础噪声清理
4. 统计词频、关键词、长度分布
5. 判断是否已足够定义粗边界
6. 如果不够，则做词频粗分桶
7. 按桶均匀抽样，保留长尾
8. 用 `QA + 文档` 联合表示做 embedding
9. 聚类并输出可视化
10. 为每个 cluster 写 size、关键词、代表样本、语义主题
11. 将这些主要语义社群归纳成数据集唯一的功能边界
12. 把这条边界定义及其证据一起保存

## 7. 下一步建议

这套流程已经足以作为第一次预处理中的正式工作流。

下一步最值得继续加强的方向是：

1. 为开放域数据集增加更细的 document 清洗
2. 把最终边界写成结构化 spec，而不只是 markdown 说明
3. 在更多数据集上复用同一流程，验证可迁移性
4. 逐步形成“数据集功能边界目录”，方便跨数据集比较
