# -*- coding: utf-8 -*-
import subprocess, json, os, time, urllib.parse, sys
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
OUT=os.path.join(ROOT,'linkedin_api'); os.makedirs(OUT,exist_ok=True)
C={'上海':'Shanghai, China','北京':'Beijing, China','深圳':'Shenzhen, China','杭州':'Hangzhou, China','西安':"Xi'an, China"}
KW=['FDE','Forward Deployed Engineer','AI Solutions','AI Application','Developer Relations','DevRel','AI Solutions Architect']
TASKS=[(q,c) for q in KW for c in C]
for i,(q,city) in enumerate(TASKS,1):
    fn=os.path.join(OUT,f'{q}_{city}.html')
    if os.path.exists(fn) and os.path.getsize(fn)>3000:
        print('skip',q,city,flush=True); continue
    url='https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords='+urllib.parse.quote(q)+'&location='+urllib.parse.quote(C[city])+'&start='
    expr='(async()=>{const out=[];for(const s of [0,25]){try{const r=await fetch('+json.dumps(url)+'+s,{credentials:"include"});out.push(await r.text());}catch(e){out.push("");}await new Promise(r=>setTimeout(r,700));}return JSON.stringify(out);})()'
    tmp=os.path.join(ROOT,'li_eval_tmp.json')
    if os.path.exists(tmp): os.remove(tmp)
    try:
        r=subprocess.run(['bsk','evaluate','--unverified','--await-promise','true','--out',tmp,expr],capture_output=True,text=True,timeout=60)
        arr=json.load(open(tmp,encoding='utf-8'))
        html=''.join(arr)
        open(fn,'w',encoding='utf-8').write(html)
        print(f'OK {i}/{len(TASKS)} {q} {city} parts={[len(a) for a in arr]} cards={html.count("data-entity-urn")}',flush=True)
    except Exception as e:
        print('ERR',q,city,repr(e),repr(r.stdout[-150:] if 'r' in dir() else ''),flush=True)
    time.sleep(0.3)
print('ALL DONE',flush=True)
