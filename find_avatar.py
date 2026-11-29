import re, glob, sys
sys.stdout.reconfigure(encoding='utf-8')
seen = set()
for p in glob.glob('明日方舟剧情全集/主线/*.html') + glob.glob('明日方舟剧情全集/支线/*.html') + glob.glob('明日方舟剧情全集/剧情/*.html'):
    h = open(p, encoding='utf-8').read()
    for m in re.finditer(r'<a class="art"[^>]*><img src="([^"]*images/avatar/([^"]+))"[^>]*><span>([^<]+)</span>', h):
        key = (m.group(2), m.group(3))
        if key not in seen:
            seen.add(key)
            print(p.split('/')[-1], m.group(2), m.group(3))
