import json
import os
from datetime import datetime

CSS = """
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0d1117; color: #c9d1d9; line-height: 1.6; }
.container { max-width: 1200px; margin: 0 auto; padding: 20px; }
h1 { color: #58a6ff; margin-bottom: 8px; font-size: 28px; }
h2 { color: #58a6ff; margin: 24px 0 12px; font-size: 20px; border-bottom: 1px solid #30363d; padding-bottom: 8px; }
h3 { color: #c9d1d9; margin: 16px 0 8px; }
.meta { color: #8b949e; font-size: 14px; margin-bottom: 20px; }
table { width: 100%; border-collapse: collapse; margin: 12px 0; }
th { background: #161b22; color: #58a6ff; text-align: left; padding: 10px 12px; border: 1px solid #30363d; position: sticky; top: 0; cursor: pointer; user-select: none; }
th:hover { background: #1f2937; }
td { padding: 8px 12px; border: 1px solid #30363d; }
tr:nth-child(even) { background: #161b22; }
tr:hover { background: #1f2937; }
a { color: #58a6ff; text-decoration: none; }
a:hover { text-decoration: underline; }
.star { color: #e3b341; font-weight: bold; }
.growth-up { color: #3fb950; }
.growth-zero { color: #8b949e; }
.tag { display: inline-block; background: #1f2937; color: #58a6ff; padding: 2px 8px; border-radius: 12px; font-size: 12px; margin: 2px; }
.feature-list { list-style: none; padding: 0; }
.feature-list li { padding: 4px 0; }
.feature-list li::before { content: "- "; color: #3fb950; }
.card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; margin: 16px 0; }
.card:hover { border-color: #58a6ff; }
.search-box { width: 100%; padding: 10px 16px; background: #161b22; border: 1px solid #30363d; border-radius: 6px; color: #c9d1d9; font-size: 14px; margin-bottom: 16px; }
.search-box:focus { outline: none; border-color: #58a6ff; }
.section { margin: 16px 0; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: bold; }
.badge-agent { background: #1a3a2a; color: #3fb950; }
.badge-llm { background: #2a1a3a; color: #bc8cff; }
.badge-vision { background: #3a2a1a; color: #e3b341; }
.badge-other { background: #1a2a3a; color: #58a6ff; }
</style>
"""

SORT_JS = """
<script>
document.addEventListener('DOMContentLoaded', function() {
  // 搜索过滤
  var searchBox = document.getElementById('searchBox');
  var table = document.getElementById('repoTable');
  if (searchBox && table) {
    searchBox.addEventListener('input', function() {
      var filter = this.value.toLowerCase();
      var rows = table.querySelectorAll('tbody tr');
      rows.forEach(function(row) {
        var text = row.textContent.toLowerCase();
        row.style.display = text.indexOf(filter) > -1 ? '' : 'none';
      });
    });
  }

  // 表头排序
  if (table) {
    var ths = table.querySelectorAll('th');
    ths.forEach(function(th, idx) {
      th.addEventListener('click', function() {
        var tbody = table.querySelector('tbody');
        var rows = Array.from(tbody.querySelectorAll('tr'));
        var asc = this.dataset.sort !== 'asc';
        ths.forEach(function(t) { t.dataset.sort = ''; });
        this.dataset.sort = asc ? 'asc' : 'desc';
        rows.sort(function(a, b) {
          var av = a.cells[idx].dataset.sort || a.cells[idx].textContent.trim();
          var bv = b.cells[idx].dataset.sort || b.cells[idx].textContent.trim();
          var an = parseFloat(av), bn = parseFloat(bv);
          if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
          return asc ? av.localeCompare(bv) : bv.localeCompare(av);
        });
        rows.forEach(function(r) { tbody.appendChild(r); });
      });
    });
  }
});
</script>
"""


def _clean_summary(text, max_len=120):
    if not text:
        return "暂无概述"
    text = str(text).strip().replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")
    if len(text) > max_len:
        text = text[:max_len] + "..."
    return text


def _esc(text):
    """HTML 转义"""
    if not text:
        return ""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _parse_topics(topics_raw):
    if isinstance(topics_raw, list):
        return topics_raw
    if isinstance(topics_raw, str):
        try:
            return json.loads(topics_raw)
        except (json.JSONDecodeError, ValueError):
            return []
    return []


def _category_badge(category):
    cat = (category or "").lower()
    if "agent" in cat:
        return f'<span class="badge badge-agent">{_esc(category)}</span>'
    if "llm" in cat or "语言" in cat:
        return f'<span class="badge badge-llm">{_esc(category)}</span>'
    if "视觉" in cat or "vision" in cat:
        return f'<span class="badge badge-vision">{_esc(category)}</span>'
    return f'<span class="badge badge-other">{_esc(category or "未分类")}</span>'


def _tags_html(topics):
    if not topics:
        return "-"
    return " ".join(f'<span class="tag">{_esc(t)}</span>' for t in topics[:6])


