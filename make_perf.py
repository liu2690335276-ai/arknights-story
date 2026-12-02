# -*- coding: utf-8 -*-
"""从 pages.json 的原始剧本里提取演出数据（站位 + 说话焦点）→ perf.json

PRTS 剧情模拟器脚本指令：
  [Character(name="spid",name2="spid2",focus=k)]   槽位 1/2/3 → 左(l)/右(r)/中(m)，focus 指定说话槽
  [charslot(slot="l/m/r", name="spid", focus="l")] 单槽写法；空 [charslot] = 清台
  [name="显示名"] 台词                              显示名按 focus / 唯一槽 / 历史绑定 对应槽位
输出 perf.json: {章节target: [[站位表, 说话槽], ...]} —— 与 final.json 中该章 's' 块顺序一一对齐。
站位表 {槽: 显示名}（未绑定说话者的槽不出现在表里）；无演出指令的对白为 null。
"""
import json, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')

from build_data import clean, body_of
pages = json.load(open('pages.json', encoding='utf-8'))
final = json.load(open('final.json', encoding='utf-8'))

RE_DIALOG = re.compile(r'^\[\s*name\s*=\s*"([^"]*)"\s*\]\s*(.*)$', re.S)
RE_DIALOG2 = re.compile(r'^\[\s*name\s*=\s*([^\]"][^\]]*?)\s*\]\s*(.*)$', re.S)
RE_CHAR3 = re.compile(r'^\[\s*Character\b([^\]]*)\]', re.I)
RE_CHARSLOT = re.compile(r'^\[\s*charslot\b([^\]]*)\]', re.I)
RE_CHARLOW = re.compile(r'^\[\s*character\b([^\]]*)\]', re.I)
RE_Q = re.compile(r'([A-Za-z0-9_]+)\s*=\s*(?:"([^"]*)"|([^\]\s,")]+))')


def qdict(s):
    d = {}
    for k, a, b in RE_Q.findall(s):
        d[k] = a if a else b
    return d

SLOTS3 = ['l', 'm', 'r']
SLOTS2 = ['l', 'r']
SLOTS1 = ['m']


def parse_perf(wt):
    """返回 (对白数, [ [站位表或None, 说话槽或None], ... ])"""
    stage = {}      # slot -> spid
    slotname = {}   # slot -> 显示名（最后在该槽说话的人）
    bound = {}      # 显示名 -> slot
    bspid = {}      # 显示名 -> spid（绑定时的立绘 ID）
    focus = None
    out = []

    def clear():
        stage.clear()
        slotname.clear()
        bound.clear()
        globals()['focus'] = None
        globals()['cleared'] = True

    for raw in body_of(wt).split('\n'):
        s = raw.strip()
        if not s:
            continue
        if s[0] != '[':
            continue
        m = RE_DIALOG.match(s) or RE_DIALOG2.match(s)
        if m:
            name = clean(m.group(1))
            if not clean(m.group(2)):
                continue
            sl = bound.get(name)
            slot = sl if (sl in stage and slotname.get(sl) == name) else None
            if slot is None and focus is not None and slotname.get(focus) == name:
                slot = focus
            if slot is None and len(stage) == 1:
                only = next(iter(stage))
                if not slotname or slotname.get(only) == name:
                    slot = only
            if slot is not None:
                bound[name] = slot
                slotname[slot] = name
                sp = stage.get(slot)
                if sp:
                    bspid[name] = sp
            # 站位表直接存官方立绘 ID（slot -> spid），渲染按 ID 走，杜绝同名串图
            st = {sl: sp for sl, sp in stage.items() if sp}
            out.append([st, slot])
            continue
        m = RE_CHAR3.match(s)
        if m:
            q = qdict(m.group(1))
            ids = [q.get('name', ''), q.get('name2', ''), q.get('name3', '')]
            ids = [x for x in ids if x]
            if not ids:
                clear()
                continue
            slots = SLOTS1 if len(ids) == 1 else (SLOTS2 if len(ids) == 2 else SLOTS3)
            newstage = dict(zip(slots, ids))
            f = q.get('focus', '')
            for sl in list(slotname):
                if sl not in newstage or newstage[sl] != stage.get(sl):
                    del slotname[sl]
            stage.clear()
            stage.update(newstage)
            if f == '0':
                focus = None
            elif f.isdigit() and 1 <= int(f) <= len(slots):
                focus = slots[int(f) - 1]
            continue
        m = RE_CHARSLOT.match(s)
        if m:
            q = qdict(m.group(1))
            if not q:
                clear()
                continue
            sl = (q.get('slot') or '').strip().lower()
            spid = q.get('name', '')
            f = (q.get('focus') or '').strip().lower()
            if sl in ('l', 'm', 'r'):
                if spid:
                    stage[sl] = spid
                    if sl in slotname and stage.get(sl) != spid:
                        del slotname[sl]
                else:
                    stage.pop(sl, None)
                    slotname.pop(sl, None)
            if f in ('l', 'm', 'r') and f in stage:
                focus = f
            elif f == '0':
                focus = None
            continue
        m = RE_CHARLOW.match(s)
        if m:
            q = qdict(m.group(1))
            if 'name' in q:
                stage['m'] = q['name']
                focus = 'm'
            else:
                clear()
            continue
        # [stop] / [Blocker] / [Dialog] / [Delay] 等：忽略
    return out, dict(bspid)


def main():
    perf = {}
    spid_map = {}
    total_d, total_staged, aligned = 0, 0, 0
    mem = json.load(open('memory.json', encoding='utf-8'))
    memgroups = json.load(open('memory_final.json', encoding='utf-8'))
    allg = [(g, pages) for g in final] + [(g, mem) for g in memgroups]
    for g, src_pages in allg:
        for it in g['items']:
            wt = src_pages.get(it['t'])
            if not wt:
                continue
            n_dialog = sum(1 for b in it['b'] if b[0] == 's')
            try:
                entries, bspid_map = parse_perf(wt)
            except Exception as e:
                print('ERR', it['t'], e)
                continue
            if len(entries) != n_dialog:
                print('跳过(不对齐):', it['t'], 'final', n_dialog, 'perf', len(entries))
                continue
            aligned += 1
            for nm, sp in bspid_map.items():
                if nm not in spid_map:
                    spid_map[nm] = sp
            # 压缩：无站位且无焦点的对白存 null
            comp = []
            for st, f in entries:
                if st:
                    comp.append([st, f])
                    total_staged += 1
                else:
                    comp.append(None)
                total_d += 1
            if any(c is not None for c in comp):
                perf[it['t']] = comp
    json.dump(perf, open('perf.json', 'w', encoding='utf-8'), ensure_ascii=False,
              separators=(',', ':'))
    json.dump(spid_map, open('perf_spids.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('章节对齐', aligned, '/ 总对白', total_d, '带站位', total_staged,
          'perf.json', round(os.path.getsize('perf.json') / 1048576, 1), 'MB')


import os
if __name__ == '__main__':
    main()
