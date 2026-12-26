# -*- coding: utf-8 -*-
import subprocess, urllib.parse, re, json, time, os, html, random
from pathlib import Path
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")

OUTDIR = Path(ROOT) / "liepin_pages"; OUTDIR.mkdir(parents=True, exist_ok=True)
# 猎聘搜索频控：每页请求间隔 8–12 秒，避免“搜索过多/风险提示/验证码”
MIN_DELAY = 8.0
JITTER = 4.0
RISK_WORDS = ('安全中心', '验证码', '搜索过多', '风险提示')
CITIES = {"上海": "020", "北京": "010", "深圳": "050090", "杭州": "070020", "西安": "270020"}
QUERIES = [
    ("FDE", ["上海", "北京", "深圳", "杭州", "西安"]),
    ("AI解决方案", ["上海", "北京", "深圳", "杭州", "西安"]),
    ("大模型应用", ["上海", "北京", "深圳", "杭州", "西安"]),
    ("AI应用开发", ["上海", "北京", "深圳", "杭州"]),
    ("技术布道", ["上海", "北京", "深圳", "杭州"]),
    ("开发者关系", ["上海", "北京", "深圳", "杭州"]),
    ("AI售前", ["上海", "北京", "深圳", "杭州", "西安"]),
]

def bsk(*args, timeout=60):
    r = subprocess.run(["bsk", *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout

def parse(path, query, city):
    h = open(path, encoding="utf-8").read()
    # split on job cards
    cards = h.split('class="job-list-item')[1:]
    jobs = []
    for c in cards:
        def grab(pat):
            m = re.search(pat, c, re.S)
            return html.unescape(m.group(1)).strip() if m else ""
        title = grab(r'<span class="_40108qEcvH" title="([^"]*)"')
        salary = grab(r'<span class="_40108lhZAM">([^<]*)</span>')
        exp = grab(r'<span class="_40108H1b2m">([^<]*)</span>')
        degree = ""
        m = re.findall(r'<span class="_40108H1b2m">([^<]*)</span>', c)
        if len(m) >= 2:
            degree = html.unescape(m[1]).strip()
        company = grab(r'<span class="_40108jhP99" title="([^"]*)"')
        loc = grab(r'<span class="_40108SIDg3">([^<]*)</span>')
        jid = ""
        m = re.search(r'cid=1_(\d+)', c)
        raw_id = ''
        m = re.search(r'cid=[12]_(\d+)', c)
        if m: raw_id = m.group(1)
        dec = urllib.parse.unquote(c)
        km = re.search(r'jobKind"\s*:\s*"?(\d)', dec)
        job_kind = km.group(1) if km else ''
        if job_kind == '2' or (not job_kind and len(raw_id) > 8):
            jid = ('19' + raw_id) if len(raw_id) == 8 else raw_id
            job_url = f'https://www.liepin.com/job/{jid}.shtml' if jid else ''
        else:
            jid = raw_id
            job_url = f'https://www.liepin.com/a/{jid}.shtml' if jid else ''
        tag = grab(r'<span class="_40108vekb8">([^<]*)</span>')
        if not title:
            continue
        jobs.append({
            "source": "猎聘", "query": query, "search_city": city,
            "job_id": jid, "title": title, "salary": salary, "exp": exp, "degree": degree,
            "company": company, "location": loc, "tag": tag,
            "url": job_url, "raw_id": raw_id, "job_kind": job_kind,
        })
    return jobs

all_jobs = []
seen = set()
blocked = False
for q, cities in QUERIES:
    if blocked:
        break
    for city in cities:
        code = CITIES[city]
        url = "https://www.liepin.com/zhaopin/?key=" + urllib.parse.quote(q) + f"&city={code}&dq={code}"
        fn = OUTDIR / f"{q}_{city}.html"
        if not fn.exists():
            time.sleep(MIN_DELAY + random.uniform(0, JITTER))
            try:
                bsk("open", url, "--max-tokens", "100", "--quiet")
                time.sleep(2.0)
                bsk("get-html", "--out", str(fn), "--max-bytes", "900000", "--quiet")
            except Exception as e:
                print("ERR", q, city, e)
                continue
            if fn.exists():
                h0 = open(fn, encoding='utf-8', errors='ignore').read()
                if any(w in h0 for w in RISK_WORDS):
                    print("BLOCKED 猎聘风控/搜索过多，停止本轮采集:", q, city, flush=True)
                    blocked = True
                    break
        jobs = parse(fn, q, city)
        new = 0
        for j in jobs:
            key = j["job_id"] or (j["title"] + j["company"])
            if key in seen:
                continue
            seen.add(key)
            all_jobs.append(j)
            new += 1
        print(f"{q} / {city}: {len(jobs)} cards, {new} new")

json.dump(all_jobs, open(os.path.join(ROOT, "liepin_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TOTAL unique:", len(all_jobs))
