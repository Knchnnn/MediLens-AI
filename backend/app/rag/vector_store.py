
import hashlib

import chromadb
from sentence_transformers import SentenceTransformer


CHROMA_PATH = "medical_knowledge_db"

client = chromadb.PersistentClient(path=CHROMA_PATH)

collection = client.get_or_create_collection(
    name="medical_knowledge"
)

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


def store_documents(documents):
    """
    Store or update medical knowledge chunks in ChromaDB.

    Existing chunks with matching IDs are updated.
    Local documents remain compatible.
    """

    all_chunks = []
    all_metadata = []
    all_ids = []

    for document in documents:

        chunks = document["chunks"]
        source = document["source"]

        source_url = document.get("source_url", "")
        title = document.get("title", source)

        source_identifier = source_url or source

        source_hash = hashlib.sha256(
            source_identifier.encode("utf-8")
        ).hexdigest()[:16]

        for index, chunk in enumerate(chunks):

            all_chunks.append(chunk)

            all_metadata.append({
                "source": source,
                "title": title,
                "source_url": source_url,
                "chunk_index": index
            })

            all_ids.append(
                f"{source_hash}_{index}"
                if source_url
                else f"{source}_{index}"
            )

    if not all_chunks:
        return 0

    # Generate embeddings.
    embeddings = embedding_model.encode(
        all_chunks
    ).tolist()

    # Update existing records and insert new records.
    collection.upsert(
        documents=all_chunks,
        metadatas=all_metadata,
        ids=all_ids,
        embeddings=embeddings
    )

    # Remove obsolete chunks belonging to refreshed web sources.
    for document in documents:

        source_url = document.get("source_url", "")

        if not source_url:
            continue

        source_hash = hashlib.sha256(
            source_url.encode("utf-8")
        ).hexdigest()[:16]

        current_ids = [
            f"{source_hash}_{index}"
            for index in range(len(document["chunks"]))
        ]

        existing = collection.get(
            where={"source_url": source_url},
            include=["metadatas"]
        )

        obsolete_ids = [
            record_id
            for record_id in existing["ids"]
            if record_id not in current_ids
        ]

        if obsolete_ids:
            collection.delete(ids=obsolete_ids)

    return len(all_chunks)

    
