# -*- coding: utf-8 -*-
import re, json, os, hashlib
FLOOR={'上海':20,'北京':20,'深圳':18,'杭州':16,'西安':15}
CITY_ORDER=['上海','杭州','深圳','北京','西安']
# Optional workspace config: <JOB_HOME>/config.json can override salary floors and city order.
try:
    _job_home = os.environ.get('JOB_HOME', os.getcwd())
    _cfg_path = os.path.join(_job_home, 'config.json')
    if os.path.exists(_cfg_path):
        _cfg = json.load(open(_cfg_path, encoding='utf-8'))
        if isinstance(_cfg.get('salary_floor'), dict):
            FLOOR.update({k: float(v) for k, v in _cfg['salary_floor'].items()})
        if isinstance(_cfg.get('cities'), list) and _cfg['cities']:
            CITY_ORDER[:] = _cfg['cities']
except Exception:
    pass
CATS=[
 ('FDE-AI应用交付', [
   r'(^|[^a-z])fde([^a-z]|$)', r'前沿部署', r'前置部署', r'前线部署', r'forward deployed', r'forward-deployed',
   r'ai交付', r'ai应用交付', r'大模型交付', r'ai落地', r'ai实施',
   r'(ai|大模型|智能体|agent|模型).{0,8}(交付|实施|部署|客户成功)', r'(交付|实施|部署|客户成功).{0,8}(ai|大模型|智能体|agent)',
 ]),
 ('DevRel-技术布道', [
   r'技术布道', r'布道师', r'开发者关系', r'devrel', r'开发者生态', r'开发者社区',
   r'开源社区', r'开源运营', r'开发者运营', r'技术社区', r'技术内容', r'技术传播',
   r'技术市场', r'生态运营', r'开发者营销', r'devrel经理', r'开发者生态运营',
   r'developer relations', r'developer advocate', r'devrel', r'developer marketing', r'developer ecosystem', r'technical evangelist', r'developer community', r'开源布道', r'技术布道师', r' advocat',
 ]),
 ('AI解决方案-售前', [
   r'(ai|人工智能|大模型|智能体|agent|llm|生成式).{0,8}(解决方案|售前|方案|架构师|顾问|咨询)',
   r'(ai|genai|llm|agent).{0,24}(solution|presales|pre-sales|architect|consultant)',
   r'(solution|presales|pre-sales|architect|consultant).{0,24}(ai|genai|llm|agent)',
   r'(解决方案|售前|方案|架构师|顾问|咨询).{0,8}(ai|人工智能|大模型|智能体|agent|llm|生成式)',
   r'ai售前', r'ai解决方案',
 ]),
 ('信创与云解决方案', [
   r'信创', r'国产化', r'国产操作系统', r'麒麟', r'统信', r'飞腾', r'鲲鹏', r'国产芯片',
   r'(云|云计算|云平台|政企|政务|行业|金融|运营商|安全|数据|数字化|大基建).{0,10}(解决方案|售前|方案|架构师|顾问)',
   r'(解决方案|售前|方案|架构师|顾问).{0,10}(云|政企|政务|行业|金融|运营商|安全|数据|数字化)',
   r'解决方案(工程师|专家|架构师|顾问|经理|岗)', r'售前(工程师|专家|架构师|顾问|经理|技术支持)',
   r'云迁移', r'迁移工程师', r'交付工程师', r'交付经理',
 ]),
 ('大模型应用开发', [
   r'大模型应用', r'ai应用开发', r'ai应用工程师', r'ai应用开发工程师', r'ai.*应用开发',
   r'agent.{0,6}(开发|工程师)', r'智能体.{0,6}(开发|工程师)', r'\brag\b', r'知识库',
   r'\bllm\b', r'ai全栈', r'ai软件工程师', r'ai工程师', r'ai开发', r'生成式ai', r'aigc', r'ai应用',
 ]),
 ('嵌入式Linux-虚拟化', [
   r'嵌入式', r'linux.{0,8}(开发|系统|工程师|运维|驱动|内核)', r'(开发|系统|工程师|运维|驱动|内核).{0,8}linux',
   r'\bbsp\b', r'驱动开发', r'内核', r'虚拟化', r'\bkvm\b', r'\bproxmox\b', r'\besxi\b', r'云计算工程师', r'云原生工程师', r'embedded linux', r'linux kernel', r'linux driver', r'virtualization', r'hypervisor',
 ]),
]
EXCL_TITLE=['实习','校招','应届','管培生','培训生','销售','客服','招聘','hr','行政','前台','文员','helpdesk','桌面','打印机','会议设备','固定资产','驻场','外派','外包','劳务','派遣','保安','司机','操作工','普工','外卖','配送','剧务','灯光','保洁','店长','店员','学徒','兼职','客户经理','大客户','商务','产品经理','项目经理','届','principal','director','staff','senior','sr.','head of','chief','vp','lead']
EXCL_STRONG=['人力资源','劳务','外包','外派','派遣','人力','人才服务','职接说','锐仕方达','博彦','外企德科','德科数字','软通动力','中软国际','文思海辉','法本信息','中电金信','柯莱特','人瑞','普利华信','管理咨询','企业管理咨询','信息咨询','万宝盛华','manpower','佰钧成','纬创软件','中电金信']
EXP_BAD=re.compile(r'(5-10年|10年以上|5年以上|5年及以上|10年及以上|8年以上|8-10年|10-15年)')
DEG_BAD=re.compile(r'^(硕士|博士)')
FOREIGN=['microsoft','微软','sap','ibm','cisco','思科','intel','英特尔','amd','nvidia','英伟达','qualcomm','高通','arm','micron','美光','asml','red hat','红帽','canonical','google','亚马逊','aws','amazon','apple','苹果','tesla','特斯拉','linkedin','领英','infosys','accenture','埃森哲','capgemini','凯捷','deloitte','德勤','pwc','普华永道','kpmg','毕马威','ey','安永','siemens','西门子','bosch','博世','schneider','施耐德','abb','philips','飞利浦','astrazeneca','阿斯利康','roche','罗氏','pfizer','辉瑞','johnson','强生','p&g','宝洁','unilever','联合利华','l\'oréal','欧莱雅','coca','可口可乐','pepsi','百事','mcdonald','麦当劳','starbucks','星巴克','nike','耐克','adidas','阿迪达斯','hp','惠普','dell','戴尔','samsung','三星','sony','索尼','panasonic','松下','ericsson','爱立信','nokia','诺基亚','oracle','甲骨文','salesforce','adobe','vmware','broadcom','airbus','空客','boeing','波音','ge','通用电气','3m','霍尼韦尔','honeywell','danaher','丹纳赫','medtronic','美敦力','novartis','诺华','merck','默沙东','gsk','葛兰素','sanofi','赛诺菲','bayer','拜耳','basf','巴斯夫','dow','陶氏','dupont','杜邦','caterpillar','卡特彼勒','john deere','迪尔','volkswagen','大众','bmw','宝马','mercedes','奔驰','toyota','丰田','honda','本田','ford','福特','gm','通用汽车','stellantis',' Nestlé','雀巢','danone','达能','kraft','卡夫','mars','玛氏','l\'oreal','欧莱雅','decathlon','迪卡侬','ikea','宜家','zara','inditex','uniqlo','优衣库','muji','无印良品','costco','沃尔玛','walmart','carrefour','家乐福','metro','麦德龙']
LEADERS=['盒马','平安健康','字节跳动','抖音','飞书','阿里','淘宝','天猫','阿里云','蚂蚁','支付宝','腾讯','微信','腾讯云','百度','文心','华为','昇腾','鸿蒙','小米','美团','京东','拼多多','网易','快手','小红书','哔哩哔哩','bilibili','滴滴','携程','微博','新浪','360','奇虎','商汤','旷视','云从','依图','智谱','月之暗面','kimi','minimax','百川智能','零一万物','面壁智能','阶跃星辰','deepseek','深度求索','科大讯飞','讯飞','大疆','dji','影石','insta360','大族','汇川','宁德时代','比亚迪','蔚来','理想汽车','小鹏','吉利','极氪','长城汽车','长安汽车','广汽','上汽','北汽','一汽','东风','赛力斯','奇瑞','零跑','新华三','h3c','紫光','浪潮','中兴','zte','联想','lenovo','海尔','海信','美的','格力','tcl','创维','长虹','康佳','oppo','vivo','荣耀','传音','安克创新','anker','绿联','欧瑞博','涂鸦智能','涂鸦','雷鸟','视源','cvte','迈瑞','联影','鱼跃','恒瑞','药明','药明康德','复兴','复星','华大','金蝶','用友','钉钉','飞书','金山','wps','猎豹','完美世界','三七互娱','世纪华通','米哈游','莉莉丝','叠纸','鹰角','腾讯游戏','网易游戏','tapTap','心动','巨人网络','盛大','恺英','神州数码','中软国际','软通动力','东软','中科创达','中电','中国电子','中国电信','中国移动','中国联通','国家电网','南方电网','中国石油','中国石化','中海油','中化','中粮','招商局','华润','保利','中建','中铁','中交','中车','中国中车','国药','上药','广药','云南白药','片仔癀','伊利','蒙牛','农夫山泉','海天','茅台','五粮液','泸州老窖','青岛啤酒','华润啤酒','安踏','李宁','特步','波司登','海澜之家','顾家家居','欧派','索菲亚','喜临门','公牛','正泰','德力西','施耐德','西门子','汇川','信捷','禾川','埃斯顿','新时达','拓斯达','机器人','优必选','越疆','宇树','傅利叶','智元机器人','银河通用','仙工智能','极智嘉','快仓','海康','大华','宇视','千方','四维图新','德赛西威','中控','和利时','川仪','横河','艾默生','霍尼韦尔','罗克韦尔','欧姆龙','三菱电机','安川','发那科','库卡','abb','基恩士','keyence','康耐视','cognex','蔡司','zeiss','卡尔蔡司','迈克生物','安图生物','新产业','迈克','迪安诊断','金域医学','华测检测','广电计量','苏试试验','国检集团','中国汽研','中汽研','招商银行','工商银行','建设银行','农业银行','中国银行','交通银行','邮储银行','中信银行','浦发银行','兴业银行','民生银行','平安银行','光大银行','华夏银行','广发银行','北京银行','上海银行','江苏银行','宁波银行','南京银行','杭州银行','徽商银行','平安科技','金融壹账通','微众银行','网商银行','百融云创','恒生电子','同花顺','东方财富','中信证券','华泰证券','中金公司','国泰君安','海通证券','广发证券','招商证券','中信建投','申万宏源']
HIGH_INTENSITY=['字节跳动','抖音','飞书','快手','拼多多','华为','阿里巴巴','阿里云','蚂蚁','支付宝','淘宝','天猫','腾讯','百度','美团','京东','小红书','得物','shein','希音','哔哩哔哩','bilibili','网易','滴滴','携程','微博','小米','vivo','oppo','荣耀','大疆','dji','影石','insta360','宁德时代','比亚迪','蔚来','理想汽车','小鹏','吉利','极氪','shein','temu']
FOREIGN_CONSULTING=['infosys','accenture','埃森哲','capgemini','凯捷','deloitte','德勤','pwc','普华永道','kpmg','毕马威','ey','安永','thoughtworks','思特沃克','tcs','cognizant','高知特','wipro','ntt','富士通','fujitsu','nec','日立','hitachi']
EN_LEADERS=['bytedance','tiktok','alibaba','ant group','tencent','baidu','huawei','xiaomi','meituan','jd.com','jd com','pinduoduo','netease','kuaishou','xiaohongshu','rednote','bilibili','didi','ctrip','trip.com','weibo','sina','sensetime','megvii','zhipu','moonshot','minimax','baichuan','stepfun','deepseek','iflytek','dji','insta360','h3c','inspur','zte','lenovo','haier','hisense','midea','gree','tcl','oppo','vivo','honor','anker','tuya','mindray','united imaging','wuxi apptec','wuxi biologics','jacobio','kingdee','yonyou','kingsoft','perfect world','miHoYo','lilith','ubisoft','ea','electronic arts','nvidia','amd','intel','qualcomm','arm','micron','asml','tsmc','applied materials','lam research','kla','cadence','synopsys','bosch','siemens','schneider electric','abb','philips','honeywell','rockwell','emerson','keysight','ni','national instruments','oracle','sap','salesforce','adobe','vmware','broadcom','cisco','dell','hp','hpe','ibm','microsoft','google','amazon','aws','apple','meta','netflix','paypal','visa','mastercard','goldman sachs','morgan stanley','jpmorgan','citi','hsbc','standard chartered','accenture','deloitte','pwc','kpmg','ey','ernst & young','infosys','cognizant','capgemini','thoughtworks','tcs','wipro','ntt','fujitsu','nec','hitachi']
FOREIGN += ['maersk','马士基','renesas','瑞萨','vertiv','维谛','palantir','foundry','bcg']
FOREIGN_PRODUCT=[x for x in FOREIGN if x not in FOREIGN_CONSULTING]

