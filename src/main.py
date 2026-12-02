"""Entry point: python src/main.py"""
from fetcher import Fetcher

START = "https://books.toscrape.com/catalogue/page-1.html"

if __name__ == "__main__":
    Fetcher().get(START, "catalogue-page-1.html")
