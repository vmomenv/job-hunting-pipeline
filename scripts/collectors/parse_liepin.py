# -*- coding: utf-8 -*-
import re,html,json,glob,os,collections,sys,urllib.parse
import os
ROOT = os.environ.get("JOB_TMP", "/tmp/opencode/job-scan")
OUT=sys.argv[2] if len(sys.argv)>2 else os.path.join(ROOT,'liepin_jobs.json')
PAGES=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'liepin_pages')
out=[]
for f in sorted(glob.glob(PAGES+'/*.html')):
    fn=os.path.basename(f)[:-5]; q,city=fn.split('_',1)
    h=open(f,encoding='utf-8',errors='ignore').read()
    for c in h.split('class="job-list-item')[1:]:
        def g(p,d=''):
            m=re.search(p,c,re.S); return html.unescape(m.group(1)).strip() if m else d
        title=g(r'<span class="_40108qEcvH" title="([^"]*)"')
        if not title: continue
        raw=g(r'cid=[12]_(\d+)')
        dec=urllib.parse.unquote(c)
        km=re.search(r'jobKind"\s*:\s*"?(\d)', dec)
        job_kind=km.group(1) if km else ''
        # 猎聘两套详情链接：猎头/代招(jobKind=1) → /a/<8位id>.shtml；普通职位(jobKind=2) → /job/19<8位id>.shtml
        if job_kind=='2' or (not job_kind and len(raw)==8 and False):
            jid=('19'+raw) if len(raw)==8 else raw
            url=f'https://www.liepin.com/job/{jid}.shtml' if jid else ''
        else:
            jid=raw
            url=f'https://www.liepin.com/a/{jid}.shtml' if jid else ''
        spans=re.findall(r'<span class="_40108H1b2m">([^<]*)</span>',c)
        out.append(dict(source='猎聘',query=q,search_city=city,job_id=jid,raw_id=raw,job_kind=job_kind,title=title,
            salary=g(r'<span class="_40108lhZAM">([^<]*)</span>'),
            exp=html.unescape(spans[0]).strip() if spans else '',
            degree=html.unescape(spans[1]).strip() if len(spans)>1 else '',
            company=g(r'<span class="_40108jhP99" title="([^"]*)"') or g(r'<span class="_40108jhP99"[^>]*>([^<]*)</span>'),
            location=g(r'<span class="_40108SIDg3">([^<]*)</span>'),
            url=url,skills=[],welfare=[],stage='',scale='',industry=''))
json.dump(out,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('files',len(glob.glob(PAGES+'/*.html')),'cards',len(out),'unique',len(set(x['job_id'] for x in out if x['job_id'])))
print(collections.Counter(x['query'] for x in out))
