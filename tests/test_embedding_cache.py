
from unittest.mock import patch

import pytest


@pytest.fixture
def store(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_API_KEY",
        "test-key",
    )

    from src.retrieval import pgvector_store

    pgvector_store.embedding_cache.clear()

    yield pgvector_store

    pgvector_store.embedding_cache.clear()


# 1. Verify repeated queries use the cache

def test_repeated_query_uses_cache(store):

    with patch.object(
        store,
        "embed_text",
        return_value=[0.1] * 3072,
    ) as mock_embed:

        first = store.get_cached_embedding(
            "Payment database timeout"
        )

        second = store.get_cached_embedding(
            "Payment database timeout"
        )

        assert first == second
        assert len(first) == 3072
        assert mock_embed.call_count == 1


# 2. Verify different queries generate embeddings

def test_different_queries_generate_embeddings(store):

    with patch.object(
        store,
        "embed_text",
        return_value=[0.1] * 3072,
    ) as mock_embed:

        store.get_cached_embedding(
            "Payment database timeout"
        )

        store.get_cached_embedding(
            "Order service failure"
        )

        assert mock_embed.call_count == 2


# 3. Verify cached embeddings cannot be corrupted

def test_cached_embedding_cannot_be_modified(store):

    with patch.object(
        store,
        "embed_text",
        return_value=[0.1] * 3072,
    ) as mock_embed:

        first = store.get_cached_embedding(
            "Payment timeout"
        )

        first[0] = 999

        second = store.get_cached_embedding(
            "Payment timeout"
        )

        assert second[0] == 0.1
        assert mock_embed.call_count == 1
