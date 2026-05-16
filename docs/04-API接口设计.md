# AI 项目趋势追踪系统 — API 接口设计

## 一、外部 API 依赖

### 1.1 GitHub REST API

#### 搜索仓库
```
GET https://api.github.com/search/repositories

请求参数:
  q        : "topic:{topic} stars:>={min_stars}"
  sort     : "stars"
  order    : "desc"
  per_page : 100

请求头:
  Accept        : "application/vnd.github.v3+json"
  Authorization : "Bearer {GITHUB_TOKEN}"

关键响应头:
  X-RateLimit-Remaining : 剩余调用次数
  X-RateLimit-Reset     : 重置时间戳
```

#### 获取仓库 README
```
GET https://api.github.com/repos/{owner}/{repo}/readme

响应: base64 编码的 README 内容
处理: base64.b64decode(response["content"]).decode("utf-8")
```

#### 限流策略
| 状态码 | 含义 | 处理方式 |
|--------|------|----------|
| 200 | 成功 | 正常处理 |
| 403 | 限流 | 根据 X-RateLimit-Reset 等待，最多 3 次 |
| 404 | 仓库不存在 | 跳过 |
| 5xx | 服务端错误 | 等待 5s 后重试，最多 3 次 |
| 超时 | 网络问题 | 重试 3 次，间隔递增 1s/2s/4s |

### 1.2 Mimo LLM API (Anthropic 兼容)

#### 分析仓库
```
POST {ANTHROPIC_BASE_URL}/v1/messages

请求头:
  x-api-key         : "{ANTHROPIC_API_KEY}"
  anthropic-version : "2023-06-01"
  content-type      : "application/json"

请求体:
{
  "model": "mimo-v2.5-pro",
  "max_tokens": 1024,
  "messages": [{"role": "user", "content": "分析指令 + 项目信息"}]
}

注意: system 参数不被支持，必须将指令合入 user message
```

#### 特性
- 模型: mimo-v2.5-pro
- 每次分析约 2000-4000 输入 token + 500 输出 token
- 支持 cache_read_input_tokens
- 空响应自动重试（缩短 README 后重发）

## 二、内部模块接口

### 2.1 config.py
```python
def load_config(config_path="config.yaml") -> dict:
    # 返回: {github, analysis, output, database, time_filter,
    #        github_token, anthropic_api_key, anthropic_base_url}
```

### 2.2 github_client.py
```python
class GitHubClient:
    def __init__(self, token: str)
    def search_by_topic(topic, min_stars, per_page) -> list[dict]
    def get_readme(owner, repo) -> str | None
```

### 2.3 db.py
```python
def init_db(db_path) -> sqlite3.Connection
def upsert_repo(conn, repo_data) -> int
def insert_snapshot(conn, repo_id, star_count)
def get_top_repos_by_growth(conn, days, min_stars, limit, start_date, end_date) -> list[dict]
def mark_analyzed(conn, repo_id)
```

### 2.4 analyzer.py
```python
def analyze_repo(api_key, base_url, description, topics, readme, model, max_chars) -> dict
```

### 2.5 report.py
```python
def generate_repo_html(repo, analysis) -> str
def generate_index_html(repos_with_analysis, generated_at, topics, time_filter) -> str
def write_output(base_dir, filename, content)
```

## 三、命令行接口

```bash
python run.py                              # 使用默认配置
python run.py --max-analyze 10             # 指定分析数量
python run.py --topic "llm"                # 只扫描特定 topic
python run.py --start-date 2025-01-01      # 时间范围起始
python run.py --end-date 2026-12-31        # 时间范围截止
python run.py --config my_config.yaml      # 指定配置文件
python run.py --help                       # 查看帮助
```
