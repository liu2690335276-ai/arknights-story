import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('final.json', encoding='utf-8'))
S = json.load(open('group_summaries.json', encoding='utf-8'))
td = {'主线': '主线', '支线': '支线', '剧情': '剧情'}


def safe(n):
    return re.sub(r'[\\/:*?"<>|\n\r\t]', '_', n).strip(' .') or 'x'


no_scene, no_gal, no_sum, no_cover = [], [], [], []
fb_s = fb_g = 0
for g in d:
    ty = td[g['ty']]
    gs = [x for x in d if x['ty'] == g['ty']]
    idx = gs.index(g) + 1
    p = '明日方舟剧情全集/%s/%02d_%s.html' % (ty, idx, safe(g['g']))
    h = open(p, encoding='utf-8').read()
    head = h.split('</header>')[0]
    if 'class="sum"' not in head:
        no_sum.append(g['g'])
    if 'class="portrait"' not in head:
        no_cover.append(g['g'])
    parts = h.split('<section class="ch" id="c')[1:]
    if len(parts) != len(g['items']):
        print('SECTION COUNT', g['g'], len(parts), len(g['items']))
    for it, sec in zip(g['items'], parts):
        if 'figure class="scene' not in sec:
            no_scene.append((g['g'], it['l']))
        if 'class="gallery"' not in sec:
            no_gal.append((g['g'], it['l']))
        fb_s += sec.count('class="fbnote">本章原文没有场景图')
        fb_g += sec.count('class="fbnote">本章原文没有对应立绘')
print('chapters', sum(len(x['items']) for x in d))
print('no scene', len(no_scene), no_scene[:10])
print('no gallery', len(no_gal), no_gal[:10])
print('no summary', len(no_sum), no_sum)
print('no cover', len(no_cover), no_cover)
print('fallback scenes', fb_s, 'fallback galleries', fb_g)
for fn in ('主线', '支线', '剧情'):
    h = open('明日方舟剧情全集/剧情/%s.html' % fn, encoding='utf-8').read()
    print('index', fn, 'sums', h.count('class="sum sm"'), 'groups', h.count('class="grp"'))
