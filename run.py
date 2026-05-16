import argparse
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import load_config
from src.github_client import GitHubClient
from src.db import init_db, upsert_repo, insert_snapshot, get_top_repos_by_growth, mark_analyzed
from src.analyzer import analyze_repo
from src.report import generate_repo_html, generate_index_html, write_output


def main():
    parser = argparse.ArgumentParser(description="AI 项目趋势追踪系统")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径")
    parser.add_argument("--max-analyze", type=int, help="最大分析数量")
    parser.add_argument("--topic", help="只扫描指定 topic")
    parser.add_argument("--start-date", help="仓库创建起始日期 (YYYY-MM-DD)")
    parser.add_argument("--end-date", help="仓库创建截止日期 (YYYY-MM-DD)")
    args = parser.parse_args()

    # 1. 加载配置
    cfg = load_config(args.config)
    max_analyze = args.max_analyze or cfg["analysis"].get("max_analyze", 15)
    reanalyze_days = cfg["analysis"].get("reanalyze_days", 7)
    readme_max_chars = cfg["analysis"].get("readme_max_chars", 4000)
    model = cfg["analysis"].get("model", "mimo-v2.5-pro")
    min_stars = cfg["github"].get("min_stars", 100)
    per_page = cfg["github"].get("per_page", 100)
    topics = [args.topic] if args.topic else cfg["github"].get("topics", [])
    output_dir = cfg["output"].get("dir", "output")
    repos_subdir = cfg["output"].get("repos_subdir", "repos")
    db_path = cfg["database"].get("path", "data/tracker.db")

    # 时间筛选
    time_cfg = cfg.get("time_filter", {})
    start_date = args.start_date or time_cfg.get("start_date", "")
    end_date = args.end_date or time_cfg.get("end_date", "")
    start_date = start_date if start_date else None
    end_date = end_date if end_date else None

    filter_info = ""
    if start_date or end_date:
        parts = []
        if start_date:
            parts.append(f"起始={start_date}")
        if end_date:
            parts.append(f"截止={end_date}")
        filter_info = f"，时间筛选: {', '.join(parts)}"

    print(f"[配置] {len(topics)} 个话题，最小 star: {min_stars}{filter_info}")

    # 2. 初始化数据库
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = init_db(db_path)
    print(f"[数据库] {db_path}")

    # 3. 搜索 GitHub 仓库
    gh = GitHubClient(cfg["github_token"])
    total_snapshots = 0

    for topic in topics:
        print(f"[搜索] {topic}")
        try:
            repos = gh.search_by_topic(topic, min_stars=min_stars, per_page=per_page)
            print(f"  → {len(repos)} 个仓库")
            for repo in repos:
                repo_id = upsert_repo(conn, repo)
                insert_snapshot(conn, repo_id, repo["current_stars"])
                total_snapshots += 1
        except Exception as e:
            print(f"  [错误] {e}")

    print(f"[入库] {total_snapshots} 条快照")

    # 4. 获取 Top 项目
    top_repos = get_top_repos_by_growth(
        conn, days=reanalyze_days, min_stars=min_stars,
        limit=max_analyze, start_date=start_date, end_date=end_date,
    )
    if not top_repos:
        print("[分析] 没有符合条件的仓库")
        if start_date or end_date:
            print(f"  提示: 当前时间筛选为 start={start_date}, end={end_date}，可放宽范围")
        conn.close()
        return

    # 过滤已分析的
    to_analyze = [r for r in top_repos if not r.get("last_analyzed_at")]
    if not to_analyze:
        to_analyze = top_repos[:max_analyze]

    print(f"[分析] {len(to_analyze)} 个仓库")

    # 5. 分析并生成文档
    time_filter_dict = {"start_date": start_date or "", "end_date": end_date or ""}
    results = []

    for i, repo in enumerate(to_analyze, 1):
        print(f"[{i}/{len(to_analyze)}] {repo['full_name']} (⭐{repo['current_stars']})")
        try:
            owner, name = repo["full_name"].split("/", 1)
            readme = gh.get_readme(owner, name)

            topics_list = json.loads(repo.get("topics", "[]")) if isinstance(repo.get("topics"), str) else repo.get("topics", [])
            analysis = analyze_repo(
                api_key=cfg["anthropic_api_key"],
                base_url=cfg.get("anthropic_base_url", "https://token-plan-cn.xiaomimimo.com/anthropic"),
                description=repo.get("description", ""),
                topics=topics_list,
                readme=readme,
                model=model,
                max_chars=readme_max_chars,
            )
            results.append((repo, analysis))

            # 生成单个 HTML
            html = generate_repo_html(repo, analysis)
            safe_name = repo["full_name"].replace("/", "__")
            write_output(output_dir, os.path.join(repos_subdir, f"{safe_name}.html"), html)

            mark_analyzed(conn, repo["repo_id"])

        except Exception as e:
            print(f"  [错误] {e}")

    # 6. 生成汇总页面
    if results:
        index_html = generate_index_html(
            results, datetime.now().strftime("%Y-%m-%d %H:%M"),
            topics, time_filter_dict,
        )
        write_output(output_dir, "index.html", index_html)
        print(f"[报告] {output_dir}/index.html")

    conn.close()

    print("\n" + "=" * 50)
    print(f"快照: {total_snapshots} | 分析: {len(results)} | 文档: {len(results)+1}")
    print(f"输出: {os.path.abspath(output_dir)}")
    print("=" * 50)


if __name__ == "__main__":
    main()
