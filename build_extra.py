import json, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')

TAG = re.compile(r'<(?:/)?(?:i|b|br|span|font|ruby|rt|center|div|p|big|small)[^>]*>?', re.I)
LINK = re.compile(r'\[\[([^\]\|]+)\|([^\]]+)\]\]')
LINK2 = re.compile(r'\[\[([^\]]+)\]\]')
RUBY = re.compile(r'\{\{ruby\|([^|{}]*)\|([^|{}]*)\}\}')
TPL = re.compile(r'\{\{[^{}]*\}\}')
COLOR = re.compile(r'\{\{color\|(#[0-9A-Fa-f]{3,8})\|([^{}]*)\}\}')


def clean(s):
    s = s.replace('<br/>', ' ').replace('<br>', ' ')
    s = re.sub(r'<color=(#[0-9A-Fa-f]{3,8})>', lambda m: '\x01' + m.group(1) + '\x02', s)
    s = s.replace('</color>', '\x03')
    s = TAG.sub('', s)
    s = RUBY.sub(lambda m: m.group(1), s)
    s = COLOR.sub(lambda m: '\x01' + m.group(1) + '\x02' + m.group(2) + '\x03', s)
    s = LINK.sub(lambda m: m.group(2), s)
    s = LINK2.sub(lambda m: m.group(1), s)
    s = TPL.sub('', s)
    s = s.replace("'''", '').replace("''", '').replace('&nbsp;', ' ')
    s = (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))
    s = s.replace('\x01', '<span style="color:').replace('\x02', '">').replace('\x03', '</span>')
    return s.strip()


def fields(wt, keys):
    """取模板内 |key=value"""
    out = {}
    if not wt.startswith('\n'):
        wt = '\n' + wt
    for k in keys:
        m = re.search(r'\n[ \t]*\|?[ \t]*' + re.escape(k) + r'[ \t]*=[ \t]*([^\n]*)', wt)
        if m:
            out[k] = m.group(1).strip()
    return out


# ---------------- 密录 ----------------
RE_NAME = re.compile(r'^\[\s*name\s*=\s*"([^"]*)"\s*\]\s*(.*)$', re.S)
RE_SLOT = re.compile(r'^\[\s*(?:charslot|Character|character)\b([^\]]*)\]', re.S)
RE_IMG = re.compile(r'^\[\s*Image\s*\(\s*image\s*=\s*"([^"]*)"', re.I)
RE_BG = re.compile(r'^\[\s*Background\s*\(\s*image\s*=\s*"([^"]*)"', re.I)
RE_DEC = re.compile(r'^\[\s*Decision\b([^\]]*)\]', re.S)
RE_OPT = re.compile(r'options\s*=\s*"([^"]*)"')
RE_HDR = re.compile(r'^\[\s*(?:HEADER|Header)\b[^\]]*\]\s*(.*)$')
RE_SLOTNAME = re.compile(r'name\s*=\s*"([^"]*)"')


def body_of(wt):
    i = wt.find('|文本数据=')
    if i < 0:
        return ''
    b = wt[i + len('|文本数据='):]
    j = b.find('{{剧情导航}}')
    if j >= 0:
        b = b[:j]
    b = b.rstrip()
    b = re.sub(r'\}\}\s*$', '', b)
    return b


def parse(wt):
    out, spk = [], collections.Counter()
    for raw in body_of(wt).split('\n'):
        s = raw.strip()
        if not s:
            continue
        if s[0] == '[':
            m = RE_NAME.match(s)
            if m:
                name, txt = clean(m.group(1)), clean(m.group(2))
                if name:
                    spk[name] += 1
                out.append(['s', name, txt])
                continue
            if RE_SLOT.match(s):
                continue
            m = RE_BG.match(s)
            if m:
                out.append(['bg', m.group(1)])
                continue
            m = RE_IMG.match(s)
            if m:
                if m.group(1):
                    out.append(['cg', m.group(1)])
                continue
            m = RE_DEC.match(s)
            if m:
                q = RE_OPT.search(m.group(1))
                if q:
                    opts = [clean(x) for x in q.group(1).split(';') if x.strip()]
                    if opts:
                        out.append(['c', opts])
                continue
            m = RE_HDR.match(s)
            if m and clean(m.group(1)):
                out.append(['h', clean(m.group(1))])
                continue
            continue
        out.append(['n', clean(s)])
    res = []
    for b in out:
        if b[0] == 'bg' and not b[1]:
            continue
        if b[0] == 'bg' and res and res[-1][0] == 'bg' and res[-1][1] == b[1]:
            continue
        if b[0] == 'cg' and res and res[-1][0] == 'cg' and res[-1][1] == b[1]:
            continue
        if b[0] in 'sn' and not b[-1]:
            continue
        res.append(b)
    return res, spk


