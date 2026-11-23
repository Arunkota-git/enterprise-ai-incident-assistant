import pytest

from src.retrieval.pgvector_store import search_runbook_chunks


TEST_CASES = [
    {
        "query": "payment API database timeout 503",
        "service": "payment-service",
        "expected_section": "Database Connection Timeout",
    },
    {
        "query": "recent payment deployment may have caused incident",
        "service": "payment-service",
        "expected_section": "Recent Deployment Investigation",
    },
    {
        "query": "payment incident contains customer PII or API keys",
        "service": "payment-service",
        "expected_section": "Security",
    },
]


@pytest.mark.parametrize("test_case", TEST_CASES)
def test_retrieval_quality(test_case):

    results = search_runbook_chunks(
        query=test_case["query"],
        service=test_case["service"],
        k=3,
    )

    sections = [
        result[3]
        for result in results
    ]

    assert (
        test_case["expected_section"]
        in sections
    )