# -*- coding: utf-8 -*-
import re, html, glob, os, json, sys
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
OUT=os.path.join(ROOT,'zhaopin_jobs.json')
FILES=sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT,'zhaopin_pages','*.html')))
DEGS=['博士','硕士','本科','大专','中专/中技','中专','高中','初中及以下','学历不限']
EXPS=['经验不限','1年以内','1-3年','3-5年','5-10年','10年以上','在校/应届','应届生']
out=[]; seen={}
for f in FILES:
    fn=os.path.basename(f)[:-5]
    q,city=fn.split('_',1) if '_' in fn else (fn,'')
    h=open(f,encoding='utf-8',errors='ignore').read()
    d=None
    try:
        m=re.search(r'<script>__INITIAL_STATE__=(\{.*?\})</script>',h,re.S)
        if m: d=json.loads(m.group(1))
    except Exception:
        d=None
    pl=(d or {}).get('positionList') or []
    if pl:
        for x in pl:
            title=(x.get('name') or '').strip()
            if not title: continue
            comp=(x.get('companyName') or '').strip()
            jid=x.get('positionId') or x.get('number') or ''
            url=x.get('positionURL') or ''
            if url and '?' in url: url=url.split('?')[0]
            loc=' '.join([z for z in [x.get('workCity') or '', x.get('cityDistrict') or '', x.get('streetName') or ''] if z])
            skills=[s.get('name','') for s in (x.get('jobSkillTags') or []) if isinstance(s,dict) and s.get('name')]
            welfare=[w if isinstance(w,str) else (w.get('name') if isinstance(w,dict) else '') for w in (x.get('welfareLabel') or [])]
            welfare=[w for w in welfare if w]
            rec=dict(source='智联招聘',query=q,search_city=city,job_id=str(jid),title=title,
                salary=(x.get('salary60') or '').strip(),exp=(x.get('workingExp') or '').strip(),
                degree=(x.get('education') or '').strip(),company=comp,location=loc,city=(x.get('workCity') or city),
                url=url,skills=skills,industry=(x.get('industryName') or ''),welfare=welfare,
                stage=(x.get('financingStage') or '') or '',scale=(x.get('companySize') or '') or '',
                property=(x.get('propertyName') or ''), posted=(x.get('publishTime') or '')[:10])
            if jid and jid in seen:
                o=seen[jid]
                if q not in o['queries']: o['queries'].append(q)
                continue
            rec['queries']=[q]
            if jid: seen[jid]=rec
            out.append(rec)
        continue
    # fallback DOM
    blocks=re.split(r'<div class="job-card(?: job-card--active)?">',h)[1:]
    for b in blocks:
        b=b.split('<div class="jobs-list-sort')[0]
        tm=re.search(r'<span aria-label="([^"]*)" class="vue-clamp__text">',b)
        if not tm: continue
        title=html.unescape(tm.group(1)).strip()
        sm=re.search(r'class="job-card__salary">\s*([^<]*?)\s*</span>',b)
        salary=html.unescape(sm.group(1)).strip() if sm else ''
        tags=[html.unescape(re.sub(r'\s+','',x)).strip() for x in re.findall(r'class="job-card__skill-tag">(.*?)</span>',b,re.S)]
        cm=re.search(r'<a href="([^"]+)"[^>]*title="([^"]*)"[^>]*class="job-card__company-name',b)
        if cm:
            curl=html.unescape(cm.group(1)).split('?')[0]; comp=html.unescape(cm.group(2)).strip()
        else:
            cm2=re.search(r'alt="([^"]*)" class="job-card__company-logo"',b); comp=html.unescape(cm2.group(1)).strip() if cm2 else ''; curl=''
        lm=re.search(r'<span title="([^"]+)">',b)
        loc=html.unescape(lm.group(1)).strip() if lm else ''
        deg=next((t for t in tags if t in DEGS),'')
        exp=next((t for t in tags if t in EXPS),'')
        industry=next((t for t in tags if '/' in t and t not in DEGS and t not in EXPS),'')
        skills=[t for t in tags if t not in (deg,exp,industry)]
        city_name=loc.split(' ')[0] if loc else city
        out.append(dict(source='智联招聘',query=q,search_city=city,job_id='',title=title,salary=salary,
            exp=exp,degree=deg,company=comp,location=loc,city=city_name,url=curl,
            skills=skills,industry=industry,welfare=[],stage='',scale='',_raw_tags=tags,queries=[q]))
json.dump(out,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
from collections import Counter
print('files',len(FILES),'cards',len(out),Counter(x['city'] for x in out).most_common())
