# AI 项目趋势追踪系统

**[English](README_EN.md)** | **中文**

自动扫描 GitHub 上的 AI 相关项目，按 star 增长率排名，用 LLM 分析项目功能和用法，生成可交互的 HTML 报告。

## 功能

- **14 个 AI 话题批量搜索** — 涵盖 LLM、Agent、RAG、MCP、DeepSeek、多模态等热门方向
- **Star 增长率追踪** — 通过快照记录计算增长趋势，发现正在崛起的新兴项目
- **时间范围筛选** — 按仓库创建时间过滤，聚焦新兴项目而非长期积累的经典项目
- **LLM 自动分析** — 调用 Mimo LLM 分析 README，生成项目摘要、核心特性、安装方式
- **HTML 交互报告** — 深色主题，支持搜索过滤、表头排序、分类标签高亮

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# Windows PowerShell
$env:GITHUB_TOKEN = "ghp_your_token"
$env:ANTHROPIC_API_KEY = "tp_your_key"
$env:ANTHROPIC_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"

# 或直接运行 run.bat（已内置配置）
```

### 3. 运行

```bash
# Windows
.\run.bat

# Linux / macOS
python run.py
```

### 4. 查看结果

浏览器打开 `output/index.html`

## 输出示例

```
output/
├── index.html                       # 汇总报告
│   ├── 搜索框（实时过滤）
│   ├── 可排序表格（Star / 增长率 / 分类）
│   └── 详细列表卡片
└── repos/
    ├── ollama__ollama.html          # 单个项目详细分析
    ├── deepseek-ai__DeepSeek-R1.html
    └── ...
```

## 命令行参数

```bash
python run.py                              # 使用默认配置
python run.py --max-analyze 10             # 只分析 Top 10
python run.py --topic "llm"                # 只扫描 LLM 话题
python run.py --start-date 2025-01-01      # 只看 2025 年后创建的项目
python run.py --end-date 2026-12-31        # 时间范围截止
python run.py --config my_config.yaml      # 使用自定义配置文件
```

## 配置说明

编辑 `config.yaml` 自定义扫描行为：

```yaml
github:
  topics:                    # 扫描的话题列表
    - "llm"
    - "ai-agents"
    - "rag"
    - "mcp"
    # ...
  min_stars: 100             # 最低 star 数过滤

analysis:
  max_analyze: 15            # 每次最多分析项目数
  reanalyze_days: 7          # 重新分析间隔（天）
  model: "mimo-v2.5-pro"     # LLM 模型

time_filter:
  start_date: "2024-01-01"   # 只看 2024 年后创建的项目
  end_date: ""               # 留空不限制
```

## 项目结构

```
github-ai-tracker/
├── run.py                 # 入口脚本
├── run.bat                # Windows 一键运行
├── config.yaml            # 配置文件
├── requirements.txt       # Python 依赖
├── src/
│   ├── config.py          # 配置加载
│   ├── github_client.py   # GitHub API 封装
│   ├── db.py              # SQLite 存储（仓库 + star 快照）
│   ├── analyzer.py        # LLM 分析
│   └── report.py          # HTML 报告生成
├── data/tracker.db        # 数据库（运行时自动创建）
├── output/                # 生成的 HTML 报告
└── docs/                  # 设计文档
```

## 工作原理

1. **搜索** — 按 14 个 AI 话题调用 GitHub Search API，获取仓库列表
2. **入库** — 仓库信息存入 SQLite，记录 star 快照
3. **排序** — 按 `增长率 × 0.6 + 当前 star × 0.4` 计算综合得分，时间范围过滤
4. **分析** — 对 Top N 项目获取 README，调用 LLM 生成结构化分析
5. **输出** — 生成交互式 HTML 报告

## 依赖

- Python 3.10+
- anthropic (Mimo LLM API 调用)
- requests (GitHub API 调用)
- pyyaml (配置文件解析)
- sqlite3 (Python 标准库)

## 设计文档

详见 [docs/](docs/) 目录（中文）：

- [痛点与方案概述](docs/01-痛点与方案概述.md)
- [架构设计](docs/02-架构设计.md)
- [功能逻辑](docs/03-功能逻辑.md)
- [API 接口设计](docs/04-API接口设计.md)
- [数据库设计](docs/05-数据库设计.md)
- [部署与使用指南](docs/06-部署与使用指南.md)
