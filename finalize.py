"""Run once on your machine: python finalize.py <github-repo-url> <your-git-email>"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sh(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def fill(text, tag, value):
    return re.sub(f"<!--{tag}-->.*?<!--/{tag}-->",
                  lambda _: f"<!--{tag}-->{value}<!--/{tag}-->", text, flags=re.S)


def report(path):
    data = json.loads((ROOT / path).read_text(encoding="utf-8"))
    return data, f"\n```json\n{json.dumps(data, indent=2)}\n```\n"


def main():
    if len(sys.argv) != 3 or not sys.argv[1].startswith("https://github.com/") or "@" not in sys.argv[2]:
        sys.exit(__doc__)
    repo, email = sys.argv[1].rstrip("/"), sys.argv[2]
    sh("git", "config", "user.name", "Abdullah Asif")
    sh("git", "config", "user.email", email)
    (ROOT / "repo_url.txt").write_text(repo + "\n", encoding="utf-8")
    sh(sys.executable, "-m", "unittest", "discover", "tests")

    shutil.rmtree(ROOT / "cache", ignore_errors=True)
    sys.path.insert(0, str(ROOT / "src"))
    from fetcher import Fetcher
    response = Fetcher().request("https://books.toscrape.com/robots.txt")
    if response.status_code == 404:
        robots = ("requested once, HTTP 404: no robots file found. "
                  "A missing file is not permission, it is just a missing file.")
    elif response.status_code == 200:
        robots = f"requested once, HTTP 200:\n```\n{response.text.strip()}\n```\n"
    else:
        sys.exit(f"robots.txt returned HTTP {response.status_code}; stopping.")

    sh(sys.executable, "src/main.py")
    clean, clean_md = report("output/run-report.json")
    sh(sys.executable, "src/main.py", "--inject-bad-url")
    demo, demo_md = report("output/failure-demo/run-report.json")
    if (clean["valid_records"], clean["failed_pages"], demo["valid_records"], demo["failed_pages"]) != (60, 0, 60, 1):
        sys.exit("CHECK FAILED: expected 60/0 and 60/1. Nothing committed. See the run reports.")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme = fill(fill(fill(readme, "ROBOTS", robots), "REPORT", clean_md), "DEMO", demo_md)
    readme = readme.replace("REPO_URL", repo).replace("cd polite-scraper", "cd " + repo.split("/")[-1].removesuffix(".git"))
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    sh("git", "add", "-A")
    sh("git", "commit", "-m", "Stage 6: add real run evidence")
    # Put your real email on the earlier commits (names and dates are unchanged).
    os.environ["FILTER_BRANCH_SQUELCH_WARNING"] = "1"
    sh("git", "filter-branch", "-f", "--env-filter",
       f"export GIT_AUTHOR_EMAIL='{email.replace(chr(39), '')}'; "
       f"export GIT_COMMITTER_EMAIL='{email.replace(chr(39), '')}'", "HEAD")
    print("\nALL CHECKS PASSED. Now push (see SUBMIT steps).")


if __name__ == "__main__":
    main()