def parse_salary(s):
    if not s: return None
    t=s.replace(' ','').replace('¥','').replace('￥','').lower()
    m=re.search(r'(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)k',t)
    if m:
        mn,mx=float(m.group(1)),float(m.group(2))
        mm=re.search(r'[·x*](\d+)薪',t); months=int(mm.group(1)) if mm else None
        return mn,mx,months
    m=re.search(r'(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)万',t)
    if m:
        mn,mx=float(m.group(1))*10,float(m.group(2))*10
        if '/年' in t or '年薪' in t: mn,mx=round(mn/12,1),round(mx/12,1)
        mm=re.search(r'[·x*](\d+)薪',t); months=int(mm.group(1)) if mm else None
        return mn,mx,months
    m=re.search(r'(\d{4,5})-(\d{4,5})元',t)
    if m:
        mn,mx=float(m.group(1))/1000,float(m.group(2))/1000
        mm=re.search(r'[·x*](\d+)薪',t); months=int(mm.group(1)) if mm else None
        return mn,mx,months
    m=re.search(r'(\d+(?:\.\d+)?)k',t)
    if m:
        v=float(m.group(1)); return v,v,None
    m=re.search(r'(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)元/天',t)
    if m: return ('daily',float(m.group(1)),float(m.group(2)))
    return None

