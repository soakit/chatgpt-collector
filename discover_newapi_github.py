# -*- coding: utf-8 -*-
"""Discover live NewAPI instances from public sources (no paid search API needed):
1. GitHub code search for new-api system_name / status markers in public repos
2. Collect candidate homepages/URLs from search snippets via GitHub API
Then verify /api/status read-only (in filter step). This script only collects URLs."""
import json
import os
import re
import urllib.parse
import urllib.request

import utils

utils.load_dotenv()
H = {
    "Authorization": f"Bearer {utils.trim(os.environ.get('GITHUB_TOKEN', ''))}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": utils.USER_AGENT,
}
QUERIES = [
    '"system_name" "New API"',
    '"QuantumNous/new-api"',
    '"new-api" "register_enabled"',
]
URL_RE = re.compile(r'https?://[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?::\d+)?')


def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=30, context=utils.CTX) as r:
        return json.loads(r.read().decode("utf8", "ignore"))


found = set()
for q in QUERIES:
    url = "https://api.github.com/search/code?" + urllib.parse.urlencode({"q": q, "per_page": 50})
    try:
        data = get(url)
    except Exception as e:
        print(f"query {q!r} failed: {type(e).__name__} {e}")
        continue
    print(f"query {q!r}: total_count={data.get('total_count')} items={len(data.get('items') or [])}")
    for item in data.get("items") or []:
        repo = (item.get("repository") or {}).get("full_name", "")
        hp = (item.get("repository") or {}).get("homepage") or ""
        if hp:
            found.add(hp.strip())
        # repository owner/name hints are not URLs; html_url points to github, skip

# also scan QuantumNous/new-api forks' homepages (already known sparse, but cheap)
for page in (1, 2, 3):
    try:
        forks = get(f"https://api.github.com/repos/QuantumNous/new-api/forks?sort=newest&per_page=100&page={page}")
    except Exception:
        break
    for f in forks:
        hp = (f.get("homepage") or "").strip()
        if hp and "github.com" not in hp:
            found.add(hp)

clean = sorted({u.rstrip("/") for u in found if u})
utils.write_file(filename="data/newapi-discovered-raw.txt", lines=clean, overwrite=True)
print(f"wrote {len(clean)} candidates to data/newapi-discovered-raw.txt")
for u in clean[:30]:
    print(" ", u)
