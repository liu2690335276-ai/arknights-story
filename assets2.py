import json, hashlib, io, os, re, sys, time, concurrent.futures as cf
import urllib.request, urllib.parse
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'
ROOT = '明日方舟剧情全集/images'
os.makedirs(ROOT, exist_ok=True)
STAGE = sys.argv[1] if len(sys.argv) > 1 else 'all'


def api(params, tries=4):
    d = urllib.parse.urlencode(params).encode()
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API, data=d, headers=H), timeout=120))
        except Exception as e:
            print('  retry', i, e, flush=True)
            time.sleep(3)
    raise RuntimeError('api failed')


def name_of(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()[:10] + '.webp'


def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=90).read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 + i * 2)


def save_webp(raw, path, width, quality=72):
    im = Image.open(io.BytesIO(raw))
    if im.mode not in ('RGBA', 'RGB'):
        im = im.convert('RGBA')
    if im.width > width:
        h = max(1, round(im.height * width / im.width))
        im = im.resize((width, h), Image.LANCZOS)
    im.save(path, 'WEBP', quality=quality, method=4)
    return os.path.getsize(path)


def run_jobs(jobs, folder, width, q, label):
    """jobs: list of (key, url)"""
    os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    mapping, fails = {}, []
    t0 = time.time()
    total = [0]

    def work(item):
        key, url = item
        fn = name_of(key)
        path = os.path.join(ROOT, folder, fn)
        if not os.path.exists(path):
            try:
                raw = get(url)
                size = save_webp(raw, path, width, q)
            except Exception as e:
                return key, None, str(e)
        mapping[key] = fn
        total[0] += os.path.getsize(path)
        return key, fn, None

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for i, (key, fn, err) in enumerate(ex.map(work, jobs), 1):
            if err:
                fails.append((key, err))
            if i % 200 == 0:
                print('  %s %d/%d %.1fs' % (label, i, len(jobs), time.time() - t0), flush=True)
    print('%s done %d files, fails %d, %.1f MB, %.0fs' % (label, len(mapping), len(fails),
          total[0] / 1048576, time.time() - t0), flush=True)
    if fails:
        print('  fails sample', fails[:5], flush=True)
    return mapping


mp = {}
mpath = os.path.join(ROOT, 'map2.json')
if os.path.exists(mpath):
    mp = json.load(open(mpath, encoding='utf-8'))

