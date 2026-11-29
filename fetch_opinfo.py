import json, re, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'
titles = json.load(open('operators.json', encoding='utf-8'))
print(len(titles))


def api(params):
    d = urllib.parse.urlencode(params).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(API, data=d, headers=H), timeout=120))


FIELDS = ['干员id', '干员外文名', '干员名jp', '稀有度', '职业', '分支', '所属国家', '所属组织', '所属团队', '画师', '情报编号', '种族']
out = {}
for i in range(0, len(titles), 40):
    batch = titles[i:i + 40]
    r = api({'action': 'query', 'titles': '|'.join(batch), 'prop': 'revisions',
             'rvprop': 'content', 'rvslots': 'main', 'format': 'json', 'formatversion': '2', 'redirects': '1'})
    for p in r['query']['pages']:
        t = p.get('title')
        revs = p.get('revisions')
        if not revs:
            print('MISS', t)
            continue
        wt = revs[0]['slots']['main']['content']
        rec = {}
        for f in FIELDS:
            m = re.search(r'\n\s*\|\s*' + re.escape(f) + r'\s*=\s*([^\n|]*)', wt)
            if m:
                v = m.group(1).strip()
                if v and '{{' not in v:
                    rec[f] = v
        out[t] = rec
    print('done', i + len(batch), flush=True)

json.dump(out, open('opinfo.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved', len(out))
bad = [k for k, v in out.items() if '干员id' not in v]
print('no id:', bad[:10], len(bad))
