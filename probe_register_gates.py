# -*- coding: utf-8 -*-
"""Read-only-ish probe of NewAPI registration gates on the two alive sites.
For each site prints /api/status fields that control registration:
enable_register, email_verification, turnstile settings, etc.
Then (no account creation) just reports those fields."""
import json

import utils

DOMAINS = ["https://aione.zeabur.app", "https://llmapi.chenshaowen.com"]

for d in DOMAINS:
    print("=" * 60)
    print(d)
    c = utils.http_get(url=f"{d}/api/status", retry=1)
    if not c:
        print("no status")
        continue
    data = json.loads(c).get("data", {})
    for k in sorted(data.keys()):
        if any(w in k.lower() for w in ["regist", "verif", "turnstile", "captcha", "invite", "email", "oauth", "linuxdo", "wechat", "github"]):
            print(f"  {k} = {data[k]!r}")
