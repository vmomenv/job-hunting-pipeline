# -*- coding: utf-8 -*-
import subprocess, os, time, urllib.parse
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
OUT=os.path.join(ROOT,'zhaopin_pages'); os.makedirs(OUT,exist_ok=True)
C={'上海':'538','北京':'530','深圳':'765','杭州':'653','西安':'854'}
KW=['FDE','前沿部署','AI交付','AI解决方案','AI售前','技术布道','开发者关系','开发者生态','大模型应用','Agent开发','信创','嵌入式Linux','虚拟化']
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
for i,(q,city) in enumerate([(q,c) for q in KW for c in C],1):
    fn=os.path.join(OUT,f'{q}_{city}.html')
    url='https://www.zhaopin.com/jobs/?pageMode=search&jl='+C[city]+'&kw='+urllib.parse.quote(q)
    r=subprocess.run(['curl','-sL','--compressed','-A',UA,'--max-time','25',url,'-o',fn],capture_output=True,text=True)
    sz=os.path.getsize(fn) if os.path.exists(fn) else 0
    ok=False
    if sz>50000:
        h=open(fn,encoding='utf-8',errors='ignore').read()
        ok='"pageMode":"search"' in h and ('"positionList":[{' in h)
    print(f'{i}/{len(KW)*len(C)} {q} {city} size={sz} ok={ok}',flush=True)
    time.sleep(0.2)
