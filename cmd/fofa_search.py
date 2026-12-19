# -*- coding: utf-8 -*-
"""Official FOFA API search (api.fofa.info) for NewAPI instances.
Config via .env: FOFA_API_KEY (required). Uses /v1/search/all with qbase64.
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


def fofa_search(query: str, size: int = 100, page: int = 1, fields: str = "host,ip,port,protocol,title"):
    key = utils.trim(os.environ.get("FOFA_API_KEY", ""))
    if not key:
        raise SystemExit("FOFA_API_KEY not set in .env")
    q = base64.b64encode(query.encode()).decode()
    params = {
        "key": key,
        "qbase64": q,
        "size": str(size),
        "page": str(page),
        "fields": fields,
        "full": "false",
    }
    url = "https://fofa.info/api/v1/search/all?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": utils.USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60, context=utils.CTX) as r:
            return json.loads(r.read().decode("utf8", "ignore"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf8", "ignore")[:500]
        raise SystemExit(f"HTTP {e.code} from FOFA (body: {body})")


def main():
    utils.load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", "--keyword", required=True, help="FOFA query syntax, e.g. title=\"New API\"")
    ap.add_argument("-f", "--file", required=True, help="output filename")
    ap.add_argument("-s", "--size", type=int, default=100)
    ap.add_argument("-p", "--page", type=int, default=1)
    args = ap.parse_args()

    data = fofa_search(args.keyword, size=args.size, page=args.page)
    if data.get("error"):
        print("FOFA error:", data.get("errmsg") or data)
        raise SystemExit(1)
    print(f"query={args.keyword!r} total={data.get('size')} page={args.page}")
    hosts = []
    for row in data.get("results") or []:
        if not row:
            continue
        host = row[0].strip() if isinstance(row, list) else str(row)
        if host:
            hosts.append(host)
    hosts = list(dict.fromkeys(hosts))
    utils.write_file(filename=args.file, lines=hosts, overwrite=True)
    print(f"wrote {len(hosts)} hosts to {args.file}")
    for h in hosts[:15]:
        print(" ", h)


if __name__ == "__main__":
    main()
