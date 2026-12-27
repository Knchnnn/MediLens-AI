
from pathlib import Path


def load_medical_documents(folder_path):
    """
    Load medical knowledge documents from a folder.
    Currently supports TXT and Markdown files.
    """

    folder = Path(folder_path)

    if not folder.exists():
        raise FileNotFoundError(
            f"Knowledge folder not found: {folder}"
        )

    documents = []

    supported_extensions = [".txt", ".md"]

    for file_path in folder.iterdir():

        if file_path.suffix.lower() not in supported_extensions:
            continue

        try:
            content = file_path.read_text(
                encoding="utf-8"
            )

            if not content.strip():
                continue

            documents.append({
                "text": content,
                "source": file_path.name
            })

        except (OSError, UnicodeDecodeError) as error:
            print(
                f"Could not read {file_path.name}: {error}"
            )

    return documents


def split_into_chunks(
    text,
    chunk_size=500,
    overlap=100
):
    """
    Split text into overlapping word-based chunks.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks
