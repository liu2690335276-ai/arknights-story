import urllib.request, urllib.parse, json, re, sys, os, time
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'

def get(params, tries=3):
    u = API + '?' + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
            return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))

wt = open('raw_nav.wiki', encoding='utf-8').read()
# 页面里有多个表格（主线/支线/剧情），其后的 Navbox 重复列了一遍全部条目（曾导致「丛林症结」组吞掉全部 1756 页）
wt = wt.split('<div class="nomobile">')[0]

groups = []
for line in wt.split('\n'):
    if not line.startswith('|-'):
        continue
rows = wt.split('\n|-')
cur = None
for chunk in rows[1:]:
    m = re.match(r'\s*\n?\s*!\s*(?:width="[^"]*"\s*\|\s*)?([^\n!|]+?)\s*\n\s*!\s*(?:width="[^"]*"\s*\|\s*)?([^\n|]+?)\s*\n\s*\|\s*(.*)', chunk, re.S)
    if not m:
        continue
    name, typ, body = m.group(1).strip(), m.group(2).strip(), m.group(3)
    links = re.findall(r'\[\[([^\]|]+)\|([^\]]+)\]\]', body)
    groups.append({'name': name, 'type': typ, 'items': [{'target': a.strip(), 'label': b.strip()} for a, b in links]})

print('groups', len(groups))
from collections import Counter
print(Counter(g['type'] for g in groups))
tot = sum(len(g['items']) for g in groups)
print('total pages', tot)
json.dump(groups, open('groups.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for g in groups[:6]:
    print(g['type'], g['name'], len(g['items']), g['items'][0])
print('...')
for g in groups:
    if g['type'] not in ('主线', '支线'):
        print('OTHER:', g['type'], g['name'], len(g['items']), g['items'][:2])
