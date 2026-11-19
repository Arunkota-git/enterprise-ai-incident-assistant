import pytest

from src.retrieval.retriever import (
    create_runbook_retriever,
    retrieve_runbook_context,
)


@pytest.fixture(scope="module")
def vector_store():

    return create_runbook_retriever(
        "data/raw/runbooks"
    )


TEST_CASES = [
    {
        "question": (
            "Payment API is returning 503 errors and "
            "database connections are timing out."
        ),
        "service": "payment-service",
        "expected_section": "Database Connection Timeout",
    },
    {
        "question": (
            "Customers cannot create orders and "
            "database queries are very slow."
        ),
        "service": "order-service",
        "expected_section": "Database Timeout",
    },
    {
        "question": (
            "Customer profiles cannot be retrieved "
            "and profile API latency has increased."
        ),
        "service": "customer-service",
        "expected_section": "Customer Profile Retrieval Failure",
    },
]


@pytest.mark.integration
@pytest.mark.parametrize(
    "test_case",
    TEST_CASES,
)
def test_retrieval_quality(
    vector_store,
    test_case,
):

    results = retrieve_runbook_context(
        query=test_case["question"],
        vector_store=vector_store,
        k=3,
        service=test_case["service"],
        environment="production",
    )

    print("\nQUESTION:")
    print(test_case["question"])

    print("\nRETRIEVED:")

    for document in results:

        print(
            document.metadata.get("service"),
            "|",
            document.metadata.get("heading_2"),
            "| chunk",
            document.metadata.get("chunk_index"),
        )

    retrieved_sections = {
        document.metadata.get("heading_2")
        for document in results
    }

    assert (
        test_case["expected_section"]
        in retrieved_sections
    )