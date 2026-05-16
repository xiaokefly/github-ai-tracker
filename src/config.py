import os
import yaml


def load_config(config_path="config.yaml"):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        raise SystemExit("错误: 环境变量 GITHUB_TOKEN 未设置")

    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if not anthropic_key:
        raise SystemExit("错误: 环境变量 ANTHROPIC_API_KEY 未设置")

    return {
        "github": cfg.get("github", {}),
        "analysis": cfg.get("analysis", {}),
        "output": cfg.get("output", {}),
        "database": cfg.get("database", {}),
        "github_token": github_token,
        "anthropic_api_key": anthropic_key,
        "anthropic_base_url": os.environ.get("ANTHROPIC_BASE_URL"),
    }
