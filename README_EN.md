# AI Project Trend Tracker

**English** | **[中文](README.md)**

Automatically scan GitHub for AI-related projects, rank them by star growth rate, analyze project features and usage with LLM, and generate interactive HTML reports.

## Features

- **14 AI Topic Batch Search** — Covers LLM, Agent, RAG, MCP, DeepSeek, Multimodal, and other trending areas
- **Star Growth Tracking** — Track growth trends via snapshots to discover emerging projects
- **Time Range Filter** — Filter repos by creation date, focus on new projects instead of long-established classics
- **LLM Auto Analysis** — Call Mimo LLM to analyze README, generate project summary, key features, and installation guide
- **Interactive HTML Reports** — Dark theme, with search filter, sortable table, and category tag highlighting

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
# Windows PowerShell
$env:GITHUB_TOKEN = "ghp_your_token"
$env:ANTHROPIC_API_KEY = "tp_your_key"
$env:ANTHROPIC_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"

# Or just run run.bat (env vars pre-configured)
```

### 3. Run

```bash
# Windows
.\run.bat

# Linux / macOS
python run.py
```

### 4. View Results

Open `output/index.html` in your browser.

## Output Structure

```
output/
├── index.html                       # Summary report
│   ├── Search box (real-time filter)
│   ├── Sortable table (Star / Growth / Category)
│   └── Detail cards
└── repos/
    ├── ollama__ollama.html          # Individual project analysis
    ├── deepseek-ai__DeepSeek-R1.html
    └── ...
```

## CLI Arguments

```bash
python run.py                              # Run with default config
python run.py --max-analyze 10             # Analyze Top 10 only
python run.py --topic "llm"                # Scan LLM topic only
python run.py --start-date 2025-01-01      # Only repos created after 2025
python run.py --end-date 2026-12-31        # Time range end date
python run.py --config my_config.yaml      # Use custom config file
```

## Configuration

Edit `config.yaml` to customize scanning behavior:

```yaml
github:
  topics:                    # Topics to scan
    - "llm"
    - "ai-agents"
    - "rag"
    - "mcp"
    # ...
  min_stars: 100             # Minimum star count filter

analysis:
  max_analyze: 15            # Max projects to analyze per run
  reanalyze_days: 7          # Re-analysis interval (days)
  model: "mimo-v2.5-pro"     # LLM model

time_filter:
  start_date: "2024-01-01"   # Only repos created after 2024
  end_date: ""               # Leave empty for no limit
```

## Project Structure

```
github-ai-tracker/
├── run.py                 # Entry point
├── run.bat                # Windows one-click runner
├── config.yaml            # Configuration file
├── requirements.txt       # Python dependencies
├── src/
│   ├── config.py          # Config loader
│   ├── github_client.py   # GitHub API wrapper
│   ├── db.py              # SQLite storage (repos + star snapshots)
│   ├── analyzer.py        # LLM analysis
│   └── report.py          # HTML report generator
├── data/tracker.db        # Database (auto-created at runtime)
├── output/                # Generated HTML reports
└── docs/                  # Design docs (Chinese)
```

## How It Works

1. **Search** — Query GitHub Search API with 14 AI topics to get repo lists
2. **Store** — Save repo info to SQLite, record star snapshots
3. **Rank** — Calculate composite score: `growth_rate * 0.6 + current_stars * 0.4`, with time range filtering
4. **Analyze** — Fetch README for Top N projects, call LLM to generate structured analysis
5. **Output** — Generate interactive HTML reports

## Dependencies

- Python 3.10+
- anthropic (Mimo LLM API client)
- requests (GitHub API client)
- pyyaml (config file parser)
- sqlite3 (Python standard library)
