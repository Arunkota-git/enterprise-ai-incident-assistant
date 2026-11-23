import pytest

from src.retrieval.embeddings import embed_text
from src.retrieval.similarity import cosine_similarity


@pytest.mark.integration
def test_semantically_similar_text_has_higher_similarity():

    text_a = (
        "Database connection pool utilisation "
        "is above 95%."
    )

    text_b = (
        "The service has almost exhausted all "
        "available database connections."
    )

    text_c = (
        "Customers are unable to reset "
        "their passwords."
    )

    vector_a = embed_text(text_a)
    vector_b = embed_text(text_b)
    vector_c = embed_text(text_c)

    similarity_ab = cosine_similarity(
        vector_a,
        vector_b,
    )

    similarity_ac = cosine_similarity(
        vector_a,
        vector_c,
    )

    print(
        "\nA ↔ B similarity:",
        similarity_ab,
    )

    print(
        "A ↔ C similarity:",
        similarity_ac,
    )

    assert similarity_ab > similarity_ac