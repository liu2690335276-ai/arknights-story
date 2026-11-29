import urllib.request, urllib.parse, json, re, sys, os, time
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'

def post(params, tries=4):
    data = urllib.parse.urlencode(params).encode()
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(API, data=data, headers=H), timeout=90)
            return json.load(r)
        except Exception as e:
            print('retry', i, e, file=sys.stderr)
            time.sleep(2 * (i + 1))
    raise RuntimeError('failed')

groups = json.load(open('groups.json', encoding='utf-8'))
titles = []
for g in groups:
    seen = set()
    items = []
    for it in g['items']:
        if it['target'] in seen:
            continue
        seen.add(it['target'])
        items.append(it)
    g['items'] = items
    titles += [it['target'] for it in items]

seen = set()
uniq = [t for t in titles if not (t in seen or seen.add(t))]
print('groups', len(groups), 'unique pages', len(uniq))

cache_path = 'pages.json'
pages = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}
todo = [t for t in uniq if t not in pages]
print('todo', len(todo))

B = 50
for i in range(0, len(todo), B):
    batch = todo[i:i + B]
    params = {'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
              'format': 'json', 'formatversion': '2', 'redirects': '1', 'titles': '|'.join(batch)}
    d = post(params)
    norm = {}
    for n in d['query'].get('normalized', []):
        norm[n['from']] = n['to']
    for r in d['query'].get('redirects', []):
        norm[r['from']] = r['to']
    got = {}
    for p in d['query'].get('pages', []):
        t = p['title']
        if 'missing' in p:
            got[t] = None
        else:
            got[t] = p['revisions'][0]['slots']['main']['content']
    for t in batch:
        key = t
        # resolve chain
        seen_chain = set()
        while key in norm and key not in seen_chain:
            seen_chain.add(key)
            key = norm[key]
        pages[t] = got.get(key, None)
    print(f'{i+len(batch)}/{len(todo)}', file=sys.stderr)
    json.dump(pages, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
    time.sleep(0.2)

json.dump(groups, open('groups.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
miss = [t for t, v in pages.items() if v is None]
print('missing', len(miss), miss[:10])
sizes = [len(v) for v in pages.values() if v]
print('total wikitext chars', sum(sizes), 'avg', sum(sizes) / max(1, len(sizes)))
