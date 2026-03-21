# 临时 TODO：待补齐数据集

更新时间：`2026-03-20`

## 1. 文档目的

本文档用于临时记录当前仍未形成“可直接通过统一入口访问的数据本体”的数据集项。

这些项在最近一次本地访问检查中被标记为 `skipped`，原因不是入口故障，而是它们目前仍处于以下状态之一：

- 只有代码仓库，没有真实 benchmark 数据
- 已预留 placeholder，但没有实际数据文件
- 上游版本尚未最终确定

参考报告：

- [reference_content_report.md](/home/cxu/mmrag2/outputs/dataset_checks/reference_content_report.md)

## 2. 当前总览

当前共 `8` 项待补齐：

1. `chemlit_qa:upstream_placeholder`
2. `fintextqa:repo`
3. `fintextqa:dataset_placeholder`
4. `legalbench_rag:repo`
5. `legalbench_rag:benchmark_placeholder`
6. `lexrag:repo`
7. `pdf_mvqa:repo`
8. `wikipedia_image_qa:upstream_placeholder`

## 3. 分类说明

### 3.1 `repo_only`

这类项表示：

- 本地已有项目仓库
- 但仓库本身不是 benchmark 数据本体
- 需要额外下载或整理真实数据

包括：

- `fintextqa:repo`
- `legalbench_rag:repo`
- `lexrag:repo`
- `pdf_mvqa:repo`

### 3.2 `placeholder / missing`

这类项表示：

- 当前只有预留位置
- 还没有正式本地数据源
- 需要先确定上游来源，再接入

包括：

- `chemlit_qa:upstream_placeholder`
- `fintextqa:dataset_placeholder`
- `legalbench_rag:benchmark_placeholder`
- `wikipedia_image_qa:upstream_placeholder`

## 4. 逐项 TODO

### 4.1 `chemlit_qa:upstream_placeholder`

当前状态：

- `missing`
- 注册表中只有手工占位

当前问题：

- 还没有落地一个正式、稳定、可复现的数据源

下一步 TODO：

1. 确认官方发布位置或可信镜像
2. 确认下载形式：`hf_dataset / snapshot / 压缩包 / 本地目录`
3. 更新 [datasets.yaml](/home/cxu/mmrag2/configs/datasets.yaml)
4. 下载并接入统一入口

### 4.2 `fintextqa:repo`

当前状态：

- `repo_only`
- 本地已有代码仓库

当前问题：

- 仓库本身不是数据本体
- 真实数据尚未落地

下一步 TODO：

1. 阅读作者仓库说明，确认数据获取方式
2. 判断是否需要联系作者或使用内部镜像
3. 数据落地后补 `dataset_placeholder`
4. 做统一 schema 接入

### 4.3 `fintextqa:dataset_placeholder`

当前状态：

- `placeholder`

当前问题：

- 真实 benchmark 数据尚未提供

下一步 TODO：

1. 与 `fintextqa:repo` 联动处理
2. 在拿到真实数据后写入对应目录
3. 补标准化入口
4. 跑访问检查与抽样验证

### 4.4 `legalbench_rag:repo`

当前状态：

- `repo_only`
- 本地已有项目仓库

当前问题：

- 只有实现或说明材料
- 没有完整 benchmark 数据本体

下一步 TODO：

1. 阅读仓库 README，确认 benchmark 数据来源
2. 下载或整理对应 benchmark/corpus
3. 确认是否需要额外许可证或手工步骤
4. 接入统一入口

### 4.5 `legalbench_rag:benchmark_placeholder`

当前状态：

- `placeholder`

当前问题：

- benchmark 数据尚未写入本地

下一步 TODO：

1. 与 `legalbench_rag:repo` 联动补齐
2. 明确最终 artifact 形态
3. 统一整理成可访问数据本体
4. 重新跑访问检查

### 4.6 `lexrag:repo`

当前状态：

- `repo_only`

当前问题：

- 当前只有仓库，没有已接入的数据本体

下一步 TODO：

1. 确认仓库是否包含公开 benchmark 数据
2. 如果没有，确认独立数据发布位置
3. 将真实数据落到 `data/raw/lexrag/...`
4. 设计对应统一入口映射

### 4.7 `pdf_mvqa:repo`

当前状态：

- `repo_only`

当前问题：

- 当前只有代码仓库
- 没有 PDF / image / QA 数据本体

下一步 TODO：

1. 确认数据下载方式
2. 补真实多模态资源
3. 明确本地引用策略：
   - 直接文件
   - archive member
   - 派生图像
4. 接入统一入口并验证多模态访问

### 4.8 `wikipedia_image_qa:upstream_placeholder`

当前状态：

- `placeholder`

当前问题：

- 还没有决定最终采用哪个上游版本

下一步 TODO：

1. 先确定具体数据源
2. 确认是否公开、是否稳定、是否适合当前 benchmark 目标
3. 更新 [datasets.yaml](/home/cxu/mmrag2/configs/datasets.yaml)
4. 下载并接入统一入口

## 5. 推荐处理优先级

建议优先顺序：

1. `legalbench_rag`
2. `pdf_mvqa`
3. `lexrag`
4. `fintextqa`
5. `wikipedia_image_qa`
6. `chemlit_qa`

原因：

- `legalbench_rag / pdf_mvqa / lexrag` 更接近“已有仓库但缺数据”，通常更容易继续推进
- `fintextqa` 可能涉及额外获取限制
- `wikipedia_image_qa` 先要定版本
- `chemlit_qa` 当前上游仍最不稳定

## 6. 完成标准

这些项可以从 TODO 中移除的标准是：

1. 已有真实本地数据
2. 能通过统一入口拿到内容
3. 至少能稳定访问：
   - `query`
   - `documents`
   - `answer`
4. 已通过：
   - [test_unified_access.py](/home/cxu/mmrag2/scripts/test_unified_access.py)
   - [check_reference_only_documents.py](/home/cxu/mmrag2/scripts/check_reference_only_documents.py)

