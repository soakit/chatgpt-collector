# -*- coding: utf-8 -*-
"""Lightweight NewAPI compatibility probe (read-only, no registration):
- GET /api/status  (already known alive)
- POST /api/user/login with a deliberately wrong password to observe the
  response shape: does the endpoint exist, does it demand Turnstile, etc.
No account is created."""
import json
import urllib.request
import urllib.error

import utils

DOMAINS = ["https://aione.zeabur.app", "https://llmapi.chenshaowen.com"]
HEADERS = {"User-Agent": utils.USER_AGENT, "Content-Type": "application/json", "Accept": "*/*"}


def post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15, context=utils.CTX) as r:
            return r.status, r.read().decode("utf8", errors="ignore")[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf8", errors="ignore")[:400]
    except Exception as e:
        return "ERR", f"{type(e).__name__}: {e}"


for d in DOMAINS:
    print("=" * 60)
    print(d, "/api/user/login (wrong password, shape probe only)")
    code, body = post(f"{d}/api/user/login", {"username": "probe_nonexistent_user_xyz", "password": "WrongPass123!"})
    print("status:", code)
    print("body:", body)
