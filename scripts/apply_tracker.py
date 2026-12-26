# -*- coding: utf-8 -*-
"""投递队列与记录：读取各日 recommendations.json，合并未投递的 S/A 级岗位。

用法：
  python3 tools/apply_tracker.py pending [--limit 10] [--grades S-优先投递,A-重点推荐]
  python3 tools/apply_tracker.py mark <job_key> --status applied|failed|skipped --note "说明"
  python3 tools/apply_tracker.py stats
"""
import os, sys, json, glob, argparse, datetime

BASE = os.environ.get('JOB_HOME', os.getcwd())
DATA_GLOB = os.path.join(BASE, '岗位归档', '_data', '*', 'recommendations.json')
TRACKER = os.path.join(BASE, '岗位归档', '_applied', '投递记录.json')
GRADE_ORDER = {'S-优先投递': 0, 'A-重点推荐': 1, 'B-可投': 2, 'C-备选/需核实': 3}
DONE_STATUSES = {'applied', 'submitted', '已投递', 'skipped'}


def load_tracker():
    if os.path.exists(TRACKER):
        try:
            d = json.load(open(TRACKER, encoding='utf-8'))
            if isinstance(d, dict) and isinstance(d.get('records'), list):
                return d
        except Exception:
            pass
    return {'updated': '', 'records': []}


def save_tracker(d):
    os.makedirs(os.path.dirname(TRACKER), exist_ok=True)
    d['updated'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    json.dump(d, open(TRACKER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def load_all_jobs():
    jobs = []
    for f in sorted(glob.glob(DATA_GLOB)):
        try:
            arr = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for j in arr:
            if j.get('job_key') and j.get('recommend_grade'):
                jobs.append(j)
    return jobs


def pending(args):
    d = load_tracker()
    done = {r.get('job_key') for r in d['records'] if r.get('status') in DONE_STATUSES}
    grades = set(x.strip() for x in args.grades.split(',') if x.strip())
    jobs = [j for j in load_all_jobs() if j.get('job_key') not in done and j.get('recommend_grade') in grades]
    # dedupe by job_key
    seen = set(); uniq = []
    for j in jobs:
        k = j['job_key']
        if k in seen: continue
        seen.add(k); uniq.append(j)
    uniq.sort(key=lambda j: (GRADE_ORDER.get(j.get('recommend_grade'), 9), j.get('browse_date', ''), -(j.get('recommend_score') or 0)))
    if args.limit:
        uniq = uniq[:args.limit]
    print(json.dumps(uniq, ensure_ascii=False, indent=1))


def mark(args):
    d = load_tracker()
    rec = {
        'job_key': args.job_key,
        'status': args.status,
        'note': args.note or '',
        'recorded_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    if args.url: rec['url'] = args.url
    if args.platform: rec['platform'] = args.platform
    if args.title: rec['title'] = args.title
    if args.company: rec['company'] = args.company
    if args.city: rec['city'] = args.city
    d['records'].append(rec)
    save_tracker(d)
    print('recorded', args.job_key, args.status)


def stats(args):
    d = load_tracker()
    from collections import Counter
    c = Counter(r.get('status') for r in d['records'])
    print(json.dumps({'total_records': len(d['records']), 'by_status': dict(c), 'updated': d.get('updated')}, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    pp = sub.add_parser('pending')
    pp.add_argument('--limit', type=int, default=0)
    pp.add_argument('--grades', default='S-优先投递,A-重点推荐')
    pp.set_defaults(func=pending)
    pm = sub.add_parser('mark')
    pm.add_argument('job_key')
    pm.add_argument('--status', required=True, choices=['applied', 'failed', 'skipped'])
    pm.add_argument('--note', default='')
    pm.add_argument('--url', default='')
    pm.add_argument('--platform', default='')
    pm.add_argument('--title', default='')
    pm.add_argument('--company', default='')
    pm.add_argument('--city', default='')
    pm.set_defaults(func=mark)
    ps = sub.add_parser('stats')
    ps.set_defaults(func=stats)
    args = p.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
