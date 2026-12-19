# -*- coding: utf-8 -*-
"""Small-sample provider trial: try existing oneapi provider on alive NewAPI domains."""
import sys

from provider.oneapi import OneAPI

domains = ["https://aione.zeabur.app", "https://llmapi.chenshaowen.com"]
for d in domains:
    print("=" * 60)
    print("DOMAIN", d)
    try:
        obj = OneAPI(domain=d)
        svc = obj.get_service(serialize=False)
    except Exception as e:
        print("EXC", type(e).__name__, str(e)[:300])
        continue
    if not svc:
        print("RESULT: no service")
        continue
    print("RESULT user=", svc.username, "available=", svc.available, "quota=", svc.quota)
    print("keys=", svc.api_keys)
    print("models=", [m.name for m in svc.models][:10])
    print("api_urls=", svc.api_urls)
