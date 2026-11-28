from __future__ import annotations

import argparse

from ocr_search_service import DocumentRequest, build_service


def main() -> None:
    parser = argparse.ArgumentParser(description="OCR a scanned PDF and search its extracted text")
    parser.add_argument("pdf", help="PDF reference accepted by the OCR endpoint")
    parser.add_argument("query")
    args = parser.parse_args()
    service = build_service()
    for hit in service.extract_and_search(DocumentRequest(args.pdf, args.query)):
        print(f"{hit.score:.3f}\t{hit.text}")


if __name__ == "__main__":
    main()
