import sys, zipfile, os, collections

apk = sys.argv[1]
site = sys.argv[2]

z = zipfile.ZipFile(apk)
names = z.namelist()
print("entries:", len(names))
print("classes.dex:", "classes.dex" in names)
print("resources.arsc:", "resources.arsc" in names)
print("AndroidManifest.xml:", "AndroidManifest.xml" in names)

assets = [n for n in names if n.startswith("assets/site/")]
print("asset files:", len(assets))
print("index:", "assets/site/index.html" in assets)
print("has 剧情/主线.html:", "assets/site/剧情/主线.html" in assets)
print("has images:", sum(1 for n in assets if "/images/" in n))

disk = []
for base, _d, fs in os.walk(site):
    for f in fs:
        disk.append(os.path.relpath(os.path.join(base, f), site).replace(os.sep, "/"))
disk_set = set("assets/site/" + p for p in disk)
missing = disk_set - set(assets)
extra = set(assets) - disk_set
print("on disk:", len(disk_set), "missing in apk:", len(missing), "extra:", len(extra))
for n in list(missing)[:5]:
    print("  missing:", n)

bad = [n for n in names if n.count("../") or n.startswith("/")]
print("suspicious paths:", len(bad))

# encoding: check names with non-ascii are utf-8 flagged
utf8 = 0
for info in z.infolist():
    if any(ord(c) > 127 for c in info.filename):
        utf8 += 1
print("non-ascii names:", utf8, "| utf-8 flag set:", all(i.flag_bits & 0x800 for i in z.infolist() if any(ord(c) > 127 for c in i.filename)))

# read a page back and look at a link target
data = z.read("assets/site/剧情/主线.html").decode("utf-8", "replace")
print("page chars:", len(data))
i = data.find("href=")
print("first href:", data[i:i+90].replace("\n", " "))
