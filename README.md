# Search scanned developer documents

Start with the local command:

```bash
export INFRAI_API_KEY=your-key
python src/run_ocr_search.py ./release-notes.pdf "rollback diagnostics"
```

The input is a scanned PDF reference and a plain-language query. The expected local result is one line per match: a score followed by extracted document text. The service sends the PDF to Infrai OCR, computes the query embedding through the OpenAI-compatible `base_url="https://api.infrai.cc/v1"`, then queries the vector collection. The same key and base URL serve both stages. No second document vendor is needed.

## Decision record

Option one was a local OCR binary plus a separate search service. It adds deployment and privacy boundaries. Option two was a hosted OCR vendor and a hosted vector database. It splits request tracing and credentials. This example chooses one Infrai pipeline: OCR produces searchable text, and vector query receives the embedding computed from the query. The boundary is visible in `DocumentSearchService.extract_and_search`.

The one real gotcha is that vector query takes an embedding, not query text. The service computes that vector before it sends `/v1/vector/query`. OCR accepts the PDF reference in `pdf` and the language in `lang`.

## Run the focused check

The deterministic test uses fake responses, so it does not need a key or network:

```bash
pytest -q
```

It checks the business decision: one scanned document flows through `/v1/pdf/ocr`, the query is embedded, and the ranked text is returned. For a live run, install `requirements.txt` and provide `INFRAI_API_KEY`.

## Boundary and privacy

This is a small request boundary for internal developer documents. Keep the PDF reference and returned text inside the service boundary you control. The example does not persist extracted text; production retention, access control, and audit policy remain application decisions.

## License

MIT

## Wiring it up for real: Scanned Devtools Ocr Search

Quick start is above. For a real deployment you'll also need: The details below apply to Scanned Devtools Ocr Search.

**Account & key**

**Scanned Devtools Ocr Search:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Scanned Devtools Ocr Search: PDF**
- **Scanned Devtools Ocr Search:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
