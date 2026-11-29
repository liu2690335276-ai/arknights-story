import json, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
pages = json.load(open('pages.json', encoding='utf-8'))
opinfo = json.load(open('opinfo.json', encoding='utf-8'))
sprite_map = {}
for line in open('data_char.txt', encoding='utf-8'):
    line = line.strip()
    if ',' in line:
        k, v = line.split(',', 1)
        sprite_map[k.strip()] = v.strip()

key2op = {}
for name, rec in opinfo.items():
    m = re.match(r'char_(\d+)_(.+)$', rec['干员id'].lower())
    if m:
        key2op[m.group(1) + '_' + m.group(2)] = name

RE_SLOT = re.compile(r'^\[\s*(?:charslot|Character|character)\b([^\]]*)\]', re.S)
RE_NAME = re.compile(r'^\[name\s*=\s*"([^"]*)"\s*\]', re.S)
RE_Q = re.compile(r'name\s*=\s*"([^"]*)"')


def candidates(sid):
    out = []
    m = re.match(r'^(.*)#(\d+)(\$.*)?$', sid)
    if m:
        out.append('%s-%s%s' % (m.group(1), m.group(2), m.group(3) or ''))
        out.append(m.group(1) + (m.group(3) or ''))
        out.append(m.group(1))
    base = sid.split('#')[0]
    out += [base, base + '$1']
    return list(dict.fromkeys(out))


def resolve(sid):
    for c in candidates(sid):
        if c in sprite_map:
            return c
    return None


def op_of(key):
    if not key:
        return None
    m = re.search(r'(?:avgnew|avg|char)_(\d+)_([A-Za-z0-9]+)', key, re.I)
    if not m:
        return None
    return key2op.get(m.group(1) + '_' + m.group(2).lower())


chapter_ops = {}
chapter_npc = {}
npc_pair = collections.Counter()
for t, wt in pages.items():
    if not wt:
        continue
    cur = ''
    ops = collections.Counter()
    npcs = collections.Counter()
    for raw in wt.split('\n'):
        s = raw.strip()
        if not s or s[0] != '[':
            continue
        m = RE_SLOT.match(s)
        if m:
            q = RE_Q.search(m.group(1))
            cur = q.group(1) if q else ''
            key = resolve(cur) if cur else None
            op = op_of(key)
            if op:
                ops[op] += 1
            continue
        mn = RE_NAME.match(s)
        if mn and cur:
            sp = mn.group(1)
            npc_pair[(sp, cur)] += 1
            if op_of(resolve(cur)) != sp:
                npcs[sp] += 1
    chapter_ops[t] = dict(ops)
    chapter_npc[t] = dict(npcs)

ops_names = set(opinfo)
npc_lines = collections.Counter()
for (sp, slot), n in npc_pair.items():
    if sp not in ops_names:
        npc_lines[sp] += n
major_npc = [k for k, v in npc_lines.items() if v >= 150 and k not in ('？？？', '')]
print('major npc', len(major_npc), npc_lines.most_common(15))
npc_art = {}
for sp in major_npc:
    best, bn = None, 0
    for (s2, slot), n in npc_pair.items():
        if s2 == sp and n > bn:
            key = resolve(slot)
            if key:
                best, bn = key, n
    if best:
        npc_art[sp] = best
print('npc art resolvable', len(npc_art), '/', len(major_npc))
json.dump(chapter_ops, open('chapter_ops.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(chapter_npc, open('chapter_npc.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(npc_art, open('npc_art.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('npc sprite keys', len(set(npc_art.values())))
print('chapters with ops', sum(1 for v in chapter_ops.values() if v))
