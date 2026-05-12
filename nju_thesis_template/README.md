# 南京大学学位论文 LaTeX 模板（已整理）

本目录来自 `南京大学学位论文模板.zip` 解压结果，并已按“主文件 + 分章节文件”模式整理好本科论文骨架。

## 当前结构
- `thesis.tex`：论文主文件（已按章节 `\include` 组织）
- `chapters/*.tex`：各章节独立文件（可分别写作）
- `njuthesis-setup.def`：个人信息与模板选项
- `njuthesis-sample.bib`：参考文献示例
- `njuthesis.cls` 及 `*.def`：模板核心文件
- `figures/`：图片资源目录
- `build/`：可选编译输出目录

## 推荐写作流程
1. 编辑 `njuthesis-setup.def`（姓名、学号、导师、题目等）
2. 分别编辑 `chapters/` 下各章内容
3. 编译主文件：
   - `latexmk -xelatex thesis.tex`

如果希望中间文件输出到 `build/`：
- `latexmk -xelatex -outdir=build thesis.tex`

## 说明
模板示例文件头注明版本信息：`v1.4.3`（示例注释日期 `2025-05-21`）。
