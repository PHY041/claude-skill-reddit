#!/usr/bin/env python3
"""GENTLE re-fetch: human-paced (5s gaps), priority subs only, one retry.
Reads public rules.json/about.json only. Minimizes footprint on the operating account."""
import sys, json, time
import os
sys.path.insert(0, os.environ.get("BROWSER_HELPER_DIR", os.path.expanduser("~/browser-helper")))  # override with BROWSER_HELPER_DIR
import browser

PRIORITY = ["Lumix","ManyBaggers","Insta360","WeddingVideography",
            "videoproduction","onebag","backpacks","NewTubers"]

data = json.load(open("/tmp/all_rules.json"))
browser.ensure_tab()
print("cooling down 20s to let rate-limit ease...", flush=True)
time.sleep(20)

def one_js(s):
    return (
        "(async()=>{var out={};"
        "try{var r=await fetch('/r/" + s + "/about/rules.json',{credentials:'include'});"
        "var tx=await r.text();out.rules=JSON.parse(tx).rules;}catch(e){out.err=String(e).slice(0,60);}"
        "try{var a=await fetch('/r/" + s + "/about.json',{credentials:'include'});"
        "var ad=(await a.json()).data||{};out.subscribers=ad.subscribers;"
        "out.public_description=ad.public_description;out.submit_text=ad.submit_text;}catch(e){}"
        "window.__PHYR=JSON.stringify(out);})()"
    )

for s in PRIORITY:
    ok = False
    for attempt in (1, 2):
        try:
            d = json.loads(browser._run_js(one_js(s), poll=50, interval=0.5))
            if d.get("rules") is not None:
                data[s] = d
                print(f"{s}: rules={len(d['rules'])}", flush=True)
                ok = True
                break
            else:
                print(f"{s}: attempt{attempt} err={d.get('err','')}", flush=True)
        except Exception as e:
            print(f"{s}: attempt{attempt} EXC {str(e)[:50]}", flush=True)
        time.sleep(8)
    time.sleep(5)

json.dump(data, open("/tmp/all_rules.json", "w"), ensure_ascii=False)
total = sum(1 for v in data.values() if v.get("rules") is not None)
print(f"\nDONE: {total}/{len(data)} have rules", flush=True)
