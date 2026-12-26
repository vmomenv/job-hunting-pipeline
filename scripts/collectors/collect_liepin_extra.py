from pathlib import Path
# -*- coding: utf-8 -*-
import subprocess, time, os, urllib.parse, sys, random
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
OUT=str(Path(ROOT) / 'liepin_pages')
os.makedirs(OUT,exist_ok=True)
# 猎聘搜索频控：每页请求间隔 8–12 秒，避免“搜索过多/风险提示/验证码”
MIN_DELAY=8.0
JITTER=4.0
RISK_WORDS=('安全中心','验证码','搜索过多','风险提示')
C={'上海':'020','北京':'010','深圳':'050090','杭州':'070020','西安':'270020'}
TASKS=[]
def add(q,cities):
    for c in cities: TASKS.append((q,c))
add('技术布道',['上海','北京','深圳','杭州'])
add('开发者关系',['上海','北京','深圳','杭州'])
add('DevRel',['上海','北京','深圳','杭州'])
add('开发者生态',['上海','北京','深圳','杭州'])
add('开源社区',['上海','北京','深圳','杭州'])
add('技术社区',['上海','北京','深圳','杭州'])
add('信创',['上海','北京','深圳','杭州','西安'])
add('信创解决方案',['上海','北京','深圳','杭州','西安'])
add('国产化',['上海','北京','深圳','杭州','西安'])
add('嵌入式Linux',['上海','北京','深圳','杭州','西安'])
add('Linux驱动',['上海','北京','深圳','杭州','西安'])
add('虚拟化',['上海','北京','深圳','杭州','西安'])
add('AI交付',['上海','北京','深圳','杭州','西安'])

def run(args,timeout=45):
    return subprocess.run(args,capture_output=True,text=True,timeout=timeout)

for i,(q,city) in enumerate(TASKS):
    fn=os.path.join(OUT,f'{q}_{city}.html')
    if os.path.exists(fn) and os.path.getsize(fn)>50000:
        print('skip',q,city,flush=True); continue
    url='https://www.liepin.com/zhaopin/?key='+urllib.parse.quote(q)+f'&city={C[city]}&dq={C[city]}'
    time.sleep(MIN_DELAY + random.uniform(0, JITTER))
    try:
        r=run(['bsk','open',url,'--max-tokens','10','--quiet','--wait-until','domcontentloaded','--timeout-ms','20000'],35)
        time.sleep(2.0)
        run(['bsk','get-html','--out',fn,'--max-bytes','900000','--quiet'],30)
        print('OK',i+1,'/',len(TASKS),q,city,os.path.getsize(fn) if os.path.exists(fn) else 0,flush=True)
        if os.path.exists(fn):
            h0=open(fn,encoding='utf-8',errors='ignore').read()
            if any(w in h0 for w in RISK_WORDS):
                print('BLOCKED 猎聘风控/搜索过多，停止本轮采集:',q,city,flush=True)
                break
    except Exception as e:
        print('ERR',q,city,e,flush=True)
print('ALL DONE',flush=True)
