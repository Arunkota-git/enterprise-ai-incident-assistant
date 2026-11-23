from src.retrieval.pgvector_store import (
    search_runbook_chunks,
)


def search_runbook_knowledge(
    query: str,
    service: str,
    environment: str = "production",
    k: int = 3,
) -> dict:
    """
    Search persistent enterprise runbook knowledge
    stored in PostgreSQL + pgvector.
    """

    if not query.strip():
        raise ValueError(
            "Runbook search query cannot be empty"
        )

    k = max(
        1,
        min(k, 5),
    )

    rows = search_runbook_chunks(
        query=query,
        service=service,
        environment=environment,
        k=k,
    )

    results = []

    for row in rows:

        results.append(
            {
                "document_id": row[0],
                "service": row[1],
                "environment": row[2],
                "section": row[3],
                "subsection": row[4],
                "chunk_index": row[5],
                "version": row[6],
                "source": row[7],
                "content": row[8],
                "score": round(
                    float(row[9]),
                    4,
                ),
            }
        )

    return {
        "query": query,
        "service": service,
        "environment": environment,
        "result_count": len(results),
        "results": results,
    }