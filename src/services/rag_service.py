from dataclasses import dataclass
from typing import Any

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
)
from src.retrieval.retriever import (
    retrieve_runbook_context,
)


# ---------------------------------------------------------
# 1. Response model
# ---------------------------------------------------------

@dataclass
class RAGResponse:
    """
    Final response returned by the RAG service.

    answer:
        Grounded LLM answer.

    sources:
        Metadata describing the runbook chunks that
        were retrieved and supplied to the LLM.
    """

    answer: str
    sources: list[dict[str, Any]]


# ---------------------------------------------------------
# 2. Gemini model
# ---------------------------------------------------------

rag_model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    max_retries=2,
)


# ---------------------------------------------------------
# 3. RAG prompt
# ---------------------------------------------------------

rag_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are an enterprise incident knowledge assistant.

Your job is to answer the user's question using ONLY
the supplied runbook context.

Rules:

- Use the runbook context as the source of truth.
- Do not invent procedures.
- Do not invent monitoring results.
- Do not invent system behaviour.
- Do not assume information that is not present in the context.
- If the context does not contain enough information,
  clearly say that the runbook does not provide enough information.
- Give precise and practical operational guidance.
- Do not expose passwords, secrets, API keys, credentials,
  payment-card data, customer PII, or other sensitive information.
- If the question asks for sensitive information,
  state that it should not be provided.
- Do not claim that an incident has been resolved unless the
  supplied context explicitly confirms it.

Runbook context:

{context}
""",
        ),
        (
            "human",
            "{question}",
        ),
    ]
)


# ---------------------------------------------------------
# 4. Format retrieved chunks for the LLM
# ---------------------------------------------------------

def format_context(
    documents: list[Document],
) -> str:
    """
    Convert retrieved runbook chunks into structured text
    that can be supplied to the LLM.

    Each chunk includes useful source information so the model
    understands where the context originated.
    """

    sections = []

    for index, document in enumerate(
        documents,
        start=1,
    ):

        source = document.metadata.get(
            "source",
            "unknown",
        )

        document_id = document.metadata.get(
            "document_id",
            "unknown",
        )

        service = document.metadata.get(
            "service",
            "unknown",
        )

        environment = document.metadata.get(
            "environment",
            "unknown",
        )

        heading_1 = document.metadata.get(
            "heading_1",
            "unknown",
        )

        heading_2 = document.metadata.get(
            "heading_2",
            "unknown",
        )

        heading_3 = document.metadata.get(
            "heading_3",
            "unknown",
        )

        version = document.metadata.get(
            "version",
            "unknown",
        )

        chunk_index = document.metadata.get(
            "chunk_index",
            "unknown",
        )

        sections.append(
            (
                f"[Context {index}]\n"
                f"Document ID: {document_id}\n"
                f"Source: {source}\n"
                f"Service: {service}\n"
                f"Environment: {environment}\n"
                f"Version: {version}\n"
                f"Heading 1: {heading_1}\n"
                f"Heading 2: {heading_2}\n"
                f"Heading 3: {heading_3}\n"
                f"Chunk Index: {chunk_index}\n\n"
                f"{document.page_content}"
            )
        )

    return "\n\n---\n\n".join(
        sections
    )


# ---------------------------------------------------------
# 5. Build source metadata returned to the caller
# ---------------------------------------------------------

def build_sources(
    documents: list[Document],
) -> list[dict[str, Any]]:
    """
    Extract useful source metadata from retrieved chunks.

    This supports auditability, debugging and later
    source citation in the API/application layer.
    """

    sources = []

    for document in documents:

        source = {
            "document_id": document.metadata.get(
                "document_id"
            ),
            "source": document.metadata.get(
                "source"
            ),
            "service": document.metadata.get(
                "service"
            ),
            "environment": document.metadata.get(
                "environment"
            ),
            "section": document.metadata.get(
                "heading_2"
            ),
            "subsection": document.metadata.get(
                "heading_3"
            ),
            "chunk_index": document.metadata.get(
                "chunk_index"
            ),
            "version": document.metadata.get(
                "version"
            ),
            "classification": document.metadata.get(
                "classification"
            ),
            "owner": document.metadata.get(
                "owner"
            ),
        }

        sources.append(
            source
        )

    return sources


# ---------------------------------------------------------
# 6. Normalise Gemini response content
# ---------------------------------------------------------

def extract_text_content(
    response,
) -> str:
    """
    Extract plain text from a Gemini/LangChain response.

    Depending on the provider/version, response.content
    may be either:

    1. A normal string

       "Check the database connection pool."

    2. A list of structured content blocks

       [
           {
               "type": "text",
               "text": "Check the database connection pool."
           }
       ]

    This function converts either format into a clean string.
    """

    content = response.content

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):

        text_parts = []

        for item in content:

            if isinstance(item, str):
                text_parts.append(
                    item
                )

                continue

            if not isinstance(
                item,
                dict,
            ):
                continue

            item_type = item.get(
                "type"
            )

            if item_type == "text":

                text = item.get(
                    "text",
                    ""
                )

                if text:
                    text_parts.append(
                        text
                    )

        return "\n".join(
            text_parts
        ).strip()

    return str(
        content
    ).strip()


# ---------------------------------------------------------
# 7. Main RAG workflow
# ---------------------------------------------------------

def answer_from_runbooks(
    question: str,
    vector_store,
    k: int = 3,
) -> RAGResponse:
    """
    Answer a question using retrieved enterprise runbook
    knowledge.

    Flow:

    Question
        ↓
    Semantic retrieval
        ↓
    Top-K runbook chunks
        ↓
    Context formatting
        ↓
    Gemini
        ↓
    Grounded answer + source metadata
    """

    # -----------------------------------------------------
    # STEP 1:
    # Validate input
    # -----------------------------------------------------

    if not question.strip():

        raise ValueError(
            "Question cannot be empty"
        )


    # -----------------------------------------------------
    # STEP 2:
    # Retrieve semantically relevant runbook chunks
    # -----------------------------------------------------

    documents = retrieve_runbook_context(
        query=question,
        vector_store=vector_store,
        k=k,
    )


    # -----------------------------------------------------
    # STEP 3:
    # Handle no retrieval results
    # -----------------------------------------------------

    if not documents:

        return RAGResponse(
            answer=(
                "No relevant runbook information "
                "was found for this question."
            ),
            sources=[],
        )


    # -----------------------------------------------------
    # STEP 4:
    # Convert retrieved chunks into prompt context
    # -----------------------------------------------------

    context = format_context(
        documents
    )


    # -----------------------------------------------------
    # STEP 5:
    # Build the final augmented prompt
    # -----------------------------------------------------

    prompt_value = rag_prompt.invoke(
        {
            "question": question,
            "context": context,
        }
    )


    # -----------------------------------------------------
    # STEP 6:
    # Generate grounded answer
    # -----------------------------------------------------

    response = rag_model.invoke(
        prompt_value.to_messages()
    )


    # -----------------------------------------------------
    # STEP 7:
    # Normalise provider response
    # -----------------------------------------------------

    answer = extract_text_content(
        response
    )


    # -----------------------------------------------------
    # STEP 8:
    # Return answer + source provenance
    # -----------------------------------------------------

    return RAGResponse(
        answer=answer,
        sources=build_sources(
            documents
        ),
    )

