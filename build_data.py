import json, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')

pages = json.load(open('pages.json', encoding='utf-8'))
groups = json.load(open('groups.json', encoding='utf-8'))
OPERATORS = set(json.load(open('operators.json', encoding='utf-8')))

RE_NAME = re.compile(r'^\[\s*name\s*=\s*"([^"]*)"\s*\]\s*(.*)$', re.S)
RE_NAME2 = re.compile(r'^\[\s*name\s*=\s*([^\]"][^\]]*?)\s*\]\s*(.*)$', re.S)
RE_SLOT = re.compile(r'^\[\s*(?:charslot|Character|character)\b([^\]]*)\]', re.S)
RE_IMG = re.compile(r'^\[\s*Image\s*\(\s*image\s*=\s*"([^"]*)"', re.I)
RE_BG = re.compile(r'^\[\s*Background\s*\(\s*image\s*=\s*"([^"]*)"', re.I)
RE_DEC = re.compile(r'^\[\s*Decision\b([^\]]*)\]', re.S)
RE_OPT = re.compile(r'options\s*=\s*"([^"]*)"')
RE_HDR = re.compile(r'^\[\s*(?:HEADER|Header)\b[^\]]*\]\s*(.*)$')
RE_Q = re.compile(r'name\s*=\s*"([^"]*)"')

TAG = re.compile(r'<(?:/)?(?:i|b|br|span|font|ruby|rt|center|div|p|big|small)[^>]*>?', re.I)
LINK = re.compile(r'\[\[([^\]\|]+)\|([^\]]+)\]\]')
LINK2 = re.compile(r'\[\[([^\]]+)\]\]')
RUBY = re.compile(r'\{\{ruby\|([^|{}]*)\|([^|{}]*)\}\}')
TPL = re.compile(r'\{\{[^{}]*\}\}')


def clean(s):
    s = s.replace('<br/>', ' ').replace('<br>', ' ')
    # 玩家名占位符
    s = s.replace('{@nickname}', '博士').replace('{@Nickname}', '博士').replace('{@nbs}', '')
    # 颜色标签保留成 span
    s = re.sub(r'<color=(#[0-9A-Fa-f]{3,8})>', lambda m: '\x01' + m.group(1) + '\x02', s)
    s = s.replace('</color>', '\x03')
    s = TAG.sub('', s)
    s = RUBY.sub(lambda m: m.group(1), s)
    s = LINK.sub(lambda m: m.group(2), s)
    s = LINK2.sub(lambda m: m.group(1), s)
    s = TPL.sub('', s)
    s = s.replace("'''", '').replace("''", '').replace('&nbsp;', ' ')
    s = (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
          .replace('"', '&quot;'))
    s = s.replace('\x01', '<span style="color:').replace('\x02', '">').replace('\x03', '</span>')
    return s.strip()


def body_of(wt):
    i = wt.find('|文本数据=')
    if i < 0:
        return ''
    b = wt[i + len('|文本数据='):]
    j = b.find('{{剧情导航}}')
    if j >= 0:
        b = b[:j]
    return re.sub(r'\}\}\s*$', '', b.rstrip())


def parse(wt):
    """返回 (blocks, speaker_counter, bg_ids)"""
    out = []
    spk = collections.Counter()
    bgs = []
    sprite = ''
    for raw in body_of(wt).split('\n'):
        s = raw.strip()
        if not s:
            continue
        if s[0] == '[':
            m = RE_NAME.match(s) or RE_NAME2.match(s)
            if m:
                name = clean(m.group(1))
                txt = clean(m.group(2))
                if name:
                    spk[name] += 1
                out.append(['s', name, txt])
                continue
            m = RE_SLOT.match(s)
            if m:
                q = RE_Q.search(m.group(1))
                sprite = q.group(1) if q else ''
                continue
            m = RE_BG.match(s)
            if m:
                out.append(['bg', m.group(1)])
                bgs.append(m.group(1))
                continue
            m = RE_IMG.match(s)
            if m:
                v = m.group(1)
                if v:
                    out.append(['cg', v])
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
        # 「[name=""]台词」的旁白式发言，clean 后可能仍有内容
        out.append(['n', clean(s)])
    # 合并相邻的空背景块 / 重复的同一张 CG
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
    return res, spk, bgs


