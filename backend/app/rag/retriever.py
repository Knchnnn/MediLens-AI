
from app.rag.vector_store import collection, embedding_model


def retrieve_medical_knowledge(query, top_k=3, max_distance=1.2):
    if not query or not query.strip():
        return []

    total_documents = collection.count()

    if total_documents == 0:
        return []

    query_embedding = embedding_model.encode(
        [query.strip()]
    ).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(total_documents, top_k * 3),
        include=["documents", "metadatas", "distances"]
    )

    retrieved_documents = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for document, metadata, distance in zip(
        documents, metadatas, distances
    ):
        if distance > max_distance:
            continue

        retrieved_documents.append({
            "text": document,
            "source": metadata.get("source", "Unknown"),
            "title": metadata.get("title", ""),
            "source_url": metadata.get("source_url", ""),
            "distance": distance
        })

    retrieved_documents.sort(key=lambda item: item["distance"])

    return retrieved_documents[:top_k]
