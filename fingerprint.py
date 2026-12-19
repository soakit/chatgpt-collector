# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path

import utils

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 25
offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0
domains = [l.strip() for l in Path("data/candidates-merged-new.txt").read_text().splitlines() if l.strip()][offset:offset + limit]
for d in domains:
    c = utils.http_get(url=f"{d}/api/status", retry=1)
    if not c:
        print(d, "-> no /api/status")
        continue
    try:
        j = json.loads(c)
        data = j.get("data") or {}
        print(d, "| version=", data.get("version"), "| system=", data.get("system_name"), "| keys=", sorted(data.keys())[:14])
    except Exception:
        print(d, "-> non-json", c[:100].replace("\n", " "))
