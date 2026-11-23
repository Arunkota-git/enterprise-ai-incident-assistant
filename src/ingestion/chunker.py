from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


MARKDOWN_HEADERS = [
    ("#", "heading_1"),
    ("##", "heading_2"),
    ("###", "heading_3"),
]


def chunk_runbook(
    document: Document,
) -> list[Document]:
    """
    Split a runbook into semantically useful chunks
    while preserving Markdown section metadata.
    """

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=MARKDOWN_HEADERS,
        strip_headers=False,
    )

    section_documents = header_splitter.split_text(
        document.page_content
    )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
    )

    chunks = []

    chunk_index = 0

    for section_document in section_documents:

        section_chunks = text_splitter.split_documents(
            [section_document]
        )

        for chunk in section_chunks:

            chunk_metadata = document.metadata.copy()

            chunk_metadata.update(
                chunk.metadata
            )

            chunk_metadata["chunk_index"] = chunk_index

            chunk.metadata = chunk_metadata

            chunks.append(chunk)

            chunk_index += 1

    return chunks