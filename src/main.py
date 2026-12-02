"""Entry point: python src/main.py"""
from discover import discover
from fetcher import Fetcher

START = "https://books.toscrape.com/catalogue/page-1.html"

if __name__ == "__main__":
    found, pages, total, _ = discover(Fetcher(), START)
    print(f"catalogue_pages={pages} discovered={total} unique_urls={len(found)}")