def infer_city(loc='', default=''):
    for c in FLOOR:
        if c in (loc or ''): return c
    if default in FLOOR: return default
    return ''

def classify(title, extra=''):
    s=title.lower()
    for cat,pats in CATS:
        for p in pats:
            if re.search(p,s,re.I):
                # DevRel false positive: pure engineering roles with '开发者生态' in title
                if cat=='DevRel-技术布道' and re.search(r'(后端|前端|全栈|算法|测试|运维).{0,4}开发',s) and not re.search(r'(布道|关系|运营|社区|营销|技术市场)',s):
                    continue
                # generic AI工程师 in 大模型应用开发 only if not already FDE/solutions/devrel
                return cat
    return None

def is_suitable(job):
    title=job.get('title','') or ''
    tl=title.lower()
    loc=job.get('location','') or ''
    city=job.get('city') or infer_city(loc, job.get('search_city',''))
    if city not in FLOOR:
        city=infer_city(loc, job.get('search_city',''))
    if city not in FLOOR: return None,'非目标城市'
    if any(x in tl for x in EXCL_TITLE): return None,'标题排除词'
    if re.search(r'(总监|合伙人|\bvp\b|\bcto\b|\bceo\b|创始人|负责人|事业部总经理)', tl):
        return None,'偏管理/负责人'
    if job.get('source') == 'LinkedIn' and job.get('posted') and job['posted'] < '2026-09-24':
        return None,'发布时间超过3个月'
    exp=job.get('exp','') or ''
    if any(x in exp for x in ['在校','应届','实习']): return None,'学生/实习经验'
    if EXP_BAD.search(exp): return None,'经验要求过高:'+exp
    deg=job.get('degree','') or ''
    if DEG_BAD.match(deg): return None,'学历要求硕士/博士'
    comp=job.get('company','') or ''
    if any(x in comp for x in EXCL_STRONG): return None,'疑似人力/外包机构'
    sal=parse_salary(job.get('salary',''))
    if not sal:
        if job.get('source')=='LinkedIn' and not (job.get('salary') or '').strip():
            sal=('unknown',0,0)
        else:
            return None,'薪资未公开/日薪'
    if sal[0]=='daily': return None,'日薪/实习'
    if sal[0]=='unknown':
        mn,mx,months=0,0,None
        r=dict(job)
        r.update(city=city, salary_min=0, salary_max=0, salary_months=None, category=classify(title),
                 salary_status='未公开-需确认底线', salary_text='未公开')
        if not r['category']: return None,'岗位方向不匹配'
        return r,None
    mn,mx,months=sal
    floor=FLOOR[city]
    if mx < floor: return None,f'薪资上限{mx:g}K低于底线{floor}K'
    cat=classify(title)
    if not cat:
        # use tags/skills/company only for a second chance? avoid noise
        return None,'岗位方向不匹配'
    # specific exclusion for obvious non-target senior/sales roles
    if re.search(r'(总监|合伙人|\bvp\b|\bcto\b|\bceo\b|创始人|负责人|事业部总经理)', tl):
        return None,'偏管理/负责人'
    if '销售' in tl and not re.search(r'(售前|解决方案|fde|交付)',tl):
        return None,'纯销售'
    if cat=='DevRel-技术布道' and re.search(r'(后端|前端|算法|测试).{0,4}开发',tl) and not re.search(r'(布道|关系|运营|社区|营销|技术市场)',tl):
        return None,'非布道类研发岗'
    r=dict(job)
    r.update(city=city, salary_min=mn, salary_max=mx, salary_months=months, category=cat,
             salary_status=('达标' if mn>=floor else '上限可达/需谈到底线'),
             salary_text=job.get('salary','') or '未公开')
    return r,None

