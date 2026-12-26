# -*- coding: utf-8 -*-
import sys, os, json, re, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import joblib

BASE = os.environ.get('JOB_HOME', os.getcwd())
DATE = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
DATA_DIR = os.path.join(BASE, '岗位归档', '_data', DATE)
OUT_ROOT = os.path.join(BASE, '岗位归档', DATE)
PLATFORMS = ['猎聘', 'BOSS直聘', '智联招聘', 'LinkedIn']
CATS = ['FDE-AI应用交付', 'AI解决方案-售前', 'DevRel-技术布道', '信创与云解决方案', '大模型应用开发', '嵌入式Linux-虚拟化']
CAP = 12
CITY_TIER = {'上海': '第一梯队（主投城市）', '杭州': '第一梯队（主投城市）', '深圳': '第一梯队（主投城市）', '北京': '北方首选', '西安': '保底城市'}

def load_platform(platform):
    # 文件名映射
    fn = os.path.join(DATA_DIR, platform + '.json')
    if not os.path.exists(fn):
        return [], [], collections.Counter()
    jobs = json.load(open(fn, encoding='utf-8'))
    if not jobs:
        return [], [], collections.Counter()
    merged = {}; order = []; queries = []
    for j in jobs:
        j = dict(j)
        q = j.pop('query', '') or ''
        qs = j.get('queries')
        if not qs:
            qs = [q] if q else []
        else:
            qs = list(qs)
        if q and q not in qs: qs.append(q)
        for x in qs:
            if x and x not in queries: queries.append(x)
        j['queries'] = qs
        k = j.get('job_id') or (re.sub(r'\s+', '', j.get('title', '')).lower(), j.get('company', ''), j.get('salary', ''), j.get('location', ''))
        if k in merged:
            o = merged[k]
            for x in qs:
                if x not in o['queries']: o['queries'].append(x)
            continue
        merged[k] = j; order.append(j)
    ok = []; reasons = collections.Counter()
    for j in order:
        r, why = joblib.evaluate(j)
        if r: ok.append(r)
        else: reasons[why] += 1
    return ok, queries, reasons

def esc(s):
    return str(s or '').replace('|', '／').replace('\n', ' ').strip()

def salary_line(j):
    sal = j.get('salary_text') or '未公开'
    st = j.get('salary_status', '')
    if st == '达标': tag = '达到城市底线'
    elif st.startswith('上限可达'): tag = '下限低于底线，上限可达，需谈到底线'
    else: tag = '未公开，需确认能否达到城市底线'
    return f"**{sal}**（{tag}）"

def join_notes(notes):
    out = []
    for n in notes:
        n = str(n or '').strip().rstrip('。；;')
        if n:
            out.append(n)
    return '；'.join(out)

def health_line(j):
    tags = j.get('company_tags') or []
    notes = j.get('health_notes') or []
    if notes:
        note = join_notes(notes)
    else:
        note = '招聘页未见明确健康线索，需面试核实'
    ev = [t for t in tags if t in ('五险一金', '六险一金', '双休', '不加班（招聘页标注）')]
    if ev:
        return f"**{j['health_grade']}**（招聘页可见：{'、'.join(ev)}；{note}）"
    return f"**{j['health_grade']}**（{note}）"

def reason_text(j):
    cat = j['category']; t = j['title']; tl = t.lower()
    if cat == 'FDE-AI应用交付':
        if re.search(r'(^|[^a-z])fde([^a-z]|$)|前沿部署|前置部署|前线部署|forward deployed', tl):
            s = '标题直接命中 FDE/前沿部署，与主投方向完全一致'
        else:
            s = 'AI 应用交付/落地类岗位，契合主投方向（FDE / AI 应用交付）'
    elif cat == 'AI解决方案-售前':
        s = 'AI 解决方案/售前岗位，属相邻方向，可复用政企客户交付与方案讲解经验'
    elif cat == 'DevRel-技术布道':
        s = '开发者关系/布道/生态方向，契合副投方向（开源社区、技术内容与社区运营经历）'
    elif cat == '信创与云解决方案':
        s = '信创/云解决方案方向，可直接复用麒麟/统信适配、约千台终端内网应用商店与客户交付经验'
    elif cat == '大模型应用开发':
        s = '大模型/Agent 应用开发方向，可复用 RAG 知识库、企业 AI 服务台与 FastAPI 微服务经验'
    else:
        s = '嵌入式 Linux/虚拟化方向，可复用嵌入式系统与 KVM/Proxmox 项目经验（保底方向）'
    s += f"；城市为{CITY_TIER.get(j['city'], j['city'])}"
    if j.get('salary_status') == '达标':
        s += '；招聘页薪资下限已达城市底线'
    elif j.get('salary_status', '').startswith('上限可达'):
        s += '；薪资上限可达底线，需谈到中位数以上'
    else:
        s += '；薪资未公开，需确认是否达到底线'
    exp = j.get('exp') or ''
    if exp in ('1-3年', '3-5年', '经验不限', '1年以上', '2年以上', '3年以上'):
        s += f'；经验要求「{exp}」，可投'
    if j.get('degree') in ('本科', '大专', '学历不限', ''):
        pass
    if j['fame'].startswith('高'):
        s += '；雇主名气/行业地位加分'
    return s

