# -*- coding: utf-8 -*-
"""按 perf_spids.json（显示名 → 立绘ID）从 PRTS Data_Char 下载演出立绘，
转 webp 存到 明日方舟剧情全集/images/npc2/，并输出 images/npc2_map.json（显示名 → 相对路径）。"""
import json, os, sys, io, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf-8')

ROOT = '明日方舟剧情全集'
OUTDIR = os.path.join(ROOT, 'images', 'npc2')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
      'Accept-Language': 'zh-CN,zh;q=0.9'}

spids = json.load(open('perf_spids.json', encoding='utf-8'))
dcsv = open('_demo/Widget_Data_Char.txt', encoding='utf-8').read()
url_of = {}
for ln in dcsv.split('\n'):
    if ',' in ln and ln.startswith(('avg', 'char', 'test')):
        k, _, v = ln.strip().partition(',')
        if v.startswith('https://'):
            url_of[k] = v

os.makedirs(OUTDIR, exist_ok=True)
map_path = os.path.join(ROOT, 'images', 'npc2_map.json')
npc2 = {}
if os.path.exists(map_path):
    npc2 = json.load(open(map_path, encoding='utf-8'))


def fname(spid):
    return spid.replace('#', '-h').replace('$', '-s').replace('/', '_') + '.webp'


from PIL import Image


def fetch_one(job):
    name, spid = job
    fn = fname(spid)
    outp = os.path.join(OUTDIR, fn)
    if os.path.exists(outp) and os.path.getsize(outp) > 0:
        return name, 'npc2/' + fn, 'cached'
    def resolve(sid):
        for c in (sid, sid.replace('#', '-'), sid.split('#')[0], sid.split('#')[0].replace('#', '-')):
            if c in url_of:
                return url_of[c]
        base = sid.split('#')[0]
        for k, u in url_of.items():
            if k.split('#')[0] == base:
                return u
        return None

    url = resolve(spid)
    if not url:
        return name, None, 'no-url:' + spid
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            data = urllib.request.urlopen(req, timeout=40).read()
            im = Image.open(io.BytesIO(data)).convert('RGBA')
            if im.height > 800:
                im = im.resize((max(1, round(im.width * 800 / im.height)), 800), Image.LANCZOS)
            im.save(outp, 'WEBP', quality=80, method=4)
            return name, 'npc2/' + fn, 'ok'
        except Exception as e:
            if attempt == 2:
                return name, None, 'fail:' + str(e)[:60]
    return name, None, 'fail'


jobs = []
seen = set()
for name, spid in spids.items():
    if name == '？？？' or not spid:
        continue
    if spid not in seen:
        seen.add(spid)
    jobs.append((name, spid))

print('待处理名', len(jobs), '唯一立绘ID', len(seen), flush=True)
results = []
with ThreadPoolExecutor(max_workers=6) as ex:
    for i, res in enumerate(ex.map(fetch_one, jobs)):
        results.append(res)
        if (i + 1) % 200 == 0:
            print(f'  {i+1}/{len(jobs)}', flush=True)

ok = fail = cached = 0
for name, path, stt in results:
    if path:
        npc2[name] = path
        if stt == 'cached':
            cached += 1
        else:
            ok += 1
    else:
        fail += 1
json.dump(npc2, open(map_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# spid → 文件路径（渲染按官方立绘 ID 走，杜绝同名不同人串图）
spid2 = {}
for spid in seen:
    fp = os.path.join(OUTDIR, fname(spid))
    if os.path.exists(fp) and os.path.getsize(fp) > 0:
        spid2[spid] = 'npc2/' + fname(spid)
json.dump(spid2, open(os.path.join(ROOT, 'images', 'npc2_spid_map.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
print('下载', ok, '缓存', cached, '失败', fail, '→ npc2_map.json 共', len(npc2), '名；spid 图', len(spid2), flush=True)
