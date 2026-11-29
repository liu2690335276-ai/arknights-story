"""把 明日方舟剧情全集/ 打包成 明日方舟剧情全集.zip（webp 已压缩，直接存储）。"""
import os, sys, zipfile, time

sys.stdout.reconfigure(encoding='utf-8')
ROOT = '明日方舟剧情全集'
OUT = '明日方舟剧情全集.zip'
STORED = {'.webp', '.png', '.jpg', '.jpeg', '.gif', '.woff2', '.woff'}

t0 = time.time()
n = 0
if os.path.exists(OUT):
    os.remove(OUT)
with zipfile.ZipFile(OUT, 'w', allowZip64=True) as z:
    for base, _dirs, names in os.walk(ROOT):
        for name in sorted(names):
            full = os.path.join(base, name)
            rel = os.path.relpath(full, ROOT).replace(os.sep, '/')
            ext = os.path.splitext(name)[1].lower()
            ct = zipfile.ZIP_STORED if ext in STORED else zipfile.ZIP_DEFLATED
            z.write(full, ROOT + '/' + rel, compress_type=ct)
            n += 1
    z.comment = b'arknights story offline reader'
print('packed %d files -> %s  %.1fMB  %.0fs' % (n, OUT, os.path.getsize(OUT) / 1048576, time.time() - t0))
