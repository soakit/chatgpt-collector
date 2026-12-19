# -*- coding: utf-8 -*-
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import utils


def probe(d):
    try:
        req = urllib.request.Request(f"{d}/api/status", headers={"User-Agent": utils.USER_AGENT, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=10, context=utils.CTX) as r:
            body = r.read().decode("utf8", errors="ignore")
        j = json.loads(body)
        data = j.get("data") or {}
        return d, data.get("system_name", ""), data.get("version", ""), len(data)
    except Exception as e:
        return d, f"ERR {type(e).__name__}", "", 0


domains = [l.strip() for l in Path("data/candidates-merged-new.txt").read_text().splitlines() if l.strip()]
alive, dead = [], 0
with ThreadPoolExecutor(max_workers=32) as ex:
    futs = {ex.submit(probe, d): d for d in domains}
    for f in as_completed(futs):
        d, sysname, ver, n = f.result()
        if sysname.startswith("ERR"):
            dead += 1
        else:
            alive.append((d, sysname, ver, n))
alive.sort()
print(f"alive={len(alive)} dead={dead} total={len(domains)}")
for d, s, v, n in alive:
    print(f"{d} | system={s} | version={v} | keys={n}")
Path("data/alive-status.txt").write_text("\n".join(f"{d} | {s} | {v}" for d, s, v, n in alive) + "\n")
