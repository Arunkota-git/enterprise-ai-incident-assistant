
from threading import Lock

from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
)

from src.config import (
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
)


# Embedding model

embedding_model = GoogleGenerativeAIEmbeddings(
    model=EMBEDDING_MODEL,
    google_api_key=GEMINI_API_KEY,
)


# Protect the shared embedding client

embedding_lock = Lock()


def embed_text(
    text: str,
) -> list[float]:

    with embedding_lock:

        return embedding_model.embed_query(
            text
        )


def embed_documents(
    texts: list[str],
) -> list[list[float]]:

    with embedding_lock:

        return embedding_model.embed_documents(
            texts
        )