def generate_repo_html(repo, analysis):
    topics = _parse_topics(repo.get("topics"))
    growth = repo.get("growth", 0)
    growth_cls = "growth-up" if growth > 0 else "growth-zero"
    growth_str = f"+{growth}" if growth > 0 else str(growth)

    features = analysis.get("key_features", [])
    features_html = ""
    if features:
        features_html = '<ul class="feature-list">' + "".join(f"<li>{_esc(f)}</li>" for f in features) + "</ul>"
    else:
        features_html = "<p>暂无</p>"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_esc(repo['full_name'])} - AI 项目分析</title>
{CSS}
</head>
<body>
<div class="container">
  <p><a href="index.html">&larr; 返回报告首页</a></p>
  <h1>{_esc(repo['full_name'])}</h1>
  <p class="meta">{_clean_summary(analysis.get('summary'), 300)}</p>

  <div class="card">
    <table>
      <tr><td style="width:120px"><strong>仓库</strong></td><td><a href="{_esc(repo.get('html_url', ''))}" target="_blank">{_esc(repo['full_name'])}</a></td></tr>
      <tr><td><strong>Star</strong></td><td><span class="star">{repo['current_stars']}</span> <span class="{growth_cls}">({growth_str} 近7天)</span></td></tr>
      <tr><td><strong>分类</strong></td><td>{_category_badge(analysis.get('category'))}</td></tr>
      <tr><td><strong>标签</strong></td><td>{_tags_html(topics)}</td></tr>
    </table>
  </div>

  <h2>核心特性</h2>
  {features_html}

  <h2>安装方式</h2>
  <div class="card"><p>{_esc(analysis.get('installation', '暂无信息'))}</p></div>

  <h2>使用要点</h2>
  <div class="card"><p>{_esc(analysis.get('usage_notes', '暂无信息'))}</p></div>

  <p class="meta">分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
</div>
</body>
</html>"""


def generate_index_html(repos_with_analysis, generated_at, topics, time_filter=None):
    rows = ""
    for i, (repo, analysis) in enumerate(repos_with_analysis, 1):
        growth = repo.get("growth", 0)
        growth_cls = "growth-up" if growth > 0 else "growth-zero"
        growth_str = f"+{growth}" if growth > 0 else str(growth)
        safe_name = repo["full_name"].replace("/", "__")
        summary = _clean_summary(analysis.get("summary"), 80)
        category = analysis.get("category", "-")

        rows += f"""<tr>
  <td data-sort="{i}">{i}</td>
  <td><a href="repos/{safe_name}.html" target="_blank">{_esc(repo['full_name'])}</a></td>
  <td data-sort="{repo['current_stars']}"><span class="star">{repo['current_stars']:,}</span></td>
  <td data-sort="{growth}"><span class="{growth_cls}">{growth_str}</span></td>
  <td>{_category_badge(category)}</td>
  <td>{summary}</td>
</tr>
"""

    filter_info = ""
    if time_filter:
        parts = []
        if time_filter.get("start_date"):
            parts.append(f"起始: {time_filter['start_date']}")
        if time_filter.get("end_date"):
            parts.append(f"截止: {time_filter['end_date']}")
        if parts:
            filter_info = f" | 时间筛选: {', '.join(parts)}"

    detail_cards = ""
    for i, (repo, analysis) in enumerate(repos_with_analysis, 1):
        safe_name = repo["full_name"].replace("/", "__")
        features = analysis.get("key_features", [])
        features_html = ""
        if features:
            features_html = "<ul class='feature-list'>" + "".join(f"<li>{_esc(f)}</li>" for f in features) + "</ul>"

        detail_cards += f"""
<div class="card">
  <h3>{i}. <a href="repos/{safe_name}.html">{_esc(repo['full_name'])}</a> {_category_badge(analysis.get('category'))}</h3>
  <p class="meta">{_clean_summary(analysis.get('summary'), 200)}</p>
  {features_html}
</div>
"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 项目趋势追踪报告</title>
{CSS}
</head>
<body>
<div class="container">
  <h1>AI 项目趋势追踪报告</h1>
  <p class="meta">生成时间: {generated_at} | 扫描话题: {len(topics)} 个 | 分析项目: {len(repos_with_analysis)} 个{filter_info}</p>

  <h2>Top 项目排名</h2>
  <input type="text" id="searchBox" class="search-box" placeholder="搜索项目名称、分类、描述...">
  <table id="repoTable">
    <thead>
      <tr>
        <th>#</th>
        <th>项目</th>
        <th>Star</th>
        <th>近期增长</th>
        <th>分类</th>
        <th>一句话摘要</th>
      </tr>
    </thead>
    <tbody>
{rows}
    </tbody>
  </table>

  <h2>详细列表</h2>
  {detail_cards}

  <p class="meta" style="margin-top:40px; text-align:center;">
    由 <a href="https://github.com">GitHub API</a> + <a href="#">Mimo LLM</a> 自动生成
  </p>
</div>
{SORT_JS}
</body>
</html>"""


def write_output(base_dir, filename, content):
    filepath = os.path.join(base_dir, filename)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
