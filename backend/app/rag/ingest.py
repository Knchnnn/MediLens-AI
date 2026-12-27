
from pathlib import Path

from app.rag.document_loader import (
    load_medical_documents,
    split_into_chunks
)

from app.rag.vector_store import store_documents


def ingest_medical_knowledge():
    # Locate the medical knowledge folder
    backend_dir = Path(__file__).resolve().parents[2]

    knowledge_folder = backend_dir / "medical_knowledge"

    # Load documents
    documents = load_medical_documents(
        knowledge_folder
    )

    if not documents:
        print("No medical documents found.")
        return

    prepared_documents = []

    # Split documents into chunks
    for document in documents:

        chunks = split_into_chunks(
            document["text"],
            chunk_size=500,
            overlap=100
        )

        prepared_documents.append({
            "source": document["source"],
            "chunks": chunks
        })

    # Store chunks in ChromaDB
    total_stored = store_documents(
        prepared_documents
    )

    print("Medical knowledge ingestion completed.")
    print("Documents loaded:", len(documents))
    print("New chunks stored:", total_stored)


if __name__ == "__main__":
    ingest_medical_knowledge()
