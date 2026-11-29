import json, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'


def api(params, tries=4):
    d = urllib.parse.urlencode(params).encode()
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API, data=d, headers=H), timeout=120))
        except Exception as e:
            print('  retry', i, e, flush=True)
            time.sleep(2 + i * 3)
    raise RuntimeError('api failed')


# 活动（SMW）
print('=== 活动 SMW ===', flush=True)
acts, offset = {}, 0
while True:
    r = api({'action': 'ask', 'format': 'json', 'link': 'none', 'limit': '200', 'offset': str(offset),
             'query': '[[分类:有活动信息的页面]]|?名称|?名称缩短|?活动开始时间|?活动结束时间|?标题图文件名|?官网链接|?活动类型'})
    res = r.get('query', {}).get('results', {})
    for k, v in res.items():
        po = v.get('printouts', {})
        acts[k] = {
            'page': k,
            'name': (po.get('名称') or [k])[0],
            'short': (po.get('名称缩短') or [''])[0],
            'start': po.get('活动开始时间', [{}])[0].get('timestamp'),
            'end': po.get('活动结束时间', [{}])[0].get('timestamp'),
            'banner': (po.get('标题图文件名') or [''])[0],
            'url': (po.get('官网链接') or [''])[0],
        }
    print('  got', len(acts), flush=True)
    nxt = r.get('query-continue-offset')
    if nxt is None:
        break
    offset = int(nxt)
    if offset > 5000:
        break
json.dump(acts, open('activities.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('activities', len(acts), flush=True)

# 立绘清单
ops = json.load(open('operators.json', encoding='utf-8'))
print('=== 立绘 imageinfo ===', flush=True)
info = {}
for i in range(0, len(ops), 40):
    batch = ops[i:i + 40]
    titles = ['文件:立绘 %s 1.png' % n for n in batch]
    r = api({'action': 'query', 'titles': '|'.join(titles), 'prop': 'imageinfo',
             'iiprop': 'url|size', 'iiurlwidth': '360', 'format': 'json', 'formatversion': '2'})
    byt = {}
    for p in r['query']['pages']:
        ii = (p.get('imageinfo') or [{}])[0]
        byt[p['title']] = ii
    for n in batch:
        t = '文件:立绘 %s 1.png' % n
        ii = byt.get(t)
        if ii is None:
            for k, v in byt.items():
                if k.replace(' ', '') == t.replace(' ', ''):
                    ii = v
                    break
        if ii and ii.get('url'):
            info[n] = {'url': ii['url'], 'thumb': ii.get('thumburl'), 'w': ii.get('width'), 'h': ii.get('height')}
        else:
            info[n] = None
    print('  %d/%d ok=%d' % (min(i + 40, len(ops)), len(ops), sum(1 for v in info.values() if v)), flush=True)
json.dump(info, open('portraits.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
miss = [k for k, v in info.items() if not v]
print('missing 立绘', len(miss), miss[:20], flush=True)
