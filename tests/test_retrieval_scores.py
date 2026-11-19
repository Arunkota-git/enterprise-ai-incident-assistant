import pytest

from src.retrieval.retriever import (
    create_runbook_retriever,
    retrieve_runbook_context_with_scores,
)


@pytest.mark.integration
def test_retrieval_scores():

    vector_store = create_runbook_retriever(
        "data/raw/runbooks"
    )

    query = (
        "Payment transactions are failing with "
        "503 errors and database connection pool "
        "utilisation is above 95%. "
        "What should the engineer investigate?"
    )

    results = retrieve_runbook_context_with_scores(
        query=query,
        vector_store=vector_store,
        k=5,
    )

    for document, score in results:

        print(
            "\n================================"
        )

        print(
            "SCORE:",
            score,
        )

        print(
            "SECTION:",
            document.metadata.get("heading_2"),
        )

        print(
            "SUBSECTION:",
            document.metadata.get("heading_3"),
        )

        print(
            "CHUNK:",
            document.metadata.get("chunk_index"),
        )

        print(
            "\nCONTENT:"
        )

        print(
            document.page_content
        )

    assert len(results) > 0