# -*- coding: utf-8 -*-
"""为每一篇剧情生成一句「小结」：
1) 泰拉年表里有对应事件（且该事件挂的篇目不太多）时，直接用年表的人工描述；
2) 否则从正文里挑一句信息量最大的句子（含专名、长度适中、避开出生/玩笑句），
   必要时再补一句，拼成一句 60-120 字的小结；
3) 实在挑不出来就退化成「本章围绕 A、B、C 展开」。
输出 chapter_notes.json：{章节路径: {"n": 小结, "d": 时间标签或空}}
"""
import json, re, sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

TAG = re.compile(r'<[^>]+>')
WS = re.compile(r'[ \t\u3000]+')
DATE_ONLY = re.compile(r'^\d{1,2}月\d{1,2}日[，,].{0,12}(出生|诞生|降生)')
JOKE = re.compile(r'9999|PRTS：Dr\.|作者的话|本文由|本页由')


def clean(s):
    s = TAG.sub('', s or '')
    s = s.replace('\u200b', '').replace('\u2060', '')
    return WS.sub(' ', s).strip()


def clip(s, n=110):
    s = s.strip()
    if len(s) <= n:
        return s
    cut = s[:n]
    for sep in ('。', '；', '！', '？'):
        i = cut.rfind(sep)
        if i >= n * 0.4:
            return cut[:i + 1]
    for sep in ('，', '、'):
        i = cut.rfind(sep)
        if i >= n * 0.5:
            return cut[:i]
    return cut + '……'


# ---------- 专名词表（用于给句子打分） ----------
OPSINFO = json.load(open('opinfo.json', encoding='utf-8'))
NPC_ART = json.load(open('npc_art.json', encoding='utf-8'))
PLACES = '''罗德岛 切尔诺伯格 龙门 卡兹戴尔 维多利亚 伦蒂尼姆 乌萨斯 拉特兰 谢拉格 卡西米尔
莱塔尼亚 哥伦比亚 伊比利亚 萨尔贡 叙拉古 米诺斯 玻利瓦尔 阿戈尔 汐斯塔 多索雷斯 特里蒙
大炎 炎国 汐斯塔 乌萨斯学生自治团 整合运动 巴别塔 莱茵生命 企鹅物流 黑钢国际 深池 红松骑士团
格拉斯哥帮 深海猎人 海嗣 萨卡兹 萨科塔 感染者 源石 天灾 移动城市'''.split()
LEX = set(k for k in OPSINFO if len(k) >= 2)
LEX |= set(k for k in NPC_ART if 2 <= len(k) <= 8)
LEX |= set(PLACES)
LEX.discard('罗德岛')


def score(s):
    """句子作为小结候选的分数。"""
    if len(s) < 16:
        return -9
    if DATE_ONLY.search(s) or JOKE.search(s):
        return -9
    # 纯罗列（人名/名词堆叠）不适合当小结
    if s.count('、') >= 3:
        return -9
    # 拟声/感叹类短句
    if len(s) < 22 and (s.endswith('！') or s.endswith('——') or '——' in s[:3]):
        return -9
    hits = sum(1 for k in LEX if k in s)
    sc = hits * 2.2 + min(len(s), 70) / 35.0
    if not hits and len(s) < 28:
        sc -= 3.0
    if s.startswith(('……', '——', '（', '『')):
        sc -= 1.2
    return sc


chrono = json.load(open('chrono.json', encoding='utf-8'))
notes = {}
MAX_SHARE = 4


def walk(node):
    for ev in node.get('ev', []) or []:
        txt = clip(clean(ev.get('x')), 150)
        date = clean(ev.get('t'))
        # 年表里有不少极短条目（如「危机合约」），当小结没意义
        if len(txt) < 16:
            continue
        leaves = ev.get('l', []) or []
        if len(leaves) > MAX_SHARE:
            continue
        for item in leaves:
            t = item[0]
            if t in notes:
                continue
            notes[t] = {'n': txt, 'd': date}


for era in chrono['tree']:
    for cent in era.get('ch', []) or []:
        for per in cent.get('pd', []) or []:
            walk(per)
print('年表直接给到小结：', len(notes))


def extract(it):
    nar, dlg = [], []
    for b in it['b']:
        if b[0] == 'n':
            s = clean(b[1])
            if s:
                nar.append(s)
        elif b[0] == 's' and b[1]:
            s = clean(b[2])
            if s:
                dlg.append((clean(b[1]), s))

    ncand = sorted(((score(s), i, s) for i, s in enumerate(nar) if score(s) > 0),
                   key=lambda c: (-c[0], c[1]))
    dcand = sorted(((score(t), i, nm, t) for i, (nm, t) in enumerate(dlg)
                    if score(t) - 0.8 > 0), key=lambda c: (-c[0], c[1]))

    # 小结优先用旁白（叙述体）；只有完全没有可用旁白时才退回台词
    if ncand:
        out = clip(ncand[0][2], 96)
        for sc2, i2, s2 in ncand[1:]:
            gap = abs(i2 - ncand[0][1])
            if len(out) >= 78:
                break
            if 1 <= gap <= 6 and s2 not in out and len(s2) >= 14:
                out = clip(out + ' ' + s2, 118)
                break
        return out
    if dcand:
        # 台词体小结：去掉「角色：」，让句子读起来像叙述；并在前面点出是谁说的
        _sc, _i0, nm, tx = dcand[0]
        body = clip(tx, 92)
        who = nm if len(nm) <= 8 else ''
        return ('%s说：%s' % (who, body)) if who else body
    return ''


DATA = json.load(open('final.json', encoding='utf-8'))
MEM = json.load(open('memory_final.json', encoding='utf-8'))

add = madd = 0
tot = 0
for group in (DATA, MEM):
    for g in group:
        for it in g['items']:
            tot += 1
            if it['t'] in notes:
                continue
            s = extract(it)
            if not s:
                cast = [k for k, c in it['spk'][:3] if k not in ('？？？', '')]
                if cast:
                    s = '本章围绕 %s 展开。' % '、'.join(cast)
            if s:
                notes[it['t']] = {'n': s, 'd': ''}
                if group is DATA:
                    add += 1
                else:
                    madd += 1

print('正文提炼：剧情 %d / 密录 %d' % (add, madd))
print('总计 %d 篇，覆盖 %d 篇' % (tot, len(notes)))
json.dump(notes, open('chapter_notes.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('写出 chapter_notes.json')
