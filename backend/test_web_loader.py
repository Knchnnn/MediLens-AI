
from app.rag.web_loader import fetch_medical_article


url = (
    "https://medlineplus.gov/"
    "lab-tests/blood-glucose-test/"
)

try:
    article = fetch_medical_article(url)

    print("\nARTICLE TITLE:")
    print(article["title"])

    print("\nSOURCE:")
    print(article["source"])

    print("\nSOURCE URL:")
    print(article["url"])

    print("\nEXTRACTED CONTENT:")
    print(article["text"][:2000])

    print("\nCONTENT LENGTH:")
    print(len(article["text"]))

    print("\nWEB LOADER TEST SUCCESSFUL!")

except Exception as error:
    print("\nWEB LOADER TEST FAILED:")
    print(error)
