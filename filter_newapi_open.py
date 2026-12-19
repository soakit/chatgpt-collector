# -*- coding: utf-8 -*-
"""Filter FOFA candidates: keep only hosts whose /api/status shows a NewAPI-family
system (system_name contains New/API/AI or version looks like new-api) AND
registration is open (register_enabled or password_register_enabled). Read-only."""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import utils


def classify(d):
    d = d.strip().lower().rstrip("/")
    if not d.startswith("http"):
        d = "https://" + d
    try:
        req = urllib.request.Request(f"{d}/api/status", headers={"User-Agent": utils.USER_AGENT, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=10, context=utils.CTX) as r:
            payload = json.loads(r.read().decode("utf8", "ignore"))
        data = payload.get("data") or {}
        return d, data.get("system_name", ""), data.get("version", ""), bool(data.get("register_enabled")), bool(data.get("password_register_enabled")), bool(data.get("turnstile_check")), bool(data.get("email_verification"))
    except Exception:
        return d, "", "", False, False, False, False


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "data/fofa-newapi-raw.txt"
    domains = [l.strip() for l in Path(src).read_text(errors="ignore").splitlines() if l.strip()]
    domains = list(dict.fromkeys(domains))
    print(f"candidates={len(domains)}")
    live, open_reg = [], []
    with ThreadPoolExecutor(max_workers=32) as ex:
        futs = {ex.submit(classify, d): d for d in domains}
        for fut in as_completed(futs):
            d, sysname, ver, reg, pwreg, ts, ev = fut.result()
            if sysname:
                live.append((d, sysname, ver, reg, pwreg, ts, ev))
                if reg or pwreg:
                    open_reg.append(d)
    print(f"live={len(live)} open_registration={len(open_reg)}")
    for row in live:
        print(" LIVE", row)
    Path("data/newapi-live.txt").write_text("\n".join(f"{d} | {s} | {v} | reg={r} pwreg={p} turnstile={t} emailver={e}" for d, s, v, r, p, t, e in live) + "\n")
    Path("data/newapi-open.txt").write_text("\n".join(open_reg) + ("\n" if open_reg else ""))
    print("wrote data/newapi-live.txt and data/newapi-open.txt")


if __name__ == "__main__":
    main()
