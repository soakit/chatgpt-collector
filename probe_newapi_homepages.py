# -*- coding: utf-8 -*-
"""Probe QuantumNous/new-api fork homepages for live NewAPI instances.
Read-only: GET /api/status on each homepage, classify by system_name/register_enabled."""
import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

import utils

utils.load_dotenv()
H = {
    "Authorization": f"Bearer {utils.trim(os.environ.get('GITHUB_TOKEN', ''))}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": utils.USER_AGENT,
}
REPO = "QuantumNous/new-api"
PAGES = [1, 2, 5, 10]


def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=20, context=utils.CTX) as r:
        return json.load(r)


def status_of(homepage):
    d = homepage.strip().lower()
    if not d.startswith("http"):
        d = "https://" + d
    d = d.rstrip("/")
    try:
        req = urllib.request.Request(f"{d}/api/status", headers={"User-Agent": utils.USER_AGENT, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=10, context=utils.CTX) as r:
            data = json.loads(r.read().decode("utf8", "ignore")).get("data") or {}
        return d, data.get("system_name", ""), data.get("version", ""), data.get("register_enabled"), data.get("password_register_enabled")
    except Exception as e:
        return d, f"ERR", "", None, None


candidates = {}
for p in PAGES:
    forks = get(f"https://api.github.com/repos/{REPO}/forks?sort=newest&per_page=100&page={p}")
    for f in forks:
        hp = (f.get("homepage") or "").strip()
        if hp and "github.com" not in hp:
            candidates[hp.lower().rstrip("/")] = f.get("full_name")
    print(f"page {p}: forks={len(forks)} cumulative candidates={len(candidates)}")

print("candidate homepages:", len(candidates))
hits, open_reg = [], []
with ThreadPoolExecutor(max_workers=32) as ex:
    futs = {ex.submit(status_of, d): d for d in candidates}
    for fut in as_completed(futs):
        d, sysname, ver, reg, pwreg = fut.result()
        if sysname != "ERR" and sysname:
            hits.append((d, sysname, ver, reg, pwreg, candidates[d]))
            if reg or pwreg:
                open_reg.append((d, sysname, ver, reg, pwreg))
print(f"live /api/status hits: {len(hits)}")
for h in hits[:30]:
    print(" HIT", h)
print(f"open-registration hits: {len(open_reg)}")
for h in open_reg:
    print(" OPEN", h)
from pathlib import Path
Path("data/newapi-homepage-hits.txt").write_text("\n".join(f"{d} | {s} | {v} | reg={r} pwreg={p}" for d, s, v, r, p, _ in hits) + "\n")
Path("data/newapi-homepage-open.txt").write_text("\n".join(d for d, *_ in open_reg) + "\n")
