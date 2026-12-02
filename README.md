# The polite scraper

## Target classification
- **Site:** https://books.toscrape.com, a sandbox built for practising scraping (stated on https://toscrape.com).
- **Why:** to practise a fetch → extract → normalize → validate → store → report pipeline.
- **How much:** the first 3 catalogue pages only (60 book pages).
- **Data:** title, URL, price, availability, rating, description, source page, fetch time.
- **Why appropriate:** it is fictional catalogue data on a site published for this purpose, with no personal data.
- **robots.txt:** <!--ROBOTS-->requested once, HTTP 404: no robots file found. A missing file is not permission, it is just a missing file.<!--/ROBOTS-->

I will not reuse this code on another site without checking its rules and terms first.

## Run it
Lane: Python 3.10+ with Requests, Beautiful Soup and Pydantic.

```bash
git clone https://github.com/abdullahasif-data/polite-scraper && cd polite-scraper
pip install -r requirements.txt
python src/main.py
```

Results are written to `output/`: `books.json`, `errors.json`, `run-report.json`.

- Broken-page demo: `python src/main.py --inject-bad-url` (writes to `output/failure-demo/`)
- Tests, offline: `python -m unittest discover tests`
- Fetch fresh pages: delete `cache/`

## Record schema
| Field | Type | Required |
|---|---|---|
| title | non-empty string | yes |
| product_url | https URL, the record's identity | yes |
| price_text | string | yes |
| price_gbp | number ≥ 0 | yes |
| availability_text | string | yes |
| rating_text | One to Five | yes |
| description | string or null | no |
| source_page | https URL | yes |
| fetched_at | UTC timestamp, `YYYY-MM-DDTHH:MM:SSZ` | yes |

## Politeness rules
- **User-agent:** `FlyRankInternship-A9/1.0 (+<repo link from repo_url.txt>)`
- **Delay:** at least 600 ms between real requests
- **Timeout:** 10 seconds
- **Status:** only 200 is parsed and cached
- **Retry:** once, for timeouts, connection errors and 5xx; never for 403 or 404
- **Cache:** pages are saved in `cache/` and reused

## Run report (real run, empty cache)
<!--REPORT-->
```json
{
  "started_at": "2026-12-02T16:11:00Z",
  "duration_seconds": 68.08,
  "catalogue_pages": 3,
  "discovered": 60,
  "pages_fetched": 63,
  "cache_hits": 0,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "failures": []
}
```
<!--/REPORT-->

### With one made-up URL
<!--DEMO-->
```json
{
  "started_at": "2026-12-02T16:12:09Z",
  "duration_seconds": 5.9,
  "catalogue_pages": 3,
  "discovered": 60,
  "pages_fetched": 0,
  "cache_hits": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 1,
  "failures": [
    {
      "url": "https://books.toscrape.com/catalogue/this-book-does-not-exist_0/index.html",
      "reason": "HTTP 404"
    }
  ]
}
```
<!--/DEMO-->

## Why no browser
The data is already in the HTML the server sends, so a browser would only add cost.

## Ethics
Use an official API when one exists. Never bypass logins, paywalls or blocks. Collect only what you need.

## Limitation
The cache never expires, so prices and availability can be stale until `cache/` is deleted.
