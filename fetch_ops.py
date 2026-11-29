import urllib.request, urllib.parse, json, sys, time, os
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'

def post(params, tries=4):
    data = urllib.parse.urlencode(params).encode()
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(API, data=data, headers=H), timeout=120)
            return json.load(r)
        except Exception as e:
            print('retry', i, e, file=sys.stderr)
            time.sleep(2 * (i + 1))
    raise RuntimeError('fail')

# all operator pages
ops = []
cont = None
while True:
    params = {'action': 'query', 'list': 'categorymembers', 'cmtitle': 'Category:干员',
              'cmlimit': '500', 'format': 'json', 'formatversion': '2'}
    if cont:
        params['cmcontinue'] = cont
    d = post(params)
    ops += [m['title'] for m in d['query']['categorymembers']]
    cont = d.get('continue', {}).get('cmcontinue')
    if not cont:
        break
ops = sorted(set(ops))
print('operators', len(ops))
json.dump(ops, open('operators.json', 'w', encoding='utf-8'), ensure_ascii=False)

# avatar urls for each operator: 头像 X.png
imgs = {}
B = 50
for i in range(0, len(ops), B):
    batch = ['文件:头像 %s.png' % o for o in ops[i:i + B]]
    d = post({'action': 'query', 'titles': '|'.join(batch), 'prop': 'imageinfo',
              'iiprop': 'url', 'format': 'json', 'formatversion': '2'})
    for pg in d['query']['pages']:
        if 'missing' in pg or 'imageinfo' not in pg:
            continue
        t = pg['title']
        name = t[len('文件:头像 '):-len('.png')]
        imgs[name] = pg['imageinfo'][0]['url']
    time.sleep(0.1)
print('avatars', len(imgs))
json.dump(imgs, open('avatars.json', 'w', encoding='utf-8'), ensure_ascii=False)
