"""Follow the catalogue's own "next" link and collect book URLs."""
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def parse_catalogue(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    books = [urljoin(page_url, a["href"]) for a in soup.select("article.product_pod h3 a[href]")]
    nxt = soup.select_one("li.next a[href]")
    return books, urljoin(page_url, nxt["href"]) if nxt else None


def discover(fetcher, start, max_pages=3):
    """Return ({book_url: source_page}, pages_read, discovered, failures)."""
    found, failures = {}, []
    url, pages, total = start, 0, 0
    while url and pages < max_pages:
        try:
            html, _ = fetcher.get(url, f"catalogue-page-{pages + 1}.html")
            books, nxt = parse_catalogue(html, url)
            if not books:
                raise ValueError("no book links found")
        except Exception as exc:
            failures.append({"url": url, "reason": str(exc)})
            break
        pages += 1
        total += len(books)
        for book in books:
            found.setdefault(book, url)  # removes duplicates
        url = nxt
    return found, pages, total, failures
