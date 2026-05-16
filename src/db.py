import json
import sqlite3


def init_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS repos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            github_id INTEGER UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            description TEXT,
            html_url TEXT,
            language TEXT,
            topics TEXT,
            homepage_url TEXT,
            license TEXT,
            github_created TEXT,
            first_seen_at TEXT DEFAULT (datetime('now')),
            last_seen_at TEXT DEFAULT (datetime('now')),
            last_analyzed_at TEXT,
            current_stars INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS star_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_id INTEGER NOT NULL,
            star_count INTEGER NOT NULL,
            recorded_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (repo_id) REFERENCES repos(id)
        );
        CREATE INDEX IF NOT EXISTS idx_repos_stars ON repos(current_stars DESC);
        CREATE INDEX IF NOT EXISTS idx_repos_analyzed ON repos(last_analyzed_at);
        CREATE INDEX IF NOT EXISTS idx_snapshots_repo_time ON star_snapshots(repo_id, recorded_at);
    """)
    return conn


def upsert_repo(conn, repo_data):
    cur = conn.cursor()
    cur.execute("SELECT id FROM repos WHERE github_id = ?", (repo_data["github_id"],))
    row = cur.fetchone()
    topics_json = json.dumps(repo_data.get("topics", []), ensure_ascii=False)
    if row:
        repo_id = row["id"]
        cur.execute("""
            UPDATE repos SET full_name=?, description=?, html_url=?, language=?,
                   topics=?, homepage_url=?, license=?, current_stars=?,
                   last_seen_at=datetime('now')
            WHERE id=?
        """, (
            repo_data["full_name"], repo_data["description"], repo_data["html_url"],
            repo_data["language"], topics_json, repo_data["homepage_url"],
            repo_data["license"], repo_data["current_stars"], repo_id,
        ))
    else:
        cur.execute("""
            INSERT INTO repos (github_id, full_name, description, html_url, language,
                               topics, homepage_url, license, github_created, current_stars)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            repo_data["github_id"], repo_data["full_name"], repo_data["description"],
            repo_data["html_url"], repo_data["language"], topics_json,
            repo_data["homepage_url"], repo_data["license"],
            repo_data["github_created"], repo_data["current_stars"],
        ))
        repo_id = cur.lastrowid
    conn.commit()
    return repo_id


def insert_snapshot(conn, repo_id, star_count):
    conn.execute(
        "INSERT INTO star_snapshots (repo_id, star_count) VALUES (?, ?)",
        (repo_id, star_count),
    )
    conn.commit()


def get_top_repos_by_growth(conn, days=7, min_stars=100, limit=50, start_date=None, end_date=None):
    where_clauses = ["r.current_stars >= ?"]
    params = [min_stars]

    if start_date:
        where_clauses.append("r.github_created >= ?")
        params.append(start_date)
    if end_date:
        where_clauses.append("r.github_created <= ?")
        params.append(end_date)

    where_sql = " AND ".join(where_clauses)
    params.extend([days, limit])

    rows = conn.execute(f"""
        SELECT r.id AS repo_id, r.full_name, r.description, r.topics, r.html_url,
               r.current_stars, r.last_analyzed_at, r.github_created,
               COALESCE(r.current_stars - s_old.star_count, 0) AS growth,
               (COALESCE(r.current_stars - s_old.star_count, 0) * 0.6
                + r.current_stars * 0.4) AS score
        FROM repos r
        LEFT JOIN (
            SELECT repo_id, star_count,
                   ROW_NUMBER() OVER (PARTITION BY repo_id ORDER BY recorded_at ASC) AS rn
            FROM star_snapshots
            WHERE recorded_at <= datetime('now', '-' || ? || ' days')
        ) s_old ON s_old.repo_id = r.id AND s_old.rn = 1
        WHERE {where_sql}
        ORDER BY score DESC
        LIMIT ?
    """, params)
    return [dict(r) for r in rows]


def get_unanalyzed_repos(conn, reanalyze_days=7, limit=15):
    rows = conn.execute("""
        SELECT id AS repo_id, full_name, description, topics, html_url,
               current_stars, last_analyzed_at
        FROM repos
        WHERE last_analyzed_at IS NULL
           OR last_analyzed_at < datetime('now', '-' || ? || ' days')
        ORDER BY current_stars DESC
        LIMIT ?
    """, (reanalyze_days, limit))
    return [dict(r) for r in rows]


def mark_analyzed(conn, repo_id):
    conn.execute(
        "UPDATE repos SET last_analyzed_at = datetime('now') WHERE id = ?",
        (repo_id,),
    )
    conn.commit()
