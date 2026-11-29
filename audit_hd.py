# -*- coding: utf-8 -*-
"""核对：1) 图片是否都是高清（bg 1280 / portrait 1024）；2) 每篇剧情是否有干员立绘 + 场景图。"""
import json, os, re, sys
from collections import Counter
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT = '明日方舟剧情全集'
IMG = ROOT + '/images'
MAP = json.load(open(IMG + '/mapping.json', encoding='utf-8'))
MAP2 = json.load(open(IMG + '/map2.json', encoding='utf-8'))


def stat(folder, key):
    files = sorted(set(key.values()))
    wc, miss, small = Counter(), [], []
    for fn in files:
        p = os.path.join(IMG, folder, fn)
        if not os.path.exists(p):
            miss.append(fn)
            continue
        with Image.open(p) as im:
            wc[im.width] += 1
            if im.width < 1000:
                small.append((fn, im.width, im.height))
    print('[%s] %d 个引用 / %d 个文件；宽度分布 %s；缺文件 %d；<1000px %d'
          % (folder, len(files), len(set(key.values())), dict(sorted(wc.items())), len(miss), len(small)))
    if small[:5]:
        print('   小图样例:', small[:5])
    return small, miss


print('=== 图片分辨率 ===')
stat('bg', MAP['bg'])
stat('portrait', MAP2['portrait'])
stat('npc', MAP2['npc'])
stat('hero', MAP['hero'])
stat('avatar', MAP['avatar'])

print('\n=== 章节页覆盖 ===')
sec_re = re.compile(r'<section class="ch" id="c(\d+)">(.*?)</section>', re.S)
tot = has_p = has_bg = both = 0
no_p, no_bg = [], []
for d in ('主线', '支线', '剧情'):
    for fn in sorted(os.listdir(os.path.join(ROOT, d))):
        if not fn.endswith('.html'):
            continue
        for m in sec_re.finditer(open(os.path.join(ROOT, d, fn), encoding='utf-8').read()):
            tot += 1
            body = m.group(2)
            p = 'images/portrait/' in body or 'images/npc/' in body
            b = 'images/bg/' in body
            has_p += p
            has_bg += b
            both += (p and b)
            if not p:
                no_p.append('%s#c%s' % (fn, m.group(1)))
            if not b:
                no_bg.append('%s#c%s' % (fn, m.group(1)))
print('章节 %d；有立绘 %d；有场景 %d；两者都有 %d' % (tot, has_p, has_bg, both))
print('无立绘 %d: %s' % (len(no_p), no_p[:10]))
print('无场景 %d: %s' % (len(no_bg), no_bg[:10]))

print('\n=== 组页封面 ===')
nocover = []
for d in ('主线', '支线', '剧情'):
    for fn in sorted(os.listdir(os.path.join(ROOT, d))):
        if not fn.endswith('.html'):
            continue
        h = open(os.path.join(ROOT, d, fn), encoding='utf-8').read()
        if 'class="portrait"' not in h:
            nocover.append(d + '/' + fn)
print('无封面组页 %d: %s' % (len(nocover), nocover))
