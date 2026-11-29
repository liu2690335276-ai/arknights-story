# -*- coding: utf-8 -*-
"""解析 PRTS「泰拉年表」→ chrono.json
层级：纪元(era) → 世纪(century) → 年份(period) → 事件(event) → 剧情章节(leaves)
未在年表出现过的章节，按「同组最早被引用的位置」归位；整组都没出现过的进「时间未定」。
"""
import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
W = 'C:/Users/26903/Desktop/akni/'

D = json.load(open(W + 'final.json', encoding='utf-8'))
titles = {}
order = []
for gi, g in enumerate(D):
    for ci, it in enumerate(g['items']):
        titles[it['t']] = (g['g'], it['l'], gi, ci)
        order.append(it['t'])
gnames = [g['g'] for g in D]
GN = set(gnames)

wt = open(W + 'raw_泰拉年表.wiki', encoding='utf-8').read()


def split_top(s, sep='|'):
    out, cur, d1, d2, i = [], [], 0, 0, 0
    while i < len(s):
        if s.startswith('{{', i):
            d1 += 1; cur.append('{{'); i += 2; continue
        if s.startswith('}}', i):
            d1 = max(0, d1 - 1); cur.append('}}'); i += 2; continue
        if s.startswith('[[', i):
            d2 += 1; cur.append('[['); i += 2; continue
        if s.startswith(']]', i):
            d2 = max(0, d2 - 1); cur.append(']]'); i += 2; continue
        c = s[i]
        if c == sep and d1 == 0 and d2 == 0:
            out.append(''.join(cur)); cur = []; i += 1; continue
        cur.append(c); i += 1
    out.append(''.join(cur))
    return out


