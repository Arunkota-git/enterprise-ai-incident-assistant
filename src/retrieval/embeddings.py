from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
)

from src.config import (
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
)


embedding_model = GoogleGenerativeAIEmbeddings(
    model=EMBEDDING_MODEL,
    google_api_key=GEMINI_API_KEY,
)


def embed_text(
    text: str,
) -> list[float]:
    """
    Convert a single text string into an embedding vector.
    """

    return embedding_model.embed_query(
        text
    )


def embed_documents(
    texts: list[str],
) -> list[list[float]]:
    """
    Convert multiple document chunks into embedding vectors.
    """

    return embedding_model.embed_documents(
        texts
    )