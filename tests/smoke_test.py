# -*- coding: utf-8 -*-
"""Smoke test for job-hunting-pipeline skill (no personal data / no network)."""
import json, os, re, subprocess, sys, tempfile, pathlib, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'


def run(cmd, env):
    r = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"command failed: {cmd}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r.stdout


def test_skill_frontmatter():
    text = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
    assert text.startswith('---\n')
    front = text.split('---', 2)[1]
    assert 'name: job-hunting-pipeline' in front
    assert 'description: Use when' in front
    assert len(front) <= 1024
    # no phone / email PII leaked into generic skill
    assert not re.search(r'1[3-9]\d{9}', text)
    assert not re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', text)


def test_build_and_tracker():
    with tempfile.TemporaryDirectory() as td:
        home = pathlib.Path(td)
        data = home / '岗位归档' / '_data' / '2026-12-25'
        data.mkdir(parents=True)
        jobs = [
            {
                'source': 'BOSS直聘', 'job_id': 'b1', 'title': 'FDE 工程师', 'salary': '25-40K·14薪',
                'exp': '3-5年', 'degree': '本科', 'company': 'Acme Robotics', 'location': '深圳·南山区',
                'city': '深圳', 'url': 'https://example.com/b1', 'welfare': ['五险一金'],
                'stage': '已上市', 'scale': '1000-9999人', 'industry': '智能硬件', 'skills': ['Python']
            },
            {
                'source': '猎聘', 'job_id': '82723023', 'title': 'FDE', 'salary': '30-50k·15薪',
                'exp': '3-5年', 'degree': '统招本科', 'company': '某上海人工智能公司', 'location': '上海',
                'city': '上海', 'url': 'https://www.liepin.com/a/82723023.shtml', 'skills': []
            },
            {
                'source': '智联招聘', 'job_id': 'z1', 'title': 'AI应用工程师', 'salary': '1.5-3万',
                'exp': '3-5年', 'degree': '本科', 'company': '协合运维', 'location': '北京',
                'city': '北京', 'url': 'https://example.com/z1', 'skills': ['双一流高校或者海外名校毕业']
            },
            {
                'source': 'BOSS直聘', 'job_id': 'x1', 'title': 'Helpdesk 桌面运维', 'salary': '10-15K',
                'exp': '1-3年', 'degree': '大专', 'company': 'Nope', 'location': '上海', 'city': '上海',
                'url': 'https://example.com/x1'
            },
        ]
        # group by platform as separate files
        by = {}
        for j in jobs:
            by.setdefault(j['source'], []).append(j)
        for pf, arr in by.items():
            json.dump(arr, open(data / f'{pf}.json', 'w', encoding='utf-8'), ensure_ascii=False)

        env = dict(os.environ, JOB_HOME=str(home))
        out = run([sys.executable, str(SCRIPTS / 'build_job_archive.py'), '2026-12-25'], env)
        assert 'recommend summary written' in out
        rec = json.load(open(data / 'recommendations.json', encoding='utf-8'))
        assert len(rec) == 3, rec
        by_title = {x['title']: x for x in rec}
        assert by_title['FDE']['company'] == '企业未公开'
        assert by_title['AI应用工程师']['degree_route'] == '需内推冲刺'
        assert by_title['FDE 工程师']['company'] == 'Acme Robotics'
        assert all(x['title'] != 'Helpdesk 桌面运维' for x in rec)
        assert (home / '岗位归档' / '2026-12-25' / '岗位推荐汇总.md').exists()

        out = run([sys.executable, str(SCRIPTS / 'apply_tracker.py'), 'pending', '--limit', '10'], env)
        pending = json.loads(out)
        assert all(x['recommend_grade'] in ('S-优先投递', 'A-重点推荐') for x in pending)
        assert pending, 'expected at least one S/A job'
        key = pending[0]['job_key']
        run([sys.executable, str(SCRIPTS / 'apply_tracker.py'), 'mark', key, '--status', 'applied', '--note', 'test'], env)
        pending2 = json.loads(run([sys.executable, str(SCRIPTS / 'apply_tracker.py'), 'pending'], env))
        assert key not in {x['job_key'] for x in pending2}
        stats = json.loads(run([sys.executable, str(SCRIPTS / 'apply_tracker.py'), 'stats'], env))
        assert stats['by_status'].get('applied') == 1


def test_liepin_url_mapping():
    with tempfile.TemporaryDirectory() as td:
        pages = pathlib.Path(td) / 'pages'
        pages.mkdir()
        ext2 = urllib.parse.quote(json.dumps({'jobId': '87281463', 'jobKind': '2'}))
        ext1 = urllib.parse.quote(json.dumps({'jobId': '82723023', 'jobKind': '1'}))
        def card(jid, title, company, ext):
            return (f'<div class="job-list-item"><div data-tlg-scm="cid=2_{jid}" data-tlg-ext="{ext}">'
                    f'<span class="_40108qEcvH" title="{title}">{title}</span>'
                    f'<span class="_40108lhZAM">30-50k</span>'
                    f'<span class="_40108H1b2m">3年以上</span><span class="_40108H1b2m">统招本科</span>'
                    f'<span class="_40108jhP99" title="{company}">{company}</span>'
                    f'<span class="_40108SIDg3">上海</span></div></div>')
        html = '<html><body>' + card('87281463', 'FDE', '某上海人工智能公司', ext2) + card('82723023', '技术FDE', '某上海人工智能公司', ext1) + '</body></html>'
        (pages / 'FDE_上海.html').write_text(html, encoding='utf-8')
        out = pathlib.Path(td) / 'out.json'
        env = dict(os.environ, JOB_TMP=str(pathlib.Path(td)))
        run([sys.executable, str(SCRIPTS / 'collectors' / 'parse_liepin.py'), str(pages), str(out)], env)
        arr = json.load(open(out, encoding='utf-8'))
        urls = {x['job_kind']: x['url'] for x in arr}
        assert urls['2'] == 'https://www.liepin.com/job/1987281463.shtml', urls
        assert urls['1'] == 'https://www.liepin.com/a/82723023.shtml', urls


if __name__ == '__main__':
    test_skill_frontmatter()
    test_build_and_tracker()
    test_liepin_url_mapping()
    print('ALL SMOKE TESTS PASSED')
