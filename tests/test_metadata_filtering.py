import pytest

from src.retrieval.retriever import (
    create_runbook_retriever,
    retrieve_runbook_context,
)


@pytest.mark.integration
def test_retrieval_filters_by_service():

    vector_store = create_runbook_retriever(
        "data/raw/runbooks"
    )

    query = (
        "Database connections are timing out. "
        "Check logs, database connectivity and "
        "recent deployments."
    )

    results = retrieve_runbook_context(
        query=query,
        vector_store=vector_store,
        k=3,
        service="payment-service",
        environment="production",
    )

    print(
        "\nFILTERED RESULTS"
    )

    for document in results:

        print(
            "\n--------------------------"
        )

        print(
            "SERVICE:",
            document.metadata.get("service"),
        )

        print(
            "SECTION:",
            document.metadata.get("heading_2"),
        )

        print(
            "CHUNK:",
            document.metadata.get("chunk_index"),
        )

        print(
            document.page_content
        )

    assert len(results) > 0

    for document in results:

        assert (
            document.metadata["service"]
            == "payment-service"
        )

        assert (
            document.metadata["environment"]
            == "production"
        )