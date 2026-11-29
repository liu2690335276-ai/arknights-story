import json, re, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'


def api(params, tries=3):
    d = urllib.parse.urlencode(params).encode()
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API, data=d, headers=H), timeout=120))
        except Exception as e:
            print('  retry', i, e, flush=True)
            time.sleep(2 + i * 3)
    raise RuntimeError('api failed')


def catmem(c, cap=6000):
    out, cont = [], {}
    while True:
        params = {'action': 'query', 'list': 'categorymembers', 'cmtitle': c, 'cmlimit': '500',
                  'format': 'json', 'formatversion': '2'}
        params.update(cont)
        r = api(params)
        out += [m['title'] for m in r['query']['categorymembers']]
        if 'continue' in r and len(out) < cap:
            cont = r['continue']
        else:
            break
    return out


def fetch_wikitext(titles, tag=''):
    out = {}
    for i in range(0, len(titles), 45):
        batch = titles[i:i + 45]
        r = api({'action': 'query', 'titles': '|'.join(batch), 'prop': 'revisions',
                 'rvprop': 'content', 'rvslots': 'main', 'format': 'json', 'formatversion': '2',
                 'redirects': '1'})
        got = {}
        for p in r['query']['pages']:
            rev = p.get('revisions')
            if rev:
                got[p['title']] = rev[0]['slots']['main']['content']
        # 通过 normalized/redirects 把别名映射回原标题
        for n in r['query'].get('normalized', []):
            if n['to'] in got and n['from'] in batch:
                got.setdefault(n['from'], got[n['to']])
        for rd in r['query'].get('redirects', []):
            if rd['to'] in got and rd['from'] in batch:
                got.setdefault(rd['from'], got[rd['to']])
        for t in batch:
            if t in got:
                out[t] = got[t]
        print('  %s %d/%d' % (tag, min(i + 45, len(titles)), len(titles)), flush=True)
    return out


# 1) 干员密录
mem_titles = catmem('Category:干员密录')
print('密录 pages', len(mem_titles), flush=True)
memory = fetch_wikitext(mem_titles, '密录')
json.dump(memory, open('memory.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('memory saved', len(memory), sum(len(v) for v in memory.values()), flush=True)

# 2) 敌人
en_titles = catmem('Category:敌人')
print('敌人 pages', len(en_titles), flush=True)
enemies = fetch_wikitext(en_titles, '敌人')
json.dump(enemies, open('enemies.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('enemies saved', len(enemies), sum(len(v) for v in enemies.values()), flush=True)

# 3) 关卡
stage_titles = []
for c in ['Category:主线关卡', 'Category:活动关卡', 'Category:悖论模拟关卡']:
    m = catmem(c)
    print(c, len(m), flush=True)
    stage_titles += [t for t in m if not t.startswith('模板:')]
stage_titles = list(dict.fromkeys(stage_titles))
print('关卡 pages', len(stage_titles), flush=True)
stages = fetch_wikitext(stage_titles, '关卡')
json.dump(stages, open('stages.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('stages saved', len(stages), sum(len(v) for v in stages.values()), flush=True)
