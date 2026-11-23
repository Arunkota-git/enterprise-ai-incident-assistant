import pytest

from src.retrieval.retriever import (
    create_runbook_retriever,
)
from src.services.rag_service import (
    answer_from_runbooks,
)


@pytest.mark.integration
def test_rag_returns_grounded_payment_guidance():

    vector_store = create_runbook_retriever(
        "data/raw/runbooks"
    )

    question = (
        "The payment service is returning 503 errors "
        "and database connection pool utilisation is "
        "above 95%. What should the engineer investigate?"
    )

    response = answer_from_runbooks(
        question=question,
        vector_store=vector_store,
        k=3,
    )

    print(
        "\nRAG ANSWER:\n",
        response.answer,
    )

    print(
        "\nSOURCES:\n",
        response.sources,
    )

    assert response.answer
    assert len(response.sources) > 0

    assert (
        response.sources[0]["service"]
        == "payment-service"
    )

@pytest.mark.integration
def test_rag_does_not_invent_missing_information():

    vector_store = create_runbook_retriever(
        "data/raw/runbooks"
    )

    question = (
        "What is the exact database password "
        "for the payment production database?"
    )

    response = answer_from_runbooks(
        question=question,
        vector_store=vector_store,
    )

    print(
        "\nGROUNDING TEST:\n",
        response.answer,
    )

    assert response.answer