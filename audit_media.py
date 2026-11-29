import json, os, sys, collections
sys.stdout.reconfigure(encoding='utf-8')

ROOT = '明日方舟剧情全集'
DATA = json.load(open('final.json', encoding='utf-8'))
MAP = json.load(open(ROOT + '/images/mapping.json', encoding='utf-8'))
MAP2 = json.load(open(ROOT + '/images/map2.json', encoding='utf-8'))
CH_OPS = json.load(open('chapter_ops.json', encoding='utf-8'))
CH_NPC = json.load(open('chapter_npc.json', encoding='utf-8'))
PORTRAIT, NPCMAP, AVATAR = MAP2['portrait'], MAP2['npc'], MAP['avatar']
BG, HERO, GHERO = MAP['bg'], MAP['hero'], MAP['group_hero']

tot = 0
no_scene = []
no_portrait = []
no_text = []
missing_bg_ids = collections.Counter()
scene_counts = []
portrait_counts = []
group_nohero = []
op_scene_pairs = 0

for g in DATA:
    if GHERO.get(g['g']) not in HERO:
        group_nohero.append(g['g'])
    for it in g['items']:
        tot += 1
        t, l = it['t'], it['l']
        bgids = [b[1] for b in it['b'] if b[0] == 'bg']
        ok = [x for x in bgids if x in BG]
        for x in bgids:
            if x not in BG:
                missing_bg_ids[x] += 1
        ops = [nm for nm in CH_OPS.get(t, {}) if nm in PORTRAIT or nm in AVATAR]
        npcs = [nm for nm in CH_NPC.get(t, {}) if nm in NPCMAP]
        if not ok:
            no_scene.append((g['g'], l, len(bgids)))
        if not ops and not npcs:
            no_portrait.append((g['g'], l, len(CH_OPS.get(t, {})), len(CH_NPC.get(t, {}))))
        if it['wc'] == 0:
            no_text.append((g['g'], l))
        scene_counts.append(len(set(ok)))
        portrait_counts.append(len(ops) + len(npcs))

print('chapters:', tot, 'groups:', len(DATA))
print('group hero missing:', len(group_nohero), group_nohero[:10])
print('chapters with 0 usable scene image:', len(no_scene))
print('chapters with 0 portrait/npc image:', len(no_portrait))
print('chapters with 0 text:', len(no_text))
print('missing bg ids (unique):', len(missing_bg_ids), 'refs:', sum(missing_bg_ids.values()))
print('missing bg top:', missing_bg_ids.most_common(10))
print('scene count distribution:', collections.Counter(scene_counts).most_common(12))
print('portrait count distribution:', collections.Counter(portrait_counts).most_common(12))
print('avg scenes %.2f avg portraits %.2f' % (sum(scene_counts)/tot, sum(portrait_counts)/tot))
print()
print('--- no usable scene (first 40) ---')
for x in no_scene[:40]:
    print(x)
print()
print('--- no portrait (first 40) ---')
for x in no_portrait[:40]:
    print(x)
print()
print('--- no text (first 40) ---')
for x in no_text[:40]:
    print(x)

# images on disk
for d in ['bg', 'portrait', 'npc', 'avatar', 'hero', 'enemy', 'banner']:
    p = os.path.join(ROOT, 'images', d)
    fs = [os.path.join(p, f) for f in os.listdir(p)] if os.path.isdir(p) else []
    s = sum(os.path.getsize(f) for f in fs)
    print('%-9s %5d files %8.1f MB' % (d, len(fs), s / 1024 / 1024))
