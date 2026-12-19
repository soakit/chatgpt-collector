# -*- coding: utf-8 -*-
"""Discover candidate NewAPI hosts from public search result pages (read-only).
Parses Bing/DuckDuckGo HTML result pages for result URLs, normalizes to origins."""
import re
import urllib.parse
import urllib.request
from html import unescape

import utils

QUERIES = [
    '"New API" "register_enabled"',
    '"New API" inurl:api status',
    'New API QuantumNous 站点',
]
HEADERS = {"User-Agent": utils.USER_AGENT, "Accept": "text/html,*/*"}

found = set()


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30, context=utils.CTX) as r:
        return r.read().decode("utf8", "ignore")


def origins_from_html(html):
    out = set()
    for m in re.finditer(r'href="(https?://[^"]+)"', html):
        u = unescape(m.group(1))
        p = urllib.parse.urlparse(u)
        if p.netloc and "bing.com" not in p.netloc and "duckduckgo.com" not in p.netloc and "microsoft.com" not in p.netloc:
            out.add(f"{p.scheme}://{p.netloc}")
    return out


for q in QUERIES:
    for engine, tpl in [
        ("bing", "https://www.bing.com/search?q="),
        ("ddg", "https://html.duckduckgo.com/html/?q="),
    ]:
        url = tpl + urllib.parse.quote(q)
        try:
            body = fetch(url)
            got = origins_from_html(body)
            found |= got
            print(f"{engine} {q!r}: +{len(got)} (total {len(found)})")
        except Exception as e:
            print(f"{engine} {q!r} FAILED {type(e).__name__}: {e}")

clean = sorted(found)
utils.write_file(filename="data/newapi-web-discovered.txt", lines=clean, overwrite=True)
print(f"wrote {len(clean)} candidates")
for u in clean[:40]:
    print(" ", u)
