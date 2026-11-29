import json, os, io, re, sys, time, hashlib, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
ROOT = '明日方舟剧情全集/images'
API = 'https://prts.wiki/api.php'


def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=120).read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))


def thumb_url(url, width):
    parts = url.split('/')
    h1, h2, name = parts[-3], parts[-2], parts[-1]
    return 'https://media.prts.wiki/thumb/%s/%s/%s/%dpx-%s' % (h1, h2, name, width, name)


def name_of(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()[:10] + '.webp'


def save(raw, path, width, q, method=5):
    im = Image.open(io.BytesIO(raw))
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGBA')
    if im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    im.save(path, 'WEBP', quality=q, method=method)
    return os.path.getsize(path)


def run(jobs, folder, width, q, label):
    """jobs: [(key, [url candidates])]"""
    os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    t0 = time.time()
    total = [0]
    fails = []

    def work(item):
        key, urls = item
        path = os.path.join(ROOT, folder, name_of(key))
        last = None
        for u in urls:
            if not u:
                continue
            try:
                raw = get(u)
                total[0] += save(raw, path, width, q)
                return None
            except Exception as e:
                last = e
        return (key, repr(last)[:80])

    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, err in enumerate(ex.map(work, jobs), 1):
            if err:
                fails.append(err)
            if i % 200 == 0:
                print('  %s %d/%d %.0fs' % (label, i, len(jobs), time.time() - t0), flush=True)
    print('%s: %d ok / %d, %.1f MB, %.0fs' % (label, len(jobs) - len(fails), len(jobs),
                                               total[0] / 1048576, time.time() - t0), flush=True)
    if fails:
        print('  fail sample:', fails[:5], flush=True)


which = sys.argv[1] if len(sys.argv) > 1 else 'all'

if which in ('all', 'bg'):
    imgmap = {}
    for line in open('data_image.txt', encoding='utf-8'):
        line = line.strip()
        if ',' in line:
            k, v = line.split(',', 1)
            imgmap[k] = v.strip()
    bgids = json.load(open('bg_ids.json', encoding='utf-8'))
    jobs = [(bid, [imgmap['bg_' + bid.lower()], thumb_url(imgmap['bg_' + bid.lower()], 1024)])
            for bid in bgids]
    print('bg jobs', len(jobs), flush=True)
    run(jobs, 'bg', 1280, 80, 'bg')

if which in ('all', 'portrait'):
    port = json.load(open('portraits.json', encoding='utf-8'))
    ops = json.load(open('operators.json', encoding='utf-8'))
    jobs = []
    for n in ops:
        rec = port.get(n) or {}
        u = rec.get('url') or rec.get('thumb')
        if u:
            jobs.append((n, [u, thumb_url(u, 1024)]))
    print('portrait jobs', len(jobs), flush=True)
    run(jobs, 'portrait', 1024, 84, 'portrait')

if which in ('all', 'npc'):
    npc_art = json.load(open('npc_art.json', encoding='utf-8'))
    sprite = {}
    for line in open('data_char.txt', encoding='utf-8'):
        line = line.strip()
        if ',' in line:
            k, v = line.split(',', 1)
            sprite[k.strip()] = v.strip()
    jobs = []
    for name, key in npc_art.items():
        u = sprite.get(key)
        if not u:
            continue
        jobs.append((name, [thumb_url(u, 720), u]))
    print('npc jobs', len(jobs), flush=True)
    run(jobs, 'npc', 720, 80, 'npc')

if which in ('all', 'avatar'):
    av = json.load(open('avatars.json', encoding='utf-8'))
    jobs = [(n, [u]) for n, u in av.items()]
    print('avatar jobs', len(jobs), flush=True)
    run(jobs, 'avatar', 160, 82, 'avatar')

if which in ('all', 'hero'):
    port = json.load(open('portraits.json', encoding='utf-8'))
    mapping = json.load(open(ROOT + '/mapping.json', encoding='utf-8'))
    jobs = []
    for n in mapping.get('hero', {}):
        rec = port.get(n) or {}
        u = rec.get('url') or rec.get('thumb')
        if u:
            jobs.append((n, [u, thumb_url(u, 720)]))
    print('hero jobs', len(jobs), flush=True)
    run(jobs, 'hero', 720, 80, 'hero')

for d in ('bg', 'portrait', 'npc', 'avatar', 'hero'):
    p = os.path.join(ROOT, d)
    fs = os.listdir(p) if os.path.isdir(p) else []
    s = sum(os.path.getsize(os.path.join(p, f)) for f in fs)
    print('%-9s %5d files %7.1f MB' % (d, len(fs), s / 1048576))
