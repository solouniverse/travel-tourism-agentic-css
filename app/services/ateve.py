import os
import requests


def search(query, domains=None):
    key = os.getenv("ATEVE_API_KEY")

    if not key:
        raise ValueError("ATEVE_API_KEY environment variable is not set in .env.")

    base = os.getenv("ATEVE_BASE_URL", "https://api.ateve.com")
    version = os.getenv("ATEVE_API_VERSION", "v1")
    url = f"{base.rstrip('/')}/{version}/search"
    headers = {"Authorization": f"Bearer {key}"}
    payload = {
        "query": query,
        "max_results": 10,
        "content": {"hightlight": True, "text": {"max_characters": 5000}},
    }

    if domains:
        payload["include_domains"] = domains

    response = requests.post(url=url, headers=headers, json=payload)

    if not response.ok:
        raise RuntimeError(
            f"Ateve returned HTTP {response.status_code}; check credetials, access and API version. Response: {response.text}"
        )

    data = response.json()

    if not isinstance(data.get("results"), list):
        raise ValueError("Unexpected Ateve response: expected results list")

    return data["results"]


def evidence(results, compact=True):
    blocks = []
    for i, r in enumerate(results, 1):
        highlights = r.get("highlights") or []
        excerpt = (
            "\n".join(highlights) if isinstance(highlights, list) else str(highlights)
        )
        body = (
            (excerpt or r.get("snippet"))
            if compact
            else (r.get("text") or r.get("snippet") or excerpt)
        )
        date = (
            r.get("published_date")
            or r.get("publishedDate")
            or r.get("published_at")
            or "Not supplied"
        )
        blocks.append(
            f'[{i}] {r.get("title", "Untitled")}\nURL: {r.get("url", "")}\nPublished: {date}\n{body or "No excerpt"}'
        )
    return "\n\n".join(blocks)
