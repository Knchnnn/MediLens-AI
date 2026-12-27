
from app.rag.web_loader import fetch_medical_article
from app.rag.document_loader import split_into_chunks
from app.rag.vector_store import store_documents


# Approved medical article URLs
MEDICAL_URLS = [
    "https://medlineplus.gov/lab-tests/blood-glucose-test/",
]


def ingest_web_articles():
    documents = []

    for url in MEDICAL_URLS:
        try:
            print(f"\nFetching: {url}")

            article = fetch_medical_article(url)

            chunks = split_into_chunks(
                article["text"],
                chunk_size=400,
                overlap=80
            )

            documents.append({
                "source": article["source"],
                "source_url": article["url"],
                "title": article["title"],
                "chunks": chunks
            })

            print("Title:", article["title"])
            print("Chunks created:", len(chunks))

        except Exception as error:
            print(f"Failed to process {url}: {error}")

    if not documents:
        print("\nNo articles were successfully processed.")
        return

    total = store_documents(documents)

    print("\nWEB INGESTION COMPLETED")
    print("New chunks stored:", total)


if __name__ == "__main__":
    ingest_web_articles()