def degree_route(job):
    """双非本科投递路径：统招本科符合；只有明写 985/211/双一流/名校等院校限制才归需内推冲刺。"""
    deg = (job.get('degree') or '').strip()
    extra_parts = []
    for k in ('title', 'requirement', 'description', 'skills'):
        v = job.get(k)
        if isinstance(v, (list, tuple)):
            extra_parts.extend(str(x) for x in v)
        elif v:
            extra_parts.append(str(v))
    extra = ' '.join(extra_parts)
    restrict_re = r"(985|211|双一流[^，。；\s\]\)'\"】]*|海外名校[^，。；\s\]\)'\"】]*|名校毕业|重点院校|院校限制|目标院校|target school)"
    m = re.search(restrict_re, extra, re.I)
    if re.search(restrict_re, deg, re.I):
        return '需内推冲刺', f"招聘页学历要求「{deg}」含院校限制，双非本科建议走内推/团队直招冲刺", deg
    if m:
        req = f"{deg or '未标注'}；限制：{m.group(1)}"
        return '需内推冲刺', f"招聘页/技能标签写明「{m.group(1)}」，双非本科建议走内推/团队直招冲刺", req
    if '统招' in deg:
        return '直接投', f"招聘页要求「{deg}」，你是统招本科，符合要求，直接投", deg
    if not deg:
        return '直接投', '学历要求未标注，按“本科/不限”口径直接投，沟通时确认', '未标注'
    return '直接投', f"招聘页学历要求「{deg}」，无院校限制，直接投", deg

