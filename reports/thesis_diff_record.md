# 论文 Diff 记录

更新时间：2026-05-29

## 1. 参考文献精简（已提交）
- 已调整参考文献展示策略，目标是缩短条目长度并保留必要信息。
- 主要内容：隐藏 DOI / URL / eprint / ISBN，限制作者显示数量，姓名首字母化。
- 涉及文件：
  - nju_thesis_template/njuthesis-setup.def

## 2. 标点与引号统一（未提交）
- 已清理中文标点冲突与冗余（如 `。；` 等）。
- 已统一中文引号配对，修复混用或不成对问题。
- 涉及文件：
  - nju_thesis_template/thesis.tex
  - nju_thesis_template/chapters/02_related_work.tex
  - nju_thesis_template/chapters/03_dataset_construction_and_two_stage_filtering.tex
  - nju_thesis_template/chapters/05_experiments_and_analysis.tex
  - nju_thesis_template/chapters/06_conclusion_and_future_work.tex

## 3. 第一章修改（未提交）
- 已删除第一章“本章小结”。
- 已重写“主要创新点”表述，并将措辞改为更常见学术表达。
- 涉及文件：
  - nju_thesis_template/chapters/01_introduction.tex

## 4. 公式换行与分列（未提交）
- 已将第四章多行 `align` 长公式拆分为多个独立 `equation`，避免一次性三行连列导致版面问题。
- 涉及文件：
  - nju_thesis_template/chapters/04_evaluation_framework_and_baselines.tex

## 5. 第四章结构调整（未提交）
- 已删除第四章整节“基准质量控制与可复现性设计”，避免该章结构割裂。
- 已在第三章“构建结果统计”后补充 1 句必要说明（可复核约束），不做大段搬运。
- 已同步精简第四章“本章小结”中对已删除章节的引用。
- 涉及文件：
  - nju_thesis_template/chapters/03_dataset_construction_and_two_stage_filtering.tex
  - nju_thesis_template/chapters/04_evaluation_framework_and_baselines.tex

## 6. 第六章结构调整（未提交）
- 已删除“主要结论”和“局限性”两个分节，仅保留“工作总结 + 未来工作”。
- 相关结论已在第五章实验分析语境下保留或前置表达。
- 涉及文件：
  - nju_thesis_template/chapters/05_experiments_and_analysis.tex
  - nju_thesis_template/chapters/06_conclusion_and_future_work.tex

## 7. 术语统一与同义词清理（未提交）
- 已统一主叙述口径为“多模态文档环境”，并清理“异构/知识/证据/数据来源”等混用。
- 已将正文核心章节中的“证据”表达替换为更常见的“文档/数据模态/来源可追溯性”等表述。
- 完整逐项表格见：
  - reports/thesis_diff_full_table.md

## 当前未提交改动（论文相关）
- nju_thesis_template/chapters/01_introduction.tex
- nju_thesis_template/chapters/02_related_work.tex
- nju_thesis_template/chapters/03_dataset_construction_and_two_stage_filtering.tex
- nju_thesis_template/chapters/04_evaluation_framework_and_baselines.tex
- nju_thesis_template/chapters/05_experiments_and_analysis.tex
- nju_thesis_template/chapters/06_conclusion_and_future_work.tex
- nju_thesis_template/thesis.tex
- nju_thesis_template/thesis.pdf
