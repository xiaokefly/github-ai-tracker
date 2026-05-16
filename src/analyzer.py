import json
import requests


ANALYSIS_PROMPT = """请分析以下 GitHub 仓库，只返回纯 JSON，不要返回任何其他文字或 markdown 格式。

仓库描述: {description}
主题标签: {topics}
README 摘要:
{readme}

返回格式（严格遵循，不要加 markdown 代码块标记）:
{{"summary":"一句话概述","key_features":["特性1","特性2"],"installation":"安装方式","usage_notes":"使用要点","category":"LLM框架或AI Agent或计算机视觉或自然语言处理或数据处理或模型训练或推理优化或其他"}}"""


def _extract_json(text):
    """从文本中提取 JSON，处理各种边界情况"""
    text = text.strip()
    if not text:
        return None

    # 去掉 markdown 代码块
    if text.startswith("```"):
        lines = text.split("\n")
        # 找到第一个非 ``` 的行和最后一个非 ``` 的行
        start = 1
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip().startswith("```"):
                end = i
                break
        text = "\n".join(lines[start:end]).strip()

    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试找到第一个 { 到最后一个 }
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        try:
            return json.loads(text[start_idx:end_idx + 1])
        except json.JSONDecodeError:
            pass

    return None


def analyze_repo(api_key, base_url, description, topics, readme, model="mimo-v2.5-pro", max_chars=4000):
    readme_truncated = (readme or "")[:max_chars]
    if not readme_truncated and not description:
        return {"summary": "无可用信息", "key_features": [], "installation": "", "usage_notes": "", "category": "其他"}

    topics_str = ", ".join(topics) if topics else "N/A"
    prompt = ANALYSIS_PROMPT.format(
        description=description or "N/A",
        topics=topics_str,
        readme=readme_truncated or description,
    )
    url = f"{base_url}/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}],
    }

    for attempt in range(2):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("content", [{}])[0].get("text", "").strip()

            if not content:
                if attempt == 0:
                    # 第一次空响应，缩短 README 重试
                    prompt = ANALYSIS_PROMPT.format(
                        description=description or "N/A",
                        topics=topics_str,
                        readme=readme_truncated[:2000] or description,
                    )
                    payload["messages"] = [{"role": "user", "content": prompt}]
                    continue
                else:
                    break

            result = _extract_json(content)
            if result:
                return result

            # JSON 解析失败但有文本内容，作为 summary
            print(f"  [警告] JSON 解析失败，使用原始文本")
            return {
                "summary": content[:200],
                "key_features": [],
                "installation": "",
                "usage_notes": "",
                "category": "其他",
            }
        except Exception as e:
            if attempt == 0:
                print(f"  [重试] 请求失败: {e}")
                continue
            print(f"  [错误] 分析失败: {e}")

    # 全部失败，用 description 作为 fallback
    return {
        "summary": description or "分析失败",
        "key_features": [],
        "installation": "",
        "usage_notes": "",
        "category": "其他",
    }
