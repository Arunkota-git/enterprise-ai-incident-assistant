from pathlib import Path

from langchain_core.documents import Document


def load_markdown_runbooks(
    directory: str,
) -> list[Document]:
    """
    Load Markdown runbooks from the supplied directory.
    """

    runbook_directory = Path(directory)

    if not runbook_directory.exists():
        raise FileNotFoundError(
            f"Runbook directory does not exist: "
            f"{runbook_directory}"
        )

    documents = []

    for file_path in runbook_directory.glob("*.md"):

        content = file_path.read_text(
            encoding="utf-8"
        )

        document = Document(
            page_content=content,
            metadata={
                "source": file_path.name,
                "source_path": str(file_path),
                "file_type": "markdown",
            },
        )

        documents.append(document)

    return documents