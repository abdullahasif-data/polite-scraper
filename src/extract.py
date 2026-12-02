"""Extract the eight raw fields from a book page."""
from bs4 import BeautifulSoup


def extract(html, url, source_page, fetched_at):
    soup = BeautifulSoup(html, "html.parser")
    product = soup.select_one("article.product_page")
    main = product.select_one("div.product_main") if product else None
    if main is None:
        raise ValueError("product area not found")

    def text(node):
        return " ".join(node.get_text().split()) if node else None

    rating = main.select_one("p.star-rating")
    classes = [c for c in rating.get("class", []) if c != "star-rating"] if rating else []
    return {
        "title": text(main.select_one("h1")),
        "product_url": url,
        "price_text": text(main.select_one("p.price_color")),
        "availability_text": text(main.select_one("p.availability")),
        "rating_text": classes[0] if classes else None,
        "description": text(product.select_one("#product_description + p")),
        "source_page": source_page,
        "fetched_at": fetched_at,
    }
