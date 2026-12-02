"""Entry point: python src/main.py"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone

from discover import discover
from extract import extract
from fetcher import ROOT, Fetcher
from schema import validate

START = "https://books.toscrape.com/catalogue/page-1.html"
FAKE = "https://books.toscrape.com/catalogue/this-book-does-not-exist_0/index.html"


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def run(fetcher, out_dir, inject_bad_url=False):
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    clock = time.monotonic()
    found, pages, total, failures = discover(fetcher, START)
    print(f"catalogue_pages={pages} discovered={total} unique_urls={len(found)}")
    if inject_bad_url:
        found[FAKE] = START

    good, bad, sample, details = {}, [], None, 0
    for url, source in found.items():
        try:  # one broken page must not kill the run
            html, fetched_at = fetcher.get(url)
            raw = extract(html, url, source, fetched_at)
        except Exception as exc:
            print(f"FAILED {url}: {exc}")
            failures.append({"url": url, "reason": str(exc)})
            continue
        details += 1
        sample = sample or raw
        try:
            good[url] = validate(raw)  # keyed by canonical URL
        except ValueError as exc:
            bad.append({"url": url, "reason": str(exc), "record": raw})

    report = {
        "started_at": started,
        "duration_seconds": round(time.monotonic() - clock, 2),
        "catalogue_pages": pages,
        "discovered": total,
        "pages_fetched": fetcher.pages_fetched,
        "cache_hits": fetcher.cache_hits,
        "valid_records": len(good),
        "invalid_records": len(bad),
        "failed_pages": len(failures),
        "failures": failures,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "books.json", list(good.values()))
    write_json(out_dir / "errors.json", bad)
    write_json(out_dir / "run-report.json", report)
    if sample:
        print("Sample raw record:", json.dumps(sample, indent=2, ensure_ascii=True))
    print(f"detail_pages={details}")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Polite scraper for books.toscrape.com")
    parser.add_argument("--inject-bad-url", action="store_true",
                        help="add one made-up book URL; writes to output/failure-demo/")
    args = parser.parse_args()
    out = ROOT / "output" / ("failure-demo" if args.inject_bad_url else "")
    result = run(Fetcher(), out, args.inject_bad_url)
    sys.exit(0 if result["valid_records"] else 1)
