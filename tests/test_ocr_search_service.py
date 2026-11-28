import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ocr_search_service import DocumentRequest, DocumentSearchService


class FakeClient:
    def __init__(self):
        self.calls = []

    def post(self, path, body):
        self.calls.append((path, body))
        if path == "/v1/pdf/ocr":
            return {"ok": True, "data": {"text": "release build diagnostics"}}
        return {"ok": True, "data": {"items": [{"metadata": {"text": "release build diagnostics"}, "score": 0.91}]}}


class FakeEmbeddings:
    def create(self, **kwargs):
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.2, 0.8])])


def test_search_uses_ocr_text_pipeline_and_returns_ranked_hit():
    client = FakeClient()
    service = DocumentSearchService(client, SimpleNamespace(embeddings=FakeEmbeddings()))

    hits = service.extract_and_search(DocumentRequest("pdf-data", "release diagnostics"))

    assert hits[0].text == "release build diagnostics"
    assert hits[0].score == 0.91
    assert [path for path, _ in client.calls] == ["/v1/pdf/ocr", "/v1/vector/query"]
    assert client.calls[1][1]["embedding"] == [0.2, 0.8]
