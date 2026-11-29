"""下载剧情 CG（[Image(image=..)]）→ 本地 1000px WebP。

用法: python assets_cg.py [--width 1000] [--q 76] [--threads 12]
产物: 明日方舟剧情全集/images/cg/<md5(id)[:10]>.webp、明日方舟剧情全集/images/cg_map.json
"""
import json, hashlib, io, os, sys, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
W = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(W, '明日方舟剧情全集')
CGD = os.path.join(OUT, 'images', 'cg')
HEAD = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9'}
WIDTH, Q, THREADS = 1000, 76, 12
args = sys.argv[1:]
if '--width' in args:
    WIDTH = int(args[args.index('--width') + 1])
if '--q' in args:
    Q = int(args[args.index('--q') + 1])
if '--threads' in args:
    THREADS = int(args[args.index('--threads') + 1])

os.makedirs(CGD, exist_ok=True)

# id -> 原始文件 URL（CG 用纯小写 id 作键）
DI = {}
for line in open(os.path.join(W, 'data_image.txt'), encoding='utf-8'):
    line = line.strip()
    if ',' in line:
        k, v = line.split(',', 1)
        DI[k.lower()] = v.strip()

DATA = json.load(open(os.path.join(W, 'final.json'), encoding='utf-8'))
SRCS = [DATA]
mp = os.path.join(W, 'memory_final.json')
if os.path.exists(mp):
    SRCS.append(json.load(open(mp, encoding='utf-8')))
ids = []
seen = set()
for src in SRCS:
    for g in src:
        for it in g['items']:
            for b in it['b']:
                if b[0] == 'cg' and b[1] not in seen:
                    seen.add(b[1])
                    ids.append(b[1])
print('CG ids:', len(ids))

lock = threading.Lock()
done = [0]
miss = []
t0 = time.time()


def fetch(u, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(u, headers=HEAD), timeout=timeout).read()


def thumb_url(url, width):
    p = url.split('/')
    fn = p[-1]
    return 'https://media.prts.wiki/thumb/%s/%s/%s/%dpx-%s' % (p[-3], p[-2], fn, width, fn)


def one(cid):
    name = hashlib.md5(cid.encode('utf-8')).hexdigest()[:10] + '.webp'
    path = os.path.join(CGD, name)
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        with lock:
            done[0] += 1
        return cid, name, 'skip'
    url = DI.get(cid.lower())
    if not url:
        with lock:
            miss.append((cid, 'no-url'))
        return cid, None, 'nourl'
    raw = None
    for tw in (1024, 800):
        try:
            raw = fetch(thumb_url(url, tw))
            break
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404):
                time.sleep(1)
        except Exception:
            time.sleep(1)
    if raw is None:
        for _ in range(3):
            try:
                raw = fetch(url)
                break
            except Exception:
                time.sleep(1.5)
    if not raw:
        with lock:
            miss.append((cid, 'fetch'))
        return cid, None, 'fetch'
    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
        has_a = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
        im = im.convert('RGBA' if has_a else 'RGB')
        if im.width > WIDTH:
            im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=Q, method=4)
        open(path, 'wb').write(buf.getvalue())
        with lock:
            done[0] += 1
            if done[0] % 100 == 0:
                print('  %d/%d  %.0fs' % (done[0], len(ids), time.time() - t0), flush=True)
        return cid, name, 'ok'
    except Exception as e:
        with lock:
            miss.append((cid, 'img:' + str(e)[:40]))
        return cid, None, 'img'


resmap = {}
with ThreadPoolExecutor(max_workers=THREADS) as ex:
    for cid, name, st in ex.map(one, ids):
        if name:
            resmap[cid] = name

old = {}
p = os.path.join(OUT, 'images', 'cg_map.json')
if os.path.exists(p):
    old = json.load(open(p, encoding='utf-8'))
old.update(resmap)
json.dump(old, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

tot = sum(os.path.getsize(os.path.join(CGD, f)) for f in os.listdir(CGD) if f.endswith('.webp'))
print('downloaded %d / %d, map %d, miss %d, %d files %.1fMB in %.0fs'
      % (len(resmap), len(ids), len(old), len(miss), len(os.listdir(CGD)), tot / 1048576, time.time() - t0))
for m in miss[:40]:
    print('MISS', m)