memory = json.load(open('memory.json', encoding='utf-8'))
groups = collections.OrderedDict()
for t in sorted(memory):
    parts = t.split('/')
    if len(parts) < 3 or parts[1] != '干员密录':
        continue
    op = parts[0]
    label = '密录 ' + '/'.join(parts[2:])
    blocks, spk = parse(memory[t])
    if not blocks:
        continue
    wc = sum(len(b[2] if b[0] == 's' else b[1]) for b in blocks if b[0] in 'sn')
    groups.setdefault(op, []).append({'t': t, 'l': label, 'wc': wc,
                                      'spk': [[k, v] for k, v in spk.most_common()], 'b': blocks})
mem_out = [{'g': k, 'items': v} for k, v in groups.items()]
json.dump(mem_out, open('memory_final.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('密录 groups', len(mem_out), 'items', sum(len(g['items']) for g in mem_out),
      'chars', sum(i['wc'] for g in mem_out for i in g['items']))

# ---------------- 敌人 ----------------
enemies = json.load(open('enemies.json', encoding='utf-8'))
en_out = []
for page, wt in enemies.items():
    info = fields(wt, ['id', '名称', 'index', '地位级别', '描述', '伤害类型', '攻击方式', '行动方式', '种类', '登场活动'])
    levels = []
    for m in re.finditer(r'==\s*(级别[^=]*)\s*==\s*\n\{\{敌人信息/levelcontent(.*?)\n\}\}', wt, re.S):
        lv = fields(m.group(2), ['最大生命值', '攻击力', '防御力', '法术抗性', '移动速度', '重量等级',
                                      '攻击间隔', '攻击速度', '数量', '描述', '地位', '种类'])
        levels.append({'name': m.group(1).strip(), 'hp': lv.get('最大生命值', ''), 'atk': lv.get('攻击力', ''),
                       'def': lv.get('防御力', ''), 'res': lv.get('法术抗性', ''), 'spd': lv.get('移动速度', ''),
                       'wt': lv.get('重量等级', ''), 'itv': lv.get('攻击间隔', ''), 'desc': clean(lv.get('描述', '')),
                       'cat': lv.get('种类', ''), 'rank': lv.get('地位', '')})
    if not levels:
        continue
    cat = info.get('种类', '') or levels[0].get('cat', '')
    rank = info.get('地位级别', '') or levels[0].get('rank', '')
    en_out.append({'p': page, 'n': clean(info.get('名称', page)), 'idx': info.get('index', ''),
                   'rank': rank, 'cat': cat,
                   'dmg': info.get('伤害类型', ''), 'atk': info.get('攻击方式', ''),
                   'move': info.get('行动方式', ''), 'ev': info.get('登场活动', ''),
                   'desc': clean(info.get('描述', '')), 'lv': levels})
json.dump(en_out, open('enemies_final.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('敌人', len(en_out), 'cats', len(set(e['cat'] for e in en_out)),
      'levels', sum(len(e['lv']) for e in en_out))

# ---------------- 关卡 ----------------
stages = json.load(open('stages.json', encoding='utf-8'))
st_out = []
for page, wt in stages.items():
    m = re.search(r'\{\{普通关卡信息\s*\n(.*?)\n\}\}', wt, re.S)
    if not m:
        continue
    f = fields(m.group(1), ['关卡代号', '关卡名', '关卡id', '关卡类型', '关卡难度', '解锁条件',
                                  '推荐等级', '所属区域', '部署上限', '敌人数量', '地图大小', '关卡描述',
                                  '作战消耗', '演习消耗', '首次掉落', '常规掉落', '额外物资'])
    code = f.get('关卡代号', '')
    if not code:
        continue
    st_out.append({'p': page, 'code': code, 'name': f.get('关卡名', ''),
                   'type': f.get('关卡类型', ''), 'region': f.get('所属区域', ''),
                   'rec': f.get('推荐等级', ''), 'cnt': f.get('敌人数量', ''),
                   'cost': f.get('作战消耗', ''), 'desc': clean(f.get('关卡描述', '')),
                   'drop1': clean(f.get('首次掉落', '')), 'drop2': clean(f.get('常规掉落', '')),
                   'hard': '突袭关卡信息' in wt,
                   'unlock': clean(f.get('解锁条件', ''))})
json.dump(st_out, open('stages_final.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('关卡', len(st_out), collections.Counter(s['type'] for s in st_out).most_common(8))

# ---------------- 活动 ----------------
acts = json.load(open('activities.json', encoding='utf-8'))
act_out = []
for page, a in acts.items():
    act_out.append({'p': page, 'name': a['name'], 'short': a['short'] or a['name'], 'sub': a['sub'],
                    'type': a['type'], 'start': a['start'], 'end': a['end'], 'banner': a['banner'],
                    'hidden': a['hidden'], 'req': clean(a['req'])})
act_out.sort(key=lambda x: x['start'] or '', reverse=True)
json.dump(act_out, open('activities_final.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('活动', len(act_out))
