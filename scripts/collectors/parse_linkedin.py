# -*- coding: utf-8 -*-
import re, html, glob, os, json, sys
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
FILES=sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT,'linkedin_api','*.html')))
CITY_MAP=[('上海','Shanghai'),('北京','Beijing'),('深圳','Shenzhen'),('杭州','Hangzhou'),('西安',"Xi'an")]
DISTRICTS={
 '上海':['浦东新区','徐汇区','黄浦区','静安区','长宁区','普陀区','虹口区','杨浦区','闵行区','宝山区','嘉定区','金山区','松江区','青浦区','奉贤区','崇明区'],
 '北京':['东城区','西城区','朝阳区','丰台区','石景山区','海淀区','门头沟区','房山区','通州区','顺义区','昌平区','大兴区','怀柔区','平谷区','密云区','延庆区'],
 '深圳':['福田区','罗湖区','南山区','宝安区','龙岗区','盐田区','龙华区','坪山区','光明区','大鹏新区'],
 '杭州':['上城区','拱墅区','西湖区','滨江区','萧山区','余杭区','临平区','钱塘区','富阳区','临安区','桐庐县','淳安县','建德市'],
 '西安':['雁塔区','碑林区','莲湖区','灞桥区','未央区','新城区','长安区','鄠邑区','高陵区','临潼区','阎良区','蓝田县','周至县'],
}
out=[]; seen={}
for f in FILES:
    fn=os.path.basename(f)[:-5]
    q,city=fn.split('_',1) if '_' in fn else (fn,'')
    h=open(f,encoding='utf-8',errors='ignore').read()
    cards=re.split(r'data-entity-urn="urn:li:jobPosting:',h)[1:]
    for c in cards:
        idm=re.match(r'(\d+)',c)
        if not idm: continue
        jid=idm.group(1)
        hm=re.search(r'<a class="base-card__full-link[^"]*"[^>]*href="([^"]+)"',c)
        url=html.unescape(hm.group(1)).split('?')[0] if hm else f'https://www.linkedin.com/jobs/view/{jid}'
        tm=re.search(r'<h3 class="base-search-card__title">(.*?)</h3>',c,re.S)
        title=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',tm.group(1)))).strip() if tm else ''
        if not title:
            sm=re.search(r'<span class="sr-only">(.*?)</span>',c,re.S)
            title=re.sub(r'\s+',' ',html.unescape(sm.group(1))).strip() if sm else ''
        cm=re.search(r'class="hidden-nested-link"[^>]*>(.*?)</a>',c,re.S)
        if not cm: cm=re.search(r'<h4 class="base-search-card__subtitle">(.*?)</h4>',c,re.S)
        comp=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',cm.group(1)))).strip() if cm else ''
        lm=re.search(r'<span class="job-search-card__location">\s*(.*?)\s*</span>',c,re.S)
        loc=re.sub(r'\s+',' ',html.unescape(lm.group(1))).strip() if lm else ''
        dm=re.search(r'<time class="job-search-card__listdate[^"]*"[^>]*datetime="([^"]+)"',c)
        date=dm.group(1) if dm else ''
        # seniority / employment type
        meta=re.findall(r'<span class="job-search-card__job-type[^"]*">\s*(.*?)\s*</span>',c,re.S)
        # determine city from location
        city_name=''
        for cn,en in CITY_MAP:
            if cn in loc or en.lower() in loc.lower(): city_name=cn; break
        if not city_name:
            for cn,ds in DISTRICTS.items():
                if loc.strip() in ds: city_name=cn; break
        if not city_name:
            if loc.strip() in ('China','中国'):
                city_name=city
        if jid in seen:
            old=seen[jid]
            if q not in old['queries']: old['queries'].append(q)
            continue
        rec=dict(source='LinkedIn',query=q,search_city=city,job_id=jid,title=title,salary='',
            exp='',degree='',company=comp,location=loc,city=city_name,url=url,
            skills=[],welfare=[],stage='',scale='',posted=date,queries=[q])
        seen[jid]=rec; out.append(rec)
json.dump(out,open(os.path.join(ROOT,'linkedin_jobs.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('files',len(FILES),'cards',len(out),'china cities',sum(1 for x in out if x['city'] in [c for c,_ in CITY_MAP]))
from collections import Counter
print(Counter(x['city'] for x in out))
