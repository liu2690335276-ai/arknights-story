import json, sys, html
sys.stdout.reconfigure(encoding='utf-8')

ROOT = '明日方舟剧情全集'
DATA = json.load(open('final.json', encoding='utf-8'))
MAP = json.load(open(ROOT + '/images/mapping.json', encoding='utf-8'))
OPS = set(MAP['avatar'])


def un(s):
    # 正文里已经做过 HTML 转义，纯文本版还原
    return html.unescape(s)


def main():
    out = []
    w = out.append
    w('明日方舟 · 剧情全集（纯文本版）')
    w('来源：PRTS 明日方舟中文 Wiki  https://prts.wiki/')
    w('目录：主线 %d 组 / 支线 %d 组 / 故事集 %d 组' % tuple(
        sum(1 for g in DATA if g['ty'] == t) for t in ('主线', '支线', '剧情')))
    w('说明：纯文本不含插图与配色；【】内为场景切换，※ 为选项。带插图的阅读版见 index.html。')
    w('')
    tycur = None
    for g in DATA:
        if g['ty'] != tycur:
            tycur = g['ty']
            w('')
            w('=' * 60)
            w('  %s' % {'主线': '主 线 剧 情', '支线': '支 线 剧 情', '剧情': '故 事 集'}[tycur])
            w('=' * 60)
        w('')
        w('#' * 4 + ' ' + g['g'])
        for n, it in enumerate(g['items'], 1):
            w('')
            w('---- %d. %s ----' % (n, un(it['l'])))
            for b in it['b']:
                if b[0] == 'n':
                    w(un(b[1]))
                elif b[0] == 's':
                    if b[1]:
                        w('%s：%s' % (un(b[1]), un(b[2])))
                    else:
                        w(un(b[2]))
                elif b[0] == 'bg':
                    pass
                elif b[0] == 'c':
                    w('※ 选项：' + ' / '.join(un(x) for x in b[1]))
                elif b[0] == 'h':
                    w('## ' + un(b[1]))
    open(ROOT + '/全剧情文本.txt', 'w', encoding='utf-8').write('\n'.join(out))
    print('txt lines', len(out), 'bytes', len('\n'.join(out).encode('utf-8')))


if __name__ == '__main__':
    main()
