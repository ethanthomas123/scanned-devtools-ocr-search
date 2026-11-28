"""OCR and retrieval workflow for scanned developer documents."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def post(self, path: str, body: Mapping[str, Any]) -> dict[str, Any]:
        payload = __import__("json").dumps(body).encode("utf-8")
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=payload,
                method="POST",
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status == 429 and attempt < 2:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                if status >= 500:
                    raise
            except URLError:
                raise

            envelope = __import__("json").loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "request rejected"}
                raise InfraiError(str(detail.get("code", "REQUEST_REJECTED")), detail, status)
            if status >= 500:
                raise RuntimeError(f"Infrai transport status {status}")
            return envelope
        raise RuntimeError("request retry budget exhausted")


@dataclass(frozen=True)
class DocumentRequest:
    pdf: str
    query: str
    language: str = "eng"


@dataclass(frozen=True)
class SearchHit:
    text: str
    score: float


class DocumentSearchService:
    def __init__(self, client: InfraiClient, embedding_client: Any, collection: str = "developer-documents") -> None:
        self.client = client
        self.embedding_client = embedding_client
        self.collection = collection

    def _embedding(self, text: str) -> list[float]:
        result = self.embedding_client.embeddings.create(model="text-embedding-3-small", input=text)
        return list(result.data[0].embedding)

    def extract_and_search(self, request: DocumentRequest) -> list[SearchHit]:
        ocr = self.client.post("/v1/pdf/ocr", {"pdf": request.pdf, "lang": request.language})
        text = str(ocr["data"].get("text", ""))
        if not text.strip():
            return []
        vector = self._embedding(request.query)
        result = self.client.post(
            "/v1/vector/query",
            {"collection": self.collection, "embedding": vector, "top_k": 5, "include_metadata": True},
        )
        hits = result["data"].get("items", [])
        return [SearchHit(str(item.get("metadata", {}).get("text", "")), float(item.get("score", 0))) for item in hits]


def build_service() -> DocumentSearchService:
    key = os.environ["INFRAI_API_KEY"]
    from openai import OpenAI

    embedding_client = OpenAI(api_key=key, base_url="https://api.infrai.cc/v1")
    return DocumentSearchService(InfraiClient(key), embedding_client)
