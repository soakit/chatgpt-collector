# -*- coding: utf-8 -*-
"""Probe QuantumNous/new-api forks page 1 (newest) read-only:
count forks that have deployments_url + homepage, and check how many
of those deployment pages report success."""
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


def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=20, context=utils.CTX) as r:
        return json.load(r)


def deployment_url(dep_url):
    try:
        items = get(f"{dep_url}?environment=production&per_page=5&page=1")
        for it in items or []:
            st = get(it.get("statuses_url", ""))
            if st:
                s0 = st[0]
                if s0.get("state") == "success" and s0.get("environment_url"):
                    return s0.get("environment_url")
    except Exception:
        return ""
    return ""


forks = get("https://api.github.com/repos/QuantumNous/new-api/forks?sort=newest&per_page=100&page=1")
print("page1 forks:", len(forks))
with_hp = [f for f in forks if f.get("homepage")]
with_dep = [f for f in forks if f.get("deployments_url")]
print("with homepage:", len(with_hp), "with deployments_url:", len(with_dep))
print("newest updated_at:", [f.get("updated_at") for f in forks[:3]])

# probe deployments of first 20 forks concurrently
targets = forks[:20]
alive = []
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = {ex.submit(deployment_url, f.get("deployments_url", "")): f for f in targets}
    for fut in as_completed(futs):
        f = futs[fut]
        u = fut.result()
        if u:
            alive.append((f.get("full_name"), u))
print(f"of first 20 forks, successful deployment urls: {len(alive)}")
for name, u in alive[:20]:
    print(" ", name, "->", u)
