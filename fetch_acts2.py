import json, re, sys, time, urllib.request, urllib.parse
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


def catmem(c, cap=4000):
    out, cont = [], {}
    while True:
        p = {'action': 'query', 'list': 'categorymembers', 'cmtitle': c, 'cmlimit': '500',
             'format': 'json', 'formatversion': '2'}
        p.update(cont)
        r = api(p)
        out += [m['title'] for m in r['query']['categorymembers']]
        if 'continue' in r and len(out) < cap:
            cont = r['continue']
        else:
            break
    return out


titles = catmem('分类:有活动信息的页面')
print('activity pages', len(titles), flush=True)
acts = {}
for i in range(0, len(titles), 45):
    batch = titles[i:i + 45]
    r = api({'action': 'query', 'titles': '|'.join(batch), 'prop': 'revisions', 'rvprop': 'content',
             'rvslots': 'main', 'format': 'json', 'formatversion': '2', 'redirects': '1'})
    for p in r['query']['pages']:
        rev = p.get('revisions')
        if not rev:
            continue
        w = rev[0]['slots']['main']['content']
        m = re.search(r'\{\{活动信息\s*\n(.*?)\n\}\}', w, re.S)
        rec = {'page': p['title'], 'type': '', 'name': p['title'], 'short': '', 'sub': '',
               'start': '', 'end': '', 'shop_end': '', 'banner': '', 'url': '', 'req': '', 'cost': ''}
        if m:
            for line in m.group(1).split('\n'):
                line = line.strip()
                if not line.startswith('|') or '=' not in line:
                    continue
                k, v = line[1:].split('=', 1)
                k, v = k.strip(), v.strip()
                if k in ('类型',):
                    rec['type'] = v
                elif k == '名称':
                    rec['name'] = v
                elif k == '名称缩短':
                    rec['short'] = v
                elif k == '副标题':
                    rec['sub'] = v
                elif k == '活动开始时间':
                    rec['start'] = v
                elif k == '活动结束时间':
                    rec['end'] = v
                elif k == '兑换结束时间':
                    rec['shop_end'] = v
                elif k == '标题图文件名':
                    rec['banner'] = v
                elif k == '官网链接':
                    rec['url'] = v
                elif k == '参加条件关卡':
                    rec['req'] = v
                elif k == '理智本消耗':
                    rec['cost'] = v
        rec['hidden'] = '|隐藏=是' in (m.group(0) if m else '')
        acts[p['title']] = rec
    print('  %d/%d' % (min(i + 45, len(titles)), len(titles)), flush=True)
json.dump(acts, open('activities.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved', len(acts), 'banner', sum(1 for v in acts.values() if v['banner']),
      'dated', sum(1 for v in acts.values() if v['start']))
