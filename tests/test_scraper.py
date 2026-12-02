"""Offline tests against a fake site (no network). Run: python -m unittest discover tests"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urljoin

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import fetcher as f  # noqa: E402
from discover import parse_catalogue  # noqa: E402
from extract import extract  # noqa: E402
from main import START, run  # noqa: E402
from schema import parse_price, validate  # noqa: E402


def book_page(n, description=True):
    desc = '<div id="product_description"><h2>Product Description</h2></div><p> Nice   book </p>'
    return (f'<p class="price_color">£0.01</p><article class="product_page"><div class="product_main">'
            f'<h1>Book {n}</h1><p class="price_color">£51.77</p><p class="instock availability">\n <i></i>\n'
            f' In stock (22 available)\n </p><p class="star-rating Three"></p></div>'
            f'{desc if description else ""}</article>')


def site():
    pages = {}
    for p in range(1, 5):
        url = urljoin(START, f"page-{p}.html")
        links = ""
        for n in range((p - 1) * 20, p * 20):
            links += f'<article class="product_pod"><h3><a href="b_{n}/index.html">x</a></h3></article>'
            pages[urljoin(url, f"b_{n}/index.html")] = book_page(n)
        pages[url] = links + f'<ul><li class="next"><a href="page-{p + 1}.html">next</a></li></ul>'
    return pages


class FakeSession:
    def __init__(self, pages):
        self.pages, self.headers, self.calls = pages, {}, []

    def get(self, url, timeout):
        assert timeout
        self.calls.append(url)
        item = self.pages.get(url, 404)
        if isinstance(item, list):
            item = item.pop(0)
        if isinstance(item, Exception):
            raise item
        r = requests.Response()
        r.status_code = item if isinstance(item, int) else 200
        r._content = b"" if isinstance(item, int) else item.encode()
        return r


class Tests(unittest.TestCase):
    def setUp(self):
        for name in ("DELAY", "RETRY_WAIT"):
            patch = mock.patch.object(f, name, 0)
            patch.start()
            self.addCleanup(patch.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def go(self, session, bad=False):
        with contextlib.redirect_stdout(io.StringIO()):
            report = run(f.Fetcher(self.tmp / "cache", session), self.tmp / "out", bad)
        return report, json.loads((self.tmp / "out/books.json").read_text(encoding="utf-8"))

    def test_run_and_rerun(self):
        session = FakeSession(site())
        first, books = self.go(session)
        second, again = self.go(session)
        self.assertEqual((first["catalogue_pages"], len(books), first["pages_fetched"]), (3, 60, 63))
        self.assertEqual((second["pages_fetched"], second["cache_hits"]), (0, 63))
        self.assertEqual(books, again)
        self.assertEqual(books[0]["price_gbp"], 51.77)

    def test_bad_url_is_skipped_without_retry(self):
        session = FakeSession(site())
        report, books = self.go(session, bad=True)
        self.assertEqual((report["failed_pages"], len(books)), (1, 60))
        self.assertEqual(sum("does-not-exist" in u for u in session.calls), 1)

    def test_retry_once_on_timeout_and_5xx(self):
        session = FakeSession({"https://a": [requests.Timeout(), "ok"], "https://b": [500, 503]})
        fetch = f.Fetcher(self.tmp, session)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fetch.get("https://a")[0], "ok")
            with self.assertRaises(f.FetchError):
                fetch.get("https://b")
        self.assertEqual(len(session.calls), 4)

    def test_price(self):
        self.assertEqual(parse_price("£51.77"), 51.77)
        self.assertIsNone(parse_price("free"))

    def test_relative_url_and_duplicates(self):
        books, nxt = parse_catalogue(
            '<article class="product_pod"><h3><a href="../x/index.html">x</a></h3></article>',
            "https://s.test/catalogue/page-1.html")
        self.assertEqual((books, nxt), (["https://s.test/x/index.html"], None))
        pages = site()
        pages[START] = pages[START].replace("b_1/", "b_0/")
        self.assertEqual(len(self.go(FakeSession(pages))[1]), 59)

    def test_missing_description(self):
        raw = extract(book_page(1, False), "https://x", "https://y", "2026-01-01T00:00:00Z")
        self.assertEqual(len(raw), 8)
        self.assertIsNone(validate(raw)["description"])

    def test_malformed_fixture(self):
        with self.assertRaises(ValueError):
            extract("<html><p>broken", "https://x", "https://y", "t")
        pages = site()
        url = urljoin(START, "b_5/index.html")
        pages[url] = pages[url].replace("£51.77", "N/A")
        report, books = self.go(FakeSession(pages))
        self.assertEqual((report["invalid_records"], len(books)), (1, 59))


if __name__ == "__main__":
    unittest.main()
