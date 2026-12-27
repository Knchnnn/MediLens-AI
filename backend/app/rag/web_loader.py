
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from datetime import datetime, timezone


# Only allow approved medical information websites.
ALLOWED_DOMAINS = {
    "medlineplus.gov",
    "www.who.int",
    "www.nhs.uk",
}


def validate_url(url):
    """Check whether a URL belongs to an approved source."""

    parsed_url = urlparse(url)

    if parsed_url.scheme != "https":
        raise ValueError("Only HTTPS URLs are allowed.")

    if parsed_url.hostname not in ALLOWED_DOMAINS:
        raise ValueError("This medical website is not approved.")

    return True


def fetch_medical_article(url):
    """
    Download and extract readable medical article content.
    Returns text and source metadata.
    """

    validate_url(url)

    headers = {
        "User-Agent": "MediLensAI/1.0 (Educational Medical Research Project)"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")

        if "text/html" not in content_type.lower():
            raise ValueError(
                "The URL did not return an HTML webpage."
            )

        # Parse webpage HTML.
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove unnecessary webpage elements.
        for element in soup.find_all([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form"
        ]):
            element.decompose()

        # Locate the main article content.
        main_content = (
            soup.find("main")
            or soup.find("article")
            or soup.find(attrs={"role": "main"})
            or soup.body
        )

        if main_content is None:
            raise ValueError("Could not find article content.")

        # Extract article title.
        title_tag = main_content.find("h1") or soup.find("h1")

        title = (
            title_tag.get_text(" ", strip=True)
            if title_tag
            else soup.title.get_text(" ", strip=True)
            if soup.title
            else "Medical Article"
        )

        # Extract article paragraphs, headings and list items.
        content_parts = []

        for element in main_content.find_all([
            "h1",
            "h2",
            "h3",
            "p",
            "li"
        ]):

            text = element.get_text(" ", strip=True)

            if not text:
                continue

            # Stop before bibliography/reference sections.
            if element.name in ["h1", "h2", "h3"]:
                heading = text.lower().strip()

                if heading in [
                    "references",
                    "bibliography",
                    "sources",
                    "references and sources"
                ]:
                    break

            content_parts.append(text)

        # Combine extracted content.
        article_text = "\n".join(content_parts)

        # Clean common encoding artifacts.
        article_text = article_text.replace("\u00c2", "")
        article_text = article_text.replace("\xa0", " ")
        article_text = article_text.replace("\ufffd", "")

        # Remove excessive blank lines.
        article_text = "\n".join(
            line.strip()
            for line in article_text.splitlines()
            if line.strip()
        )

        # Validate extracted content.
        if len(article_text) < 200:
            raise ValueError(
                "Extracted content is too short. "
                "The website may have blocked or changed its page."
            )

        return {
            "title": title,
            "text": article_text,
            "source": urlparse(url).hostname,
            "url": url,
            "fetched_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except requests.RequestException as error:
        raise RuntimeError(
            f"Unable to download medical article: {error}"
        ) from error
