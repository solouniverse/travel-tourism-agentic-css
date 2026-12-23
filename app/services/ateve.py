"""Ateve web search client and evidence formatting."""

import os
import requests


def search(query, domains=None):
    """Search the web through the Ateve API and return the list of results.

    Reads ``ATEVE_API_KEY`` (required), ``ATEVE_BASE_URL`` and
    ``ATEVE_API_VERSION``. Requests up to 10 results with highlights and up to
    5000 characters of page text each. ``domains`` optionally restricts the
    search to those sites.

    Raises ``ValueError`` if the key is missing or the response has no results
    list, and ``RuntimeError`` on a non-2xx response.
    """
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
    """Format search results as numbered evidence blocks for the LLM.

    Each block has the citation number, title, URL, published date and a body.
    With ``compact`` the body is the highlights (or the snippet); without it,
    the full page text is preferred. The numbers match the ``[1]``, ``[2]``
    citations the assistant is asked to use.
    """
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
