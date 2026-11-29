import os, re, sys
from collections import Counter
from urllib.parse import unquote, urlsplit

sys.stdout.reconfigure(encoding='utf-8')
ROOT = '明日方舟剧情全集'
ATTR = re.compile(r'(?:href|src)="([^"]*)"')
ID = re.compile(r'\bid="([^"]+)"')

files = []
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if f.endswith('.html'):
            files.append(os.path.join(dp, f))
files += [f for f in os.listdir('.') if f.endswith('.html')]
files.sort()

idcache = {}
errs = []
missing_file = 0
missing_anchor = 0
total_refs = 0


def ids_of(path):
    if path not in idcache:
        try:
            idcache[path] = set(ID.findall(open(path, encoding='utf-8').read()))
        except OSError:
            idcache[path] = set()
    return idcache[path]


for f in files:
    html = open(f, encoding='utf-8').read()
    d = os.path.dirname(f)
    for raw in ATTR.findall(html):
        if (not raw or raw.startswith(('http://', 'https://', 'mailto:', 'javascript:', 'data:'))
                or "'+" in raw or "+'" in raw or "' + " in raw or raw.startswith("'") or '${' in raw):
            continue
        total_refs += 1
        url = unquote(raw)
        sp = urlsplit(url)
        path, frag = sp.path, sp.fragment
        if not path:
            if frag and frag not in ids_of(f):
                missing_anchor += 1
                if len(errs) < 50:
                    errs.append('%s :: anchor #%s' % (f, frag))
            continue
        tgt = os.path.normpath(os.path.join(d, path))
        if not os.path.exists(tgt):
            missing_file += 1
            if len(errs) < 50:
                errs.append('%s :: %s -> %s' % (f, raw, tgt))
            continue
        if frag and tgt.endswith('.html') and not frag.startswith('focus=') and frag not in ids_of(tgt):
            missing_anchor += 1
            if len(errs) < 50:
                errs.append('%s :: %s (no #%s in target)' % (f, raw, frag))

print('html files', len(files))
print('local refs', total_refs)
print('missing file', missing_file, '| missing anchor', missing_anchor)
for e in errs:
    print(' -', e)
