"""Download every MedlinePlus medical test page. Run again to refresh."""
import re, time, requests
from dotenv import load_dotenv
load_dotenv()
from app.auth.database import db
from app.rag.document_loader import split_into_chunks
from app.rag.web_loader import fetch_medical_article
from app.rag.vector_store import store_documents

INDEX = "https://medlineplus.gov/lab-tests/"

def test_links(html):
    pattern = r'href="(?:(?:https?:)?//(?:www\.)?medlineplus\.gov)?/?lab-tests/([a-z0-9-]+)/?"'
    return sorted({f"{INDEX}{slug}/" for slug in re.findall(pattern, html)})

def main():
    links = test_links(requests.get(INDEX, timeout=30).text)
    if not links:
        raise SystemExit("No test pages found. MedlinePlus may have changed its page layout.")
    failed = 0
    for number, url in enumerate(links, 1):
        try:
            a = fetch_medical_article(url)
            chunks = [f'{a["title"]}. {c}' for c in split_into_chunks(a["text"], 150, 30)]
            store_documents([{"source": "MedlinePlus", "title": a["title"], "source_url": url, "chunks": chunks}])
            db.medical_sources.replace_one({"url": url},
                {"url": url, "title": a["title"], "fetched_at": a["fetched_at"]}, upsert=True)
            print(f"{number}/{len(links)} {a['title']}")
        except Exception as error:
            failed += 1
            print("Skipped", url, error)
        time.sleep(1)  # be polite to the server
    print(f"Done: {len(links) - failed} pages saved, {failed} skipped.")

if __name__ == "__main__":
    main()
