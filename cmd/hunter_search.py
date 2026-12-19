# -*- coding: utf-8 -*-
"""Hunter (hunter.qianxin.com) official API search for NewAPI instances.
Config via .env: HUNTER_API_KEY (required). Hunter query syntax roughly:
  web.title="New API"  /  web.body="New API"
Writes candidate URLs (one per line) to the output file."""
import argparse
import base64
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import utils


def hunter_search(query: str, page: int = 1, page_size: int = 100):
    key = utils.trim(os.environ.get("HUNTER_API_KEY", ""))
    if not key:
        raise SystemExit("HUNTER_API_KEY not set in .env")
    params = {
        "api-key": key,
        "search": base64.urlsafe_b64encode(query.encode()).decode(),
        "page": str(page),
        "page_size": str(page_size),
        "is_web": "3",
    }
    url = "https://hunter.qianxin.com/openApi/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": utils.USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60, context=utils.CTX) as r:
            return json.loads(r.read().decode("utf8", "ignore"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf8", "ignore")[:500]
        raise SystemExit(f"HTTP {e.code} from Hunter (body: {body})")


def main():
    utils.load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", "--keyword", required=True, help='Hunter query syntax, e.g. web.title="New API"')
    ap.add_argument("-f", "--file", required=True, help="output filename")
    ap.add_argument("-s", "--size", type=int, default=100)
    ap.add_argument("-p", "--page", type=int, default=1)
    args = ap.parse_args()

    data = hunter_search(args.keyword, page=args.page, page_size=args.size)
    if data.get("code") not in (200, "200", None):
        print("Hunter error:", data.get("message") or data)
        raise SystemExit(1)
    inner = data.get("data") or {}
    total = inner.get("total")
    print(f"query={args.keyword!r} total={total} page={args.page}")
    hosts = []
    for row in inner.get("arr") or []:
        if not isinstance(row, dict):
            continue
        url = (row.get("url") or "").strip()
        if not url:
            ip, port = row.get("ip", ""), row.get("port", "")
            proto = row.get("protocol") or "https"
            if ip:
                url = f"{proto}://{ip}" + (f":{port}" if port and str(port) not in ("443", "80") else "")
        if url:
            hosts.append(url)
    hosts = list(dict.fromkeys(hosts))
    utils.write_file(filename=args.file, lines=hosts, overwrite=True)
    print(f"wrote {len(hosts)} hosts to {args.file}")
    for h in hosts[:15]:
        print(" ", h)


if __name__ == "__main__":
    main()
