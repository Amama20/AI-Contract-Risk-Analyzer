"""
Vector Search / Semantic Search service (Bonus: also underpins RAG-based Q&A).

Uses ChromaDB with a local sentence-transformers embedding model, so semantic
search works fully offline with no API key. Each document's chunks are stored in
a single persistent collection, filtered by document_id at query time.
"""
import logging
from typing import List, Optional

from app.config import settings
from app.services.document_processor import chunk_text

logger = logging.getLogger("vector_store")

_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if _collection is not None:
        return _collection

    import chromadb
    from chromadb.utils import embedding_functions

    _client = chromadb.PersistentClient(path=settings.VECTOR_DIR)
    embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.EMBEDDING_MODEL
    )
    _collection = _client.get_or_create_collection(
        name="contract_chunks", embedding_function=embed_fn
    )
    return _collection


def index_document(document_id: str, filename: str, text: str) -> int:
    """Chunks and embeds a document's text. Returns number of chunks indexed."""
    try:
        collection = _get_collection()
        chunks = chunk_text(text)
        if not chunks:
            return 0

        # Remove any previous chunks for this document (re-analysis case).
        try:
            collection.delete(where={"document_id": document_id})
        except Exception:
            pass

        ids = [f"{document_id}_{i}" for i in range(len(chunks))]
        metadatas = [{"document_id": document_id, "filename": filename, "chunk_index": i}
                     for i in range(len(chunks))]
        collection.add(ids=ids, documents=chunks, metadatas=metadatas)
        return len(chunks)
    except Exception as e:  # noqa: BLE001
        logger.warning("Vector indexing failed (semantic search will be degraded): %s", e)
        return 0


def semantic_search(query: str, document_id: Optional[str] = None, top_k: int = 5) -> List[dict]:
    """Returns list of {document_id, filename, snippet, score}. Lower distance = better match,
    converted here to a 0-1 similarity-like score for display."""
    try:
        collection = _get_collection()
        where = {"document_id": document_id} if document_id else None
        results = collection.query(query_texts=[query], n_results=top_k, where=where)
    except Exception as e:  # noqa: BLE001
        logger.warning("Semantic search failed: %s", e)
        return []

    output = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0] if results.get("distances") else [0] * len(docs)

    for doc, meta, dist in zip(docs, metas, dists):
        similarity = max(0.0, 1.0 - dist / 2)  # rough normalization for display purposes
        output.append({
            "document_id": meta.get("document_id"),
            "filename": meta.get("filename"),
            "snippet": doc[:500],
            "score": round(similarity, 3),
        })
    return output


def delete_document(document_id: str):
    try:
        collection = _get_collection()
        collection.delete(where={"document_id": document_id})
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to delete vectors for document %s: %s", document_id, e)