def md_meta(wt, key):
    m = re.search(r'\|%s=([^\n|]*)' % key, wt or '')
    return m.group(1).strip() if m else ''


def label_of(target):
    """由页面标题推出章节名，如 '15-17 “她”/END/SP1' -> '15-17 “她” 行动后 SP1'"""
    parts = target.split('/')
    first = parts[0]
    smap = {'BEG': ' 行动前', 'END': ' 行动后', 'ENTRY': ' 序曲'}
    if len(parts) == 1:
        return first
    if parts[-1] in ('BEG', 'END', 'ENTRY'):
        return first + smap[parts[-1]]
    if parts[-1] == 'NBT':
        return first
    if len(parts) >= 3:
        return first + smap.get(parts[1], ' ' + parts[1]) + ' ' + '/'.join(parts[2:])
    return first + ' ' + parts[-1]


def main():
    seen = set()
    out = []
    order = {'主线': 0, '支线': 1, '剧情': 2}
    # 1) 表格里的分组（保持官方顺序）
    glist = []
    for g in groups:
        glist.append({'g': g['name'], 'ty': g['type'], 'items': [
            {'t': it['target'], 'l': it['label']} for it in g['items']]})
        seen.update(it['target'] for it in g['items'])
    # 2) 表格之外的页面（集成战略/生息演算/特殊节点），按页面自带的 剧情分组 归档
    extras = collections.defaultdict(list)
    for t in sorted(set(pages) - seen):
        wt = pages[t]
        if not wt:
            continue
        gp = md_meta(wt, '剧情分组') or '其他剧情'
        if gp in ('剧情', '其他剧情'):
            gp = '特殊剧情 · 隐藏段落与序曲'
        ty = md_meta(wt, '剧情类型') or '剧情'
        extras[(ty, gp)].append({'t': t, 'l': label_of(t)})
    byname = {g['g']: g for g in glist}
    for (ty, gp), items in extras.items():
        if gp in byname:
            have = {i['t'] for i in byname[gp]['items']}
            byname[gp]['items'] += [i for i in items if i['t'] not in have]
        else:
            g = {'g': gp, 'ty': ty, 'items': items}
            glist.append(g)
            byname[gp] = g
    # 3) 解析正文
    for g in glist:
        items = []
        for it in g['items']:
            wt = pages.get(it['t'])
            if not wt:
                continue
            blocks, spk, bgs = parse(wt)
            if not blocks:
                continue
            wc = sum(len(b[2] if b[0] == 's' else b[1]) for b in blocks if b[0] in 'sn')
            items.append({'t': it['t'], 'l': it['l'], 'wc': wc,
                          'spk': [[k, v] for k, v in spk.most_common()],
                          'b': blocks})
        if items:
            out.append({'g': g['g'], 'ty': g['ty'], 'items': items})
    out.sort(key=lambda g: order.get(g['ty'], 3))
    json.dump(out, open('final.json', 'w', encoding='utf-8'), ensure_ascii=False)

    np_ = sum(len(g['items']) for g in out)
    wc = sum(i['wc'] for g in out for i in g['items'])
    bgs = set()
    for g in out:
        for i in g['items']:
            for b in i['b']:
                if b[0] == 'bg':
                    bgs.add(b[1])
    print('groups', len(out), 'pages', np_, 'chars', wc, 'unique bg used', len(bgs))
    for ty in ('主线', '支线', '剧情'):
        gs = [g for g in out if g['ty'] == ty]
        print(ty, 'groups', len(gs), 'pages', sum(len(g['items']) for g in gs),
              'chars', sum(i['wc'] for g in gs for i in g['items']))
    json.dump(sorted(bgs), open('bg_ids.json', 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