def name_match(comp, names):
    cl = (comp or '').lower()
    for x in names:
        xl = (x or '').lower().strip()
        if not xl:
            continue
        if all(ord(ch) < 128 for ch in xl) and re.search(r'[a-z0-9]', xl):
            if re.search(r'(?<![a-z0-9])' + re.escape(xl) + r'(?![a-z0-9])', cl):
                return True
        else:
            if xl in cl:
                return True
    return False

def company_profile(comp, stage='', scale='', welfare=None, industry=''):
    welfare=welfare or []
    cl=comp.lower()
    tags=[]; notes=[]; score=0
    anon = ('某' in comp) or (not comp) or any(x in comp for x in ['大型','知名公司','互联网公司','计算机软件公司','科技推广服务公司','咨询服务公司','专业技术服务公司','商务服务业公司','培训服务公司','人力资源','劳务'])
    # known name checks should precede anon heuristic; '某' always anon
    is_foreign_product = name_match(comp, FOREIGN_PRODUCT)
    is_foreign_consulting = name_match(comp, FOREIGN_CONSULTING)
    is_leader = name_match(comp, LEADERS) or name_match(comp, EN_LEADERS)
    if is_foreign_consulting and not any(x.lower() in cl for x in ['thoughtworks','思特沃克']):
        is_leader = False
    if is_foreign_product:
        tags.append('外企'); score += 2.5
    elif is_foreign_consulting:
        tags.append('外企'); tags.append('咨询/服务'); score += 1.5
    if is_leader:
        tags.append('行业龙头/知名'); score += 0.8
    if '已上市' in stage or '上市' in comp or '上市' in stage:
        if not any('上市' in t for t in tags): tags.append('上市公司')
        score += 0.5
    if any(x in comp for x in ['某','匿名']) and not (is_foreign_product or is_foreign_consulting or is_leader):
        anon=True
    if anon and not (is_foreign_product or is_foreign_consulting or is_leader):
        tags.append('企业未公开'); score -= 2.0
        notes.append('猎头/匿名岗位：企业名称未公开，无法判断名气与健康度；沟通时先确认公司主体、行业、客户与合同方。')
    elif anon:
        # e.g. "某深圳大型通信设备公司" while matching leader keyword accidentally? handle
        if not (is_foreign_product or is_foreign_consulting or is_leader):
            pass
    # if comp is anonymized like "某深圳大型通信设备公司" could match '华为'? no direct name; remains anon
    if scale:
        if any(x in scale for x in ['10000人以上','1000-9999人']):
            tags.append('大型企业'); score += 0.4
    if industry:
        pass
    # welfare signals
    wset=set(welfare)
    has_six='六险一金' in wset
    has_five='五险一金' in wset or has_six
    has_shuangxiu=('双休' in wset or '周末双休' in wset)
    has_no_ot='不加班' in wset
    has_ot_pay=('加班补助' in wset or '节假日加班费' in wset)
    if has_six: tags.append('六险一金'); score += 2.0
    elif has_five: tags.append('五险一金'); score += 1.0
    if has_shuangxiu: tags.append('双休'); score += 1.8
    if has_no_ot: tags.append('不加班（招聘页标注）'); score += 2.2
    if has_ot_pay:
        tags.append('有加班补助/加班费'); score -= 0.3
        notes.append('福利含“加班补助/节假日加班费”，可能有一定加班，需问清频率与调休。')
    # high intensity known
    is_high=name_match(comp, HIGH_INTENSITY)
    if is_high:
        tags.append('高强度需重点核实')
        notes.append('知名大厂/平台，业务节奏与加班强度因团队差异大；面试务必问清作息、周末上线频率与调休。')
        score -= 0.8
    if is_foreign_consulting:
        notes.append('外企咨询/服务型项目制，可能有项目期加班；确认项目周期、出差与调休。')
        score -= 1.2
    if is_foreign_product and not (has_five or has_shuangxiu or has_no_ot):
        notes.append('外企，劳动合规通常较规范；团队加班强度仍需面试确认。')
    if not welfare and not is_foreign_product and not is_foreign_consulting:
        notes.append('招聘列表未标注五险一金/双休等福利，需在沟通时确认（是否六险一金、双休、加班频率）。')
    elif welfare and not (has_five or has_six):
        notes.append('招聘页福利标签未列五险一金，需确认。')
    if has_five and not has_six and not has_shuangxiu:
        notes.append('五险一金已列；是否双休/加班强度未注明，需确认。')
    if has_six and not has_shuangxiu:
        notes.append('六险一金已列；是否双休/加班强度仍需确认。')
    # grade
    if score >= 2.4: grade='A-优先'
    elif score >= 1.0: grade='B-较好'
    else: grade='C-待核实'
    # priority adjustment for unknown small company
    return {'tags':tags,'notes':notes,'score':round(score,2),'grade':grade,'anonymous':anon}

