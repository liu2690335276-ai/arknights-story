import urllib.request, urllib.parse, json, sys, os
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
     'Accept-Language': 'zh-CN,zh;q=0.9'}
API = 'https://prts.wiki/api.php'

def post(params):
    data = urllib.parse.urlencode(params).encode()
    r = urllib.request.urlopen(urllib.request.Request(API, data=data, headers=H), timeout=120)
    return json.load(r)

d = post({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
          'format': 'json', 'formatversion': '2', 'titles': 'Widget:Data_Char|Widget:Data_Image|Widget:Data_Audio'})
mapping = {}
for pg in d['query']['pages']:
    t = pg['title']
    key = 'char' if 'Char' in t else ('Image' in t and 'image' or 'audio')
    c = pg['revisions'][0]['slots']['main']['content']
    fn = {'char': 'data_char.txt', 'image': 'data_image.txt', 'audio': 'data_audio.txt'}[key]
    open(fn, 'w', encoding='utf-8').write(c)
    print(t, '->', fn, len(c))

c = open('data_char.txt', encoding='utf-8').read()
for k in ['avg_4185_amoris_1', 'avg_npc_1360_1', 'char_002_amiya', 'npc_1360', 'amoris']:
    lines = [l for l in c.split('\n') if k in l]
    print('###', k, len(lines), lines[:3])
print('keys sample', c.split('\n')[:3])
