from __future__ import annotations

import base64
import json
import math
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        environment_key = os.environ.get("INFRAI_API_KEY")
        self.key = key or environment_key or ""
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            request = urllib.request.Request(self.base_url + path, data=payload, method=method)
            request.add_header("Authorization", f"Bearer {self.key}")
            request.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
                    headers = response.headers
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read()
                headers = error.headers
            except urllib.error.URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error.reason), 503) from error
            envelope = json.loads(raw.decode() or "{}")
            if status == 429:
                retry_after = headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("RETRY_LIMIT", {"path": path}, 429)


@dataclass(frozen=True)
class ResearchNote:
    source_id: str
    title: str
    url: str
    excerpt: str
    event_id: str
    asset_kind: str
    moderation_status: str


def cosine(left: list[float], right: list[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right))
    denominator = math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right))
    return numerator / denominator if denominator else 0.0


def distinct_notes(notes: list[ResearchNote], embeddings: list[list[float]], threshold: float = 0.92) -> list[ResearchNote]:
    kept: list[ResearchNote] = []
    kept_vectors: list[list[float]] = []
    for note, vector in zip(notes, embeddings):
        if all(cosine(vector, prior) < threshold for prior in kept_vectors):
            kept.append(note)
            kept_vectors.append(vector)
    return kept


def collect_research(query: str, bucket: str = "game-research") -> dict[str, Any]:
    client = InfraiClient()
    client.request("POST", "/v1/storage/bucket/create", {"name": bucket})
    search = client.request("POST", "/v1/web/search", {"query": query, "max_results": 8, "include_domains": [], "exclude_domains": []})
    results = search["data"]["results"]
    notes: list[ResearchNote] = []
    for index, result in enumerate(results):
        page = client.request("POST", "/v1/web/scrape", {"url": result["url"], "format": "markdown"})["data"]
        notes.append(ResearchNote(str(index), result.get("title", result["url"]), result["url"], page.get("content", "")[:1200], "live-event-research", "player-generated-asset", "pending-review"))
    texts = [f"{note.title}\n{note.excerpt}" for note in notes]
    embeddings = [client.request("POST", "/v1/embeddings", {"input": text, "model": "text-embedding-3-small"})["data"]["embedding"] for text in texts]
    unique = distinct_notes(notes, embeddings)
    dimension = len(embeddings[0]) if embeddings else 1
    client.request("POST", "/v1/vector/collection/create", {"collection": "game-research-citations", "dimension": dimension, "metric": "cosine", "metadata": {"domain": "game-backend"}})
    client.request("POST", "/v1/vector/upsert", {"collection": "game-research-citations", "vectors": [{"id": note.source_id, "values": vector, "metadata": {"title": note.title, "url": note.url, "event_id": note.event_id, "asset_kind": note.asset_kind, "moderation_status": note.moderation_status}} for note, vector in zip(unique, embeddings)]})
    archive = json.dumps({"query": query, "citations": [note.__dict__ for note in unique]}, indent=2).encode()
    client.request("PUT", f"/v1/storage/object/put/{bucket}/citations.json", {"data_base64": base64.b64encode(archive).decode(), "content_type": "application/json"})
    return {"query": query, "unique_citations": [note.__dict__ for note in unique], "archive_key": "citations.json"}


if __name__ == "__main__":
    print(json.dumps(collect_research(os.environ.get("RESEARCH_QUERY", "player-generated game assets moderation")), indent=2))