def risk_text(j):
    notes = list(j.get('health_notes') or [])
    if j.get('anonymous'):
        notes.append('企业名称未公开：先问清公司主体、客户行业、合同签约方与是否驻场')
    notes.append('通用待核实：团队规模与汇报线、是否出差/驻场、实际加班与调休、薪资总包构成、到岗时间')
    # dedupe preserving
    seen = set(); out = []
    for n in notes:
        if n not in seen:
            seen.add(n); out.append(n)
    return join_notes(out)

def write_job_file(path, platform, cat, jobs, total_count, queries):
    lines = []
    lines.append(f"# {platform} · {cat} · {DATE}")
    lines.append('')
    lines.append('> **筛选口径**：目标城市（上海/杭州/深圳优先，北京北方首选，西安保底）；经验 ≤5 年、非实习/校招/应届；本科/大专可投；薪资下限达到或上限可达城市底线（上海/北京 20K+，深圳 18K+，杭州 16–18K+，西安 15K）。')
    lines.append('> **健康度说明**：只记录招聘页可见福利标签（五险一金/六险一金/双休/不加班标注等）与公开可验证线索；**“未标注”不等于没有，“标注”也不等于实际无加班，一律需面试核实**。')
    if queries:
        lines.append(f"> **本平台已检索关键词**：{'、'.join(queries[:40])}{' 等' if len(queries) > 40 else ''}")
    if total_count > len(jobs):
        lines.append(f"> **收录说明**：本类共筛出 {total_count} 条符合口径岗位，按匹配度与健康线索排序收录前 {len(jobs)} 条；完整候选见 `岗位归档/_data/{DATE}/{platform}.json`。")
    lines.append('')
    for i, j in enumerate(jobs, 1):
        lines.append(f"## {i}. {j['company']} — {j['title']}")
        lines.append('')
        lines.append(f"- **城市**：{j.get('location') or j['city']}")
        lines.append(f"- **薪资**：{salary_line(j)}")
        lines.append(f"- **经验/学历**：{j.get('exp') or '未标注'} / {j.get('degree') or '未标注'}")
        lines.append(f"- **投递路径**：**{j.get('degree_route', '直接投')}**（{j.get('degree_route_detail', '')}）")
        lines.append(f"- **匹配度**：{j['fit_grade']}（{j['fit_score']}）｜**类别**：{cat}")
        lines.append(f"- **推荐等级**：**{j.get('recommend_grade', '—')}**（投递优先级分 {j.get('recommend_score', '—')}；S 优先投、A 重点投、B 可投、C 备选/先核实）")
        lines.append(f"- **名气**：{j['fame']}")
        lines.append(f"- **健康度**：{health_line(j)}")
        if j.get('company_tags'):
            lines.append(f"- **企业标签**：{'、'.join(j['company_tags'])}")
        if j.get('skills'):
            lines.append(f"- **技能/关键词**：{'、'.join(str(x) for x in j['skills'][:10])}")
        if j.get('industry'):
            lines.append(f"- **行业**：{j['industry']}")
        if j.get('posted'):
            lines.append(f"- **发布时间**：{j['posted']}")
        lines.append(f"- **匹配理由**：{reason_text(j)}")
        lines.append(f"- **风险/待核实**：{risk_text(j)}")
        lines.append(f"- **来源**：[{platform}原文]({j.get('url')})")
        lines.append('')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))

