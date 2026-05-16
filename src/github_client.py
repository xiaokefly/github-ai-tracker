import base64
import time
import requests


class GitHubClient:
    def __init__(self, token):
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"Bearer {token}",
        }
        self.base_url = "https://api.github.com"

    def _request(self, url, params=None):
        for attempt in range(3):
            try:
                resp = requests.get(url, headers=self.headers, params=params, timeout=30)
                remaining = int(resp.headers.get("X-RateLimit-Remaining", 5000))
                if remaining < 500:
                    print(f"  [警告] GitHub API 剩余调用次数: {remaining}")
                if resp.status_code == 403:
                    reset = int(resp.headers.get("X-RateLimit-Reset", 0))
                    wait = max(reset - int(time.time()), 60)
                    print(f"  [限流] 等待 {wait} 秒后重试...")
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                time.sleep(1.2)
                return resp.json()
            except requests.exceptions.RequestException as e:
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise
        return None

    def search_by_topic(self, topic, min_stars=100, per_page=100):
        url = f"{self.base_url}/search/repositories"
        params = {
            "q": f"topic:{topic} stars:>={min_stars}",
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
        }
        data = self._request(url, params)
        if not data or "items" not in data:
            return []
        repos = []
        for item in data["items"]:
            repos.append({
                "github_id": item["id"],
                "full_name": item["full_name"],
                "description": item.get("description") or "",
                "html_url": item.get("html_url", ""),
                "language": item.get("language") or "",
                "topics": item.get("topics", []),
                "homepage_url": item.get("homepage") or "",
                "license": (item.get("license") or {}).get("spdx_id") or "",
                "github_created": item.get("created_at", ""),
                "current_stars": item.get("stargazers_count", 0),
            })
        return repos

    def get_readme(self, owner, repo):
        url = f"{self.base_url}/repos/{owner}/{repo}/readme"
        try:
            data = self._request(url)
            if data and "content" in data:
                return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        except Exception:
            pass
        return None
