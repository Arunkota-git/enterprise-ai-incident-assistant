import pytest

from src.retrieval.embeddings import embed_text


@pytest.mark.integration
def test_embed_text_returns_vector():

    vector = embed_text(
        "Database connection pool utilisation is above 90%."
    )

    print(
        "\nVECTOR LENGTH:",
        len(vector),
    )

    print(
        "FIRST 10 VALUES:",
        vector[:10],
    )

    assert isinstance(vector, list)
    assert len(vector) > 0
    assert isinstance(vector[0], float)