def main():
    all_data = {}
    for pf in PLATFORMS:
        try:
            ok, queries, reasons = load_platform(pf)
        except Exception as e:
            print('ERR load', pf, e)
            ok, queries, reasons = [], [], collections.Counter()
        all_data[pf] = {'ok': ok, 'queries': queries, 'reasons': reasons}
        print(pf, 'suitable', len(ok), 'queries', len(queries))
    # write category files
    index_rows = []
    focus = []
    for pf in PLATFORMS:
        ok = all_data[pf]['ok']; queries = all_data[pf]['queries']
        by = collections.defaultdict(list)
        for j in ok: by[j['category']].append(j)
        for cat in CATS:
            arr = by.get(cat, [])
            arr.sort(key=lambda x: (-x['fit_score'], -x['health_score'], x['company']))
            # dedupe company+title normalized within same city
            ded = []; seen = set()
            for j in arr:
                k = (re.sub(r'\s+', '', j['title']).lower(), j['company'], j['city'])
                if k in seen: continue
                seen.add(k); ded.append(j)
            top = ded[:CAP]
            for j in top:
                index_rows.append((pf, cat, j))
            if top:
                out = os.path.join(OUT_ROOT, pf, cat, '岗位.md')
                write_job_file(out, pf, cat, top, len(ded), queries)
                print(' wrote', os.path.relpath(out, BASE), len(top), '/', len(ded))
    # focus list: good health & fame
    for pf, cat, j in index_rows:
        if j['health_grade'] in ('A-优先', 'B-较好') and (j['fame'].startswith('高') or j['fame'].startswith('中')):
            focus.append((pf, cat, j))
    focus.sort(key=lambda x: (-x[2]['fit_score'], -x[2]['health_score']))
    focus = focus[:30]
    # index
    L = []
    L.append(f"# 岗位归档索引 · {DATE}")
    L.append('')
    L.append(f"> **推荐等级汇总**：[岗位推荐汇总.md](岗位推荐汇总.md)（S 优先投递 / A 重点推荐 / B 可投 / C 备选或需核实，含 231 条岗位逐条分级）")
    L.append('> 归档结构：`岗位归档/{date}/<平台>/<岗位类别>/岗位.md`；原始结构化数据：`岗位归档/_data/{date}/<平台>.json`。'.format(date=DATE))
    L.append('> 口径：主投 FDE / AI 应用交付 / AI 解决方案；副投 DevRel / 技术布道；相邻信创与云解决方案、大模型应用开发；保底嵌入式 Linux / 虚拟化。**已排除**：实习/校招/应届、经验 5–10 年及以上的过资深岗位、硕士起投、低于城市薪资底线、Helpdesk/桌面运维/驻场外包/人力派遣/销售客服等。')
    L.append('> 健康度仅基于招聘页线索与公开认知，**不能保证实际无加班**；所有“五险一金/双休/不加班”标注与团队作息均需面试核实。')
    L.append('')
    L.append('## 一、平台 × 类别收录数量')
    L.append('')
    header = '| 平台 | ' + ' | '.join(CATS) + ' | 合计 |'
    L.append(header)
    L.append('|' + '---|' * (len(CATS) + 2))
    totals = collections.Counter(); col_tot = collections.Counter()
    per = collections.defaultdict(collections.Counter)
    for pf, cat, j in index_rows:
        per[pf][cat] += 1; totals[pf] += 1; col_tot[cat] += 1
    for pf in PLATFORMS:
        cells = []
        for cat in CATS:
            n = per[pf][cat]
            if n:
                cells.append(f"[{n}]({pf}/{cat}/岗位.md)")
            else:
                cells.append('—')
        L.append(f"| {pf} | " + ' | '.join(cells) + f" | {totals[pf]} |")
    L.append('| **合计** | ' + ' | '.join(str(col_tot[c]) for c in CATS) + f" | {sum(totals.values())} |")
    L.append('')
    # degree route section (for 双非本科)
    restricted = [(pf, cat, j) for pf, cat, j in index_rows if j.get('degree_route') == '需内推冲刺']
    direct = [(pf, cat, j) for pf, cat, j in index_rows if j.get('degree_route') != '需内推冲刺']
    direct_unknown = [x for x in direct if not (x[2].get('degree') or '').strip()]
    L.append('## 二、双非本科投递路径：直接投 vs 需内推冲刺')
    L.append('')
    L.append(f'> 归档 {len(index_rows)} 条中：**直接投 {len(direct)} 条**（其中 {len(direct_unknown)} 条招聘页未标注学历要求，投递时确认；“统招本科”要求已符合，不构成障碍），**需内推冲刺 {len(restricted)} 条**（招聘页明写 985/211/双一流/名校等院校限制）。双非本科不自我淘汰：直接投的岗位正常投递；需内推冲刺的岗位优先找内推、团队直招或业务负责人，不裸投 HR 初筛。')
    L.append('')
    if restricted:
        L.append('**需内推冲刺（写明 985/211/双一流/名校等院校限制）**')
        L.append('')
        L.append('| # | 平台 | 类别 | 公司 | 岗位 | 城市 | 学历要求/限制 | 来源 |')
        L.append('|---|---|---|---|---|---|---|---|')
        for i, (pf, cat, j) in enumerate(restricted, 1):
            L.append(f"| {i} | {pf} | {cat} | {esc(j['company'])} | [{esc(j['title'])}]({j.get('url')}) | {j['city']} | {esc(j.get('degree_req') or j.get('degree') or '未标注')} | [{pf}原文]({j.get('url')}) |")
        L.append('')
    else:
        L.append('- 暂无写明 985/211/双一流/名校等院校限制的岗位，全部按“直接投”处理。')
        L.append('')
    L.append('> “直接投”岗位在各平台/类别 `岗位.md` 中逐条标注 **投递路径：直接投**；本表之外不再单列。')
    L.append('')
    L.append('## 三、今日重点关注（名气/健康线索较好，按匹配度排序）')
    L.append('')
    L.append('| # | 平台 | 类别 | 公司 | 岗位 | 城市 | 薪资 | 健康度 | 名气 |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for i, (pf, cat, j) in enumerate(focus, 1):
        L.append(f"| {i} | {pf} | {cat} | {esc(j['company'])} | [{esc(j['title'])}]({j.get('url')}) | {j['city']} | {esc(j.get('salary_text'))} | {j['health_grade']} | {esc(j['fame'])} |")
    L.append('')
    L.append('## 四、按平台查看')
    L.append('')
    for pf in PLATFORMS:
        info = all_data[pf]
        L.append(f"### {pf}（筛出 {len(info['ok'])} 条；已检索关键词 {len(info['queries'])} 个）")
        L.append('')
        if info['queries']:
            L.append(f"- 检索关键词：{'、'.join(info['queries'])}")
        cats = [c for c in CATS if per[pf][c]]
        if cats:
            for c in cats:
                L.append(f"- [{c}]({pf}/{c}/岗位.md)：{per[pf][c]} 条")
        else:
            L.append('- 今日未筛出符合口径岗位（可能是平台反爬限制、薪资/经验不符或已过滤）。')
        L.append('')
    L.append('## 五、重点提醒与待核实')
    L.append('')
    L.append('- **健康度分级**：A-优先（明确外企/行业龙头 + 六险一金/双休/不加班等强线索）；B-较好（五险一金或上市/大型企业等中等线索）；C-待核实（信息不足或仅有基础线索）。分级只代表“线索强弱”，不代表企业实际劳动合规情况。')
    L.append('- **高强度/大厂标注**：字节、阿里、蚂蚁、腾讯、百度、美团、京东、华为、小米、小红书、快手、拼多多、网易、影石、宁德时代、比亚迪、理想、蔚来、小鹏、吉利等大厂/平台业务节奏差异大，招聘页或标注加班补助；“高强度需重点核实”岗位面试务必问清作息、周末上线频率与调休。')
    L.append('- **招聘页标注“不加班/双休/五险一金”**：仅为页面标签，不代表团队实际执行；需在面试/HR 沟通时确认。')
    L.append('- **匿名/猎头岗位**（“某知名公司”“某大型公司”等）：无法判断雇主名气与健康度，沟通时先确认公司主体、行业、客户与合同签约方，再决定是否投递。')
    L.append('- **LinkedIn 岗位**：平台不展示薪资与经验要求，需向招聘方确认薪资是否达到城市底线；已按工作地点过滤，剔除非目标城市结果。')
    L.append('- 遵守客户 NDA：不写内网架构与敏感细节；原始只读简历未改动。')
    L.append('')
    L.append(f"*生成脚本：`tools/build_job_archive.py`；筛选/健康度规则：`tools/joblib.py`。*")
    os.makedirs(OUT_ROOT, exist_ok=True)
    open(os.path.join(OUT_ROOT, '索引.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print('index written, total archived', len(index_rows), 'focus', len(focus))
    write_recommend_summary(index_rows)

def write_recommend_summary(index_rows):
    GRADES = ['S-优先投递', 'A-重点推荐', 'B-可投', 'C-备选/需核实']
    desc = {
        'S-优先投递': '方向高度匹配（尤其 FDE / 前沿部署）、名气或健康 A/B、薪资达到底线、可直接投；建议 1 周内优先联系',
        'A-重点推荐': '方向匹配且雇主/方向有亮点，但公司或健康线索待核实、外企薪资未公开、或属次级方向强匹配；建议本周重点投',
        'B-可投': '方向匹配但名气/健康线索一般、薪资接近底线、或嵌入式保底/DevRel 副投；可批量投递',
        'C-备选/需核实': '匿名企业、健康线索不足、薪资/地点/语言/资深要求存疑或匹配偏弱；先核实再投，时间有限可暂缓',
    }
    by = {g: [] for g in GRADES}
    for pf, cat, j in index_rows:
        g = j.get('recommend_grade') or 'C-备选/需核实'
        if g not in by: g = 'C-备选/需核实'
        by[g].append((pf, cat, j))
    for g in GRADES:
        by[g].sort(key=lambda x: (-x[2].get('recommend_score', 0), -x[2]['fit_score'], x[2]['company']))
    L = []
    L.append(f"# 岗位推荐汇总 · {DATE}")
    L.append('')
    L.append(f"> **数据范围**：猎聘 / BOSS直聘 / 智联招聘 / LinkedIn 四平台当日归档共 {len(index_rows)} 条（从 825 条符合口径岗位中按每平台每类别匹配度与健康线索取前 12 条）。")
    L.append('> **投递原则**：S 优先投 → A 重点投 → B 可批量投 → C 先核实/暂缓。学历：你是统招本科，230 条直接投；仅 1 条写明“双一流/海外名校”归为需内推冲刺（在 B 级有提醒）。')
    L.append('> **提醒**：名气与健康度只反映招聘页线索与公开认知，不代表实际无加班或劳动合规；面试务必核实薪资总包、作息、出差/驻场、合同主体与到岗时间。')
    L.append('')
    L.append('## 一、推荐等级定义与数量')
    L.append('')
    L.append('| 等级 | 含义 | 数量 |')
    L.append('|---|---|---:|')
    for g in GRADES:
        L.append(f"| **{g}** | {desc[g]} | {len(by[g])} |")
    L.append(f"| **合计** | — | {sum(len(by[g]) for g in GRADES)} |")
    L.append('')
    L.append('## 二、分布（平台 / 类别）')
    L.append('')
    L.append('### 按平台')
    L.append('')
    L.append('| 平台 | S-优先投递 | A-重点推荐 | B-可投 | C-备选/需核实 | 合计 |')
    L.append('|---|---:|---:|---:|---:|---:|')
    for pf in PLATFORMS:
        cells = [sum(1 for x in by[g] if x[0] == pf) for g in GRADES]
        L.append(f"| {pf} | " + ' | '.join(str(c) for c in cells) + f" | {sum(cells)} |")
    L.append('')
    L.append('### 按类别')
    L.append('')
    L.append('| 类别 | S-优先投递 | A-重点推荐 | B-可投 | C-备选/需核实 | 合计 |')
    L.append('|---|---:|---:|---:|---:|---:|')
    for cat in CATS:
        cells = [sum(1 for x in by[g] if x[1] == cat) for g in GRADES]
        if sum(cells):
            L.append(f"| {cat} | " + ' | '.join(str(c) for c in cells) + f" | {sum(cells)} |")
    L.append('')
    sec = ['三', '四', '五', '六']
    for idx, g in enumerate(GRADES):
        arr = by[g]
        L.append(f"## {sec[idx]}、{g}（{len(arr)} 条）")
        L.append('')
        if not arr:
            L.append('- 暂无。')
            L.append('')
            continue
        if g in ('S-优先投递', 'A-重点推荐'):
            L.append('| # | 平台 | 类别 | 公司 | 岗位 | 城市 | 薪资 | 名气 / 健康度 | 投递路径 | 提醒 |')
            L.append('|---|---|---|---|---|---|---|---|---|---|')
            for i, (pf, cat, j) in enumerate(arr, 1):
                flags = '；'.join(j.get('recommend_flags') or []) or '—'
                L.append(f"| {i} | {pf} | {cat} | {esc(j['company'])} | [{esc(j['title'])}]({j.get('url')}) | {j['city']} | {esc(j.get('salary_text') or '未公开')} | {esc(j['fame'].split('（')[0])} / {j['health_grade']} | {j['degree_route']} | {esc(flags)} |")
        else:
            L.append('| # | 平台 | 类别 | 公司 | 岗位 | 城市 | 薪资 | 名气 / 健康度 | 提醒 |')
            L.append('|---|---|---|---|---|---|---|---|---|')
            for i, (pf, cat, j) in enumerate(arr, 1):
                flags = '；'.join(j.get('recommend_flags') or []) or '—'
                L.append(f"| {i} | {pf} | {cat} | {esc(j['company'])} | [{esc(j['title'])}]({j.get('url')}) | {j['city']} | {esc(j.get('salary_text') or '未公开')} | {esc(j['fame'].split('（')[0])} / {j['health_grade']} | {esc(flags)} |")
        L.append('')
    L.append('## 七、投递节奏建议')
    L.append('')
    L.append('1. **第 1 天**：S 级 7 条全部联系（马士基、影石 Insta360、兆易创新、阿里云、彩讯股份、DeepSeek、雷鸟创新），按岗位准备 3 句定制话术，附简历与作品链接。')
    L.append('2. **第 2–3 天**：A 级 41 条优先投名企/外企：大疆、阿斯利康、理想汽车、TapTap、Anker、百度、字节跳动、英伟达、高通、联想、维谛、盒马、中国电子云、科大讯飞、神州数码；外企先确认薪资能否达到底线与英文要求。')
    L.append('3. **第 4–5 天**：A 级其余 + B 级挑 15–20 条直接投；使用 `tools/build_resume.py` 的两版简历，按 JD 只改标题与个人简介首句。')
    L.append('4. **C 级**：猎聘匿名“某公司”岗位先问清公司主体、客户行业、合同签约方与是否驻场，再决定是否投递；薪资未公开岗位先确认能否达到城市底线。')
    L.append('5. **跟进**：3–5 天无回复跟进一次；用表格记录公司、岗位、城市、薪资、投递日期、回复、面试、复盘。')
    L.append('')
    L.append('---')
    L.append('')
    L.append(f"*生成脚本：`tools/build_job_archive.py`；筛选/推荐等级规则：`tools/joblib.py`（`recommend()`）。*")
    p = os.path.join(OUT_ROOT, '岗位推荐汇总.md')
    open(p, 'w', encoding='utf-8').write('\n'.join(L))
    # structured recommendations for automation / tracker
    rec_out = []
    for pf, cat, j in index_rows:
        rec_out.append({
            'job_key': f"{pf}:{j.get('job_id') or j.get('url')}",
            'platform': pf, 'category': cat, 'title': j.get('title'), 'company': j.get('company'),
            'city': j.get('city'), 'salary': j.get('salary_text') or '未公开', 'location': j.get('location'),
            'exp': j.get('exp') or '', 'degree': j.get('degree') or '', 'url': j.get('url'),
            'fit_score': j.get('fit_score'), 'fit_grade': j.get('fit_grade'),
            'recommend_grade': j.get('recommend_grade'), 'recommend_score': j.get('recommend_score'),
            'recommend_flags': j.get('recommend_flags') or [], 'fame': j.get('fame'),
            'health_grade': j.get('health_grade'), 'health_score': j.get('health_score'),
            'degree_route': j.get('degree_route'), 'anonymous': bool(j.get('anonymous')),
            'posted': j.get('posted') or '', 'browse_date': DATE,
        })
    rec_path = os.path.join(DATA_DIR, 'recommendations.json')
    os.makedirs(DATA_DIR, exist_ok=True)
    json.dump(rec_out, open(rec_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('recommend summary written, grades', {g: len(by[g]) for g in GRADES}, 'json', rec_path)

if __name__ == '__main__':
    main()
