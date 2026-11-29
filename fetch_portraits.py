import json, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'


def api(p, tries=4):
    d = urllib.parse.urlencode(p).encode()
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API, data=d, headers=H), timeout=120))
        except Exception as e:
            print('  retry', i, e, flush=True)
            time.sleep(3)
    raise RuntimeError('fail')


ops = json.load(open('operators.json', encoding='utf-8'))
info = {}
for i in range(0, len(ops), 40):
    batch = ops[i:i + 40]
    titles = ['文件:立绘 %s 1.png' % n for n in batch]
    r = api({'action': 'query', 'titles': '|'.join(titles), 'prop': 'imageinfo',
             'iiprop': 'url|size', 'iiurlwidth': '360', 'format': 'json', 'formatversion': '2'})
    byt = {}
    for p in r['query']['pages']:
        ii = (p.get('imageinfo') or [{}])[0]
        byt[p['title'].replace(' ', '')] = ii
    for n in batch:
        t = ('文件:立绘 %s 1.png' % n).replace(' ', '')
        ii = byt.get(t) or {}
        if ii.get('url'):
            info[n] = {'url': ii['url'], 'thumb': ii.get('thumburl'), 'w': ii.get('width'), 'h': ii.get('height')}
        else:
            info[n] = None
    print('  %d/%d' % (min(i + 40, len(ops)), len(ops)), flush=True)
json.dump(info, open('portraits.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
miss = [k for k, v in info.items() if not v]
print('missing', len(miss), miss[:10])