# ---------- 立绘 ----------
if STAGE in ('all', 'portrait'):
    ops = json.load(open('operators.json', encoding='utf-8'))
    port = json.load(open('portraits.json', encoding='utf-8')) if os.path.exists('portraits.json') else {}
    jobs, missing = [], []
    if not port:
        for i in range(0, len(ops), 40):
            batch = ops[i:i + 40]
            r = api({'action': 'query', 'titles': '|'.join('文件:立绘 %s 1.png' % n for n in batch),
                     'prop': 'imageinfo', 'iiprop': 'url', 'iiurlwidth': '360',
                     'format': 'json', 'formatversion': '2'})
            for p in r['query']['pages']:
                ii = (p.get('imageinfo') or [{}])[0]
                port[p['title']] = {'thumb': ii.get('thumburl'), 'url': ii.get('url')}
            print('  imageinfo %d/%d' % (min(i + 40, len(ops)), len(ops)), flush=True)
        json.dump(port, open('portraits.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for n in ops:
        rec = port.get(n)
        if not rec:
            t = '文件:立绘 %s 1.png' % n
            rec = port.get(t) or port.get(t.replace(' ', '_'))
            if not rec:
                for k, v in port.items():
                    if k.replace(' ', '') == t.replace(' ', ''):
                        rec = v
                        break
        if rec and (rec.get('thumb') or rec.get('url')):
            jobs.append((n, rec.get('thumb') or rec.get('url')))
        else:
            missing.append(n)
    print('立绘 jobs', len(jobs), 'missing', len(missing), missing[:10], flush=True)
    mp['portrait'] = run_jobs(jobs, 'portrait', 360, 75, '立绘')

# ---------- NPC 立绘 ----------
if STAGE in ('all', 'npc'):
    npc_art = json.load(open('npc_art.json', encoding='utf-8'))
    sprite_map = {}
    for line in open('data_char.txt', encoding='utf-8'):
        line = line.strip()
        if ',' in line:
            k, v = line.split(',', 1)
            sprite_map[k.strip()] = v.strip()
    jobs = []
    for sp, key in npc_art.items():
        u = sprite_map.get(key)
        if not u:
            continue
        path = u.split('/')[-1]
        h1, h2 = u.split('/')[-3], u.split('/')[-2]
        jobs.append((sp, 'https://media.prts.wiki/thumb/%s/%s/%s/300px-%s' % (h1, h2, path, path)))
    print('npc jobs', len(jobs), flush=True)
    mp['npc'] = run_jobs(jobs, 'npc', 300, 70, 'NPC立绘')

# ---------- 敌人 ----------
if STAGE in ('all', 'enemy'):
    enemies = json.load(open('enemies.json', encoding='utf-8'))
    pat = []
    for page, wt in enemies.items():
        m = re.search(r'\[\[\s*(?:文件|File|Image)\s*:\s*([^|\]]+)', wt or '')
        if m and re.match(r'头像\s*敌人', m.group(1).strip()):
            pat.append((page, m.group(1).strip()))
        else:
            pat.append((page, '头像 敌人 %s.png' % page))
    print('enemy imgs', len(pat), flush=True)
    urls = {}
    for i in range(0, len(pat), 45):
        batch = pat[i:i + 45]
        r = api({'action': 'query', 'titles': '|'.join('文件:' + f for _, f in batch),
                 'prop': 'imageinfo', 'iiprop': 'url', 'iiurlwidth': '160',
                 'format': 'json', 'formatversion': '2'})
        byt = {}
        for p in r['query']['pages']:
            ii = (p.get('imageinfo') or [{}])[0]
            t = (ii.get('thumburl') or ii.get('url'))
            if t:
                byt[p['title'].replace('文件:', '').replace('File:', '').replace('Image:', '')] = t
        for page, f in batch:
            u = byt.get(f) or byt.get(f.replace('_', ' '))
            if u:
                urls[page] = u
        print('  enemy imageinfo %d/%d' % (min(i + 45, len(pat)), len(pat)), flush=True)
    jobs = [(p, u) for p, u in urls.items()]
    mp['enemy'] = run_jobs(jobs, 'enemy', 160, 76, '敌人')

# ---------- 活动横幅 ----------
if STAGE in ('all', 'banner') and os.path.exists('activities.json'):
    acts = json.load(open('activities.json', encoding='utf-8'))
    pat = [(k, v['banner']) for k, v in acts.items() if v.get('banner')]
    print('banner imgs', len(pat), flush=True)
    urls = {}
    for i in range(0, len(pat), 45):
        batch = pat[i:i + 45]
        r = api({'action': 'query', 'titles': '|'.join('文件:' + f for _, f in batch),
                 'prop': 'imageinfo', 'iiprop': 'url', 'iiurlwidth': '640',
                 'format': 'json', 'formatversion': '2'})
        byt = {}
        for p in r['query']['pages']:
            ii = (p.get('imageinfo') or [{}])[0]
            t = (ii.get('thumburl') or ii.get('url'))
            if t:
                byt[p['title'].replace('文件:', '')] = t
        for k, f in batch:
            u = byt.get(f) or byt.get(f.replace('_', ' '))
            if u:
                urls[k] = u
    mp['banner'] = run_jobs([(k, u) for k, u in urls.items()], 'banner', 640, 70, '活动横幅')

json.dump(mp, open(mpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('map2 saved', {k: len(v) for k, v in mp.items()})
