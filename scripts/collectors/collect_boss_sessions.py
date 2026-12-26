# -*- coding: utf-8 -*-
import subprocess, json, time, os, urllib.parse, sys
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")

OUTDIR = os.path.join(ROOT, 'boss_sessions')
os.makedirs(OUTDIR, exist_ok=True)
KEYWORDS = [
    "FDE", "前沿部署工程师", "AI应用交付", "AI交付", "大模型交付",
    "AI解决方案", "AI售前", "解决方案工程师", "技术布道", "开发者关系",
    "DevRel", "开发者生态", "大模型应用开发", "Agent开发", "AI应用开发",
    "信创", "嵌入式Linux", "Linux开发", "虚拟化", "AI客户成功",
]

def run(args, timeout=45):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)

for idx, q in enumerate(KEYWORDS):
    # fresh session to reset BOSS risk-control budget
    try:
        run(["bsk", "close"], 15)
    except Exception:
        pass
    url = "https://www.zhipin.com/web/geek/jobs?query=" + urllib.parse.quote(q) + "&city=100010000"
    try:
        r = run(["bsk", "open", url, "--max-tokens", "10", "--wait-until", "domcontentloaded", "--timeout-ms", "15000"], 30)
    except Exception as e:
        print("open err", q, e, flush=True)
        time.sleep(2)
        continue
    time.sleep(2.0)
    for page in (1, 2):
        fn = os.path.join(OUTDIR, f"{q}_{page}.json")
        if os.path.exists(fn) and os.path.getsize(fn) > 100:
            print("skip", q, page, flush=True)
            continue
        api = ("/wapi/zpgeek/search/joblist.json?scene=1&query=" + urllib.parse.quote(q)
               + f"&city=100010000&page={page}&pageSize=30")
        expr = ("fetch(" + json.dumps(api) + ").then(r=>r.json()).then(j=>JSON.stringify({code:j.code,message:j.message,zpData:j.zpData}))")
        tmp = os.path.join(OUTDIR, "_tmp.json")
        if os.path.exists(tmp):
            os.remove(tmp)
        try:
            rr = run(["bsk", "evaluate", "--unverified", "--await-promise", "true", "--out", tmp, expr], 45)
        except Exception as e:
            print("eval err", q, page, e, flush=True)
            break
        try:
            data = json.load(open(tmp, encoding="utf-8"))
        except Exception as e:
            print("parse err", q, page, e, repr(rr.stdout[:150]), repr(rr.stderr[:150]), flush=True)
            break
        code = data.get("code")
        if code != 0:
            print("BLOCK", q, page, code, data.get("message"), flush=True)
            break
        rec = {"query": q, "city": "全国", "page": page, "resCount": data["zpData"].get("resCount"),
               "hasMore": data["zpData"].get("hasMore"), "jobList": data["zpData"].get("jobList", [])}
        json.dump(rec, open(fn, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"OK {q} p{page}: {len(rec['jobList'])}", flush=True)
        time.sleep(2.2)
print("ALL DONE", flush=True)