def evaluate(job):
    """full evaluation; returns enriched dict or (None, reason)"""
    r,why=is_suitable(job)
    if not r: return None,why
    t=r['title']; tl=t.lower(); cat=r['category']
    welfare=list(r.get('welfare') or [])
    # extra tags from job listing
    skills=r.get('skills') or []
    if skills: r['skills']=skills[:8]
    prof=company_profile(r['company'], r.get('stage',''), r.get('scale',''), welfare, r.get('industry',''))
    if prof['anonymous']:
        # 平台隐藏雇主名称时统一写“企业未公开”；不写“某国内/某知名公司”等模糊代称。
        # 如后续能从详情页拿到招聘方/猎头完整名称，应写入 company 并标注“（猎头/代招）”。
        r['company_raw']=r.get('company') or ''
        r['company']='企业未公开'
        prof['notes']=[n for n in prof['notes'] if '某' not in n]
        prof['notes'].append('平台隐藏企业名称；投递前先确认实际雇主、合同签约方与是否驻场')
    r['company_tags']=prof['tags']; r['health_notes']=prof['notes']; r['health_score']=prof['score']; r['health_grade']=prof['grade']; r['anonymous']=prof['anonymous']
    r['degree_route'], r['degree_route_detail'], r['degree_req'] = degree_route(r)
    skl = ' '.join(str(x) for x in (r.get('skills') or []))
    if any(k in skl for k in ['兼职','可远程','远程办公','居家']) or any(k in (r.get('location') or '') for k in ['远程']):
        r['health_notes'].append('岗位标签含“兼职/远程”等信息，需核实是否全职劳动合同、社保主体与工作地点')
    # fit score
    s=0
    if cat=='FDE-AI应用交付':
        if re.search(r'(^|[^a-z])fde([^a-z]|$)|前沿部署|前置部署|前线部署',tl): s+=14
        elif re.search(r'(ai交付|ai应用交付|大模型交付|ai落地|ai实施)',tl): s+=12
        else: s+=9
    elif cat=='AI解决方案-售前':
        if re.search(r'(ai|人工智能|大模型|智能体)',tl) and re.search(r'(解决方案|售前|方案|架构师|顾问)',tl): s+=12
        else: s+=8
    elif cat=='DevRel-技术布道':
        if re.search(r'(布道|开发者关系|devrel|开发者生态|技术市场|开发者社区|开源社区|开发者运营|技术社区)',tl): s+=13
        else: s+=8
    elif cat=='信创与云解决方案':
        s+=7
        if re.search(r'(信创|国产化|麒麟|统信|鲲鹏|飞腾)',tl): s+=4
        if re.search(r'(ai|人工智能|大模型|智能体)',tl): s+=2
    elif cat=='大模型应用开发':
        s+=8
        if re.search(r'(agent|智能体|rag|知识库|大模型应用|ai应用)',tl): s+=3
    elif cat=='嵌入式Linux-虚拟化':
        s+=8
        if re.search(r'(嵌入式linux|linux.*(开发|系统|驱动|内核)|虚拟化|kvm|proxmox|esxi|bsp)',tl): s+=3
    # company/fame bonus
    s += max(0,prof['score'])*1.5
    # salary
    if r['salary_status']=='达标': s+=3
    else: s+=1
    if r['salary_min']>=25: s+=2
    # exp
    if r['exp'] in ('1-3年','3-5年','经验不限','3年以上','1年以上','2年以上'): s+=1.5
    elif re.search(r'(\d+-\d+年|\d+年以上)',r['exp'] or ''):
        # wide ranges like 2-9年 / 3-10年
        nums=[int(x) for x in re.findall(r'\d+',r['exp'])]
        if nums and max(nums)>=8: s-=1.5
        elif nums and min(nums)>=5: s-=1.0
    # senior title
    if re.search(r'(高级|资深|专家|架构师|总监|负责人|经理|leader|lead)',tl): s-=1.0
    if re.search(r'(初级|junior|助理|专员|1-3年)',tl) and r['salary_min']<18: s-=1.0
    # city priority slight
    s += {'上海':1.2,'杭州':1.0,'深圳':1.0,'北京':0.8,'西安':0.4}.get(r['city'],0)
    if any(x in r['company_tags'] for x in ['行业龙头/知名','外企']):
        r['fame']='高（行业龙头/外企/知名）'
    elif any(x in r['company_tags'] for x in ['上市公司','大型企业']):
        r['fame']='中（上市/大型企业）'
    else:
        r['fame']='待核实'
    r['fit_score']=round(s,2)
    r['fit_grade']='S' if s>=33 else ('A' if s>=25 else ('B' if s>=17 else 'C'))
    # recommendation grading for delivery priority
    rg, rs, rflags = recommend(r)
    r['recommend_grade']=rg; r['recommend_score']=rs; r['recommend_flags']=rflags
    return r,None

