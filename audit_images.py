import json, re, os, sys
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('final.json', encoding='utf-8'))
td = {'主线': '主线', '支线': '支线', '剧情': '剧情'}


def safe(n):
    return re.sub(r'[\\/:*?"<>|\n\r\t]', '_', n).strip(' .') or 'x'


refs = {}
avatar_hits = []
for g in d:
    ty = td[g['ty']]
    gs = [x for x in d if x['ty'] == g['ty']]
    idx = gs.index(g) + 1
    p = '明日方舟剧情全集/%s/%02d_%s.html' % (ty, idx, safe(g['g']))
    h = open(p, encoding='utf-8').read()
    for m in re.finditer(r'<img[^>]+src="([^"]*images/(bg|portrait|npc|avatar|hero)/([^"]+))"', h):
        src, folder, fn = m.group(1), m.group(2), m.group(3)
        refs.setdefault(folder, set()).add(fn)
    if 'images/avatar/' in h:
        avatar_hits.append((g['g'], h.count('images/avatar/')))

print('referenced files:', {k: len(v) for k, v in refs.items()})
print('groups with avatar imgs:', len(avatar_hits), avatar_hits[:10])
root = '明日方舟剧情全集/images'
for folder in ('bg', 'portrait', 'npc', 'hero', 'avatar'):
    files = sorted(refs.get(folder, []))
    small, sizes = [], []
    for fn in files:
        p = os.path.join(root, folder, fn)
        try:
            im = Image.open(p)
            w, h = im.size
        except Exception as e:
            print('ERR', folder, fn, e)
            continue
        sizes.append((w, h))
        threshold = {'bg': 1000, 'portrait': 900, 'npc': 700, 'hero': 700, 'avatar': 150}[folder]
        if w < threshold:
            small.append((fn, w, h))
    if sizes:
        print('%-9s refs=%4d min=%dx%d max=%dx%d below=%d %s' % (
            folder, len(sizes), min(x[0] for x in sizes), min(x[1] for x in sizes),
            max(x[0] for x in sizes), max(x[1] for x in sizes), len(small), small[:5]))
