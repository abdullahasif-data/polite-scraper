"""Entry point: python src/main.py"""
import json

from discover import discover
from extract import extract
from fetcher import Fetcher

START = "https://books.toscrape.com/catalogue/page-1.html"

if __name__ == "__main__":
    fetcher = Fetcher()
    found, pages, total, _ = discover(fetcher, START)
    print(f"catalogue_pages={pages} discovered={total} unique_urls={len(found)}")
    records = []
    for url, source in found.items():
        html, fetched_at = fetcher.get(url)
        records.append(extract(html, url, source, fetched_at))
    print(json.dumps(records[:1], indent=2, ensure_ascii=False))
    print(f"detail_pages={len(records)}")
