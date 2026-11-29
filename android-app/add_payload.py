import os, sys, zipfile

apk, dex, assets_dir = sys.argv[1], sys.argv[2], sys.argv[3]

STORED = {".webp", ".png", ".jpg", ".jpeg", ".gif", ".woff2", ".woff", ".mp3", ".m4a", ".mp4"}

files = 0
with zipfile.ZipFile(apk, "a") as z:
    z.write(dex, "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
    for base, _dirs, names in os.walk(assets_dir):
        for name in names:
            full = os.path.join(base, name)
            rel = os.path.relpath(full, assets_dir).replace(os.sep, "/")
            ext = os.path.splitext(name)[1].lower()
            ct = zipfile.ZIP_STORED if ext in STORED else zipfile.ZIP_DEFLATED
            z.write(full, "assets/" + rel, compress_type=ct)
            files += 1
print("packed", files, "asset files into", apk)
