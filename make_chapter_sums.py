# -*- coding: utf-8 -*-
"""为每篇章节提炼一句「速览」：出场角色 + 关键实体（势力/地点/组织） + 一句点睛台词。
实体词表来自站内数据（干员名、NPC 名、国家、组织、种族）+ 少量手工补充的势力/城市。
输出 chapter_sums.json，键为章节路径 t。"""
import json, re, sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

DATA = json.load(open('final.json', encoding='utf-8'))
OPSINFO = json.load(open('opinfo.json', encoding='utf-8'))
NPC_ART = json.load(open('npc_art.json', encoding='utf-8'))
ACTS = json.load(open('activities_final.json', encoding='utf-8'))
TAG = re.compile(r'<[^>]+>')

EXTRA = '''整合运动 深海猎人 深海教会 海嗣 巴别塔 莱茵生命 企鹅物流 黑钢国际 龙门近卫局
格拉斯哥帮 红松骑士团 深池 萨卡兹王庭 王庭 萨科塔 伦蒂尼姆 切尔诺伯格 龙门 卡兹戴尔
维多利亚 乌萨斯 炎国 拉特兰 谢拉格 卡西米尔 莱塔尼亚 哥伦比亚 伊比利亚 萨尔贡 叙拉古
米诺斯 玻利瓦尔 阿戈尔 汐斯塔 多索雷斯 特里蒙 岁兽 天灾 源石技艺 感染者 源石病 大炎
移动城市 罗德岛本舰 乌萨斯学生自治团 学生自治团 汐斯塔火山 荒漠 冰原 盐漠 雨林'''.split()

VAGUE_SPK = {'？？？', '???', '？', '未知', '旁白', '众人', '所有人', '某人', '声音', '……'}

# 通用身份词，做"关键实体"没有信息量
GENERIC_ENT = set('''医生 护士 士兵 军官 商人 记者 村民 矿工 工人 学生 老师 队长 首领 市民
难民 猎人 海盗 卫兵 保镖 秘书 管家 厨师 司机 顾客 客人 路人 少年 少女 孩子 男人 女人
老人 青年 研究员 学者 贵族 神父 修士 信徒 议员 官员 商贩 店主 玩家 观众 干员 助理
工作人员 接待员 服务生 侍者 佣兵 赏金猎人 农夫 渔夫 船员 水手 向导 翻译 医生 医师
感染者 病人 伤者 尸体 人群 人群 人群 声音 广播 系统 录音 通讯 报纸 电视'''.split())

# ---------- 词表 ----------
LEX = {}
for nm in OPSINFO:
    LEX.setdefault(nm, 'op')
for nm in NPC_ART:
    if 2 <= len(nm) <= 8 and not nm.startswith('('):
        LEX.setdefault(nm, 'npc')
for v in OPSINFO.values():
    for k in ('所属国家', '所属组织', '种族'):
        s = (v.get(k) or '').strip()
        if not s:
            continue
        for part in s.replace('-', ' ').split():
            if 2 <= len(part) <= 8:
                LEX.setdefault(part, 'org')
for a in ACTS:
    for s in (a.get('name'), a.get('short')):
        if s and 3 <= len(s) <= 10:
            LEX.setdefault(s, 'act')
for s in EXTRA:
    LEX[s] = 'key'
# 去掉明显是通用词的词条
for bad in ('罗德岛',):
    LEX.pop(bad, None)
TERMS = sorted(LEX, key=len, reverse=True)
print('词表', len(TERMS))


def lines_of(it):
    out = []
    for b in it['b']:
        if b[0] == 's':
            out.append((b[1] or '', TAG.sub('', b[2] or '').strip()))
        elif b[0] == 'n':
            out.append(('', TAG.sub('', b[1] or '').strip()))
    return [(nm, tx) for nm, tx in out if tx]


def entities(ls, cast):
    text = '\n'.join(tx for _, tx in ls)
    hits = Counter()
    for t in TERMS:
        if len(t) < 2 or t in cast or t in GENERIC_ENT:
            continue
        if any(t in c for c in cast):
            continue
        c = text.count(t)
        # 两个字的人名容易被"今年/雪山"这类词误伤，要求更多次出现
        if c >= (3 if len(t) == 2 else 2):
            hits[t] = c
    # 去重叠：已选长词则跳过其子串
    picked = []
    for t, c in hits.most_common(40):
        if any(t in p for p in picked):
            continue
        picked.append(t)
        if len(picked) >= 2:
            break
    return picked


def clip(s, n=38):
    if len(s) <= n:
        return s
    cut = s[:n]
    m = max(cut.rfind(p) for p in '，。！？；')
    return cut[:m + 1] if m >= 12 else cut.rstrip('，。、…—') + '…'


def summarize(ls):
    spk = Counter(nm for nm, _ in ls
                  if nm and nm not in VAGUE_SPK and '声音' not in nm and len(nm) >= 2)
    cast = [nm for nm, c in spk.most_common(8) if c >= 2]
    ent = entities(ls, set(cast))

    best, bs = '', -1
    for nm, tx in ls:
        L = len(tx)
        if not 10 <= L <= 44:
            continue
        hit = sum(1 for e in ent if e in tx) * 2 + (0.8 if not nm else 0)
        sc = hit + min(L, 34) / 34.0
        if sc > bs:
            best, bs = tx, sc
    if not best:
        cand = [tx for _, tx in ls if 5 <= len(tx)]
        best = cand[0] if cand else ''
    best = clip(best, 38)
    return cast, ent, best


CACHE = {}
for g in DATA:
    for it in g['items']:
        CACHE[it['t']] = lines_of(it)

MEM = json.load(open('memory_final.json', encoding='utf-8'))
for g in MEM:
    for it in g['items']:
        CACHE[it['t']] = lines_of(it)

out = {}
for t, ls in CACHE.items():
    cast, ent, quote = summarize(ls)
    out[t] = {'c': cast[:4], 'k': ent, 'q': quote, 'n': len(cast)}

json.dump(out, open('chapter_sums.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('篇数', len(out))

if len(sys.argv) > 1 and sys.argv[1] == 'show':
    import random
    random.seed(11)
    for t in random.sample(list(out), 16):
        r = out[t]
        print('— %s（%d 人）' % (t, r['n']))
        print('   角', '、'.join(r['c']), '｜实', ' · '.join(r['k']))
        print('   句', r['q'])
