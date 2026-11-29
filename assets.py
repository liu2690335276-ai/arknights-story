import json, os, re, sys, io, time, hashlib, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'
OUT = '明日方舟剧情全集/images'
os.makedirs(OUT + '/bg', exist_ok=True)
os.makedirs(OUT + '/avatar', exist_ok=True)
os.makedirs(OUT + '/hero', exist_ok=True)


def api(params):
    data = urllib.parse.urlencode(params).encode()
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(
                urllib.request.Request(API, data=data, headers=H), timeout=90))
        except Exception as e:
            if i == 3:
                raise
            time.sleep(2 * (i + 1))


def fetch(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=120).read()
        except Exception as e:
            if i == 3:
                raise
            time.sleep(1.5 * (i + 1))


def thumb_url(url, width):
    # https://media.prts.wiki/h1/h2/Name.png -> .../thumb/h1/h2/Name.png/320px-Name.png
    parts = url.split('/')
    h1, h2, name = parts[-3], parts[-2], parts[-1]
    return 'https://media.prts.wiki/thumb/%s/%s/%s/%dpx-%s' % (h1, h2, name, width, name)


def to_webp(data, width, path, quality=70, max_h=None):
    im = Image.open(io.BytesIO(data))
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGBA')
    w, h = im.size
    if w > width:
        im = im.resize((width, max(1, round(h * width / w))), Image.LANCZOS)
    if max_h and im.size[1] > max_h:
        im = im.crop((0, 0, im.size[0], max_h))
    im.save(path, 'WEBP', quality=quality, method=4)
    return os.path.getsize(path)


def key(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()[:10]


def job_bg(item):
    bid, url = item
    p = '%s/bg/%s.webp' % (OUT, key(bid))
    if os.path.exists(p):
        return None
    try:
        data = fetch(thumb_url(url, 480))
        return to_webp(data, 480, p, 66)
    except Exception as e:
        return ('ERR', bid, repr(e)[:100])


def job_avatar(item):
    name, url = item
    p = '%s/avatar/%s.webp' % (OUT, key(name))
    if os.path.exists(p):
        return None
    try:
        data = fetch(url)
        return to_webp(data, 96, p, 80)
    except Exception as e:
        return ('ERR', name, repr(e)[:100])


def job_hero(item):
    name, url = item
    p = '%s/hero/%s.webp' % (OUT, key(name))
    if os.path.exists(p):
        return None
    try:
        data = fetch(thumb_url(url, 420))
        return to_webp(data, 420, p, 74)
    except Exception as e:
        return ('ERR', name, repr(e)[:100])


def main():
    # bg 映射：脚本里的背景 id -> Data_Image 的 key（bg_ + 小写 id）
    imgmap = {}
    for line in open('data_image.txt', encoding='utf-8'):
        line = line.strip()
        if ',' in line:
            k, v = line.split(',', 1)
            imgmap[k] = v.strip()
    bgids = json.load(open('bg_ids.json', encoding='utf-8'))
    bg_pairs = [(i, imgmap['bg_' + i.lower()]) for i in bgids]
    mapping = {'bg': {bid: key(bid) + '.webp' for bid, _ in bg_pairs}}

    avatars = json.load(open('avatars.json', encoding='utf-8'))
    mapping['avatar'] = {n: key(n) + '.webp' for n in avatars}

    # 每组封面立绘：取该组台词最多的干员
    final = json.load(open('final.json', encoding='utf-8'))
    ops = set(avatars)
    heroes = {}
    for g in final:
        best = None
        for it in g['items']:
            for name, c in it['spk'][:40]:
                if name in ops:
                    if best is None or c > best[1]:
                        best = (name, c)
        if best:
            heroes[g['g']] = best[0]
    names = sorted(set(heroes.values()))
    print('hero operators needed:', len(names))
    hurl = {}
    for i in range(0, len(names), 40):
        batch = ['文件:立绘 %s 1.png' % n for n in names[i:i + 40]]
        d = api({'action': 'query', 'titles': '|'.join(batch), 'prop': 'imageinfo',
                 'iiprop': 'url', 'format': 'json', 'formatversion': '2'})
        for p in d['query']['pages']:
            if 'imageinfo' in p and 'missing' not in p:
                t = p['title']
                n = re.sub(r'^文件:立绘 ', '', t)
                n = re.sub(r' 1\.png$', '', n)
                hurl[n] = p['imageinfo'][0]['url']
        time.sleep(0.2)
    print('hero art found:', len(hurl))
    hero_pairs = [(n, u) for n, u in hurl.items()]
    mapping['hero'] = {n: key(n) + '.webp' for n, _ in hero_pairs}
    mapping['group_hero'] = {g: heroes[g] for g in heroes if heroes[g] in mapping['hero']}
    mapping['group_hero_name'] = heroes

    json.dump(mapping, open('明日方舟剧情全集/images/mapping.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)

    for label, fn, pairs in (('bg', job_bg, bg_pairs), ('avatar', job_avatar, avatars.items()),
                             ('hero', job_hero, hero_pairs)):
        t0 = time.time()
        errs = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for r in ex.map(fn, pairs):
                if isinstance(r, tuple):
                    errs.append(r)
        print('%s done %d/%d errs %d %.1fs' % (label, len(pairs) - len(errs), len(pairs),
                                               len(errs), time.time() - t0))
        for e in errs[:5]:
            print('  ', e)


if __name__ == '__main__':
    main()
