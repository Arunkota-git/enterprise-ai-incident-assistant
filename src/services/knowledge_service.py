from pathlib import Path

from src.retrieval.retriever import (
    create_runbook_retriever,
    retrieve_runbook_context_with_scores,
)


# ---------------------------------------------------------
# Project paths
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RUNBOOK_DIRECTORY = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "runbooks"
)


# ---------------------------------------------------------
# Cached vector store
# ---------------------------------------------------------

_vector_store = None


def get_runbook_vector_store():
    """
    Build the development vector store once and reuse it.

    Later this implementation will be replaced by a
    persistent vector database such as pgvector.
    """

    global _vector_store

    if _vector_store is None:

        _vector_store = create_runbook_retriever(
            str(RUNBOOK_DIRECTORY)
        )

    return _vector_store


# ---------------------------------------------------------
# Runbook search service
# ---------------------------------------------------------

def search_runbook_knowledge(
    query: str,
    service: str,
    environment: str = "production",
    k: int = 3,
) -> dict:
    """
    Retrieve operational knowledge from enterprise runbooks.

    Returns evidence only. It does not call an LLM.
    """

    if not query.strip():
        raise ValueError(
            "Runbook search query cannot be empty"
        )

    k = max(
        1,
        min(k, 5),
    )

    vector_store = get_runbook_vector_store()

    results = retrieve_runbook_context_with_scores(
        query=query,
        vector_store=vector_store,
        k=k,
        service=service,
        environment=environment,
    )

    evidence = []

    for document, score in results:

        evidence.append(
            {
                "score": round(
                    float(score),
                    4,
                ),
                "document_id": document.metadata.get(
                    "document_id"
                ),
                "service": document.metadata.get(
                    "service"
                ),
                "environment": document.metadata.get(
                    "environment"
                ),
                "section": document.metadata.get(
                    "heading_2"
                ),
                "subsection": document.metadata.get(
                    "heading_3"
                ),
                "chunk_index": document.metadata.get(
                    "chunk_index"
                ),
                "version": document.metadata.get(
                    "version"
                ),
                "source": document.metadata.get(
                    "source"
                ),
                "content": document.page_content,
            }
        )

    return {
        "query": query,
        "service": service,
        "environment": environment,
        "result_count": len(evidence),
        "results": evidence,
    }