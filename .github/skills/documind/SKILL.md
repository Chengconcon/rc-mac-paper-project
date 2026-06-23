---
name: documind
description: '论文写作与文献处理技能。用于学术论文撰写、文献信息提取、文档格式转换（PDF/DOCX/TXT转Markdown）、参考文献整理、论文结构规划、格式润色、多文档对比分析。Use when: writing academic papers, extracting structured data from research papers, converting documents between formats, organizing references and citations, planning paper outlines, polishing academic prose, comparing multiple document versions, analyzing literature.'
argument-hint: '[论文任务：提取/转换/润色/规划/对比]'
user-invocable: true
---

# Documind — 论文写作与文献处理

## 定位

Documind 是一个基于 AI 的文档处理工具，专门针对学术论文写作场景设计。它可以将 PDF、DOCX、TXT、HTML、PNG/JPG 等格式的文献转换为可编辑的 Markdown，并通过自定义 Schema 从文献中提取结构化信息。

## 适用场景

| 场景 | 触发词 | 使用方式 |
|------|--------|----------|
| 文献信息提取 | 提取论文数据、解析实验参数、导出表格 | `POST /api/extract` + 自定义 schema |
| 文档格式转换 | PDF转Markdown、DOCX转文本、文献转可编辑格式 | `POST /api/format` |
| 论文提纲规划 | 论文结构、章节规划、大纲生成 | 结合 AI 模型对话 |
| 多文档对比 | 多篇文献对比、版本差异分析 | 批量 `/api/extract` |
| 参考文献整理 | 引用格式、bibtex、参考文献列表 | 自定义提取 schema |
| 格式润色 | 学术语言润色、格式统一 | `/api/format` + markdown |

## 工具服务

Documind 本地服务运行在 `http://127.0.0.1:4100`，实现代码位于 `documind-main/`。

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 服务状态、可用模型、模板列表 |
| `/api/extract` | POST | 上传文件并提取结构化数据 |
| `/api/format` | POST | 文件转 Markdown 或纯文本 |
| `/api/templates` | GET | 列出可用的提取模板 |
| `/api/models` | GET | 列出支持的 LLM 模型 |

### 启动服务

```bash
# Windows 直接运行
start_documind.bat

# 或手动启动
cd documind-main
npm start
```

## 工作流程

### 1. 文献提取

当需要从 PDF 论文中提取结构化数据（如实验参数、数据集、方法对比）时：

1. 根据需求定义提取 Schema（JSON 数组，含 name/type/description 字段）
2. 调用 `POST /api/extract`，传入文件 + schema
3. 解析返回的 `data` 字段获取结构化结果

**Schema 示例（提取论文实验参数）**：
```json
[
  { "name": "method", "type": "string", "description": "研究方法名称" },
  { "name": "dataset", "type": "string", "description": "使用的数据集" },
  { "name": "accuracy", "type": "number", "description": "主要准确率指标" },
  { "name": "baseline_comparison", "type": "array", "description": "对比的基线方法", "children": [
    { "name": "name", "type": "string", "description": "基线方法名称" },
    { "name": "score", "type": "number", "description": "基线得分" }
  ]}
]
```

### 2. 格式转换

将文献转换为可编辑格式，便于进一步处理：

- **Markdown**：保留标题层级、表格、列表结构，适合后续编辑
- **纯文本**：去除所有格式，适合文本分析

### 3. 论文规划

结合 AI 模型进行：
- 根据研究方向生成论文大纲
- 文献综述结构建议
- 章节逻辑检查

### 4. 多文档管理

批量处理多篇文献时建议：
- 先用 `/api/format` 统一转为 Markdown
- 再用 `/api/extract` + 统一 schema 提取关键信息
- 汇总为对比表格或综述草稿

## 支持的模型

| 提供商 | 可用模型 |
|--------|----------|
| OpenAI | gpt-4o, gpt-4o-mini, gpt-4.1, gpt-4.1-mini |
| Google | gemini-2.0-flash-001, gemini-1.5-flash, gemini-1.5-pro |
| 本地 (Ollama) | llama3.2-vision |

## 配置要求

在 `documind-main/.env` 中配置至少一个 AI 提供商的 API Key：

```env
OPENAI_API_KEY=sk-xxx    # 使用 OpenAI 模型时必填
GEMINI_API_KEY=xxx        # 使用 Gemini 模型时必填
BASE_URL=http://xxx:11434/v1  # 使用本地 Ollama 时必填
```

## 内置提取模板

| 模板名 | 适用场景 |
|--------|----------|
| `bank_statement` | 银行对账单 |
| `invoice` | 发票 |
| `drivers_license_uk` | 英国驾照 |

自定义 Schema 可覆盖任意文档类型的提取需求。

## 注意事项

1. **系统依赖**：PDF/Office 转换需要 Ghostscript、GraphicsMagick、LibreOffice 在系统 PATH 中
2. **文件大小**：上传限制 50MB
3. **API Key**：未配置时提取功能不可用，但 `/health` 和 `/api/templates` 仍可访问