def strip_markup(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<br\s*/?>', '　', s, flags=re.I)
    s = s.replace("'''", '').replace("''", '')
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'\[\[([^\]|]+)\|([^\]]*)\]\]', r'\2', s)
    s = re.sub(r'\[\[([^\]|]+)\]\]', r'\1', s)
    s = re.sub(r'\{\{color\|[^|]*\|([^}]*)\}\}', r'\1', s)
    s = re.sub(r'\{\{popup\|[^}]*\}\}', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s.strip('　 ')


def norm(t):
    t = t.strip()
    if t in titles:
        return t
    if '_' in t:
        cand = t.replace('_', ' ')
        if cand in titles:
            return cand
    base = t.split('/')[0]
    if base in titles:
        return base
    if '_' in base:
        cand = base.replace('_', ' ')
        if cand in titles:
            return cand
    return None


def row_cells(block):
    cells, cur_kind, cur = [], None, []
    for line in block.split('\n'):
        m = re.match(r'^\s*([!|])(?![|}])(.*)$', line)
        if m:
            if cur_kind:
                cells.append((cur_kind, '\n'.join(cur)))
            cur_kind, cur = m.group(1), [m.group(2)]
        else:
            cur.append(line)
    if cur_kind:
        cells.append((cur_kind, '\n'.join(cur)))
    return cells


def label_text(cell):
    parts = split_top(cell, '|')
    txt = '|'.join(parts[1:]) if len(parts) > 1 else cell
    txt = re.sub(r'rowspan\s*=\s*"?\d+"?', '', txt)
    txt = re.sub(r'colspan\s*=\s*"?\d+"?', '', txt)
    txt = re.sub(r'style\s*=\s*"[^"]*"', '', txt)
    return strip_markup(txt)


tree = []
h2 = None
skip = False
lines = wt.split('\n')
i = 0
seq = 0
while i < len(lines):
    ln = lines[i]
    m = re.match(r'^(==+)\s*(.*?)\s*\1\s*$', ln)
    if m:
        lvl, name = len(m.group(1)), strip_markup(m.group(2))
        if lvl == 2:
            h2 = name
            skip = name in ('注释与链接', '出处编辑格式')
            if not skip:
                tree.append({'n': name, 'ch': []})
        elif not skip and lvl == 3:
            tree[-1]['ch'].append({'n': name, 'pd': []})
        elif not skip and lvl == 4:
            if not tree[-1]['ch']:
                tree[-1]['ch'].append({'n': '', 'pd': []})
            tree[-1]['ch'][-1]['pd'].append({'n': name, 'ev': []})
        i += 1
        continue
    if skip or not ln.startswith('{|'):
        i += 1
        continue

    j = i + 1
    body = []
    while j < len(lines) and not lines[j].startswith('|}'):
        body.append(lines[j])
        j += 1
    i = j + 1
    if not tree:
        continue
    era = tree[-1]
    if not era['ch']:
        era['ch'].append({'n': '', 'pd': [{'n': '', 'ev': []}]})
    cent = era['ch'][-1]
    if not cent['pd']:
        cent['pd'].append({'n': '', 'ev': []})
    per = cent['pd'][-1]

    rows = re.split(r'\n\|-+\s*(?:\n|$)', '\n' + '\n'.join(body))
    yearlab = ''
    for block in rows:
        if not block.strip():
            continue
        cells = row_cells(block)
        if not cells:
            continue
        lab = ''
        kind, text = cells[0]
        if kind == '!':
            lab = label_text(text)
            content = cells[1][1] if len(cells) > 1 else ''
        else:
            content = text
        if not content.strip():
            continue
        body_txt = content
        fm = re.search(r'\{\{\s*(?:并行折叠框|折叠框)\s*\|', content)
        if fm:
            body_txt = split_top(content[fm.end():], '|')[0]
        ev_text = strip_markup(body_txt)
        if not ev_text:
            continue
        if lab.endswith('年') or re.match(r'^\d{3,4}', lab):
            yearlab = lab
            tlab = ''
        else:
            tlab = lab
        srcs = []
        for a, frag, b in re.findall(r'\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]*))?\]\]', content):
            a = a.strip()
            frag = (frag or '').strip()
            disp = (b or '').strip()
            n = norm(a)
            if n:
                srcs.append(['c', n, disp])
            elif a in GN:
                srcs.append(['g', a, disp])
            elif frag in GN:
                srcs.append(['g', frag, disp])
            elif a == '剧情一览' and disp:
                hits = [g for g in gnames if g and g in disp]
                if hits:
                    for h in hits:
                        srcs.append(['g', h, disp])
                else:
                    srcs.append(['e', a, disp])
            else:
                srcs.append(['e', a, disp])
        if srcs or ev_text:
            seq += 1
            per['ev'].append({'t': tlab, 'x': ev_text, 's': srcs, 'k': seq})

# ---- 章节归位 ----
anchor = {}          # 组名 → (k, dst)
ev_by_k = {}
for era in tree:
    for c in era['ch']:
        for p in c['pd']:
            for e in p['ev']:
                ev_by_k[e['k']] = e
                for s in e['s']:
                    if s[0] == 'c':
                        grp = titles[s[1]][0]
                        if grp not in anchor:
                            anchor[grp] = e['k']
                    elif s[0] == 'g' and s[1] not in anchor:
                        anchor[s[1]] = e['k']

placed = set()
for era in tree:
    for c in era['ch']:
        for p in c['pd']:
            for e in p['ev']:
                e['l'] = []
                for s in e['s']:
                    if s[0] == 'c' and s[1] not in placed:
                        placed.add(s[1])
                        e['l'].append([s[1], s[2]])

# 同组未定位的章节 → 该组锚点事件
for g in D:
    for it in g['items']:
        if it['t'] in placed:
            continue
        k = anchor.get(g['g'])
        if k is None:
            continue
        placed.add(it['t'])
        ev_by_k[k]['l'].append([it['t'], it['l']])

# 整组都没出现的 → 时间未定
misc = []
for g in D:
    rest = [[it['t'], it['l']] for it in g['items'] if it['t'] not in placed]
    if rest:
        misc.append({'n': g['g'], 'ty': g['ty'], 'l': rest})
if misc:
    tree.append({'n': '时间未定', 'ch': [{'n': '未出现在泰拉年表中的剧情', 'pd': [
        {'n': '', 'ev': [{'t': '', 'x': m['n'], 's': [], 'k': 0, 'l': m['l'], 'grp': m['ty']} for m in misc]}]}]})

for era in tree:
    for c in era['ch']:
        for p in c['pd']:
            for e in p['ev']:
                e['s'] = [s for s in e['s'] if s[0] != 'c']
                if not e['l'] and not e['s']:
                    pass

ev_total = sum(len(p['ev']) for era in tree for c in era['ch'] for p in c['pd'])
json.dump({'tree': tree, 'stats': {'events': ev_total, 'chapters': len(titles), 'placed': len(placed)}},
          open(W + 'chrono.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('events', ev_total, 'chapters', len(titles), 'placed', len(placed),
      'misc groups', len(misc), 'size', len(json.dumps({'tree': tree}, ensure_ascii=False)) // 1024, 'KB')
for era in tree:
    n_ch = sum(len(p['ev']) for c in era['ch'] for p in c['pd'])
    print(' era', era['n'], 'centuries', len(era['ch']), 'events', n_ch)
