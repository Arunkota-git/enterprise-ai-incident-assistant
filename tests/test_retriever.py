import pytest

from src.retrieval.retriever import (
    create_runbook_retriever,
    retrieve_runbook_context,
)


@pytest.mark.integration
def test_retriever_returns_relevant_payment_runbook():

    vector_store = create_runbook_retriever(
        "data/raw/runbooks"
    )

    query = (
        "Payment transactions are failing because "
        "database connections are timing out and "
        "the connection pool is nearly exhausted."
    )

    results = retrieve_runbook_context(
        query=query,
        vector_store=vector_store,
        k=3,
    )

    assert len(results) > 0

    first_result = results[0]

    print(
        "\nTOP RESULT:"
    )

    print(
        first_result.page_content
    )

    print(
        "\nMETADATA:"
    )

    print(
        first_result.metadata
    )

    assert (
        first_result.metadata["service"]
        == "payment-service"
    )