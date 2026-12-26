# -*- coding: utf-8 -*-
import json,glob,os
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
recs=[]
# initial 3 pages city-specific
for line in open(os.path.join(ROOT,'boss_raw.jsonl'),encoding='utf-8'):
    d=json.loads(line)
    for x in d['jobList']:
        recs.append((d['query'],d['city'],x))
# session files nationwide
for fn in glob.glob(os.path.join(ROOT,'boss_sessions','*.json')):
    if fn.endswith('_tmp.json'): continue
    d=json.load(open(fn,encoding='utf-8'))
    for x in d.get('jobList',[]):
        recs.append((d['query'],'全国',x))
out=[]
seen={}
for q,sc,x in recs:
    jid=x.get('encryptJobId','')
    rec=dict(source='BOSS直聘',query=q,search_city=sc,job_id=jid,title=x.get('jobName',''),salary=x.get('salaryDesc',''),
        exp=x.get('jobExperience',''),degree=x.get('jobDegree',''),
        company=x.get('brandName') or x.get('companyName') or '',
        location=(x.get('cityName','')+('·'+x['areaDistrict'] if x.get('areaDistrict') else '')+('·'+x['businessDistrict'] if x.get('businessDistrict') else '')),
        city=x.get('cityName',''),welfare=x.get('welfareList',[]),skills=x.get('skills',[]),
        stage=x.get('brandStageName',''),scale=x.get('brandScaleName',''),industry=x.get('brandIndustry',''),
        boss=x.get('bossName',''),boss_title=x.get('bossTitle',''),proxy=x.get('proxyJob',0),
        url=f'https://www.zhipin.com/job_detail/{jid}.html' if jid else '')
    if jid in seen:
        old=seen[jid]
        if q not in old.setdefault('queries',[]): old['queries'].append(q)
        continue
    rec['queries']=[q]
    seen[jid]=rec; out.append(rec)
json.dump(out,open(os.path.join(ROOT,'boss_jobs.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('records',len(recs),'unique jobs',len(out))