OTHER_CITIES=['武汉','成都','广州','南京','苏州','天津','重庆','青岛','长沙','郑州','合肥','厦门','济南','大连','沈阳','福州','珠海','东莞','佛山','宁波','无锡']

def recommend(job):
    """基于匹配度/方向优先级/名气健康/薪资/风险，给出投递优先级 S/A/B/C。"""
    pf=job.get('source','')
    cat=job.get('category','')
    s=float(job.get('fit_score') or 0)
    s += {'FDE-AI应用交付':4.0,'AI解决方案-售前':2.5,'DevRel-技术布道':1.5,'信创与云解决方案':2.0,'大模型应用开发':0.5,'嵌入式Linux-虚拟化':-1.0}.get(cat,0)
    hg=job.get('health_grade','')
    s += {'A-优先':1.5,'B-较好':0.5,'C-待核实':-0.5}.get(hg,0)
    fame=job.get('fame','') or ''
    s += 0.5 if fame.startswith('高') else (0.2 if fame.startswith('中') else 0)
    if pf=='LinkedIn' and hg=='A-优先' and fame.startswith('高'):
        s += 4.0  # 外企 A 健康但平台不展示薪资，补回部分分差
    flags=[]
    cap=None
    if job.get('anonymous'):
        s -= 4; cap='C-备选/需核实'
        flags.append('企业未公开，先确认公司主体/合同方/是否驻场')
    if job.get('degree_route')=='需内推冲刺':
        s -= 2; cap='B-可投'
        flags.append('需内推冲刺（院校限制）')
    if (job.get('salary_status') or '').startswith('未公开'):
        s -= 0.3
        flags.append('薪资未公开，确认能否达到城市底线')
    skl=' '.join(str(x) for x in (job.get('skills') or []))
    if any(k in skl for k in ['兼职','可远程','远程办公','居家']):
        s -= 2; cap='B-可投'
        flags.append('岗位标签含兼职/远程，确认是否全职劳动合同、社保主体与工作地点')
    if any('高强度' in t for t in (job.get('company_tags') or [])):
        s -= 0.2
        flags.append('大厂/高强度，面试问清作息与调休')
    title=job.get('title','') or ''
    city=job.get('city','') or ''
    for c in OTHER_CITIES:
        if c in title and c != city:
            flags.append(f'标题含「{c}」，地点显示{city}，投递前确认')
            break
    if re.search(r'(资深|高级|专家|架构师)', title):
        flags.append('标题偏资深/架构师，确认年限与职级要求')
    if re.search(r'PM/BA|日语', title):
        flags.append('标题含 PM/BA 或语言要求，确认岗位职责与语言门槛')
    if cat=='嵌入式Linux-虚拟化':
        flags.append('保底方向（嵌入式/虚拟化）')
    if cat=='DevRel-技术布道':
        flags.append('副投方向（DevRel/开发者生态）')
    s=round(s,2)
    notable = fame.startswith('高') or fame.startswith('中') or hg=='A-优先'
    if cap:
        grade=cap
    elif s>=25.0 and hg in ('A-优先','B-较好') and job.get('degree_route')=='直接投' and not job.get('anonymous') and notable:
        grade='S-优先投递'
    elif s>=21.0 and (notable or (hg=='B-较好' and s>=25.0)):
        grade='A-重点推荐'
    elif s>=15.0:
        grade='B-可投'
    else:
        grade='C-备选/需核实'
    return grade, s, flags
