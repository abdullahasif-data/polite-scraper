"""Polite, cached HTTP fetching."""
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 10  # seconds
DELAY = 0.6  # minimum gap between real requests
RETRY_WAIT = 2


class FetchError(Exception):
    pass


def user_agent():
    url = (ROOT / "repo_url.txt").read_text(encoding="utf-8").strip()
    return f"FlyRankInternship-A9/1.0 (+{url})"


class Fetcher:
    def __init__(self, cache_dir=ROOT / "cache", session=None):
        self.cache_dir = Path(cache_dir)
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = user_agent()
        self.pages_fetched = 0
        self.cache_hits = 0
        self._last = None

    def request(self, url):
        """One real request, with delay and timeout."""
        if self._last is not None:
            time.sleep(max(0, DELAY - (time.monotonic() - self._last)))
        try:
            return self.session.get(url, timeout=TIMEOUT)
        finally:
            self._last = time.monotonic()

    def get(self, url, name=None):
        """Return (html, fetched_at). Only 200 responses are cached."""
        path = self.cache_dir / (name or hashlib.sha256(url.encode()).hexdigest()[:20] + ".html")
        if path.exists():
            self.cache_hits += 1
            body = path.read_bytes()
            print(f"CACHE HIT {url} ({len(body)} bytes)")
        else:
            body = self._download(url)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            self.pages_fetched += 1
            print(f"FETCH {url} ({len(body)} bytes)")
        # File time = when the page was really fetched, so reruns keep provenance.
        stamp = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        return body.decode("utf-8", errors="replace"), stamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    def _download(self, url):
        for attempt in (1, 2):
            try:
                response = self.request(url)
            except (requests.Timeout, requests.ConnectionError) as exc:
                error = f"{type(exc).__name__}"
            except requests.RequestException as exc:
                raise FetchError(str(exc)) from exc
            else:
                if response.status_code == 200:
                    return response.content
                error = f"HTTP {response.status_code}"
                if response.status_code < 500:  # never retry 403/404
                    raise FetchError(error)
            if attempt == 1:
                time.sleep(RETRY_WAIT)
        raise FetchError(f"{error} (after 1 retry)")
