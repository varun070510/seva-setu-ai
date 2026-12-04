from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.rag.ingest import ingest_knowledge_base  # noqa: E402
from app.rag.qdrant_store import reset_qdrant_client  # noqa: E402


def main() -> None:
    try:
        count = ingest_knowledge_base()
        print(f"Indexed {count} RAG chunks into Qdrant.")
    finally:
        reset_qdrant_client()


if __name__ == "__main__":
    main()
