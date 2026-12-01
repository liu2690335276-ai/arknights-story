import json, os, re, sys, time, zlib, urllib.parse
from collections import Counter, defaultdict, OrderedDict
import timeline
import relation

sys.stdout.reconfigure(encoding='utf-8')

ROOT = '明日方舟剧情全集'
DATA = json.load(open('final.json', encoding='utf-8'))
MEM = json.load(open('memory_final.json', encoding='utf-8'))
MAP = json.load(open(ROOT + '/images/mapping.json', encoding='utf-8'))
MAP2 = json.load(open(ROOT + '/images/map2.json', encoding='utf-8'))
CGMAP = json.load(open(ROOT + '/images/cg_map.json', encoding='utf-8'))
OPSINFO = json.load(open('opinfo.json', encoding='utf-8'))
CHAPTER_OPS = json.load(open('chapter_ops.json', encoding='utf-8'))
CHAPTER_NPC = json.load(open('chapter_npc.json', encoding='utf-8'))
NPC_ART = json.load(open('npc_art.json', encoding='utf-8'))
ENEMIES = json.load(open('enemies_final.json', encoding='utf-8'))
STAGES = json.load(open('stages_final.json', encoding='utf-8'))
ACTS = json.load(open('activities_final.json', encoding='utf-8'))
SUMS = json.load(open('group_summaries.json', encoding='utf-8'))
BRIEF = json.load(open('chapter_sums.json', encoding='utf-8'))
NOTES = json.load(open('chapter_notes.json', encoding='utf-8'))

# 少数特殊玩法/愚人节剧情没有登记出场干员，用本组主题干员兜底，
# 保证每组都至少有一张可点进干员页的高清立绘。
EXTRA_CAST = {
    '沙中之火': ['森蚺'],
    '断罪者的挑战状': ['断罪者'],
    '刻俄柏的灰蕈迷境': ['刻俄柏'],
}

# 个别剧情用带形态后缀的名字，立绘和干员页仍指向本体
ART_ALIAS = {'阿米娅(医疗)': '阿米娅'}

AVATARS = MAP['avatar']
BG = MAP['bg']
HERO = MAP['hero']
GHERO = MAP['group_hero']
PORTRAIT = MAP2['portrait']
NPCMAP = MAP2['npc']

PERFD = {}
try:
    PERFD = json.load(open('perf.json', encoding='utf-8'))
except OSError:
    PERFD = {}
NPC2MAP = {}
try:
    NPC2MAP = json.load(open(ROOT + '/images/npc2_map.json', encoding='utf-8'))
except OSError:
    NPC2MAP = {}


GENERIC_NPC = [('整合运动', '整合运动成员'), ('萨卡兹', '萨卡兹战士'), ('深池', '深池士兵'),
               ('维多利亚士兵', '维多利亚士兵'), ('维多利亚军', '维多利亚士兵'),
               ('罗德岛', '罗德岛干员'), ('近卫局', '近卫局成员'), ('拓荒队', '拓荒队成员'),
               ('感染者骑士', '感染者骑士'), ('幻影弩手', '幻影弩手'), ('盾卫', '盾卫')]


def perf_sprites(names, base):
    """演出播放器立绘映射：显示名 → 高清立绘 / NPC 立绘 / 头像 / 阵营通用立绘"""
    out = {}
    for k in names:
        if k == '？？？':
            continue
        if k in NPC2MAP:
            out[k] = base + 'images/' + NPC2MAP[k]
            continue
        a2 = ART_ALIAS.get(k, k)
        if a2 in PORTRAIT:
            out[k] = base + 'images/portrait/' + PORTRAIT[a2]
        elif a2 in NPCMAP:
            out[k] = base + 'images/npc/' + NPCMAP[a2]
        elif k in AVATARS:
            out[k] = base + 'images/avatar/' + AVATARS[k]
        else:
            # 阵营/职业关键词 → 通用群演立绘（整合运动成员、萨卡兹战士等）
            for kw, gn in GENERIC_NPC:
                if kw in k and gn in NPCMAP:
                    out[k] = base + 'images/npc/' + NPCMAP[gn]
                    break
    return out
ENEMYIMG = MAP2['enemy']
BANNER = MAP2['banner']
OPS = {k for k in OPSINFO}
TYPE_DIR = {'主线': '主线', '支线': '支线', '剧情': '剧情'}
TYPE_DESC = {'主线': '主线剧情', '支线': '支线剧情 / 活动', '剧情': '故事集与特殊剧情'}

CSS = """
:root{--bg:#faf8f4;--fg:#2b2823;--mute:#8b8378;--line:#e3ddd2;--acc:#b0472f;--card:#fffdf9;
--nar:#57514a;--sel:#fff4e6;--fs:16px;--lh:1.85;--fw:400;--rad:12px;
--ff:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;
--spk-s:52%;--spk-l:38%;--spk-l2:48%}
@media (prefers-color-scheme:dark){:root{--bg:#1b1a18;--fg:#ddd8d0;--mute:#8d867c;--line:#33302c;
--acc:#e2705a;--card:#232220;--nar:#a8a29a;--sel:#2e2721;
--spk-s:58%;--spk-l:72%;--spk-l2:80%}}
html[data-theme="light"]{--bg:#faf8f4;--fg:#2b2823;--mute:#8b8378;--line:#e3ddd2;--card:#fffdf9;
--nar:#57514a;--sel:#fff4e6;--spk-s:52%;--spk-l:38%;--spk-l2:48%}
html[data-theme="sepia"]{--bg:#f3e8d0;--fg:#3a3123;--mute:#8b7f6a;--line:#e2d3b4;--card:#fbf3df;--acc:#9a5320;
--nar:#5c523f;--sel:#f6e6c4;--spk-s:48%;--spk-l:34%;--spk-l2:44%}
html[data-theme="green"]{--bg:#e7efe1;--fg:#26301f;--mute:#75836b;--line:#cfdcc4;--card:#f2f7ed;--acc:#3d6b31;
--nar:#4b5943;--sel:#dcebd0;--spk-s:45%;--spk-l:32%;--spk-l2:42%}
html[data-theme="dark"]{--bg:#1b1a18;--fg:#ddd8d0;--mute:#8d867c;--line:#33302c;--card:#232220;--acc:#e2705a;
--nar:#a8a29a;--sel:#2e2721;--spk-s:58%;--spk-l:72%;--spk-l2:80%}
html[data-theme="black"]{--bg:#000;--fg:#cfcac2;--mute:#7e7870;--line:#2a2825;--card:#0e0e0d;--acc:#e2705a;
--nar:#9d968c;--sel:#1c1b19;--spk-s:58%;--spk-l:74%;--spk-l2:82%}
:root{--sat:env(safe-area-inset-top,0px);--sab:env(safe-area-inset-bottom,0px);
--sal:env(safe-area-inset-left,0px);--sar:env(safe-area-inset-right,0px)}
*{box-sizing:border-box}
html{font-size:var(--fs);-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font-size:var(--fs);line-height:var(--lh);
font-weight:var(--fw);font-family:var(--ff);
-webkit-tap-highlight-color:transparent;overscroll-behavior-y:none}
a{color:var(--acc);text-decoration:none}
a:hover{text-decoration:underline}
img{max-width:100%}
.wrap{max-width:44rem;margin:0 auto;padding:0 .95rem 4.5rem;
padding-left:calc(.95rem + var(--sal));padding-right:calc(.95rem + var(--sar));
padding-bottom:calc(4.5rem + var(--sab))}
.topbar{position:sticky;top:0;z-index:30;background:var(--bg);border-bottom:1px solid var(--line);
padding-top:var(--sat)}
.topbar .in{max-width:44rem;margin:0 auto;display:flex;align-items:center;gap:.15rem;
padding:.4rem .6rem;overflow:hidden;padding-left:calc(.6rem + var(--sal));
padding-right:calc(.6rem + var(--sar))}
.topbar .navs{flex:1;min-width:0;display:flex;align-items:center;gap:.15rem;overflow-x:auto;
scrollbar-width:none;-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 1.6rem),transparent);
mask-image:linear-gradient(90deg,#000 calc(100% - 1.6rem),transparent)}
.topbar .navs::-webkit-scrollbar{display:none}
.topbar .acts{flex:none;display:flex;align-items:center;gap:.3rem}
.topbar a{color:var(--mute);font-size:.85rem;padding:.32rem .5rem;border-radius:8px;white-space:nowrap}
.topbar a:hover{color:var(--fg);background:var(--card);text-decoration:none}
.topbar a.on{color:var(--acc);font-weight:700}
.topbar .home{color:var(--fg);font-weight:700}
.topbar .sp{flex:1}
.topbar button{background:var(--card);border:1px solid var(--line);color:var(--fg);border-radius:8px;
font-size:.8rem;padding:.28rem .45rem;cursor:pointer}
header.top{padding:1.6rem 0 .9rem;border-bottom:1px solid var(--line);margin-bottom:1.1rem}
h1{font-size:1.55rem;margin:0 0 .3rem;line-height:1.35;letter-spacing:.02em}
h2{font-size:1.2rem;margin:0 0 .2rem;line-height:1.45}
h3{font-size:1rem}
.sub,.meta{color:var(--mute);font-size:.85rem;margin:.15rem 0}
.sub{font-size:.92rem}
.sum{background:var(--sel);border-left:3px solid var(--acc);border-radius:0 9px 9px 0;
padding:.5rem .75rem;margin:.55rem 0 .15rem;font-size:.9rem;line-height:1.75;color:var(--nar)}
.sum b{color:var(--acc);font-size:.72rem;letter-spacing:.12em;margin-right:.45rem;font-weight:700}
.sum.sm{font-size:.83rem;line-height:1.65;padding:.42rem .62rem;margin:.4rem 0 .1rem;border-left-width:2px}
p.brief{margin:.1rem 0 .25rem;font-size:.83rem;line-height:1.72;color:var(--mute)}
p.brief .bl{color:var(--acc);font-weight:700;font-size:.7rem;letter-spacing:.1em;margin-right:.5rem;
padding:0 .28rem;border:1px solid var(--acc);border-radius:4px;opacity:.85}
p.brief b{color:var(--fg);font-weight:600}
p.brief .sep{margin:0 .4rem;color:var(--line)}
p.brief em{font-style:normal;color:var(--nar)}
p.note{margin:.5rem 0 .35rem;font-size:.9rem;line-height:1.78;color:var(--nar);
padding:.34rem 0 .34rem .62rem;border-left:2px solid var(--acc);background:var(--sel);
border-radius:0 8px 8px 0}
p.note .nl{color:var(--acc);font-weight:700;font-size:.7rem;letter-spacing:.1em;margin-right:.5rem;
vertical-align:.06em}
p.note .nd{color:var(--mute);font-size:.74rem;margin-left:.45rem;white-space:nowrap}
p.note.dlg{color:var(--fg);background:transparent;border-left-style:dashed}
p.note.dlg .nl{color:var(--mute)}
.fbnote{font-size:.74rem;color:var(--mute);margin:-.35rem 0 .85rem}
figure.scene.fbscene{margin:.35rem 0 .4rem}
nav.crumb{font-size:.82rem;color:var(--mute);padding:.7rem 0;display:flex;gap:.35rem;flex-wrap:wrap;
align-items:center}
nav.crumb a{color:var(--mute)}nav.crumb a:hover{color:var(--acc)}
.tag{display:inline-block;font-size:.72rem;color:var(--mute);border:1px solid var(--line);
border-radius:6px;padding:0 .35rem;margin-right:.3rem;line-height:1.6}
.chhead{display:flex;gap:1rem;align-items:flex-end}
.chhead .portrait{width:104px;height:104px;object-fit:cover;object-position:center 12%;
border-radius:var(--rad);border:1px solid var(--line);flex:none;background:var(--card)}
.cover{width:100%;aspect-ratio:12/5;object-fit:cover;object-position:center 25%;
border-radius:var(--rad);border:1px solid var(--line);margin:.9rem 0;display:block;background:var(--card)}
.cast{margin:.5rem 0 1.2rem}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(86px,1fr));gap:.55rem;margin:.7rem 0 1.2rem}
.art{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--card);text-align:center;
display:block;color:var(--fg)}
.art:hover{text-decoration:none;border-color:var(--acc)}
.art img{width:100%;aspect-ratio:3/4;object-fit:cover;object-position:center 10%;display:block;
background:linear-gradient(180deg,var(--sel),var(--card))}
.art span{display:block;font-size:.72rem;line-height:1.35;padding:.25rem .1rem .35rem;color:var(--fg);
overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.art em{display:block;font-size:.66rem;color:var(--mute);font-style:normal;margin-top:-.2rem}
section.ch{border-top:1px solid var(--line);padding-top:1.4rem;margin-top:2.2rem;
content-visibility:auto;contain-intrinsic-size:auto 800px}
section.ch:first-of-type{border-top:0;margin-top:1rem}
h3.sh{font-size:.95rem;color:var(--mute);font-weight:600;margin:1.8rem 0 .7rem;
letter-spacing:.08em;border-left:3px solid var(--acc);padding-left:.6rem}
p{margin:.5rem 0}
p.nar{color:var(--nar)}
p.dlg{display:block;margin:.6rem 0}
p.dlg .nm{color:var(--acc);font-weight:600;margin-right:.5rem}
figure.scene{margin:1.3rem 0;border-radius:10px;overflow:hidden;border:1px solid var(--line)}
figure.scene img{width:100%;max-height:38vh;object-fit:cover;display:block}
figure.cg{margin:1.4rem 0;border-radius:10px;overflow:hidden;border:1px solid var(--line);background:#0d0d0d}
figure.cg img{width:100%;height:auto;display:block}
.opt{border:1px dashed var(--line);background:var(--sel);border-radius:10px;padding:.6rem .8rem;
margin:1rem 0;font-size:.9rem}
.opt b{color:var(--acc);font-weight:600;margin-right:.4rem}
.opt span{display:inline-block;margin:.12rem .8rem .12rem 0}
.pager{display:flex;justify-content:space-between;gap:1rem;margin:1.6rem 0 0;font-size:.9rem}
.pager a{max-width:48%}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--rad);padding:.9rem 1rem;
margin:.8rem 0}
.card h3{margin:0 0 .2rem}
.grp{background:var(--card);border:1px solid var(--line);border-radius:var(--rad);padding:1rem 1.05rem;
margin:.9rem 0}
.grp h3{margin:0;font-size:1.06rem}
.grp .gh{display:flex;gap:.85rem;align-items:center}
.grp .gh img{width:56px;height:56px;border-radius:10px;object-fit:cover;object-position:center 12%;
border:1px solid var(--line);flex:none;background:var(--sel)}
.grp .gn{color:var(--mute);font-size:.8rem;margin:.15rem 0 0}
ol.chs{margin:.7rem 0 0;padding-left:1.35rem;font-size:.92rem}
ol.chs li{margin:.15rem 0;color:var(--mute)}
ol.chs li a{color:var(--fg)}
ol.chs li .wc{font-size:.74rem;color:var(--mute);margin-left:.3rem}
ol.chs li .nl2{display:block;font-size:.78rem;color:var(--mute);line-height:1.55;
margin:.1rem 0 .28rem;padding-left:.1rem;border-left:2px solid var(--line);padding-left:.45rem}
ol.chs li .nl2::before{content:"小结";font-size:.66rem;letter-spacing:.08em;color:var(--acc);
margin-right:.35rem;opacity:.75}
.bar{position:sticky;top:2.55rem;z-index:20;background:var(--bg);border-bottom:1px solid var(--line);
padding:.5rem 0;display:flex;gap:.5rem;align-items:center;flex-wrap:wrap}
#q{flex:1;min-width:9rem;padding:.45rem .7rem;border:1px solid var(--line);border-radius:9px;
background:var(--card);color:var(--fg);font-size:.92rem}
#q:focus{outline:2px solid var(--acc);outline-offset:1px}
select{padding:.42rem .5rem;border:1px solid var(--line);border-radius:9px;background:var(--card);
color:var(--fg);font-size:.85rem;max-width:45vw}
.cnt{color:var(--mute);font-size:.78rem}
.hidden{display:none!important}
table.tb{width:100%;border-collapse:collapse;font-size:.86rem;margin:.4rem 0}
table.tb th,table.tb td{border-bottom:1px solid var(--line);padding:.3rem .35rem;text-align:left;
vertical-align:top}
table.tb th{color:var(--mute);font-weight:600;white-space:nowrap}
.kv{display:grid;grid-template-columns:5.2rem 1fr;gap:.15rem .5rem;font-size:.88rem;margin:.5rem 0}
.kv dt{color:var(--mute)}
.kv dd{margin:0}
.opcard{display:flex;gap:.8rem;align-items:flex-start;padding:.75rem 0;border-bottom:1px solid var(--line)}
.opcard img{width:46px;height:46px;border-radius:50%;flex:none;border:1px solid var(--line)}
.opcard .st{width:8rem;flex:none}
.opcard .st b{display:block;font-size:.94rem}
.opcard .st small{color:var(--mute);font-size:.74rem}
.opcard .ls{font-size:.83rem;line-height:1.7;color:var(--nar)}
.ecard{display:grid;grid-template-columns:64px 1fr;gap:.7rem;padding:.7rem 0;border-bottom:1px solid var(--line);
content-visibility:auto;contain-intrinsic-size:auto 120px}
.ecard img{width:64px;height:64px;object-fit:contain;background:var(--sel);border-radius:10px;
border:1px solid var(--line)}
.ecard b{font-size:.94rem}
.ecard .stats{color:var(--mute);font-size:.76rem;margin-top:.15rem}
.ecard details{font-size:.82rem;color:var(--nar);margin-top:.25rem}
.ecard summary{cursor:pointer;color:var(--mute);font-size:.78rem}
.stg{display:flex;gap:.6rem;align-items:baseline;padding:.45rem 0;border-bottom:1px solid var(--line);
font-size:.9rem;flex-wrap:wrap}
.stg .cd{font-weight:700;color:var(--acc);min-width:4.2rem}
.stg .m{color:var(--mute);font-size:.78rem}
.actcard{display:grid;grid-template-columns:1fr;gap:.5rem;background:var(--card);border:1px solid var(--line);
border-radius:var(--rad);padding:.7rem;margin:.8rem 0;content-visibility:auto;contain-intrinsic-size:auto 220px}
.actcard img{width:100%;aspect-ratio:16/7;object-fit:cover;border-radius:8px;background:var(--sel)}
.actcard h3{margin:.1rem 0;font-size:1rem}
.chipnav{display:flex;flex-wrap:wrap;gap:.3rem;margin:.6rem 0}
.chipnav a{font-size:.8rem;border:1px solid var(--line);border-radius:999px;padding:.15rem .55rem;
color:var(--mute);background:var(--card)}
.chipnav a:hover{color:var(--fg);border-color:var(--acc);text-decoration:none}
.tocbar{position:sticky;top:calc(2.55rem + var(--sat));z-index:19;background:var(--bg);padding:.4rem 0;
border-bottom:1px solid var(--line);display:flex;gap:.5rem;align-items:center}
.tocbar select{flex:1;max-width:none}
.fab{position:fixed;right:calc(.8rem + var(--sar));bottom:calc(.9rem + var(--sab));z-index:40;
width:2.6rem;height:2.6rem;border-radius:50%;
border:1px solid var(--line);background:var(--card);color:var(--fg);font-size:1rem;display:flex;
align-items:center;justify-content:center;box-shadow:0 2px 10px rgba(0,0,0,.12);cursor:pointer}
footer{margin-top:2.6rem;padding-top:.9rem;border-top:1px solid var(--line);color:var(--mute);font-size:.76rem}
footer p{margin:0}footer p+p{margin-top:.55rem}
footer .sig{font-size:.66rem;opacity:.7;letter-spacing:.05em}
@media(max-width:600px){
 .wrap{padding:0 .8rem 4rem;padding-left:calc(.8rem + var(--sal));
 padding-right:calc(.8rem + var(--sar));padding-bottom:calc(4rem + var(--sab))}
 h1{font-size:1.3rem}
 h2{font-size:1.08rem}
 .gallery{grid-template-columns:repeat(auto-fill,minmax(72px,1fr));gap:.45rem}
 .art span{font-size:.66rem}
 .chhead .portrait{width:76px;height:76px}
 .opcard .st{width:6rem}
 .cover{aspect-ratio:4/3}
 figure.scene img{max-height:30vh}
 .stg{font-size:.86rem}
}
/* ---- 平板 / 大屏：放宽正文宽度，放大图与立绘 ---- */
@media(min-width:760px){
 .wrap,.topbar .in{max-width:min(92vw,46rem)}
 header.top{padding:1.9rem 0 1rem}
 .gallery{grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:.68rem}
 .chhead .portrait{width:120px;height:120px}
 figure.scene img{max-height:46vh}
 .card{padding:1.05rem 1.2rem}
}
@media(min-width:1000px){
 .wrap,.topbar .in{max-width:min(90vw,54rem)}
 .gallery{grid-template-columns:repeat(auto-fill,minmax(112px,1fr))}
 figure.scene img{max-height:50vh}
 figure.cg img{max-height:70vh;object-fit:contain}
 .chhead .portrait{width:132px;height:132px}
 h1{font-size:1.7rem}
 h2{font-size:1.28rem}
}
@media(min-width:1400px){
 .wrap,.topbar .in{max-width:min(84vw,64rem)}
 .gallery{grid-template-columns:repeat(auto-fill,minmax(124px,1fr))}
 figure.scene img{max-height:56vh}
}
/* 横屏手机 / 矮屏：压缩纵向留白 */
@media(orientation:landscape) and (max-height:560px){
 header.top{padding:1rem 0 .7rem}
 figure.scene img{max-height:52vh}
 .gallery{grid-template-columns:repeat(auto-fill,minmax(70px,1fr))}
}
/* ---- 说话人配色 ---- */
body.spk1 p.dlg .nm,body.spk1 p.dlg .nm a{color:var(--spk-c,var(--acc))}
body.spk2 p.dlg{color:var(--spk-c,var(--fg))}
body.spk2 p.dlg .nm,body.spk2 p.dlg .nm a{color:var(--spk-c,var(--acc))}
/* ---- 阅读设置面板 ---- */
.fab.set{bottom:calc(4rem + var(--sab));font-size:1.05rem}
.fab:active{transform:scale(.94)}
#sheet{position:fixed;inset:0;z-index:60;display:none}
#sheet.on{display:block}
#sheet .mask{position:absolute;inset:0;background:rgba(0,0,0,.42)}
#sheet .panel{position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:100%;max-width:540px;
max-height:88vh;overflow:auto;background:var(--bg);border:1px solid var(--line);border-bottom:0;
border-radius:20px 20px 0 0;padding:.4rem 1.05rem calc(.9rem + env(safe-area-inset-bottom));
box-shadow:0 -12px 44px rgba(0,0,0,.22);animation:up .22s cubic-bezier(.2,.8,.2,1)}
@keyframes up{from{transform:translateX(-50%) translateY(26px);opacity:.4}
to{transform:translateX(-50%) translateY(0);opacity:1}}
#sheet .grab{width:2.6rem;height:.26rem;border-radius:99px;background:var(--line);margin:.1rem auto .55rem}
#sheet .hd{display:flex;align-items:center;gap:.5rem}
#sheet .hd h3{margin:0;font-size:1rem;letter-spacing:.02em}
#sheet .hd .x{margin-left:auto;border:0;background:transparent;color:var(--mute);font-size:.95rem;
cursor:pointer;width:1.8rem;height:1.8rem;border-radius:50%;line-height:1}
#sheet .hd .x:hover{background:var(--sel);color:var(--fg)}
#sheet .pv{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.6rem .75rem;
margin:.6rem 0 .1rem}
#sheet .pv .who{font-size:.76rem;font-weight:600;color:var(--acc);margin-bottom:.2rem;letter-spacing:.03em}
#sheet .pv p{margin:0;color:var(--nar);font-size:calc(var(--fs) * .95);line-height:var(--lh)}
#sheet .sec{padding:.6rem 0;border-bottom:1px dashed var(--line)}
#sheet .sec:last-of-type{border-bottom:0}
#sheet .lbl{display:flex;align-items:baseline;justify-content:space-between;font-size:.76rem;
color:var(--mute);margin-bottom:.42rem;letter-spacing:.04em}
#sheet .lbl b{color:var(--fg);font-size:.82rem;font-weight:600;letter-spacing:0}
#sheet .stp{display:grid;grid-template-columns:2.3rem 1fr 2.3rem;gap:.5rem;align-items:center}
#sheet .stp button{height:1.9rem;border:1px solid var(--line);border-radius:9px;background:var(--card);
color:var(--fg);font-size:.82rem;cursor:pointer}
#sheet .stp button:hover{border-color:var(--acc);color:var(--acc)}
#sheet .stp input{width:100%;accent-color:var(--acc);height:1.3rem}
#sheet .seg{display:flex;gap:.35rem;flex-wrap:wrap}
#sheet .seg button{flex:1;min-width:3.2rem;padding:.42rem .3rem;border:1px solid var(--line);
border-radius:9px;background:var(--card);color:var(--fg);font-size:.78rem;cursor:pointer;
transition:.12s;white-space:nowrap}
#sheet .seg button:hover{border-color:var(--acc)}
#sheet .seg button.on{background:var(--acc);color:#fff;border-color:transparent;
box-shadow:0 2px 9px rgba(0,0,0,.14)}
#sheet .th{display:flex;gap:.4rem}
#sheet .th button{flex:1;height:2.85rem;border-radius:11px;border:1px solid var(--line);cursor:pointer;
font-size:.66rem;display:flex;align-items:flex-end;justify-content:center;padding:0 0 .22rem;
color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.5);transition:.12s;letter-spacing:.03em}
#sheet .th button:hover{transform:translateY(-1px)}
#sheet .th button.on{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc) inset}
#sheet .acc{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap}
#sheet .acc i{width:1.45rem;height:1.45rem;border-radius:50%;cursor:pointer;
border:1px solid rgba(0,0,0,.14);display:inline-block;transition:.12s}
#sheet .acc i:hover{transform:scale(1.12)}
#sheet .acc i.on{box-shadow:0 0 0 2px var(--bg),0 0 0 3.5px var(--acc)}
#sheet .acc input[type=color]{width:2rem;height:1.85rem;border:1px solid var(--line);border-radius:9px;
background:var(--card);padding:0;cursor:pointer}
#sheet .acc button{border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:9px;
padding:.38rem .55rem;font-size:.76rem;cursor:pointer}
#sheet .acc button:hover{border-color:var(--acc)}
#sheet .foot{display:flex;gap:.55rem;margin-top:.8rem}
#sheet .foot button{flex:1;padding:.6rem;border-radius:11px;border:1px solid var(--line);
background:var(--card);color:var(--fg);font-size:.86rem;cursor:pointer}
#sheet .foot button.pri{background:var(--acc);color:#fff;border-color:transparent;font-weight:600}
.sy{display:flex;flex-direction:column;gap:.42rem;margin-top:.15rem}
.sy input{width:100%;padding:.45rem .6rem;border:1px solid var(--line);border-radius:9px;
background:var(--card);color:var(--fg);font-size:.82rem}
.sy input:focus{outline:2px solid var(--acc);outline-offset:1px}
.syb{display:flex;gap:.4rem;margin-top:.45rem;flex-wrap:wrap}
.syb button{flex:1;min-width:5.2rem;padding:.42rem .4rem;border:1px solid var(--line);border-radius:9px;
background:var(--card);color:var(--fg);font-size:.78rem;cursor:pointer}
.syb button:hover{border-color:var(--acc);color:var(--acc)}
.syhint{color:var(--mute);font-size:.72rem;line-height:1.65;margin:.5rem 0 0}
@media(max-width:600px){
 #sheet .panel{max-width:none;border-radius:16px 16px 0 0;padding-left:.9rem;padding-right:.9rem}
 #sheet .seg button{min-width:2.7rem;font-size:.74rem;padding:.4rem .2rem}
 #sheet .th button{height:2.45rem;font-size:.6rem}
 #sheet .pv p{font-size:calc(var(--fs) * .92)}
}
/* ---- 书签 / 阅读进度 ---- */
#rdtoast{position:fixed;left:50%;bottom:5rem;transform:translate(-50%,10px);z-index:80;
background:rgba(28,26,24,.93);color:#fff;font-size:.8rem;padding:.5rem .95rem;border-radius:999px;
opacity:0;pointer-events:none;transition:.22s;max-width:86vw;text-align:center}
#rdtoast.on{opacity:1;transform:translate(-50%,0)}
.resume{position:fixed;left:calc(.8rem + var(--sal));bottom:calc(3.7rem + var(--sab));z-index:45;
display:flex;align-items:center;gap:.4rem;background:var(--card);border:1px solid var(--line);
border-radius:999px;padding:.4rem .35rem .4rem .8rem;font-size:.78rem;
box-shadow:0 4px 18px rgba(0,0,0,.16);max-width:calc(100vw - 5.6rem);
transition:opacity .55s,transform .55s}
.resume.fade{opacity:0;transform:translateY(8px);pointer-events:none}
.resume a{color:var(--fg);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:15rem}
.resume .x{border:0;background:transparent;color:var(--mute);font-size:.82rem;cursor:pointer;padding:.1rem .25rem}
#bmsheet{position:fixed;inset:0;z-index:62;display:none}
#bmsheet.on{display:block}
#bmsheet .mask{position:absolute;inset:0;background:rgba(0,0,0,.42)}
#bmsheet .panel{position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:100%;max-width:540px;
max-height:82vh;overflow:auto;background:var(--bg);border:1px solid var(--line);border-bottom:0;
border-radius:20px 20px 0 0;padding:.6rem 1rem calc(1rem + var(--sab));
box-shadow:0 -10px 40px rgba(0,0,0,.22);animation:up .2s ease-out}
#bmsheet .grab{width:2.6rem;height:.26rem;border-radius:99px;background:var(--line);margin:.1rem auto .55rem}
#bmsheet .hd{display:flex;align-items:center;gap:.5rem}
#bmsheet .hd h3{margin:0;font-size:1rem}
#bmsheet .hd .x{margin-left:auto;border:0;background:transparent;color:var(--mute);font-size:.95rem;
cursor:pointer;width:1.9rem;height:1.9rem;border-radius:9px}
#bmsheet .hd .x:hover{background:var(--sel);color:var(--fg)}
.bm-add{width:100%;margin:.55rem 0 .2rem;padding:.6rem;border-radius:11px;border:1px dashed var(--line);
background:var(--card);color:var(--fg);font-size:.88rem;cursor:pointer}
.bm-add:hover{border-color:var(--acc);color:var(--acc)}
.bm-list{display:flex;flex-direction:column}
.bm-item{display:flex;gap:.5rem;align-items:flex-start;padding:.62rem 0;border-bottom:1px solid var(--line)}
.bm-item:last-child{border-bottom:0}
.bm-item a{flex:1;min-width:0;color:var(--fg);font-size:.9rem;line-height:1.45}
.bm-item a:hover{color:var(--acc);text-decoration:none}
.bm-item a b{font-weight:600;display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bm-item a small{display:block;color:var(--mute);font-size:.72rem;margin-top:.12rem}
.bm-item .del{border:0;background:transparent;color:var(--mute);font-size:.8rem;cursor:pointer;
padding:.25rem .35rem;border-radius:8px}
.bm-item .del:hover{background:var(--sel);color:var(--acc)}
.bm-empty{color:var(--mute);font-size:.84rem;line-height:1.75;padding:.9rem 0}
#rdhome .rdk{display:flex;align-items:center;gap:.7rem}
#rdhome .rdk b{font-size:.92rem;font-weight:600}
#rdhome .rdk span{color:var(--mute);font-size:.78rem}
.sr{padding:.62rem 0;border-bottom:1px solid var(--line)}
.sr .sh{display:flex;gap:.5rem;align-items:baseline;font-size:.76rem;color:var(--mute);margin-bottom:.18rem}
.sr .sh a{color:var(--mute)}
.sr .st{font-size:.85rem;line-height:1.65;color:var(--nar);margin:0}
.sr .st b{color:var(--acc);font-weight:600;margin-right:.4rem}
mark{background:var(--sel);color:var(--fg);border-bottom:1px solid var(--acc);padding:0 .05em}
.sechit{display:flex;gap:.5rem;align-items:baseline;padding:.4rem 0;border-bottom:1px dashed var(--line);
font-size:.86rem}
.sechit small{color:var(--mute);font-size:.72rem}
:root{--c0:#b03030;--c1:#a85400;--c2:#8a6a00;--c3:#5c7a00;--c4:#2f7a3e;--c5:#0b7068;--c6:#16609c;--c7:#3b4fa8;--c8:#6f3fa8;--c9:#a33078;--c10:#8a4a2a;--c11:#4a6572;--c12:#9c3b1e;--c13:#2b6f8a;}
@media (prefers-color-scheme:dark){:root{--c0:#ff8b84;--c1:#f0a35e;--c2:#d8c05a;--c3:#b7cf6a;--c4:#86d68a;--c5:#5fd3c4;--c6:#7cc0ff;--c7:#a9b3ff;--c8:#c9a6ff;--c9:#ff9ed0;--c10:#d9a883;--c11:#a9c4d2;--c12:#ff9c73;--c13:#8fd0e8;}}
html[data-theme="light"]{--c0:#b03030;--c1:#a85400;--c2:#8a6a00;--c3:#5c7a00;--c4:#2f7a3e;--c5:#0b7068;--c6:#16609c;--c7:#3b4fa8;--c8:#6f3fa8;--c9:#a33078;--c10:#8a4a2a;--c11:#4a6572;--c12:#9c3b1e;--c13:#2b6f8a;}
html[data-theme="sepia"]{--c0:#b03030;--c1:#a85400;--c2:#8a6a00;--c3:#5c7a00;--c4:#2f7a3e;--c5:#0b7068;--c6:#16609c;--c7:#3b4fa8;--c8:#6f3fa8;--c9:#a33078;--c10:#8a4a2a;--c11:#4a6572;--c12:#9c3b1e;--c13:#2b6f8a;}
html[data-theme="green"]{--c0:#b03030;--c1:#a85400;--c2:#8a6a00;--c3:#5c7a00;--c4:#2f7a3e;--c5:#0b7068;--c6:#16609c;--c7:#3b4fa8;--c8:#6f3fa8;--c9:#a33078;--c10:#8a4a2a;--c11:#4a6572;--c12:#9c3b1e;--c13:#2b6f8a;}
html[data-theme="dark"]{--c0:#ff8b84;--c1:#f0a35e;--c2:#d8c05a;--c3:#b7cf6a;--c4:#86d68a;--c5:#5fd3c4;--c6:#7cc0ff;--c7:#a9b3ff;--c8:#c9a6ff;--c9:#ff9ed0;--c10:#d9a883;--c11:#a9c4d2;--c12:#ff9c73;--c13:#8fd0e8;}
html[data-theme="ark"]{--bg:#0d0e10;--fg:#e7e4dd;--mute:#8b8880;--line:#2a2d31;--card:#15171a;--nar:#b8b3a9;--sel:#1d1a13;--acc:#e8a33d;--spk-s:55%;--spk-l:72%;--spk-l2:80%}
html[data-theme="ink"]{--bg:#f4f1e8;--fg:#1f1d19;--mute:#7d776a;--line:#ddd7c8;--card:#fbf8f0;--nar:#4d483f;--sel:#e9e3d1;--acc:#2f5d50;--spk-s:45%;--spk-l:32%;--spk-l2:42%}
html[data-theme="terminal"]{--bg:#07110b;--fg:#b8f0c8;--mute:#6f9c7f;--line:#1e3a28;--card:#0c1a12;--nar:#8fc7a2;--sel:#0f2418;--acc:#46d17f;--spk-s:60%;--spk-l:70%;--spk-l2:80%}
html[data-theme="black"]{--c0:#ff8b84;--c1:#f0a35e;--c2:#d8c05a;--c3:#b7cf6a;--c4:#86d68a;--c5:#5fd3c4;--c6:#7cc0ff;--c7:#a9b3ff;--c8:#c9a6ff;--c9:#ff9ed0;--c10:#d9a883;--c11:#a9c4d2;--c12:#ff9c73;--c13:#8fd0e8;}
p.dlg[data-c="0"]{--spk-c:var(--c0)}
p.dlg[data-c="1"]{--spk-c:var(--c1)}
p.dlg[data-c="2"]{--spk-c:var(--c2)}
p.dlg[data-c="3"]{--spk-c:var(--c3)}
p.dlg[data-c="4"]{--spk-c:var(--c4)}
p.dlg[data-c="5"]{--spk-c:var(--c5)}
p.dlg[data-c="6"]{--spk-c:var(--c6)}
p.dlg[data-c="7"]{--spk-c:var(--c7)}
p.dlg[data-c="8"]{--spk-c:var(--c8)}
p.dlg[data-c="9"]{--spk-c:var(--c9)}
p.dlg[data-c="10"]{--spk-c:var(--c10)}
p.dlg[data-c="11"]{--spk-c:var(--c11)}
p.dlg[data-c="12"]{--spk-c:var(--c12)}
p.dlg[data-c="13"]{--spk-c:var(--c13)}

/* ---- 视觉收紧：更小的圆角、更薄的描边、更克制的强调 ---- */
.card,.grp,.opt,.actcard,figure.scene,figure.cg,.cover,.chhead .portrait{border-radius:5px}
.art{border-radius:4px}
#q,.topbar button,.topbar a,.chipnav a,.stg,.kv,.sheet .panel{border-radius:6px}
.sum,.sum.sm,p.note{border-radius:0 4px 4px 0}
.sum{border-left-width:2px}
p.note{border-left-width:2px;background:transparent;padding-left:.7rem}
.fab{box-shadow:0 1px 6px rgba(0,0,0,.18)}
h1,h2{letter-spacing:.01em}
.meta,.sub,.fbnote,.cnt{letter-spacing:.01em}
#sheet .th{display:grid;grid-template-columns:repeat(5,1fr);gap:.35rem}
#sheet .th button{height:2.2rem;border-radius:5px;font-size:.6rem;font-weight:600}
#sheet .th button[data-th=""]{text-shadow:0 1px 2px rgba(0,0,0,.7)}
/* ---- v2.9：图片放大 / 章节指示 / 全部页面 / 章节单 ---- */
#lb{position:fixed;inset:0;z-index:120;display:none;background:rgba(2,3,4,.94)}
#lb.on{display:block}
#lbin{position:absolute;inset:0;overflow:auto;-webkit-overflow-scrolling:touch;
display:flex;align-items:flex-start;justify-content:center;padding:2.6rem .4rem calc(2.4rem + var(--sab))}
#lb img{display:block;max-width:100%;margin:auto;border-radius:4px}
#lb.z img{max-width:none}
#lb .lbx{position:fixed;top:calc(.55rem + var(--sat));right:calc(.55rem + var(--sar));width:2.3rem;height:2.3rem;
border-radius:50%;border:1px solid rgba(255,255,255,.28);background:rgba(18,19,22,.72);color:#eee;
font-size:1rem;cursor:pointer;z-index:2;line-height:1}
#lb .lbt{position:fixed;left:0;right:0;bottom:calc(.7rem + var(--sab));text-align:center;color:#cfcac2;
font-size:.72rem;opacity:.78;pointer-events:none;text-shadow:0 1px 4px rgba(0,0,0,.6);letter-spacing:.02em}
.rdchip{position:fixed;left:calc(.75rem + var(--sal));bottom:calc(.8rem + var(--sab));z-index:44;
display:flex;align-items:center;gap:.45rem;background:rgba(12,13,15,.82);border:1px solid rgba(255,255,255,.16);
color:var(--fg);border-radius:999px;padding:.44rem .8rem;font-size:.78rem;cursor:pointer;
box-shadow:0 3px 12px rgba(0,0,0,.3);max-width:min(60vw,17rem);backdrop-filter:blur(6px)}
.rdchip b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.rdchip i{font-style:normal;color:var(--mute);flex:none;font-size:.72rem}
.rdchip.hide{display:none}
.rdchip:active{transform:scale(.97)}
p.brief a{color:var(--fg);font-weight:600;text-decoration:none;border-bottom:1px dotted var(--line)}
p.brief a:hover{color:var(--acc);border-color:var(--acc)}
.chipnav.chnum{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-bottom:.2rem;margin-bottom:.2rem}
.chipnav.chnum::-webkit-scrollbar{display:none}
.chipnav.chnum a{flex:none;min-width:2rem;text-align:center}
.chipnav.chnum a.on{color:var(--acc);border-color:var(--acc);font-weight:700}
#nvsheet,#chs{position:fixed;inset:0;z-index:63;display:none}
#nvsheet.on,#chs.on{display:block}
#nvsheet .mask,#chs .mask{position:absolute;inset:0;background:rgba(0,0,0,.42)}
#nvsheet .panel,#chs .panel{position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:100%;max-width:540px;
max-height:86vh;overflow:auto;background:var(--bg);border:1px solid var(--line);border-bottom:0;
border-radius:20px 20px 0 0;padding:.4rem 1.05rem calc(1rem + env(safe-area-inset-bottom));
box-shadow:0 -12px 44px rgba(0,0,0,.22);animation:up .22s cubic-bezier(.2,.8,.2,1)}
#nvsheet .grab,#chs .grab{width:2.6rem;height:.26rem;border-radius:99px;background:var(--line);margin:.1rem auto .55rem}
#nvsheet .hd,#chs .hd{display:flex;align-items:center;gap:.5rem}
#nvsheet .hd h3,#chs .hd h3{margin:0;font-size:1rem;letter-spacing:.02em}
#nvsheet .hd .x,#chs .hd .x{margin-left:auto;border:0;background:transparent;color:var(--mute);font-size:.95rem;
cursor:pointer;width:1.8rem;height:1.8rem;border-radius:50%;line-height:1}
#nvsheet .hd .x:hover,#chs .hd .x:hover{background:var(--sel);color:var(--fg)}
#nvsheet .nv{display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem;margin:.6rem 0 .3rem}
#nvsheet .nv a{display:flex;flex-direction:column;align-items:center;justify-content:center;
padding:.9rem .3rem;border:1px solid var(--line);border-radius:12px;background:var(--card);
color:var(--fg);font-size:.86rem;font-weight:600;text-decoration:none}
#nvsheet .nv a:active{transform:scale(.97)}
#nvsheet .nv a.on{border-color:var(--acc);color:var(--acc)}
#chs .list{margin:.5rem 0 .3rem}
#chs .list a{display:flex;gap:.6rem;align-items:baseline;padding:.52rem .55rem;border-radius:9px;
color:var(--fg);text-decoration:none;border-bottom:1px dashed var(--line)}
#chs .list a:last-child{border-bottom:0}
#chs .list a i{font-style:normal;color:var(--mute);font-size:.74rem;flex:none;min-width:1.7rem}
#chs .list a span{font-size:.87rem;line-height:1.5;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#chs .list a.on{background:var(--sel)}
#chs .list a.on i,#chs .list a.on span{color:var(--acc);font-weight:600}
/* ---- v2.9：剧情演出悬浮播放器 ---- */
#pfwin{position:fixed;z-index:70;width:340px;height:280px;background:#000;border:1px solid var(--line);
border-radius:12px;overflow:hidden;box-shadow:0 10px 44px rgba(0,0,0,.5);will-change:transform}\n#pfwin.dragging .pfspr{transition:none!important}\n#pfwin.dragging .pfbox{backdrop-filter:none}\n#pfwin.dragging .pfbg{transition:none}
#pfwin .pfstage{position:absolute;inset:0;overflow:hidden;background:
 radial-gradient(circle at 50% 30%,#141822 0%,#07090d 100%);cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
#pfwin .pfstage.drag{cursor:grabbing}
#pfwin .pfbg{position:absolute;inset:0;background-size:cover;background-position:center;opacity:.55;
filter:brightness(.8);transition:background-image .3s,opacity .3s}
#pfwin .pfbg.cg{opacity:1;filter:none;background-size:contain;background-repeat:no-repeat;
background-position:center}
#pfwin .pfspr{position:absolute;bottom:12%;height:72%;width:42%;background-size:contain;
background-repeat:no-repeat;background-position:bottom center;transform:translateX(-50%);
transition:left .28s,opacity .28s,filter .28s;will-change:left}
#pfwin .pfspr.dim{opacity:.4;filter:brightness(.4) saturate(.85)}
#pfwin .pfspr.lit{opacity:1;filter:brightness(1.06) drop-shadow(0 6px 14px rgba(0,0,0,.55))}
#pfwin .pfspr.none{opacity:0}
#pfwin .pfspr.ghost{
border-radius:16px 16px 0 0;display:flex;align-items:flex-end;justify-content:center;
color:#8d97a8;font-size:.62rem;padding-bottom:6px;text-align:center;
text-shadow:0 1px 4px rgba(0,0,0,.9)}
#pfwin .pfbox{position:absolute;left:0;right:0;bottom:0;background:rgba(8,9,12,.8);
padding:.4rem .6rem .5rem;backdrop-filter:blur(4px)}
#pfwin .pfname{font-size:.72rem;font-weight:700;color:var(--acc);margin-bottom:.12rem}
#pfwin .pftext{font-size:.8rem;line-height:1.55;color:var(--fg);min-height:2.4em;max-height:4.3em;overflow:hidden}
#pfwin .pftext.pfnar{color:#b9c4d4}
#pfwin .pfbar{position:absolute;top:0;left:0;right:0;display:flex;align-items:center;gap:.28rem;cursor:move;
padding:.28rem .4rem;background:linear-gradient(rgba(0,0,0,.6),transparent);z-index:5}
#pfwin .pfbar button{border:1px solid rgba(255,255,255,.25);background:rgba(15,16,20,.65);color:#eee;
border-radius:7px;font-size:.72rem;padding:.18rem .45rem;cursor:pointer;font-family:inherit}
#pfwin .pfbar button:hover{border-color:var(--acc);color:var(--acc)}
#pfwin .pfbar .sp{flex:1}
#pfwin .pfbar .minb,#pfwin .pfbar .xb{width:1.5rem;height:1.5rem;padding:0;text-align:center}
#pfwin .pfprog{position:absolute;top:.34rem;left:.4rem;font-size:.66rem;color:#aeb6c2;z-index:5;
text-shadow:0 1px 3px rgba(0,0,0,.7);pointer-events:none}
#pfwin .pfrs{position:absolute;right:0;bottom:0;width:26px;height:26px;cursor:nwse-resize;z-index:6;
background:linear-gradient(135deg,transparent 50%,rgba(255,255,255,.5) 50%)}
#pfmin{position:fixed;right:calc(.8rem + var(--sar));bottom:calc(7.6rem + var(--sab));z-index:69;
border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:999px;
padding:.4rem .85rem;font-size:.78rem;cursor:pointer;box-shadow:0 4px 16px rgba(0,0,0,.25);display:none}
body.pfnovel .pfmark{background:var(--sel);border-radius:8px;box-shadow:0 0 0 2px var(--sel)}
html.prehide body{visibility:hidden}
html.prehide body{visibility:hidden}
body.pfnovel #pfwin .pfbox{display:none}
"""

JS = """
<script>
(function(){
 var D={fs:16,lh:185,fw:400,ff:0,th:'',acc:'',spk:1};
 var FF=[['系统默认','"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif'],
         ['黑体','"PingFang SC","Microsoft YaHei","Heiti SC","Noto Sans CJK SC",sans-serif'],
         ['宋体','"Songti SC","SimSun","Noto Serif CJK SC",serif'],
         ['圆体','"Yuanti SC","PingFang SC","Microsoft YaHei",sans-serif']];
 var K='rd_settings',S={};
 try{S=JSON.parse(localStorage.getItem(K)||'{}')||{}}catch(e){S={}}
 for(var k in D){if(!(k in S))S[k]=D[k]}
 var R=document.documentElement;
 function $(id){return document.getElementById(id)}
 function mark(sel, k){
  var bs = document.querySelectorAll(sel + ' [data-v]');
  for (var i = 0; i < bs.length; i++) bs[i].classList.toggle('on', String(bs[i].dataset.v) === String(S[k]));
 }
 var FWN = {300:'细', 400:'常规', 500:'中等', 600:'中粗', 700:'粗'};
 function sync(){
  if($('sFs')) $('sFs').value = S.fs;
  if($('vFs')) $('vFs').textContent = S.fs + ' px';
  if($('vLh')) $('vLh').textContent = (S.lh / 100).toFixed(2);
  if($('vFw')) $('vFw').textContent = FWN[S.fw] || S.fw;
  mark('#sLhSeg', 'lh'); mark('#sFwSeg', 'fw'); mark('#sFfSeg', 'ff'); mark('#sSpkSeg', 'spk');
  var tw = document.querySelectorAll('#sTh button');
  for (var i = 0; i < tw.length; i++) tw[i].classList.toggle('on', tw[i].dataset.th === S.th);
  var as = document.querySelectorAll('#acc i');
  for (var i = 0; i < as.length; i++) as[i].classList.toggle('on', (as[i].dataset.c || '').toLowerCase() === (S.acc || '').toLowerCase());
  if($('sAcc') && S.acc) $('sAcc').value = S.acc;
 }
 function apply(){
  R.style.setProperty('--fs',S.fs+'px');
  R.style.setProperty('--lh',(S.lh/100).toFixed(2));
  R.style.setProperty('--fw',S.fw);
  R.style.setProperty('--ff',FF[S.ff][1]);
  if(S.acc){R.style.setProperty('--acc',S.acc)}else{R.style.removeProperty('--acc')}
  if(S.th){R.setAttribute('data-theme',S.th)}else{R.removeAttribute('data-theme')}
  if(window.rdThemes){
   var t = window.rdThemes[S.th || ''] || null;
   var mc = document.querySelector('meta[name="theme-color"]');
   if(t){ R.style.background = t; if(mc) mc.content = t; }
   else { R.style.removeProperty('background'); if(mc) mc.content = '#faf8f4'; }
  }
  document.body.classList.toggle('spk1',+S.spk===1);
  document.body.classList.toggle('spk2',+S.spk===2);
  try{localStorage.setItem(K,JSON.stringify(S))}catch(e){}
  sync();
 }
 window.rdApply=apply;
 window.rdSet=function(k,v){S[k]=v;apply()};
 window.rdReset=function(){S={};for(var k in D){S[k]=D[k]}apply()};
 window.fsUp=function(){S.fs=Math.min(26,S.fs+1);apply()};
 window.fsDn=function(){S.fs=Math.max(13,S.fs-1);apply()};
 window.openSheet=function(){var s=$('sheet');if(s){s.classList.add('on')}};
 window.closeSheet=function(){var s=$('sheet');if(s){s.classList.remove('on')}};
 function seg(sel, k, cast){
  var el = document.querySelector(sel);
  if(!el) return;
  el.onclick = function(e){
   var b = e.target.closest('button');
   if(!b || b.dataset.v === undefined) return;
   S[k] = cast ? cast(b.dataset.v) : b.dataset.v;
   apply();
  };
 }
 function bind(){
  if($('sFs')) $('sFs').oninput = function(){ S.fs = +this.value; apply(); };
  seg('#sLhSeg', 'lh', Number); seg('#sFwSeg', 'fw', Number);
  seg('#sFfSeg', 'ff', Number); seg('#sSpkSeg', 'spk', Number);
  var th = document.querySelectorAll('#sTh button');
  for (var i = 0; i < th.length; i++) th[i].onclick = function(){ S.th = this.dataset.th; apply(); };
  var as = document.querySelectorAll('#acc i');
  for (var i = 0; i < as.length; i++) as[i].onclick = function(){ S.acc = this.dataset.c; apply(); };
  if($('sAcc')) $('sAcc').oninput = function(){ S.acc = this.value; apply(); };
  if($('accOff')) $('accOff').onclick = function(){ S.acc = ''; apply(); };
  if($('rsReset')) $('rsReset').onclick = function(){ rdReset(); };
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') closeSheet(); });
 }
 if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){bind();apply()})}
 else{bind();apply()}
})();
function bindSearch(inputSel,itemSel,parentSel,cntSel){
 var q=document.querySelector(inputSel);if(!q)return;
 function run(){var v=q.value.trim().toLowerCase(),shown=0;
  var items=document.querySelectorAll(itemSel);
  for(var i=0;i<items.length;i++){var el=items[i];
   var s=(el.dataset.s||el.textContent||'').toLowerCase();
   var hit=!v||s.indexOf(v)>=0;
   el.classList.toggle('hidden',!hit);if(hit)shown++;}
  if(parentSel){document.querySelectorAll(parentSel).forEach(function(p){
   var any=p.querySelectorAll(itemSel+':not(.hidden)').length>0;
   p.classList.toggle('hidden',!any);});}
  var c=document.querySelector(cntSel);if(c)c.textContent=v?shown+' 项匹配':'';}
 q.addEventListener('input',run);run();
}
</script>
"""


JS_BM = """
<script>
(function(){
 var RK='rd_pos',LK='rd_last',BK='rd_marks',MAXB=120;
 function $(id){return document.getElementById(id)}
 function ls(k,d){try{var v=JSON.parse(localStorage.getItem(k)||'null');return v==null?d:v}catch(e){return d}}
 function lss(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
 function esc(x){return String(x).replace(/[&<>"]/g,function(c){
  return c==='&'?'&amp;':c==='<'?'&lt;':c==='>'?'&gt;':'&quot;'})}
 function secs(){return [].slice.call(document.querySelectorAll('section.ch'))}
 function pageName(){return (document.title||'').split(' · ')[0]||'未命名'}
 function pkey(){return location.pathname}
 function secTitle(sec){if(!sec)return '';
  var h=sec.querySelector('h2');if(!h)return sec.id||'';
  var c=h.cloneNode(true),m=c.querySelector('.meta');if(m&&m.parentNode)m.parentNode.removeChild(m);
  return (c.textContent||'').trim()}
 function curSec(){var a=secs();if(!a.length)return null;var y=(window.pageYOffset||0)+100,b=null;
  for(var i=0;i<a.length;i++){var t=a[i].getBoundingClientRect().top+(window.pageYOffset||0);
   if(t<=y)b=a[i];else break}
  return b||a[0]}
 function pos(){var s=curSec(),a=secs(),y=Math.round(window.pageYOffset||0);
  if(!s)return {p:pkey(),t:pageName(),c:pageName(),a:'',i:0,n:0,off:y,y:y,ts:Date.now()};
  var top=s.getBoundingClientRect().top+(window.pageYOffset||0);
  return {p:pkey(),t:pageName(),c:secTitle(s),a:s.id||'',i:a.indexOf(s)+1,n:a.length,
   off:Math.max(0,Math.round(y-top)),y:y,ts:Date.now()}}
 function goTo(a,off){off=off||0;var el=a?document.getElementById(a):null;
  if(el){el.scrollIntoView(true);window.setTimeout(function(){window.scrollBy(0,off)},170)}
  else{window.scrollTo(0,off)}}
 function save(){var r=pos(),all=ls(RK,{});all[r.p]=r;
  var ks=Object.keys(all);
  if(ks.length>80){ks.sort(function(x,y){return (all[x].ts||0)-(all[y].ts||0)});
   for(var i=0;i<ks.length-80;i++)delete all[ks[i]]}
  lss(RK,all);lss(LK,r)}
 var tid=null,moved=false;
 window.addEventListener('scroll',function(){moved=true;
  if(tid)return;tid=setTimeout(function(){tid=null;if(moved)save()},1200)},{passive:true});
 window.addEventListener('pagehide',function(){if(moved)save()});
 document.addEventListener('visibilitychange',function(){if(document.hidden&&moved)save()});
 var lastY=window.pageYOffset||0;
 window.setInterval(function(){if(document.hidden)return;
  var y=window.pageYOffset||0;
  if(Math.abs(y-lastY)>40){moved=true;lastY=y}
  if(moved)save()},5000);
 function toast(m){var t=$('rdtoast');
  if(!t){t=document.createElement('div');t.id='rdtoast';document.body.appendChild(t)}
  t.textContent=m;t.className='on';clearTimeout(toast.t);
  toast.t=setTimeout(function(){t.className=''},1900)}
 function ago(ts){var d=(Date.now()-ts)/1000;
  if(d<90)return '刚刚';if(d<3600)return Math.floor(d/60)+' 分钟前';
  if(d<86400)return Math.floor(d/3600)+' 小时前';
  if(d<1728000)return Math.floor(d/86400)+' 天前';
  var t=new Date(ts);return (t.getMonth()+1)+' 月 '+t.getDate()+' 日'}
 function renderBM(){var box=$('bmList');if(!box)return;
  var all=ls(BK,[]).filter(function(x){return !x.del});box.innerHTML='';
  if(!all.length){var p=document.createElement('p');p.className='bm-empty';
   p.textContent='还没有书签。读到想记住的地方，点上面的「收藏当前位置」；以后在这里一点就能跳回来。';
   box.appendChild(p);return}
  all.forEach(function(x){
   var row=document.createElement('div');row.className='bm-item';
   var a=document.createElement('a');a.href=x.p+'#bm-'+x.id;
   var b=document.createElement('b');b.textContent=x.c||x.t;a.appendChild(b);
   var sm=document.createElement('small');
   sm.textContent=x.t+(x.n?' · 第 '+x.i+'/'+x.n+' 篇':'')+' · '+ago(x.ts);
   a.appendChild(sm);
   var del=document.createElement('button');del.className='del';del.textContent='✕';
   del.title='删除这条书签';
   del.onclick=function(ev){ev.preventDefault();ev.stopPropagation();delBM(x.id)};
   row.appendChild(a);row.appendChild(del);box.appendChild(row)})}
 function addBM(){var r=pos();
  r.id='b'+Date.now().toString(36)+Math.floor(Math.random()*46656).toString(36);
  var all=ls(BK,[]);all=all.filter(function(x){return !(x.p===r.p&&x.a===r.a)});
  all.unshift(r);if(all.length>MAXB)all=all.slice(0,MAXB);
  lss(BK,all);renderBM();toast('已收藏：'+(r.c||r.t))}
 function delBM(id){var all=ls(BK,[]),hit=null;
  all=all.filter(function(x){if(x.id===id){hit=x;return false}return true});
  if(hit){hit.del=1;hit.ts=Date.now();all.push(hit)}
  lss(BK,all);renderBM();toast('已删除书签')}
 window.openBM=function(){renderBM();var s=$('bmsheet');if(s)s.classList.add('on')};
 window.closeBM=function(){var s=$('bmsheet');if(s)s.classList.remove('on')};
 window.addBM=addBM;
 function pill(){if($('rdpill'))return;
  var h=decodeURIComponent(location.hash||'');if(h)return;
  var r=ls(RK,{})[pkey()];if(!r||!r.off||r.off<150)return;
  var d=document.createElement('div');d.id='rdpill';d.className='resume';
  var a=document.createElement('a');a.href='javascript:void(0)';
  a.textContent='继续上次：'+(r.c||r.t)+(r.n?'（'+r.i+'/'+r.n+'）':'');
  a.onclick=function(){goTo(r.a,r.off);if(d.parentNode)d.parentNode.removeChild(d)};
  var x=document.createElement('button');x.className='x';x.textContent='✕';x.title='关闭';
  x.onclick=function(){if(d.parentNode)d.parentNode.removeChild(d)};
  d.appendChild(a);d.appendChild(x);document.body.appendChild(d);
  setTimeout(function(){d.classList.add('fade');
   setTimeout(function(){if(d.parentNode)d.parentNode.removeChild(d)},650)},5000)}
 function home(){var box=$('rdhome');if(!box)return;
  var l=ls(LK,null),bm=ls(BK,[]).filter(function(x){return !x.del}),out='';
  if(l){out+='<div class="card"><h3>继续阅读</h3><div class="rdk"><b>'+esc(l.c||l.t)+'</b>'
   +'<span>'+(l.n?'第 '+l.i+'/'+l.n+' 篇 · ':'')+ago(l.ts)+'</span></div>'
   +'<div class="chipnav"><a href="'+esc(l.p)+'#resume">接着上次读</a>'
   +'<a href="'+esc(l.p)+'">这页开头</a></div></div>'}
  if(bm.length){out+='<div class="card"><h3>书签</h3><p class="meta">'+bm.length+' 条 · 点标题直接跳转</p>';
   bm.slice(0,6).forEach(function(x){
    out+='<div class="bm-item"><a href="'+esc(x.p)+'#bm-'+esc(x.id)+'"><b>'+esc(x.c||x.t)+'</b>'
     +'<small>'+esc(x.t)+(x.n?' · 第 '+x.i+'/'+x.n+' 篇':'')+' · '+ago(x.ts)+'</small></a></div>'});
   out+='<div class="chipnav"><a href="javascript:void(0)" onclick="openBM()">管理全部书签</a></div></div>'}
  box.innerHTML=out}
 function normMarks(a){var m={};(a||[]).forEach(function(x){
   if(!x||!x.id)return;var o=m[x.id];if(!o||(x.ts||0)>(o.ts||0))m[x.id]=x});
  var now=Date.now(),arr=[];
  for(var k in m){var x=m[k];if(x.del&&now-(x.ts||0)>90*864e5)continue;arr.push(x)}
  arr.sort(function(x,y){return (y.ts||0)-(x.ts||0)});
  var live=arr.filter(function(x){return !x.del}),dead=arr.filter(function(x){return x.del});
  return dead.concat(live).slice(0,200)}
 function mergePos(a,b){var out={};[a||{},b||{}].forEach(function(o){for(var k in o){
   var r=o[k];if(!r)continue;if(!out[k]||(r.ts||0)>(out[k].ts||0))out[k]=r}});
  var ks=Object.keys(out);
  if(ks.length>80){ks.sort(function(x,y){return (out[x].ts||0)-(out[y].ts||0)});
   for(var i=0;i<ks.length-80;i++)delete out[ks[i]]}
  return out}
 function mergeLast(a,b){if(!a)return b||null;if(!b)return a;return (a.ts||0)>=(b.ts||0)?a:b}
 function syCfg(){var c=ls('rd_sync',null)||{};return {url:c.url||'',user:c.user||'',pass:c.pass||'',
  auto:c.auto===0?0:1,last:c.last||0}}
 function dal(method,url,user,pass,body){
  return new Promise(function(res,rej){
   if(window.AndroidSync&&window.AndroidSync.request){
    try{var raw=window.AndroidSync.request(method,url,user||'',pass||'',body||'');
     var r=JSON.parse(raw);
     if(r.err){rej(new Error(r.err));return}
     res({status:r.status,text:r.text||''})}catch(e){rej(e)}
    return}
   var h={'Content-Type':'application/json'};
   if(user||pass){try{h['Authorization']='Basic '+btoa(unescape(encodeURIComponent((user||'')+':'+(pass||''))))}catch(e){}}
   fetch(url,{method:method,headers:h,body:(method==='PUT'?body:undefined),cache:'no-store',mode:'cors'})
    .then(function(r){return r.text().then(function(t){res({status:r.status,text:t})})})
    .catch(function(e){rej(e)})})}
 function syState(t,cls){var e=$('syState');if(!e)return;e.textContent=t;
  e.style.color=cls==='err'?'#c0392b':(cls==='ok'?'var(--acc)':'')}
 function syFill(){var c=syCfg();
  if($('syUrl'))$('syUrl').value=c.url;if($('syUser'))$('syUser').value=c.user;
  if($('syPass'))$('syPass').value=c.pass;
  if($('syAuto'))$('syAuto').textContent='自动同步：'+(c.auto?'开':'关');
  if(c.url)syState(c.last?'上次 '+ago(c.last):'已设置')}
 function sySave(){var c=syCfg();
  c.url=($('syUrl')?$('syUrl').value.trim():'');c.user=($('syUser')?$('syUser').value.trim():'');
  c.pass=($('syPass')?$('syPass').value:'');
  lss('rd_sync',c);syState(c.url?'已设置':'未设置');return c}
 function collect(){return {app:'akni',ver:1,updated:Date.now(),
  pos:ls(RK,{}),last:ls(LK,null),marks:ls(BK,[])}}
 function applyMerged(m){lss(RK,m.pos||{});if(m.last)lss(LK,m.last);lss(BK,m.marks||[]);
  renderBM();home()}
 function syUrlFix(u){u=(u||'').trim();if(u&&u.slice(-1)==='/')u+='akni-sync.json';return u}
 function syncNow(silent){
  var c=sySave();
  if(!c.url){if(!silent)toast('先填 WebDAV 文件地址');return Promise.resolve(false)}
  syState('同步中…');
  return dal('GET',syUrlFix(c.url),c.user,c.pass).then(function(g){
   var remote=null;
   if(g.status===200&&g.text){try{remote=JSON.parse(g.text)}catch(e){remote=null}}
   else if(g.status!==404&&g.status!==200){throw new Error('读取失败 HTTP '+g.status)}
   var local=collect();
   var merged={app:'akni',ver:1,updated:Date.now(),
    pos:mergePos(local.pos,remote&&remote.pos),
    last:mergeLast(local.last,remote&&remote.last),
    marks:normMarks((local.marks||[]).concat((remote&&remote.marks)||[]))};
   applyMerged(merged);
   return dal('PUT',syUrlFix(c.url),c.user,c.pass,JSON.stringify(merged)).then(function(w){
    if(w.status<200||w.status>=300)throw new Error('写入失败 HTTP '+w.status);
    c.last=Date.now();lss('rd_sync',c);syState('已同步 '+(merged.marks.filter(function(x){return !x.del}).length)+' 书签','ok');
    if(!silent)toast('同步完成');
    return true})}).catch(function(e){
    syState('失败：'+(e&&e.message?e.message:'网络错误'),'err');
    if(!silent)toast('同步失败：'+(e&&e.message?e.message:'网络错误'));
    return false})}
 function syTest(){var c=sySave();
  if(!c.url){toast('先填地址');return}
  syState('测试中…');
  dal('GET',syUrlFix(c.url),c.user,c.pass).then(function(g){
   if(g.status===200)syState('连接成功','ok');
   else if(g.status===404)syState('地址可达（还没有文件）','ok');
   else if(g.status===401||g.status===403)syState('认证失败 401/403','err');
   else syState('返回 HTTP '+g.status,'err')}).catch(function(e){
   syState('连接失败','err')})}
 window.rdSyncNow=syncNow;window.rdSyncTest=syTest;
 function syExport(){var d=collect();
  var blob=new Blob([JSON.stringify(d,null,1)],{type:'application/json'});
  var a=document.createElement('a');a.href=URL.createObjectURL(blob);
  a.download='akni-sync-'+new Date().toISOString().slice(0,10)+'.json';
  document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);
   if(a.parentNode)a.parentNode.removeChild(a)},400);toast('已导出文件')}
 function syImport(file){var r=new FileReader();
  r.onload=function(){try{var d=JSON.parse(r.result);
   var local=collect();
   applyMerged({pos:mergePos(local.pos,d.pos),last:mergeLast(local.last,d.last),
    marks:normMarks((local.marks||[]).concat(d.marks||[]))});
   toast('已导入并合并')}catch(e){toast('文件格式不对')}};
  r.readAsText(file)}
 function syBind(){
  ['syUrl','syUser','syPass'].forEach(function(id){var e=$(id);if(e)e.onchange=function(){sySave()}});
  if($('syNow'))$('syNow').onclick=function(){syncNow(false)};
  if($('syTest'))$('syTest').onclick=syTest;
  if($('syAuto'))$('syAuto').onclick=function(){var c=syCfg();c.auto=c.auto?0:1;lss('rd_sync',c);
   this.textContent='自动同步：'+(c.auto?'开':'关')};
  if($('syExp'))$('syExp').onclick=syExport;
  if($('syImp')&&$('syFile')){$('syImp').onclick=function(){$('syFile').click()};
   $('syFile').onchange=function(){if(this.files&&this.files[0])syImport(this.files[0]);this.value=''}}
  syFill()}
 function syAuto(){var c=syCfg();
  if(!c.auto||!c.url)return;
  if(Date.now()-(c.last||0)<3e5)return;
  setTimeout(function(){syncNow(true)},2200)}
 function handleHash(){var h=decodeURIComponent(location.hash||'');
  if(h.indexOf('#bm-')===0){var id=h.slice(4);
   var m=ls(BK,[]).filter(function(x){return x.id===id})[0];
   if(m)setTimeout(function(){goTo(m.a,m.off)},220);return true}
  if(h==='#resume'){var r=ls(RK,{})[pkey()];
   if(r){setTimeout(function(){goTo(r.a,r.off)},220);return true}}
  return false}
 window.addEventListener('hashchange',function(){handleHash()});
 function init(){syBind();var hit=handleHash();
  if(hit)return;
  if(secs().length)setTimeout(pill,700);
  home();syAuto()}
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);
 else init();
})();
</script>
"""

JS_PF = "(\n<script>\n(function(){\n var win = null, stage = null, bgEl = null, spBox = null, boxWrap = null, boxName = null,\n     boxText = null, playBtn = null, modeBtn = null, progEl = null, minBtn = null;\n var secs = function(){ return [].slice.call(document.querySelectorAll('section.ch')); };\n function secTitle(sec){ var h = sec.querySelector('h2'); if(!h) return '';\n  var c = h.cloneNode(true), m = c.querySelector('.meta'); if(m && m.parentNode) m.parentNode.removeChild(m);\n  return (c.textContent || '').trim(); }\n var segs = [], curCh = 0, idx = 0, playing = true, mode = 'stage', timer = null;\n var pool = {};\n var pfx = 0, pfy = 0, pfRaf = 0, rsRaf = 0, rsTw = 0, rsTh = 0;\n function place(){ if (win) win.style.transform = 'translate(' + pfx + 'px,' + pfy + 'px)'; }\n var PF_SIL = 'url(\"data:image/svg+xml,' + encodeURIComponent('<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 200 480\"><defs><linearGradient id=\"g\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"><stop offset=\"0\" stop-color=\"#232936\"/><stop offset=\"1\" stop-color=\"#04050a\"/></linearGradient></defs><ellipse cx=\"100\" cy=\"58\" rx=\"34\" ry=\"38\" fill=\"#232936\"/><path fill=\"url(#g)\" d=\"M100 96 C56 96 42 124 38 154 L16 474 L184 474 L162 154 C158 124 144 96 100 96 Z\"/><path fill=\"none\" stroke=\"rgba(255,255,255,0.08)\" stroke-width=\"2\" d=\"M100 96 C56 96 42 124 38 154 L20 462\"/></svg>') + '\")';\n try{ mode = localStorage.getItem('rd_pf_mode') === 'novel' ? 'novel' : 'stage'; }catch(e){}\n var geo = null;\n try{ geo = JSON.parse(localStorage.getItem('rd_pf') || 'null'); }catch(e){}\n\n /* 当前章节的节拍：标题 / 章内小标题 / 对白（含站位数据）/ 旁白 / 场景 / CG / 选项 */\n function buildCh(ch){\n  var sec = secs()[ch]; if(!sec) return [];\n  var out = [{t: 'h', el: sec.querySelector('h2'), text: secTitle(sec)}];\n  var body = sec.querySelector('.body');\n  if (!body) return out;\n  var els = body.querySelectorAll('h3.sh, p.dlg, p.nar, figure.scene img, figure.cg img, div.opt');\n  var di = 0;\n  var perf = (window.PFD && window.PFD[ch]) || null;\n  for (var i = 0; i < els.length; i++) {\n   var el = els[i];\n   if (el.tagName === 'H3') { out.push({t: 'h3', el: el, text: el.textContent.trim()}); continue; }\n   if (el.tagName === 'IMG') {\n    var fig = el.closest('figure');\n    out.push({t: fig && fig.classList.contains('cg') ? 'cg' : 'bg', el: fig, src: el.getAttribute('src')});\n    continue;\n   }\n   if (el.hasAttribute('style')) continue;\n   if (el.classList.contains('dlg')) {\n    var nm = el.querySelector('.nm');\n    var rest = el.cloneNode(true); var n2 = rest.querySelector('.nm');\n    if(n2 && n2.parentNode) n2.parentNode.removeChild(n2);\n    out.push({t: 'd', el: el, name: nm ? nm.textContent.trim() : '',\n              text: (rest.textContent || '').trim(),\n              pf: perf && perf[di] ? perf[di] : null});\n    di++;\n   } else if (el.classList.contains('opt')) {\n    out.push({t: 'opt', el: el, text: (el.textContent || '').trim()});\n   } else {\n    out.push({t: 'n', el: el, text: (el.textContent || '').trim()});\n   }\n  }\n  return out;\n }\n function curSecIdx(){\n  var a = secs(); if(!a.length) return 0;\n  var y = (window.pageYOffset || 0) + Math.round(innerHeight * 0.35), b = 0;\n  for(var i = 0; i < a.length; i++){\n   var t = a[i].getBoundingClientRect().top + (window.pageYOffset || 0);\n   if(t <= y) b = i; else break;\n  }\n  return b;\n }\n function mark(b){\n  var old = document.querySelectorAll('.pfmark');\n  for(var k = 0; k < old.length; k++) old[k].classList.remove('pfmark');\n  if(!b || !b.el || !b.el.classList) return;\n  b.el.classList.add('pfmark');\n  if(mode === 'novel'){ try{ b.el.scrollIntoView({block: 'center', behavior: 'smooth'}); }catch(e){} }\n }\n var seekPlay = true;\n try{ seekPlay = localStorage.getItem('rd_pf_seekplay') !== '0'; }catch(e){}\n function applyBgFor(i_){\n  var i2 = i_;\n  while (i2 >= 0) { if (segs[i2] && segs[i2].t === 'bg') break; i2--; }\n  if (i2 < 0) { i2 = i_ + 1; while (i2 < segs.length) { if (segs[i2] && segs[i2].t === 'bg') break; i2++; } }\n  if (i2 >= 0 && i2 < segs.length && segs[i2] && segs[i2].t === 'bg') {\n   bgEl.style.backgroundImage = 'url(' + segs[i2].src + ')';\n   bgEl.style.backgroundSize = 'cover';\n   bgEl.classList.remove('cg');\n  }\n }\n var SLOTX = {l: 26, m: 50, r: 74};\n function renderStage(b){\n  var st = b.pf && b.pf[0], f = b.pf && b.pf[1];\n  if (b.t === 'cg') { bgEl.style.backgroundImage = 'url(' + b.src + ')';\n   bgEl.style.backgroundSize = 'contain'; bgEl.classList.add('cg'); for (var pn0 in pool) pool[pn0].className = 'pfspr none'; return; }\n  if (b.t === 'bg') { bgEl.style.backgroundImage = 'url(' + b.src + ')';\n   bgEl.style.backgroundSize = 'cover'; bgEl.classList.remove('cg'); return; }\n  var want = {};\n  if (st) { for (var sl in st) { var nm2 = st[sl];\n    if (nm2) want[nm2] = SLOTX[sl] || 50; } }\n  if (!Object.keys(want).length && b.name) want[b.name] = 50;\n  for (var nm in pool) if (!(nm in want)) pool[nm].className = 'pfspr none';\n  for (var nm3 in want) {\n   var el = pool[nm3];\n   if (!el) {\n    el = document.createElement('div');\n    var url = window.PFS[nm3] || PF_SIL;\n    el.style.backgroundImage = (url === PF_SIL) ? url : 'url(\"' + url + '\")';\n    var ghost = url === PF_SIL;\n    el.className = 'pfspr none' + (ghost ? ' ghost' : '');\n    el.setAttribute('data-nm', nm3);\n    if (ghost) el.textContent = nm3;\n    spBox.appendChild(el); pool[nm3] = el;\n   }\n   el.style.left = want[nm3] + '%';\n   var lit = f ? (st && st[f] === nm3) : (nm3 === b.name);\n   el.className = 'pfspr ' + (lit ? 'lit' : 'dim');\n  }\n }\n function renderBox(b){\n  if (mode === 'novel' || b.t === 'bg' || b.t === 'cg') { boxWrap.style.display = 'none'; return; }\n  boxWrap.style.display = 'block';\n  if (b.t === 'd') {\n   boxName.textContent = b.name || ''; boxName.style.display = b.name ? 'block' : 'none';\n   boxText.textContent = b.text || '……'; boxText.className = 'pftext';\n  } else if (b.t === 'n') {\n   boxName.style.display = 'none'; boxText.textContent = b.text || '……';\n   boxText.className = 'pftext pfnar';\n  } else if (b.t === 'h' || b.t === 'h3') {\n   boxName.style.display = 'none'; boxText.textContent = '—— ' + b.text + ' ——';\n   boxText.className = 'pftext pfnar';\n  } else if (b.t === 'opt') {\n   boxName.style.display = 'none'; boxText.textContent = '『选择』' + b.text;\n   boxText.className = 'pftext pfnar';\n  }\n }\n function render(i_){\n  var b = segs[i_]; if(!b) return;\n  mark(b); renderStage(b); renderBox(b);\n  if (progEl) progEl.textContent = '第 ' + (curCh + 1) + '/' + secs().length + ' 章 · ' +\n   (i_ + 1) + '/' + segs.length;\n }\n function arm(){ clearTimeout(timer); if (!playing) return;\n  var b = segs[idx]; if (!b) return;\n  var ms = 800 + Math.min(4600, (b.text || '').length * 40) + (b.t === 'bg' || b.t === 'cg' ? 700 : 0);\n  timer = setTimeout(function(){ if (!playing) return; advance(); }, ms); }\n function advance(){\n  idx++;\n  if (idx >= segs.length) {\n   if (curCh + 1 < secs().length) { curCh++; segs = buildCh(curCh); idx = 0; applyBgFor(0); }\n   else { playing = false; updateBtn();\n    boxWrap.style.display = 'block'; boxName.style.display = 'none';\n    boxText.textContent = '—— 本页演出结束 ——'; return; }\n  }\n  render(idx); arm(); }\n function updateBtn(){ if (playBtn) playBtn.textContent = playing ? '⏸' : '▶'; }\n function play(){ playing = true; updateBtn(); arm(); }\n function pause(){ playing = false; clearTimeout(timer); updateBtn(); }\n function halt(){ playing = false; clearTimeout(timer); updateBtn(); }\n function clamp(v, a, b2){ return Math.max(a, Math.min(b2, v)); }\n function saveGeo(){\n  try{ localStorage.setItem('rd_pf', JSON.stringify({\n   x: win.offsetLeft, y: win.offsetTop, w: win.offsetWidth, h: win.offsetHeight, mode: mode})); }catch(e){} }\n function applyMode(){\n  document.body.classList.toggle('pfnovel', mode === 'novel');\n  if (modeBtn) modeBtn.textContent = mode === 'stage' ? '小说模式' : '演出模式';\n  if (segs.length) render(idx);\n  try{ localStorage.setItem('rd_pf_mode', mode); }catch(e){}\n }\n function build(){\n  win = document.createElement('div'); win.id = 'pfwin';\n   win.style.left = '0px'; win.style.top = '0px';\n  stage = document.createElement('div'); stage.className = 'pfstage';\n  bgEl = document.createElement('div'); bgEl.className = 'pfbg';\n  spBox = document.createElement('div');\n  boxWrap = document.createElement('div'); boxWrap.className = 'pfbox';\n  boxName = document.createElement('div'); boxName.className = 'pfname';\n  boxText = document.createElement('div'); boxText.className = 'pftext';\n  boxWrap.appendChild(boxName); boxWrap.appendChild(boxText);\n  var barEl = document.createElement('div'); barEl.className = 'pfbar';\n  progEl = document.createElement('div'); progEl.className = 'pfprog';\n  function btn(label, title, fn){\n   var b = document.createElement('button'); b.textContent = label; b.title = title;\n   b.onclick = function(ev){ ev.stopPropagation(); fn(); };\n   barEl.appendChild(b); return b; }\n  btn('⏮', '上一章', function(){ if (curCh > 0) { curCh--; segs = buildCh(curCh); idx = 0; render(idx); arm(); } });\n  playBtn = btn('⏸', '自动播放 / 手动点按', function(){ playing ? pause() : play(); });\n  btn('⏭', '下一章', function(){ if (curCh + 1 < secs().length) { curCh++; segs = buildCh(curCh); idx = 0; render(idx); arm(); } });\n  modeBtn = btn('', '切换：演出对话框 / 小说阅读', function(){\n   mode = mode === 'stage' ? 'novel' : 'stage'; applyMode(); });\n  var seekBtn = btn(seekPlay ? '联动▶' : '联动⏸', '开关：点正文后是否自动播放（▶=自动播放 / ⏸=仅跳转暂停）', function(){\n   seekPlay = !seekPlay;\n   try{ localStorage.setItem('rd_pf_seekplay', seekPlay ? '1' : '0'); }catch(e){}\n   seekBtn.textContent = seekPlay ? '联动▶' : '联动⏸';\n  });\n  var sp = document.createElement('span'); sp.className = 'sp'; barEl.appendChild(sp);\n  var mb = btn('─', '最小化到角落', function(){ minimize(); }); mb.className = 'minb';\n  var xb = btn('✕', '关闭演出', function(){ pfToggle(); }); xb.className = 'xb';\n  barEl.appendChild(progEl);\n  stage.appendChild(bgEl); stage.appendChild(spBox);\n  stage.appendChild(boxWrap); stage.appendChild(barEl);\n  var rs = document.createElement('div'); rs.className = 'pfrs'; rs.title = '拖拽调整大小';\n  win.appendChild(stage); win.appendChild(rs);\n  document.body.appendChild(win);\n  minBtn = document.createElement('button'); minBtn.id = 'pfmin'; minBtn.textContent = '▷ 演出中 · 点击恢复';\n  minBtn.onclick = function(){ restore(); };\n  document.body.appendChild(minBtn);\n  /* 拖动 / 点按推进（整个窗口可拖，按钮与缩放角除外；标题栏拖动不触发推进） */\n  var dst = null;\n  win.addEventListener('pointerdown', function(e){\n   if (e.target.closest && (e.target.closest('.pfbar button') || e.target.closest('.pfrs'))) return;\n   dst = {x: e.clientX, y: e.clientY, gx: pfx, gy: pfy, moved: false, id: e.pointerId,\n    onBar: !!(e.target.closest && e.target.closest('.pfbar'))};\n   try{ win.setPointerCapture(e.pointerId); }catch(err){}\n  });\n  win.addEventListener('pointermove', function(e){\n   if (!dst || e.pointerId !== dst.id) return;\n   var dx = e.clientX - dst.x, dy = e.clientY - dst.y;\n   if (!dst.moved && Math.abs(dx) + Math.abs(dy) < 8) return;\n   dst.moved = true; win.classList.add('dragging');\n   pfx = clamp(dst.gx + dx, 4, innerWidth - 64); pfy = clamp(dst.gy + dy, 4, innerHeight - 64);\n   if (!pfRaf) { pfRaf = requestAnimationFrame(function(){ pfRaf = 0; place(); }); }\n  });\n  win.addEventListener('pointerup', function(e){\n   if (dst && !dst.moved && !dst.onBar && e.pointerId === dst.id) advance();\n   dst = null; win.classList.remove('dragging'); place(); saveGeo();\n  });\n  win.addEventListener('pointercancel', function(){ win.classList.remove('dragging'); dst = null; });\n  /* 缩放 */\n  var rs2 = rs;\n  rs2.addEventListener('pointerdown', function(e){\n   e.stopPropagation();\n   var rs0 = {x: e.clientX, y: e.clientY, w: win.offsetWidth, h: win.offsetHeight, id: e.pointerId};\n   function mv(ev){\n    if (ev.pointerId !== rs0.id) return;\n    rsTw = clamp(rs0.w + (ev.clientX - rs0.x), 240, innerWidth - 16);\n    rsTh = clamp(rs0.h + (ev.clientY - rs0.y), 200, innerHeight - 16);\n    if (!rsRaf) { rsRaf = requestAnimationFrame(function(){ rsRaf = 0; win.style.width = rsTw + 'px'; win.style.height = rsTh + 'px'; }); } }\n   function up(){ window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); saveGeo(); }\n   window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);\n  });\n }\n function minimize(){ if (win) win.style.display = 'none'; if (minBtn) minBtn.style.display = 'block'; }\n function restore(){ if (win) win.style.display = 'block'; if (minBtn) minBtn.style.display = 'none'; }\n window.pfToggle = function(){\n  var a = secs();\n  if (!win) build();\n  if (win.style.display === 'block') { halt(); win.style.display = 'none';\n   if (minBtn) minBtn.style.display = 'none'; saveGeo(); return; }\n  if (!a.length) { boxText.textContent = '本页没有可演出的剧情'; boxWrap.style.display = 'block';\n   win.style.display = 'block'; return; }\n  var vw = innerWidth, vh = innerHeight;\n  var w = geo && geo.w ? geo.w : Math.min(360, vw - 24);\n  var h = geo && geo.h ? geo.h : Math.min(300, vh - 130);\n  var x = geo && geo.x !== undefined ? geo.x : vw - w - 12;\n  var y = geo && geo.y !== undefined ? geo.y : vh - h - 96;\n  win.style.width = w + 'px'; win.style.height = h + 'px';\n  pfx = clamp(x, 4, vw - 60); pfy = clamp(y, 4, vh - 60); place();\n  win.style.display = 'block'; restore();\n  applyMode();\n  curCh = curSecIdx(); segs = buildCh(curCh); idx = 0;\n  render(idx); playing = true; updateBtn(); arm();\n };\n document.addEventListener('click', function(e){\n  if (!win || win.style.display !== 'block') return;\n  if (e.target.closest && (e.target.closest('a') || e.target.closest('#pfwin'))) return;\n  var el = e.target.closest ? e.target.closest('p.dlg, p.nar') : null;\n  if (!el) return;\n  var sec = el.closest('section.ch'); if (!sec) return;\n  var a = secs(), ch = a.indexOf(sec); if (ch < 0) return;\n  var bs = (ch === curCh) ? segs : buildCh(ch);\n  var k = -1; for (var i = 0; i < bs.length; i++) if (bs[i].el === el) { k = i; break; }\n  if (k < 0) return;\n  curCh = ch; segs = bs; idx = k;\n  if (bs[k] && bs[k].t !== 'bg' && bs[k].t !== 'cg') applyBgFor(k);\n  render(idx);\n  if (seekPlay) { if (!playing) { playing = true; updateBtn(); } arm(); }\n  else { clearTimeout(timer); playing = false; updateBtn(); }\n });\n window.addEventListener('pagehide', function(){ halt(); });\n})();\n</script>\n)\n"
JS_RD = """
<script>
(function(){
 function $(id){return document.getElementById(id)}

 /* ---- 全部页面面板 ---- */
 window.openNav=function(){var s=$('nvsheet');if(s)s.classList.add('on')};
 window.closeNav=function(){var s=$('nvsheet');if(s)s.classList.remove('on')};

 /* ---- 图片点击放大 ---- */
 var lb=null,lbin=null,lbimg=null;
 function buildLB(){
  lb=document.createElement('div');lb.id='lb';
  lbin=document.createElement('div');lbin.id='lbin';
  lbimg=document.createElement('img');
  lbin.appendChild(lbimg);lb.appendChild(lbin);
  var x=document.createElement('button');x.className='lbx';x.textContent='✕';x.title='关闭';
  x.onclick=function(e){e.stopPropagation();closeLB()};
  var t=document.createElement('div');t.className='lbt';
  t.textContent='点图片：原始大小 / 适应屏幕 · 点空白处关闭';
  lb.appendChild(x);lb.appendChild(t);
  lb.addEventListener('click',function(e){
   if(e.target===lb||e.target===lbin)closeLB()});
  lbimg.addEventListener('click',function(e){e.stopPropagation();
   lb.classList.toggle('z');
   if(lb.classList.contains('z')){
    lbin.scrollLeft=(lbin.scrollWidth-lbin.clientWidth)/2;
    lbin.scrollTop=(lbin.scrollHeight-lbin.clientHeight)/2}});
  document.body.appendChild(lb)}
 function openLB(src,txt){
  if(!lb)buildLB();
  lb.classList.remove('z');lbimg.src=src;lbimg.alt=txt||'';
  lbin.scrollTop=0;lbin.scrollLeft=0;
  lb.classList.add('on');document.documentElement.style.overflow='hidden'}
 function closeLB(){if(!lb)return;
  lb.classList.remove('on');lbimg.src='';
  document.documentElement.style.overflow=''}
 document.addEventListener('click',function(e){
  var im=e.target&&e.target.closest?e.target.closest('figure.cg img,figure.scene img,.chhead .portrait'):null;
  if(im){e.preventDefault();openLB(im.getAttribute('src'),im.alt)}},true);

 /* ---- 当前章节指示条 ---- */
 var chip=null,cur=0;
 function secs(){return [].slice.call(document.querySelectorAll('section.ch'))}
 function secTitle(sec){if(!sec)return '';
  var h=sec.querySelector('h2');if(!h)return sec.id||'';
  var c=h.cloneNode(true),m=c.querySelector('.meta');if(m&&m.parentNode)m.parentNode.removeChild(m);
  return (c.textContent||'').trim()}
 function short(s,n){s=(s||'').trim();return s.length>n?s.slice(0,n-1)+'…':s}
 function curSec(){var a=secs(),y=(window.pageYOffset||0)+Math.round(innerHeight*0.35),b=null;
  for(var i=0;i<a.length;i++){var t=a[i].getBoundingClientRect().top+(window.pageYOffset||0);
   if(t<=y)b=a[i];else break}
  return b||a[0]}
 function buildChip(){
  chip=document.createElement('button');chip.className='rdchip hide';chip.type='button';
  chip.title='打开章节单';
  var b=document.createElement('b');var i=document.createElement('i');
  chip.appendChild(b);chip.appendChild(i);
  chip.onclick=function(){openChs()};
  document.body.appendChild(chip)}
 function updChip(){
  var a=secs();
  if(a.length<2){if(chip)chip.classList.add('hide');return}
  if(!chip)buildChip();
  var s=curSec(),idx=a.indexOf(s)+1;
  chip.firstChild.textContent=short(secTitle(s),12);
  chip.lastChild.textContent=' '+idx+'/'+a.length;
  chip.classList.remove('hide');
  if(idx!==cur){cur=idx;
   var ns=document.querySelectorAll('.chipnav.chnum a');
   for(var k=0;k<ns.length;k++)ns[k].classList.toggle('on',k===idx-1)}}
 var chipTid=null;
 window.addEventListener('scroll',function(){
  if(chipTid)return;chipTid=setTimeout(function(){chipTid=null;updChip()},260)},{passive:true});

 /* ---- 章节单 ---- */
 var chs=null;
 function openChs(){
  var a=secs();if(!a.length)return;
  if(!chs){
   chs=document.createElement('div');chs.id='chs';
   var mask=document.createElement('div');mask.className='mask';
   var panel=document.createElement('div');panel.className='panel';
   var grab=document.createElement('div');grab.className='grab';
   var hd=document.createElement('div');hd.className='hd';
   hd.innerHTML='<h3>跳到章节</h3>';
   var x=document.createElement('button');x.className='x';x.textContent='✕';x.title='关闭';
   x.onclick=closeChs;hd.appendChild(x);
   var list=document.createElement('div');list.className='list';
   for(var i=0;i<a.length;i++){
    var row=document.createElement('a');row.href='#'+(a[i].id||'');
    var num=document.createElement('i');num.textContent=(i+1);
    var sp=document.createElement('span');sp.textContent=secTitle(a[i]);
    row.appendChild(num);row.appendChild(sp);
    row.onclick=function(){setTimeout(closeChs,150)};
    list.appendChild(row)}
   panel.appendChild(grab);panel.appendChild(hd);panel.appendChild(list);
   chs.appendChild(mask);chs.appendChild(panel);
   document.body.appendChild(chs);
   mask.onclick=closeChs}
  else{
   var rows=chs.querySelectorAll('.list a');
   for(var k=0;k<rows.length;k++)rows[k].classList.toggle('on',k===cur-1)}
  chs.classList.add('on');
  var on=chs.querySelector('.list a.on');
  if(on&&on.scrollIntoView)on.scrollIntoView({block:'center'})}
 function closeChs(){if(chs)chs.classList.remove('on')}

 /* ---- Esc 关闭全部浮层 ---- */
 document.addEventListener('keydown',function(e){
  if(e.key!=='Escape')return;
  closeNav();closeLB();closeChs();
  if(window.closeBM)window.closeBM()});


 /* ---- 左右滑动切换章节（组页 / 密录页） ---- */
 (function(){
  var a = secs(); if (a.length < 2) return;
  var sx = 0, sy = 0, st0 = 0, ok = false;
  function cur(){ var y = (window.pageYOffset||0) + innerHeight*0.35, b = 0;
   for (var i=0;i<a.length;i++){ var t = a[i].getBoundingClientRect().top + (window.pageYOffset||0);
    if (t<=y) b=i; else break; } return b; }
  document.addEventListener("touchstart", function(e){
   if (e.touches.length !== 1) { ok = false; return; }
   var t = e.target;
   if (t.closest && t.closest('.topbar,#lb,.panel,#pfwin,#rgstar,.chnum,.rgtools2,.fab,#nvsheet,#chs,#sheet,#bmsheet')) { ok = false; return; }
   sx = e.touches[0].clientX; sy = e.touches[0].clientY; st0 = Date.now(); ok = true;
  }, {passive: true});
  document.addEventListener("touchend", function(e){
   if (!ok) return; ok = false;
   var dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
   if (Date.now() - st0 > 800 || Math.abs(dx) < 72 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
   var ci = cur(), ni = ci + (dx < 0 ? 1 : -1);
   if (ni < 0 || ni >= a.length) return;
   try { a[ni].scrollIntoView({behavior: 'smooth', block: 'start'}); } catch (err) { a[ni].scrollIntoView(true); }
  }, {passive: true});
 })();

 /* ---- 启动 ---- */
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',updChip);
 else updChip();
})();
</script>
"""


def esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))


def q(url):
    return urllib.parse.quote(url, safe='/')


def prts(name):
    return 'https://prts.wiki/w/' + q(name)


def safe(name):
    s = re.sub(r'[\\/:*?"<>|\n\r\t]', '_', name).strip(' .')
    return s or 'x'


def hue(nm):
    """说话人 → 稳定调色板序号（同一角色全站同色，14 色轮转）"""
    return zlib.crc32(nm.encode('utf-8')) % 14


def fmt(n):
    if n >= 10000:
        return '%.1f 万字' % (n / 10000.0)
    return '%d 字' % n


NAV = [('index.html', '首页'), ('时间线/index.html', '时间线'),
       ('剧情/主线.html', '主线'), ('剧情/支线.html', '支线'),
       ('剧情/剧情.html', '故事集'), ('干员/index.html', '干员'),
       ('干员关系/index.html', '关系图'), ('密录/index.html', '密录'),
       ('搜索/index.html', '搜索'), ('敌人/index.html', '敌人'), ('关卡/index.html', '关卡'), ('活动/index.html', '活动')]


def head(title, base, active=''):
    nav = ''.join('<a href="%s%s"%s>%s</a>' % (base, u, ' class="on"' if u == active else '', esc(t))
                  for u, t in NAV)
    fs = ('<button onclick="pfToggle()" title="剧情演出：悬浮播放器（可拖动 / 缩放 / 最小化）">▷</button>'
          '<button onclick="openNav()" title="全部页面">☰</button>'
          '<button onclick="openBM()" title="书签">☆</button>'
          '<button onclick="openSheet()" title="阅读设置：字号 · 配色 · 说话人颜色">Aa</button>')
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
            '<meta name="theme-color" content="#faf8f4">\n'
            '<title>%s</title>\n%s\n<style>%s</style>\n</head>\n<body>\n'
            '<div class="topbar"><div class="in"><div class="navs">%s</div>'
            '<div class="acts">%s</div></div></div>\n'
            '<div class="wrap">\n' % (esc(title), _early_theme_js(), CSS, nav, fs))


SITE_VER = '3.0'

THEMES = [('', '自动', 'linear-gradient(135deg,#faf8f4 50%,#1b1a18 50%)', '#ffffff'),
          ('light', '纸白', '#faf8f4', '#2b2823'), ('sepia', '米黄', '#f3e8d0', '#3a3123'),
          ('ink', '墨', '#f4f1e8', '#1f1d19'), ('green', '护眼', '#e7efe1', '#26301f'),
          ('dark', '深色', '#1b1a18', '#ddd8d0'), ('ark', '方舟', '#0d0e10', '#e8a33d'),
          ('black', '纯黑', '#000000', '#cfcac2'), ('terminal', '终端', '#07110b', '#46d17f')]


FONTS = [('系统默认', 'inherit'), ('黑体', '"PingFang SC","Microsoft YaHei",sans-serif'),
         ('宋体', '"Songti SC",SimSun,serif'), ('圆体', '"Yuanti SC","PingFang SC",sans-serif')]
ACCENTS = ['#b0472f', '#c2410c', '#a16207', '#15803d', '#0e7490', '#1d4ed8', '#7e22ce', '#be123c']

# 先行主题脚本：在 <style> 之前执行，第一帧就把 data-theme / 字号 / 强调色 / 状态栏色
# 全部就位，消除「点栏目跳转时闪一下初始浅色主题」的问题。
_theme_map = ','.join('%s:["%s"]' % (('""' if k == '' else '"' + k + '"'), c)
                      for k, n, c, t in THEMES)
_ff_js = '[' + ','.join('"%s"' % f.replace('"', '\\"') for n, f in FONTS) + ']'
def _early_theme_js():
    """先行脚本：<style> 之前执行。第一帧就套用主题/字号/强调色（消除切页闪主题），
    并在带锚点或续读时先隐藏页面、定位后再显示（消除先闪页顶再跳走）。"""
    import json as _j
    tm = {k: [c] for k, n, c, t in THEMES}
    ff = [f for n, f in FONTS]
    return ('<script>window.__TM=' + _j.dumps(tm, ensure_ascii=False)
            + ';window.__FF=' + _j.dumps(ff, ensure_ascii=False) + ';</script>\n'
            + '<script>(function(){\nvar r=document.documentElement;\nfunction show(){\n  var c=String(r.className||\"\").replace(/ ?prehide/g,\"\");\n  if(c!==r.className)r.className=c;\n}\nfunction scrollToHash(){\n  var h=decodeURIComponent(location.hash||\"\").slice(1);\n  if(!h)return;\n  var el=document.getElementById(h);\n  if(el){try{el.scrollIntoView(true)}catch(e){}}\n}\nfunction restorePos(){\n  var p=null;\n  try{p=(JSON.parse(localStorage.getItem(\"rd_pos\")||\"{}\")[location.pathname])||null}catch(e){}\n  if(!p||!p.a)return;\n  var el=document.getElementById(p.a);\n  if(el){try{el.scrollIntoView(true)}catch(e){}window.scrollBy(0,p.off||0)}\n}\ntry{\n  var s=JSON.parse(localStorage.getItem(\"rd_settings\")||\"{}\")||{};\n  if(s.fs)r.style.setProperty(\"--fs\",s.fs+\"px\");\n  if(s.lh)r.style.setProperty(\"--lh\",(s.lh/100).toFixed(2));\n  if(s.fw)r.style.setProperty(\"--fw\",s.fw);\n  if(s.ff!==undefined&&window.__FF[s.ff])r.style.setProperty(\"--ff\",window.__FF[s.ff]);\n  if(s.acc)r.style.setProperty(\"--acc\",s.acc);\n  var th=(s.th||\"\");\n  if(th&&window.__TM[th]){\n    r.setAttribute(\"data-theme\",th);\n    r.style.background=window.__TM[th][0];\n    var m=document.querySelector(\"meta[name=theme-color]\");\n    if(m)m.content=window.__TM[th][0];\n  }\n}catch(e){}\ntry{\n  if(\"scrollRestoration\" in history)history.scrollRestoration=\"manual\";\n  var hasHash=!!location.hash;\n  var last=null;\n  try{last=(JSON.parse(localStorage.getItem(\"rd_pos\")||\"{}\")[location.pathname])||null}catch(e){}\n  var wantPos=!hasHash&&!!last&&!!last.a&&(last.y||0)>200;\n  if(hasHash||wantPos){\n    r.className=(r.className?r.className+\" \":\"\")+\"prehide\";\n    var done=false;\n    var settle=function(){\n      if(done)return;\n      done=true;\n      try{if(hasHash)scrollToHash();else restorePos()}catch(e){}\n      setTimeout(show,60);\n    };\n    window.addEventListener(\"load\",settle);\n    setTimeout(settle,900);\n  }\n}catch(e){show()}\nsetTimeout(show,1500);\n})();</script>')


def settings_ui():
    sw = ''.join('<button data-th="%s" style="background:%s;color:%s" title="%s">%s</button>'
                 % (k, c, t, n, n) for k, n, c, t in THEMES)
    lh = ''.join('<button data-v="%d">%s</button>' % (v, l)
                 for v, l in ((150, '1.5'), (170, '1.7'), (185, '1.85'), (200, '2.0'), (220, '2.2')))
    fw = ''.join('<button data-v="%d">%s</button>' % (v, l)
                 for v, l in ((300, '细'), (400, '常规'), (500, '中等'), (600, '中粗'), (700, '粗')))
    ff = ''.join('<button data-v="%d" style="font-family:%s">%s</button>' % (i, esc(f), n)
                 for i, (n, f) in enumerate(FONTS))
    spk = ''.join('<button data-v="%s">%s</button>' % (v, l)
                  for v, l in (('0', '关闭'), ('1', '名字'), ('2', '整句')))
    acc = ''.join('<i data-c="%s" style="background:%s" title="%s"></i>' % (c, c, c) for c in ACCENTS)
    return ('<div id="sheet"><div class="mask" onclick="closeSheet()"></div><div class="panel">'
            '<div class="grab"></div>'
            '<div class="hd"><h3>阅读设置</h3>'
            '<button class="x" onclick="closeSheet()" title="关闭">✕</button></div>'
            '<div class="pv"><div class="who">阿米娅</div>'
            '<p>博士，今天的作战计划已经整理好了——先把故事读顺吧。</p></div>'
            '<div class="sec"><div class="lbl"><span>字号</span><b id="vFs">16 px</b></div>'
            '<div class="stp"><button onclick="fsDn()" title="减小字号">A−</button>'
            '<input id="sFs" type="range" min="13" max="26" step="1">'
            '<button onclick="fsUp()" title="增大字号">A＋</button></div></div>'
            '<div class="sec"><div class="lbl"><span>行距</span><b id="vLh">1.85</b></div>'
            '<div class="seg" id="sLhSeg">%s</div></div>'
            '<div class="sec"><div class="lbl"><span>字重</span><b id="vFw">常规</b></div>'
            '<div class="seg" id="sFwSeg">%s</div></div>'
            '<div class="sec"><div class="lbl"><span>字体</span><b></b></div>'
            '<div class="seg" id="sFfSeg">%s</div></div>'
            '<div class="sec"><div class="lbl"><span>界面配色</span><b></b></div>'
            '<div class="th" id="sTh">%s</div></div>'
            '<div class="sec"><div class="lbl"><span>说话人配色</span><b></b></div>'
            '<div class="seg" id="sSpkSeg">%s</div></div>'
            '<div class="sec"><div class="lbl"><span>强调色</span><b></b></div>'
            '<div class="acc" id="acc">%s<input id="sAcc" type="color" value="#b0472f" title="自定义颜色">'
            '<button id="accOff">跟随主题</button></div></div>'
            '<div class="sec"><div class="lbl"><span>云同步 · WebDAV</span><b id="syState">未设置</b></div>'
            '<div class="sy">'
            '<input id="syUrl" placeholder="文件地址，如 https://dav.jianguoyun.com/dav/akni-sync.json" autocomplete="off">'
            '<input id="syUser" placeholder="账号（坚果云填登录邮箱）" autocomplete="off">'
            '<input id="syPass" type="password" placeholder="应用密码（不是登录密码）" autocomplete="off">'
            '</div>'
            '<div class="syb"><button id="syTest">测试连接</button>'
            '<button id="syNow">立即同步</button>'
            '<button id="syAuto">自动同步：开</button></div>'
            '<div class="syb"><button id="syExp">导出到文件</button>'
            '<button id="syImp">从文件导入</button>'
            '<input id="syFile" type="file" accept=".json,application/json" hidden></div>'
            '<p class="syhint">只同步阅读进度和书签，数据存在你自己的网盘。'
            '坚果云：账号设置 → 安全选项 → 添加应用密码；地址填 <b>/dav/akni-sync.json</b>。'
            '网页版受浏览器跨域限制，同步请用 App。导出 / 导入在任何环境都能用。</p></div>'
            '<div class="foot"><button id="rsReset">恢复默认</button>'
            '<button class="pri" onclick="closeSheet()">完成</button></div>'
            '</div></div>\n' % (lh, fw, ff, sw, spk, acc))


def bm_ui():
    return ('<div id="bmsheet"><div class="mask" onclick="closeBM()"></div><div class="panel">'
            '<div class="grab"></div>'
            '<div class="hd"><h3>书签</h3>'
            '<button class="x" onclick="closeBM()" title="关闭">✕</button></div>'
            '<button class="bm-add" onclick="addBM()">☆ 收藏当前位置</button>'
            '<div class="bm-list" id="bmList"></div>'
            '</div></div>\n')


def nav_sheet(base):
    """窄屏顶栏滑不到的入口（搜索 / 敌人 / 关卡 / 活动…）收进「全部页面」面板"""
    tiles = ''.join('<a href="%s%s">%s</a>' % (base, u, esc(t)) for u, t in NAV)
    return ('<div id="nvsheet"><div class="mask" onclick="closeNav()"></div><div class="panel">'
            '<div class="grab"></div>'
            '<div class="hd"><h3>全部页面</h3>'
            '<button class="x" onclick="closeNav()" title="关闭">✕</button></div>'
            '<div class="nv">%s</div>'
            '</div></div>\n' % tiles)


def foot(base, stamp):
    return ('<footer><p>剧情文本与图片来自 <a href="https://prts.wiki/" target="_blank" rel="noopener">'
            'PRTS 明日方舟中文 Wiki</a>，感谢明日方舟 Wiki 的整理。仅供学习交流，不用于商业用途；'
            '剧情截至 7.5 周年。整理时间 %s · v%s。</p>'
            '<p class="sig">by 旭旭只爱迷迭香</p></footer>\n'
            '</div>\n<button class="fab" onclick="scrollTo({top:0,behavior:\'smooth\'})" '
            'title="回到顶部">↑</button>\n%s\n%s\n%s\n%s\n%s\n</body>\n</html>\n'
            % (stamp, SITE_VER, settings_ui(), bm_ui(), nav_sheet(base), JS, JS_BM + JS_RD + JS_PF))


# ---------------- 立绘墙 ----------------
def art_card(name, base, target=None, sub=''):
    art = ART_ALIAS.get(name, name)
    fn = PORTRAIT.get(art)
    if fn:
        src = base + 'images/portrait/' + fn
    elif art in NPCMAP:
        src = base + 'images/npc/' + NPCMAP[art]
    elif art in AVATARS:
        src = base + 'images/avatar/' + AVATARS[art]
    else:
        return ''
    href = target or (prts(name) if name not in OPS else prts(name))
    sub_html = '<em>%s</em>' % esc(sub) if sub else ''
    return ('<a class="art" href="%s"><img src="%s" alt="%s" loading="lazy">'
            '<span>%s</span>%s</a>' % (esc(href), src, esc(name), esc(name), sub_html))


def gallery(target, base, op_limit=14, npc_limit=4, fallback=None, note=''):
    """章节 / 密录的立绘墙；没有原始立绘时用本组主要登场干员兜底"""
    ops = CHAPTER_OPS.get(target) or {}
    cards = []
    for nm, cnt in sorted(ops.items(), key=lambda kv: -kv[1])[:op_limit]:
        art = ART_ALIAS.get(nm, nm)
        card = art_card(nm, base, base + '干员/%s.html' % safe(art) if art in OPS else None,
                        OPSINFO.get(art, {}).get('职业', ''))
        if card:
            cards.append(card)
    npcs = CHAPTER_NPC.get(target) or {}
    shown = 0
    for nm, cnt in sorted(npcs.items(), key=lambda kv: -kv[1]):
        if nm in OPS or nm not in NPCMAP or shown >= npc_limit:
            continue
        card = art_card(nm, base, prts(nm), 'NPC')
        if card:
            cards.append(card)
            shown += 1
    if not cards and fallback:
        for nm in fallback:
            card = ''
            if nm in OPS:
                card = art_card(nm, base, base + '干员/%s.html' % safe(nm),
                                OPSINFO.get(nm, {}).get('职业', ''))
            elif nm in NPCMAP:
                card = art_card(nm, base, prts(nm), 'NPC')
            if card:
                cards.append(card)
    if not cards:
        return ''
    pre = '<p class="fbnote">%s</p>\n' % esc(note) if note else ''
    return pre + '<div class="gallery">%s</div>\n' % ''.join(cards)


def group_cast(g, limit=10):
    """本组有高清立绘的登场角色，按台词数排序"""
    cnt = {}
    for it in g['items']:
        for nm, c in (CHAPTER_OPS.get(it['t']) or {}).items():
            if nm in PORTRAIT:
                cnt[nm] = cnt.get(nm, 0) + c
    if not cnt:
        for it in g['items']:
            for nm, c in (CHAPTER_NPC.get(it['t']) or {}).items():
                if nm in NPCMAP:
                    cnt[nm] = cnt.get(nm, 0) + c
    if not cnt:
        for nm in EXTRA_CAST.get(g['g'], []):
            if nm in PORTRAIT:
                cnt[nm] = 1
    return [nm for nm, _ in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))][:limit]


def group_cover(g, base):
    """组封面：优先原 group hero，缺图时用本组主役立绘"""
    hero = GHERO.get(g['g'])
    if hero and hero in HERO:
        return base + 'images/hero/' + HERO[hero]
    for nm in group_cast(g, 10):
        if nm in PORTRAIT:
            return base + 'images/portrait/' + PORTRAIT[nm]
        if nm in NPCMAP:
            return base + 'images/npc/' + NPCMAP[nm]
    return ''




def palette_map(items):
    """同一页内给每个说话人分配互不相同的调色板序号（超出 14 人后重复使用）。"""
    cnt = Counter()
    for it in items:
        for nm, _ in it['spk']:
            if nm:
                cnt[nm] += 1
    used, m = set(), {}
    for nm, _ in cnt.most_common():
        i = hue(nm)
        for _ in range(14):
            if i not in used:
                break
            i = (i + 1) % 14
        used.add(i)
        m[nm] = i
        if len(used) >= 14:
            used.clear()
    return m


def brief_html(t, base=''):
    """章节标题后的「速览」：登场角色 + 关键实体 + 一句点睛台词。
    台词已在数据里做过 HTML 转义，不能再 esc 一次。"""
    r = BRIEF.get(t)
    if not r:
        return ''
    global brief_base
    brief_base = base
    cast = [c for c in (r.get('c') or []) if c]
    ent = [k for k in (r.get('k') or []) if k]
    quote = (r.get('q') or '').strip()
    seg = []
    if cast:
        # 有本地干员页的名字做成链接（与正文说话人同规则），其余保持纯文本
        parts = []
        for c in cast[:3]:
            if c in OPS:
                parts.append('<a href="%s干员/%s.html">%s</a>' % (brief_base, safe(c), esc(c)))
            else:
                parts.append(esc(c))
        n = r.get('n') or len(cast)
        seg.append('登场 <b>%s</b>%s' % ('、'.join(parts), (' 等 %d 人' % n) if n > len(cast[:3]) else ''))
    if ent:
        seg.append('涉及 <b>%s</b>' % esc('、'.join(ent[:2])))
    if quote:
        seg.append('<em>「%s」</em>' % quote)
    if not seg:
        return ''
    return '<p class="brief"><span class="bl">速览</span>%s</p>\n' % '<span class="sep">｜</span>'.join(seg)


brief_base = ''


def note_html(t, short=False):
    """章节标题下的「小结」：一句话说明这一段讲了什么。"""
    r = NOTES.get(t)
    if not r:
        return ''
    n = (r.get('n') or '').strip().replace('\n', ' ')
    if not n:
        return ''
    d = (r.get('d') or '').strip()
    if short and len(n) > 80:
        n = n[:80].rstrip('，、；·') + '…'
    # 以「角色说：」开头的摘录式小结，用虚线边以示区别
    cls = 'note dlg' if '说：' in n[:14] else 'note'
    nd = '<span class="nd">%s</span>' % esc(d) if d and not short else ''
    return '<p class="%s"><span class="nl">小结</span>%s%s</p>\n' % (cls, esc(n), nd)


def note_line(t, limit=68):
    """目录里的极简小结（一行）。"""
    r = NOTES.get(t)
    if not r:
        return ''
    n = (r.get('n') or '').strip()
    if not n:
        return ''
    n = n.replace('\n', ' ')
    if len(n) > limit:
        n = n[:limit].rstrip('，、；·') + '…'
    return n


# ---------------- 剧情 ----------------
def build_group(g, gfname, base, d, items_links, stamp):
    ty = g['ty']
    twc = sum(i['wc'] for i in g['items'])
    o = [head('%s · %s · 明日方舟剧情全集' % (g['g'], ty), base, '剧情/%s.html' % d)]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a><span>›</span><a href="%s剧情/%s.html">%s</a>'
             '</nav>\n' % (base, base, d, esc(TYPE_DESC[ty])))
    hero = group_cover(g, base)
    htag = '<img class="portrait" src="%s" alt="">' % hero if hero else ''
    o.append('<header class="top chhead">%s<div><h1>%s</h1><p class="sub">%s · %d 篇 · %s</p>'
             '%s<p class="meta">共 %d 位干员在本组出场，点立绘进干员页</p></div></header>\n'
             % (htag, esc(g['g']), ty, len(g['items']), fmt(twc),
                ('<p class="sum"><b>梗概</b>%s</p>' % esc(SUMS.get(g['g'], ''))) if SUMS.get(g['g']) else '',
                len({k for it in g['items'] for k, _ in it['spk'] if k in OPS})))

    # 场景图兜底：本章没有可用 bg 时，依次借上一章 / 下一章 / 本组最常用场景
    bg_seq = [[b[1] for b in it['b'] if b[0] == 'bg' and b[1] in BG] for it in g['items']]
    all_bg = [x for ids in bg_seq for x in ids]
    group_bg = max(set(all_bg), key=lambda x: (all_bg.count(x), -all_bg.index(x))) if all_bg else None
    next_bg = [None] * len(g['items'])
    nb = nb_src = None
    for i in range(len(g['items']) - 1, -1, -1):
        if bg_seq[i]:
            nb, nb_src = bg_seq[i][-1], g['items'][i]['l']
        next_bg[i] = (nb, nb_src)
    prev_bg = prev_src = None
    cast = group_cast(g, 10)
    cmap = palette_map(g['items'])
    cmap = palette_map(g['items'])

    # 章节目录 + 下拉跳转
    o.append('<div class="tocbar"><select onchange="if(this.value)location.hash=this.value">'
             '<option value="">跳到章节…</option>%s</select></div>\n'
             % ''.join('<option value="#c%d">%d. %s</option>' % (n, n, esc(it['l']))
                       for n, it in enumerate(g['items'], 1)))
    o.append('<div class="chipnav chnum">%s</div>\n' % ''.join(
        '<a href="#c%d">%d</a>' % (n, n) for n, _ in enumerate(g['items'], 1)))

    for n, it in enumerate(g['items'], 1):
        o.append('<section class="ch" id="c%d">\n<h2>%s<span class="meta">  · %s</span></h2>\n'
                 % (n, esc(it['l']), fmt(it['wc'])))
        o.append(note_html(it['t']))
        o.append(brief_html(it['t'], base))
        meta = ['<a href="%s" target="_blank" rel="noopener">PRTS 原文</a>' % esc(prts(it['t']))]
        st = STAGE_BY_PREFIX.get(it['t'].split('/')[0])
        if st:
            meta.append('<a href="%s#%s">关卡 %s %s</a>'
                        % (base + '关卡/' + stage_file(st) + '.html', stg_anchor(st), esc(st['code']),
                           esc(st['name'])))
        o.append('<p class="meta">%s</p>\n' % ' · '.join(meta))
        if not bg_seq[n - 1]:
            if prev_bg:
                fb, fbnote = prev_bg, '本章原文没有场景图，借用上一章《%s》的场景。' % prev_src
            elif next_bg[n - 1][0]:
                fb, fbnote = next_bg[n - 1][0], '本章原文没有场景图，借用下一章《%s》的场景。' % next_bg[n - 1][1]
            else:
                fb, fbnote = group_bg, '本章原文没有场景图，借用本组最常用的一张场景图。'
            if fb:
                o.append('<figure class="scene fbscene"><img src="%simages/bg/%s" alt="" '
                         'loading="lazy"></figure>\n' % (base, BG[fb]))
                o.append('<p class="fbnote">%s</p>\n' % esc(fbnote))
        gal = gallery(it['t'], base)
        if not gal and cast:
            gal = gallery(it['t'], base, fallback=cast,
                          note='本章原文没有对应立绘，以下为本组主要登场干员。')
        o.append(gal)
        o.append('<div class="body">\n')
        if not any(b[0] in 'sn' for b in it['b']):
            o.append('<p class="nar" style="border:1px dashed var(--line);border-radius:10px;'
                     'padding:.7rem .9rem">本段为纯演出/视频片段，原页面没有文字对白。'
                     '可点上方「PRTS 原文」观看原片段。</p>\n')
        for b in it['b']:
            t = b[0]
            if t == 'n':
                o.append('<p class="nar">%s</p>\n' % b[1])
            elif t == 's':
                nm, tx = b[1], b[2]
                if not nm:
                    o.append('<p class="nar">%s</p>\n' % tx)
                elif nm in OPS:
                    o.append('<p class="dlg" data-c="%d"><b class="nm"><a href="%s%s">%s</a></b>%s</p>\n'
                             % (cmap.get(nm, hue(nm)), base, '干员/%s.html' % safe(nm), esc(nm), tx))
                else:
                    o.append('<p class="dlg" data-c="%d"><b class="nm">%s</b>%s</p>\n'
                             % (cmap.get(nm, hue(nm)), esc(nm), tx))
            elif t == 'bg':
                if b[1] in BG:
                    o.append('<figure class="scene"><img src="%simages/bg/%s" alt="" '
                             'loading="lazy"></figure>\n' % (base, BG[b[1]]))
            elif t == 'cg':
                if b[1] in CGMAP:
                    o.append('<figure class="cg"><img src="%simages/cg/%s" alt="CG" '
                             'loading="lazy"></figure>\n' % (base, CGMAP[b[1]]))
            elif t == 'c':
                o.append('<div class="opt"><b>选项</b>%s</div>\n'
                         % ''.join('<span>%s</span>' % x for x in b[1]))
            elif t == 'h':
                o.append('<h3 class="sh">%s</h3>\n' % b[1])
        o.append('</div>\n')
        pg = []
        if n > 1:
            pg.append('<a href="#c%d">← %s</a>' % (n - 1, esc(g['items'][n - 2]['l'])))
        if n < len(g['items']):
            pg.append('<a href="#c%d" style="text-align:right">%s →</a>' % (n + 1, esc(g['items'][n]['l'])))
        if pg:
            o.append('<div class="pager">%s</div>\n' % ''.join(pg))
        o.append('</section>\n')
        if bg_seq[n - 1]:
            prev_bg, prev_src = bg_seq[n - 1][-1], it['l']

    nav = []
    if items_links.get('prev'):
        nav.append('<a href="%s%s">← %s</a>' % (base, items_links['prev'][1], esc(items_links['prev'][0])))
    nav.append('<a href="%sindex.html">目录</a>' % base)
    if items_links.get('next'):
        nav.append('<a href="%s%s" style="text-align:right">%s →</a>'
                   % (base, items_links['next'][1], esc(items_links['next'][0])))
    o.append('<div class="pager" style="margin-top:2.4rem">%s</div>\n' % ''.join(nav))
    pfd, spk_all = {}, []
    for n, it in enumerate(g['items'], 1):
        e = PERFD.get(it['t'])
        if e:
            pfd[n - 1] = e
        for k, _ in it['spk']:
            if k not in spk_all:
                spk_all.append(k)
    o.append('<script>window.PFD=' + json.dumps(pfd, ensure_ascii=False, separators=(',', ':'))
             + ';window.PFS=' + json.dumps(perf_sprites(spk_all, base), ensure_ascii=False, separators=(',', ':'))
             + ';</script>')
    o.append(foot(base, stamp))
    return ''.join(o)


def build_type_index(ty, base, groups, stamp):
    """主线/支线/剧情 三个分类目录页"""
    d = TYPE_DIR[ty]
    o = [head('%s · 明日方舟剧情全集' % TYPE_DESC[ty], base, '剧情/%s.html' % d)]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    tot = sum(len(g['items']) for g in groups)
    wc = sum(i['wc'] for g in groups for i in g['items'])
    o.append('<header class="top"><h1>%s</h1><p class="sub">%d 组 · %d 篇 · %s</p></header>\n'
             % (esc(TYPE_DESC[ty]), len(groups), tot, fmt(wc)))
    o.append('<div class="bar"><input id="q" placeholder="搜索章节名 / 干员名"><span class="cnt" id="cnt"></span></div>\n')
    for g in groups:
        href = GFILE[g['g']]
        cover = group_cover(g, base)
        img = ('<img src="%s" alt="" loading="lazy">' % cover) if cover else ''
        summ = SUMS.get(g['g'], '')
        lic = ''.join(
            '<li data-s="%s"><a href="%s#c%d">%s</a><span class="wc">%s</span>%s</li>'
            % (esc((it['l'] + ' ' + it['t'] + ' ' + ' '.join(k for k, _ in it['spk'][:25])).lower()),
               base + href, n, esc(it['l']), fmt(it['wc']),
               ('<span class="nl2">%s</span>' % esc(note_line(it['t']))) if note_line(it['t']) else '')
            for n, it in enumerate(g['items'], 1))
        o.append('<section class="grp" data-s="%s"><div class="gh">%s<div>'
                 '<h3><a href="%s%s">%s</a></h3>%s<p class="gn">%d 篇 · %s</p></div></div>'
                 '<ol class="chs">%s</ol></section>\n'
                 % (esc((g['g'] + ' ' + summ + ' ' + ' '.join(i['l'] for i in g['items'])).lower()), img,
                    base, href, esc(g['g']),
                    ('<p class="sum sm">%s</p>' % esc(summ)) if summ else '',
                    len(g['items']), fmt(sum(i['wc'] for i in g['items'])), lic))
    o.append(foot(base, stamp))
    o.append('<script>bindSearch("#q",".chs li",".grp","#cnt")</script>')
    return ''.join(o)


# ---------------- 干员 ----------------
def build_ops_index(base, app, stamp):
    o = [head('干员档案 · 明日方舟剧情全集', base, '干员/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    o.append('<header class="top"><h1>干员档案</h1>'
             '<p class="sub">%d 位干员在本站登场 · 点击进入本地档案页（含立绘、出场章节、密录）</p>'
             '</header>\n' % len(app))
    jobs = sorted({v.get('职业', '') for v in OPSINFO.values() if v.get('职业')})
    o.append('<div class="bar"><input id="q" placeholder="搜索干员名 / 职业 / 组织">'
             '<select id="job"><option value="">全部职业</option>%s</select>'
             '<span class="cnt" id="cnt"></span></div>\n'
             % ''.join('<option>%s</option>' % esc(j) for j in jobs))
    ordered = sorted(app.items(), key=lambda kv: -kv[1][0])
    for nm, vals in ordered:
        lines, cnt, chapters = vals
        info = OPSINFO.get(nm, {})
        img = AVATARS.get(nm)
        o.append('<div class="opcard" data-s="%s" data-job="%s"><img src="%simages/avatar/%s" alt="" '
                 'loading="lazy"><div class="st"><b><a href="%s干员/%s.html">%s</a></b>'
                 '<small>%s · %d 篇 · %d 句</small></div><div class="ls">%s</div></div>\n'
                 % (esc((nm + ' ' + info.get('职业', '') + ' ' + info.get('所属组织', '')
                          + ' ' + info.get('所属国家', '')).lower()), esc(info.get('职业', '')),
                    base, img or '', base, safe(nm), esc(nm), esc(info.get('职业', '')), cnt, lines,
                    ' · '.join('<a href="%s%s" title="%s">%s</a>' % (base, h, esc(gl), esc(l))
                               for gl, l, h, c in chapters[:14])))
    o.append(foot(base, stamp))
    o.append("""<script>
bindSearch("#q",".opcard",null,"#cnt");
var jb=document.getElementById('job');
jb.addEventListener('change',function(){var v=jb.value;
 document.querySelectorAll('.opcard').forEach(function(e){
  e.classList.toggle('hidden',!!v&&e.dataset.job!==v);});
 document.getElementById('q').dispatchEvent(new Event('input'));});
</script>""")
    return ''.join(o)


def build_op_page(nm, app, stamp):
    base = '../'
    info = OPSINFO.get(nm, {})
    lines, cnt, chapters = app[nm]
    o = [head('%s · 干员档案 · 明日方舟剧情全集' % nm, base, '干员/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a><span>›</span>'
             '<a href="%s干员/index.html">干员档案</a></nav>\n' % (base, base))
    img = PORTRAIT.get(nm)
    src = base + 'images/portrait/' + img if img else base + 'images/avatar/' + AVATARS[nm]
    o.append('<header class="top chhead"><img class="portrait" src="%s" alt="">'
             '<div><h1>%s</h1><p class="sub">%s · %s</p></div></header>\n'
             % (src, esc(nm), esc(info.get('职业', '')), esc(info.get('干员外文名', ''))))
    o.append('<dl class="kv">')
    for k, label in (('稀有度', '稀有度'), ('职业', '职业'), ('分支', '分支'), ('所属国家', '国家'),
                     ('所属组织', '组织'), ('种族', '种族'), ('画师', '画师'), ('情报编号', '编号'),
                     ('干员id', '内部 ID')):
        if info.get(k):
            v = info[k]
            if k == '稀有度' and v.isdigit():
                v = '★' * int(v)
            o.append('<dt>%s</dt><dd>%s</dd>' % (label, esc(v)))
    o.append('<dt>剧情</dt><dd>%d 篇 · %d 句台词</dd>' % (cnt, lines))
    o.append('</dl>\n')
    ex = ['<a href="%s" target="_blank" rel="noopener">PRTS 干员档案</a>' % esc(prts(nm)),
          '<a href="%s" target="_blank" rel="noopener">语音记录</a>' % esc(prts(nm + '/语音')),
          '<a href="%s" target="_blank" rel="noopener">干员密录（PRTS）</a>' % esc(prts(nm + '/干员密录/1'))]
    o.append('<p class="meta">外部：%s</p>\n' % ' · '.join(ex))
    # 密录
    if nm in MEMBY:
        o.append('<h3 class="sh">干员密录</h3><div class="chipnav">%s</div>\n'
                 % ''.join('<a href="%s密录/%s.html#m%d">%s</a>' % (base, safe(nm), i + 1, esc(it['l']))
                           for i, it in enumerate(MEMBY[nm])))
    # 出场章节
    ps = PARTNERS.get(nm) or []
    if ps:
        o.append('<h3 class="sh">常同场干员</h3><div class="chipnav">%s</div>\n'
                 % ''.join('<a href="%s干员/%s.html">%s <small style="color:var(--mute)">%d</small></a>'
                           % (base, safe(o2), esc(o2), w) for o2, w in ps[:10]))
        o.append('<p class="meta"><a href="%s干员关系/index.html#focus=%s">在关系网中查看 %s →</a></p>\n'
                 % (base, urllib.parse.quote(nm), esc(nm)))
    o.append('<h3 class="sh">出场章节（%d 篇）</h3>\n' % cnt)
    o.append('<div class="bar" style="position:static"><input id="q" placeholder="搜索章节 / 分组">'
             '<span class="cnt" id="cnt"></span></div>\n')
    for gl, lab, href, c in chapters:
        o.append('<div class="opcard" data-s="%s" style="display:block">'
                 '<b style="font-size:.9rem"><a href="%s%s">%s</a></b>'
                 '<div class="meta">%s · %d 句</div></div>\n'
                 % (esc((lab + ' ' + gl).lower()), base, href, esc(lab), esc(gl), c))
    o.append(foot(base, stamp))
    o.append('<script>bindSearch("#q",".opcard",null,"#cnt")</script>')
    return ''.join(o)


# ---------------- 密录 ----------------
def build_memory_index(base, stamp):
    o = [head('干员密录 · 明日方舟剧情全集', base, '密录/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    tot = sum(len(v['items']) for v in MEM)
    o.append('<header class="top"><h1>干员密录</h1><p class="sub">%d 位干员 · %d 篇密录 · %s</p>'
             '</header>\n' % (len(MEM), tot, fmt(sum(i['wc'] for g in MEM for i in g['items']))))
    o.append('<div class="bar"><input id="q" placeholder="搜索干员名 / 密录标题">'
             '<span class="cnt" id="cnt"></span></div>\n')
    for g in sorted(MEM, key=lambda g: g['g']):
        nm = g['g']
        img = AVATARS.get(nm) or ''
        o.append('<div class="opcard" data-s="%s"><img src="%simages/avatar/%s" alt="" loading="lazy">'
                 '<div class="st"><b><a href="%s密录/%s.html">%s</a></b><small>%d 篇 · %s</small></div>'
                 '<div class="ls">%s</div></div>\n'
                 % (esc(nm.lower()), base, img, base, safe(nm), esc(nm), len(g['items']),
                    fmt(sum(i['wc'] for i in g['items'])),
                    ' · '.join('<a href="%s密录/%s.html#m%d">%s</a>' % (base, safe(nm), i + 1, esc(it['l']))
                               for i, it in enumerate(g['items']))))
    o.append(foot(base, stamp))
    o.append('<script>bindSearch("#q",".opcard",null,"#cnt")</script>')
    return ''.join(o)


def build_memory_page(g, base, stamp):
    nm = g['g']
    info = OPSINFO.get(nm, {})
    o = [head('%s · 干员密录 · 明日方舟剧情全集' % nm, base, '密录/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a><span>›</span>'
             '<a href="%s密录/index.html">干员密录</a></nav>\n' % (base, base))
    img = PORTRAIT.get(nm)
    src = base + 'images/portrait/' + img if img else (base + 'images/avatar/' + AVATARS[nm] if AVATARS.get(nm) else '')
    o.append('<header class="top chhead">%s<div><h1>%s · 干员密录</h1>'
             '<p class="sub">%d 篇 · %s%s</p></div></header>\n'
             % ('<img class="portrait" src="%s" alt="">' % src if src else '', esc(nm), len(g['items']),
                fmt(sum(i['wc'] for i in g['items'])),
                (' · <a href="%s干员/%s.html">干员档案</a>' % (base, safe(nm)) if nm in OPPAGES else '')))
    cmap = palette_map(g['items'])
    for i, it in enumerate(g['items'], 1):
        o.append('<section class="ch" id="m%d"><h2>%s<span class="meta"> · %s</span></h2>%s%s'
                 '<p class="meta"><a href="%s" target="_blank" rel="noopener">PRTS 原文</a></p>\n'
                 % (i, esc(it['l']), fmt(it['wc']), note_html(it['t']), brief_html(it['t'], base),
                    esc(prts(it['t']))))
        spk = [k for k, _ in it['spk'] if k in OPS]
        if spk:
            o.append('<div class="gallery">%s</div>\n' % ''.join(
                art_card(k, base, (base + '干员/%s.html' % safe(k)) if k in OPPAGES else prts(k),
                         OPSINFO.get(k, {}).get('职业', ''))
                for k in spk[:8]))
        if not any(b[0] in 'sn' for b in it['b']):
            o.append('<p class="nar">（本段无文字对白）</p>\n')
        for b in it['b']:
            t = b[0]
            if t == 'n':
                o.append('<p class="nar">%s</p>\n' % b[1])
            elif t == 's':
                sp, tx = b[1], b[2]
                if not sp:
                    o.append('<p class="nar">%s</p>\n' % tx)
                elif sp in OPS:
                    o.append('<p class="dlg" data-c="%d"><b class="nm">'
                             '<a href="%s干员/%s.html">%s</a></b>%s</p>\n'
                             % (cmap.get(sp, hue(sp)), base, safe(sp), esc(sp), tx))
                else:
                    o.append('<p class="dlg" data-c="%d"><b class="nm">%s</b>%s</p>\n'
                             % (cmap.get(sp, hue(sp)), esc(sp), tx))
            elif t == 'bg':
                if b[1] in BG:
                    o.append('<figure class="scene"><img src="%simages/bg/%s" alt="" loading="lazy"></figure>\n'
                             % (base, BG[b[1]]))
            elif t == 'cg':
                if b[1] in CGMAP:
                    o.append('<figure class="cg"><img src="%simages/cg/%s" alt="CG" loading="lazy"></figure>\n'
                             % (base, CGMAP[b[1]]))
            elif t == 'c':
                o.append('<div class="opt"><b>选项</b>%s</div>\n'
                         % ''.join('<span>%s</span>' % x for x in b[1]))
            elif t == 'h':
                o.append('<h3 class="sh">%s</h3>\n' % b[1])
        o.append('</section>\n')
    pfd, spk_all = {}, []
    for n, it in enumerate(g['items'], 1):
        e = PERFD.get(it['t'])
        if e:
            pfd[n - 1] = e
        for k, _ in it['spk']:
            if k not in spk_all:
                spk_all.append(k)
    o.append('<script>window.PFD=' + json.dumps(pfd, ensure_ascii=False, separators=(',', ':'))
             + ';window.PFS=' + json.dumps(perf_sprites(spk_all, base), ensure_ascii=False, separators=(',', ':'))
             + ';</script>')
    o.append(foot(base, stamp))
    return ''.join(o)


# ---------------- 敌人 ----------------
def en_slug(cat):
    return safe(cat or '未分类')


def build_enemy_index(groups, stamp):
    base = '../'
    o = [head('敌人档案 · 明日方舟剧情全集', base, '敌人/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    o.append('<header class="top"><h1>敌人档案</h1><p class="sub">%d 个单位 · %d 个种类分类</p>'
             '</header>\n' % (len(ENEMIES), len(groups)))
    o.append('<p class="meta">按「种类」归档；数据含地位级别、生命/攻击/防御/法抗/重量/攻击间隔与基础描述。</p>\n')
    o.append('<div class="chipnav">%s</div>\n' % ''.join(
        '<a href="%s.html">%s · %d</a>' % (en_slug(c), esc(c or '未分类'), len(v))
        for c, v in groups.items()))
    o.append(foot(base, stamp))
    return ''.join(o)


def build_enemy_group(cat, items, stamp):
    base = '../'
    o = [head('%s · 敌人档案 · 明日方舟剧情全集' % (cat or '未分类'), base, '敌人/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a><span>›</span>'
             '<a href="index.html">敌人档案</a></nav>\n' % base)
    o.append('<header class="top"><h1>%s</h1><p class="sub">%d 个单位</p></header>\n'
             % (esc(cat or '未分类'), len(items)))
    o.append('<div class="bar"><input id="q" placeholder="搜索名称 / 描述 / 登场活动">'
             '<select id="rk"><option value="">全部级别</option>'
             '<option>普通</option><option>精英</option><option>领袖</option></select>'
             '<span class="cnt" id="cnt"></span></div>\n')
    for e in sorted(items, key=lambda x: (x['rank'] != '领袖', x['rank'] != '精英',
                                          int(x['idx']) if x['idx'].lstrip('-').isdigit() else 9999, x['n'])):
        img = ENEMYIMG.get(e['p'])
        lv = e['lv'][0] if e['lv'] else {}
        stats = '生命 %s · 攻击 %s · 防御 %s · 法抗 %s · 重量 %s · 间隔 %s' % (
            lv.get('hp', '-'), lv.get('atk', '-'), lv.get('def', '-'), lv.get('res', '-'),
            lv.get('wt', '-'), lv.get('itv', '-'))
        extra = ''
        if len(e['lv']) > 1:
            rows = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                           % (esc(x['name']), esc(x.get('hp', '')), esc(x.get('atk', '')),
                              esc(x.get('def', '')), esc(x.get('res', ''))) for x in e['lv'])
            extra = ('<table class="tb"><tr><th>级别</th><th>生命</th><th>攻击</th><th>防御</th><th>法抗</th></tr>'
                     '%s</table>' % rows)
        o.append('<div class="ecard" data-s="%s" data-rk="%s">%s<div><b>%s</b>'
                 '<span class="tag">%s</span>%s'
                 '<div class="stats">%s</div>'
                 '<details><summary>描述与详情</summary><p>%s</p>%s<p class="meta">%s · '
                 '<a href="%s" target="_blank" rel="noopener">PRTS</a></p></details></div></div>\n'
                 % (esc((e['n'] + ' ' + e['desc'] + ' ' + e['ev'] + ' ' + cat).lower()), esc(e['rank']),
                    ('<img src="%simages/enemy/%s" alt="" loading="lazy">' % (base, img)) if img
                    else '<img alt="">',
                    esc(e['n']), esc(e['rank']), ('<span class="tag">%s</span>' % esc(e['ev'])) if e.get('ev') else '',
                    stats, esc(e['desc']) or '（无描述）', extra,
                    esc(' '.join(x for x in [e.get('idx', ''), e.get('dmg', ''),
                                             e.get('atk', ''), e.get('move', '')] if x)),
                    esc(prts(e['p']))))
    o.append(foot(base, stamp))
    o.append("""<script>
bindSearch("#q",".ecard",null,"#cnt");
var rk=document.getElementById('rk');
rk.addEventListener('change',function(){var v=rk.value;
 document.querySelectorAll('.ecard').forEach(function(e){
  e.classList.toggle('hidden',!!v&&e.dataset.rk!==v);});
 document.getElementById('q').dispatchEvent(new Event('input'));});
</script>""")
    return ''.join(o)


# ---------------- 关卡 ----------------
def stage_file(s):
    return {'主线': '主线', '活动': '活动', '悖论模拟': '悖论模拟'}.get(s['type'], '活动')


def stg_anchor(s):
    return ANCHOR.get(s['p'], 's')


def build_stage_page(ty, items, base, stamp):
    # 同名关卡去重（普通 / 突袭页会生成重复记录），保留信息更全的一条
    ranked = sorted(items, key=lambda s: (not (s['rec'] or '').startswith(('LV', '精英')),
                                           '-' in (s['rec'] or ''), s['code']))
    seen = set()
    uniq = []
    for s in ranked:
        k = (s['code'], s['name'])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(s)
    items = uniq
    o = [head('%s关卡 · 明日方舟剧情全集' % ty, base, '关卡/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a><span>›</span>'
             '<a href="%s关卡/index.html">关卡</a></nav>\n' % (base, base))
    o.append('<header class="top"><h1>%s关卡</h1><p class="sub">%d 个关卡 · 点击「剧情」跳到对应章节</p>'
             '</header>\n' % (esc(ty), len(items)))
    o.append('<div class="bar"><input id="q" placeholder="搜索代号 / 名称 / 区域">'
             '<span class="cnt" id="cnt"></span></div>\n')
    regions = OrderedDict()
    for s in sorted(items, key=lambda x: (x['region'] or 'zzz', x['code'])):
        regions.setdefault(s['region'] or '其他', []).append(s)
    for reg, lst in regions.items():
        o.append('<h3 class="sh">%s <span class="meta">%d 关</span></h3>\n' % (esc(reg), len(lst)))
        for s in lst:
            chs = CHAPTER_BY_PREFIX.get(s['p']) or []
            ch_html = ''
            if chs:
                ch_html = ' · 剧情 ' + '、'.join('<a href="%s%s#c%d">%s</a>'
                                                % (base, GFILE[g], n, esc(lab)) for g, lab, n in chs)
            o.append('<div class="stg" data-s="%s" id="%s"><span class="cd">%s</span>'
                     '<span><b>%s</b> <span class="m">%s · 推荐 %s · 敌人 %s · 消耗 %s</span>%s</span></div>\n'
                     % (esc((s['code'] + ' ' + s['name'] + ' ' + (s['region'] or '')).lower()),
                        stg_anchor(s), esc(s['code']), esc(s['name']), esc(s['region'] or ''),
                        esc(s['rec'] or '—'), esc(s['cnt'] or '—'), esc(s['cost'] or '—'), ch_html))
    o.append(foot(base, stamp))
    o.append('<script>bindSearch("#q",".stg",null,"#cnt")</script>')
    return ''.join(o)


def build_stage_index(stamp):
    base = '../'
    cnt = defaultdict(int)
    for s in STAGES:
        cnt[s['type']] += 1
    o = [head('关卡一览 · 明日方舟剧情全集', base, '关卡/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    o.append('<header class="top"><h1>关卡一览</h1><p class="sub">共 %d 个关卡（%s）</p></header>\n'
             % (len(STAGES), '、'.join('%s %d' % (k, v) for k, v in cnt.items())))
    o.append('<div class="card"><h3><a href="%s关卡/主线.html">主线关卡</a></h3>'
             '<p class="meta">%d 关 · 序章至最新主线</p></div>\n' % (base, cnt['主线']))
    o.append('<div class="card"><h3><a href="%s关卡/活动.html">活动 / 支线关卡</a></h3>'
             '<p class="meta">%d 关 · SideStory、联动与常驻活动</p></div>\n' % (base, cnt['活动']))
    o.append('<div class="card"><h3><a href="%s关卡/悖论模拟.html">悖论模拟</a></h3>'
             '<p class="meta">%d 关</p></div>\n' % (base, cnt['悖论模拟']))
    o.append(foot(base, stamp))
    return ''.join(o)


# ---------------- 活动 ----------------
def build_activity_page(stamp):
    base = '../'
    o = [head('活动一览 · 明日方舟剧情全集', base, '活动/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    o.append('<header class="top"><h1>活动一览</h1><p class="sub">%d 个活动 · 按开始时间倒序</p>'
             '</header>\n' % len(ACTS))
    o.append('<div class="bar"><input id="q" placeholder="搜索活动名 / 类型">'
             '<span class="cnt" id="cnt"></span></div>\n')
    for a in ACTS:
        if a.get('hidden'):
            continue
        bn = BANNER.get(a['p'])
        img = '<img src="%simages/banner/%s" alt="" loading="lazy">' % (base, bn) if bn else ''
        date = (a['start'] or '')[:10].replace('-', '.')
        links = []
        g = ACT_GROUP.get(a['p']) or ACT_GROUP.get(a['short'])
        if g:
            links.append('<a href="%s%s">剧情：%s</a>' % (base, GFILE[g], esc(g)))
        links.append('<a href="%s" target="_blank" rel="noopener">PRTS 活动页</a>' % esc(prts(a['p'])))
        o.append('<div class="actcard" data-s="%s">%s<h3>%s</h3>'
                 '<p class="meta">%s · %s%s</p><p class="meta">%s</p></div>\n'
                 % (esc((a['name'] + ' ' + a['short'] + ' ' + a['type'] + ' ' + a['p']).lower()),
                    img, esc(a['name']), esc(date), esc(a['type']),
                    (' · ' + esc(a['sub'])) if a.get('sub') else '', ' · '.join(links)))
    o.append(foot(base, stamp))
    o.append('<script>bindSearch("#q",".actcard",null,"#cnt")</script>')
    return ''.join(o)


# ---------------- 首页 ----------------
def build_search_page(stamp):
    """全文搜索：索引按 ~5MB 切片写成 搜索/dN.js，首次搜索时按需加载。"""
    base = '../'
    rows = []
    lines = 0
    for g in DATA:
        fn = GFILE[g['g']]
        for n, it in enumerate(g['items'], 1):
            f = []
            for b in it['b']:
                if b[0] == 's':
                    f.append(b[1] or '')
                    f.append(b[2] or '')
                elif b[0] == 'n':
                    f.append('')
                    f.append(b[1] or '')
            if not f:
                continue
            lines += len(f) // 2
            rows.append([fn, g['g'], it['l'], 'c%d' % n, 0, '\x01'.join(f)])
    for g in MEM:
        nm = g['g']
        fn = '密录/%s.html' % safe(nm)
        for n, it in enumerate(g['items'], 1):
            f = []
            for b in it['b']:
                if b[0] == 's':
                    f.append(b[1] or '')
                    f.append(b[2] or '')
                elif b[0] == 'n':
                    f.append('')
                    f.append(b[1] or '')
            if not f:
                continue
            lines += len(f) // 2
            rows.append([fn, nm + ' · 干员密录', it['l'], 'm%d' % n, 1, '\x01'.join(f)])

    # 按 ~5MB 切片
    shards, cur, size = [], [], 0
    for r in rows:
        rj = json.dumps(r, ensure_ascii=False, separators=(',', ':'))
        cur.append(rj)
        size += len(rj.encode('utf-8')) + 1
        if size >= 5 * 1024 * 1024:
            shards.append(cur)
            cur, size = [], 0
    if cur:
        shards.append(cur)

    sd = os.path.join(ROOT, '搜索')
    os.makedirs(sd, exist_ok=True)
    for i, sh in enumerate(shards):
        body = 'SRC.push(%s);\n' % (','.join(sh))
        with open(os.path.join(sd, 'd%d.js' % i), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(body)

    o = [head('全文搜索 · 明日方舟剧情全集', base, '搜索/index.html')]
    o.append('<nav class="crumb"><a href="%sindex.html">目录</a></nav>\n' % base)
    o.append('<header class="top"><h1>全文搜索</h1>'
             '<p class="sub">%d 篇 · %d 行台词 · 搜角色名 / 任意台词 / 章节名</p></header>\n'
             % (len(rows), lines))
    o.append('<div class="bar" style="position:sticky"><input id="q" '
             'placeholder="输入台词或角色名，如「源石」「阿米娅」"><span class="cnt" id="cnt"></span></div>\n')
    o.append('<div class="chipnav" id="flt"><a href="javascript:void(0)" data-k="" class="on">全部</a>'
             '<a href="javascript:void(0)" data-k="0">剧情</a>'
             '<a href="javascript:void(0)" data-k="1">密录</a></div>\n')
    o.append('<p class="meta" id="stat">输入 1 个字以上开始搜索；首次搜索需要加载索引（约 %d MB，之后会缓存）。</p>\n'
             % max(1, round(sum(os.path.getsize(os.path.join(sd, 'd%d.js' % i)) for i in range(len(shards))) / 1048576.0)))
    o.append('<div id="hits"></div>\n')
    o.append(foot(base, stamp))
    o.append('<script>var SRC=[],SH=%d;</script>\n' % len(shards))
    o.append(SEARCH_JS)
    return ''.join(o)


SEARCH_JS = """
<script>
(function(){
var q=document.getElementById('q'),hits=document.getElementById('hits'),
    stat=document.getElementById('stat'),cnt=document.getElementById('cnt'),
    flt=document.getElementById('flt'),kind='',loaded=0,loading=false,wait=[];
function esc(x){return String(x)}
function hl(t,v){var out='',i=0,n=v.length,guard=0;
 while(i<t.length&&guard++<4000){var j=t.indexOf(v,i);
  if(j<0){out+=t.slice(i);break}
  var amp=t.lastIndexOf('&',j),semi=t.lastIndexOf(';',j);
  if(amp>semi){out+=t.slice(i,j+1);i=j+1;continue}
  out+=t.slice(i,j)+'<mark>'+t.slice(j,j+n)+'</mark>';i=j+n}
 return out}
function render(msg,html){hits.innerHTML=html;stat.textContent=msg}
function load(cb){
 if(loaded>=SH){cb();return}
 wait.push(cb);
 if(loading)return;
 loading=true;stat.textContent='正在加载索引…（0/'+SH+'）';
 for(var i=0;i<SH;i++){
  (function(i){var el=document.createElement('script');
   el.src='d'+i+'.js';
   el.onload=function(){loaded++;stat.textContent='正在加载索引…（'+loaded+'/'+SH+'）';
    if(loaded>=SH){loading=false;var w=wait;wait=[];w.forEach(function(f){f()})}};
   el.onerror=function(){loaded++;stat.textContent='索引片段加载失败：d'+i+'.js'};
   document.head.appendChild(el)})(i)}
}
function scan(){
 var v=q.value.trim();cnt.textContent='';
 if(!v){render('输入 1 个字以上开始搜索；首次搜索需要加载索引。','');return}
 var low=v.toLowerCase(),sec=[],line=[],total=0,MAX=200;
 for(var i=0;i<SRC.length;i++){
  var r=SRC[i];
  if(kind!==''&&String(r[4])!==kind)continue;
  if((r[1]+' '+r[2]).toLowerCase().indexOf(low)>=0&&sec.length<40)
   sec.push('<div class="sechit"><a href="../'+r[0]+'#'+(r[4]===1?'m':'c')+r[3].slice(1)+'">'+
    hl(r[2],v)+'</a><small>'+hl(r[1],v)+'</small></div>');
  var s=r[5];if(s.indexOf(v)<0)continue;
  var f=s.split('\u0001');
  for(var k=1;k<f.length;k+=2){
   if(f[k].indexOf(v)<0)continue;
   total++;
   if(line.length<MAX){
    var spk=f[k-1]||'旁白';
    line.push('<div class="sr"><div class="sh"><a href="../'+r[0]+'#'+(r[4]===1?'m':'c')+r[3].slice(1)+'">'+r[2]+
     '</a><span>'+r[1]+'</span></div><p class="st"><b>'+hl(spk,v)+'</b>'+hl(f[k],v)+'</p></div>');
   }
   if(total>8000)break;
  }
  if(total>8000)break;
 }
 var html='';
 if(sec.length)html+='<h3 class="sh">章节 · '+sec.length+'</h3>'+sec.join('');
 if(line.length)html+='<h3 class="sh">台词 · '+(total>MAX?('前 '+MAX+' / '+total+' 条'):total+' 条')+'</h3>'+line.join('');
 if(!html)html='<p class="meta">没有找到「'+v.replace(/</g,'&lt;')+'」，换个短一点的词试试。</p>';
 render('「'+v+'」：章节 '+sec.length+' 条，台词 '+total+' 条',html);
 cnt.textContent=total?total+' 条台词':'';
}
function run(){var v=q.value.trim();if(!v){scan();return}load(scan)}
var t=null;q.addEventListener('input',function(){clearTimeout(t);t=setTimeout(run,220)});
flt.addEventListener('click',function(e){var a=e.target.closest('a');if(!a)return;
 var as=flt.querySelectorAll('a');for(var i=0;i<as.length;i++)as[i].className='';
 a.className='on';kind=a.dataset.k;run()});
var h=decodeURIComponent(location.hash||'');
if(h.indexOf('#q=')===0){q.value=h.slice(3);run()}
})();
</script>
"""



def build_home(stamp, op_count):
    base = ''
    tot_pages = sum(len(g['items']) for g in DATA)
    tot_wc = sum(i['wc'] for g in DATA for i in g['items'])
    cg_use = sum(1 for g in DATA for i in g['items'] for b in i['b'] if b[0] == 'cg' and b[1] in CGMAP)
    mem_pages = sum(len(g['items']) for g in MEM)
    o = [head('明日方舟 · 剧情全集', base, 'index.html')]
    o.append('<header class="top"><h1>明日方舟 · 剧情全集</h1>'
             '<p class="sub">主线 · 支线 · 故事集 · 密录 · 干员 · 敌人 · 关卡 · 活动</p></header>\n')
    o.append('<div id="rdhome"></div>\n')
    o.append('<div class="card"><h3>剧情</h3><p class="meta">%d 组 · %d 篇 · %s · %d 张剧情 CG</p>'
             '<div class="chipnav"><a href="剧情/主线.html">主线</a><a href="剧情/支线.html">支线</a>'
             '<a href="剧情/剧情.html">故事集</a></div></div>\n'
             % (len(DATA), tot_pages, fmt(tot_wc), cg_use))
    o.append('<div class="card"><h3>干员密录</h3><p class="meta">%d 位干员 · %d 篇</p>'
             '<div class="chipnav"><a href="密录/index.html">进入密录</a></div></div>\n'
             % (len(MEM), mem_pages))
    o.append('<div class="card"><h3>干员档案</h3><p class="meta">%d 位干员 · 立绘 / 出场章节 / 密录</p>'
             '<div class="chipnav"><a href="干员/index.html">干员索引</a></div></div>\n' % op_count)
    o.append('<div class="card"><h3>敌人档案</h3><p class="meta">%d 个单位 · 按种类归档</p>'
             '<div class="chipnav"><a href="敌人/index.html">敌人索引</a></div></div>\n' % len(ENEMIES))
    o.append('<div class="card"><h3>关卡资料</h3><p class="meta">%d 个关卡 · 关卡与剧情双向跳转</p>'
             '<div class="chipnav"><a href="关卡/index.html">关卡一览</a></div></div>\n' % len(STAGES))
    o.append('<div class="card"><h3>活动一览</h3><p class="meta">%d 个活动 · 时间线</p>'
             '<div class="chipnav"><a href="活动/index.html">活动时间线</a></div></div>\n'
             % sum(1 for a in ACTS if not a.get('hidden')))
    o.append('<div class="card"><h3>剧情时间线</h3><p class="meta">按泰拉年表排序 · 可缩放思维导图 · 点击直达章节</p>'
             '<div class="chipnav"><a href="时间线/index.html">打开思维导图</a></div></div>\n')
    o.append('<div class="card"><h3>干员关系网</h3><p class="meta">%d 位干员 · %d 条共演关系 · 可缩放拖动</p>'
             '<div class="chipnav"><a href="干员关系/index.html">打开关系网</a></div></div>\n'
             % (len({a for e in RG_EDGES for a in e[:2]}), len(RG_EDGES)))
    o.append('<h3 class="sh">剧情总搜索</h3>\n')
    o.append('<div class="bar" style="position:static"><input id="q" placeholder="章节名 / 分组 / 干员名">'
             '<span class="cnt" id="cnt"></span></div>\n'
             '<p class="meta">这里是章节索引；想按台词原文搜（比如某句话、某个角色说过什么），'
             '用 <a href="搜索/index.html">全文搜索</a>。</p>\n<div id="hits"></div>\n')
    o.append(foot(base, stamp))
    # 索引 JSON（章节标题 + 干员 + 立绘）
    idx = []
    for g in DATA:
        for n, it in enumerate(g['items'], 1):
            idx.append([g['g'], it['l'], it['t'], GFILE[g['g']], n,
                        ' '.join(k for k, _ in it['spk']), 0])
    for g in MEM:
        for n, it in enumerate(g['items'], 1):
            idx.append([g['g'] + ' · 干员密录', it['l'], it['t'], '密录/%s.html' % safe(g['g']), n,
                        ' '.join(k for k, _ in it['spk']), 1])
    o.append('<script>var IDX=%s;</script>\n' % json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
    o.append("""<script>
var q=document.getElementById('q'),hits=document.getElementById('hits'),cnt=document.getElementById('cnt');
function run(){var v=q.value.trim().toLowerCase();if(!v){hits.innerHTML='';cnt.textContent='';return;}
 var out=[],i;
 for(i=0;i<IDX.length&&out.length<200;i++){var r=IDX[i];
  var s=(r[0]+' '+r[1]+' '+r[2]+' '+r[5]).toLowerCase();
  if(s.indexOf(v)>=0){var pre=r[6]===1?'m':'c';
   out.push('<div class="opcard" style="display:block"><b><a href="'+r[3]+'#'+pre+r[4]+'">'+
   r[1].replace(/</g,'&lt;')+'</a></b><div class="meta">'+r[0].replace(/</g,'&lt;')+'</div></div>');}}
 cnt.textContent=out.length+' 条';
 hits.innerHTML=out.join('');}
q.addEventListener('input',run);
</script>""")
    return ''.join(o)


# ---------------- 索引构建 ----------------
GFILE = {}
STAGE_BY_PREFIX = {}
CHAPTER_BY_PREFIX = {}
ACT_GROUP = {}
MEMBY = {g['g']: g['items'] for g in MEM}
ANCHOR = {s['p']: 's%d' % i for i, s in enumerate(STAGES)}
OPPAGES = set()
RG_EDGES = []
PARTNERS = {}


def main():
    stamp = time.strftime('%Y-%m-%d %H:%M')
    os.makedirs(ROOT, exist_ok=True)
    for d in ('主线', '支线', '剧情', '干员', '密录', '敌人', '关卡', '活动', '时间线', '干员关系', '搜索'):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        # 不再整目录删除：直接覆盖写，避免触发批量删除保护；
        # 若改过组名，旧页面会残留，可用 clean_orphans.py 单独清理。

    # 剧情文件命名
    order = []
    for ty in ('主线', '支线', '剧情'):
        gs = [g for g in DATA if g['ty'] == ty]
        for n, g in enumerate(gs, 1):
            GFILE[g['g']] = '%s/%02d_%s.html' % (TYPE_DIR[ty], n, safe(g['g']))
            order.append(g)

    # 关卡前缀索引
    for s in STAGES:
        STAGE_BY_PREFIX[s['p']] = s
        CHAPTER_BY_PREFIX.setdefault(s['p'], [])
    for g in DATA:
        for n, it in enumerate(g['items'], 1):
            pfx = it['t'].split('/')[0]
            CHAPTER_BY_PREFIX.setdefault(pfx, []).append((g['g'], it['l'], n))

    # 活动 → 剧情组
    gnames = {g['g'] for g in DATA}
    for a in ACTS:
        for key in (a['p'], a['short'], a['name']):
            if key in gnames:
                ACT_GROUP[a['p']] = key
                break
        else:
            for gname in gnames:
                if gname and (gname in a['p'] or a['p'] in gname):
                    ACT_GROUP[a['p']] = gname
                    break

    # 干员出场统计：台词（spk）+ 立绘出场（chapter_ops）
    target_info = {}
    for g in DATA:
        for n, it in enumerate(g['items'], 1):
            target_info[it['t']] = (g['g'], it['l'], GFILE[g['g']] + '#c%d' % n)

    lines_of, chaps = {}, {}
    for target, info in target_info.items():
        gl, lab, href = info
        chaps.setdefault(href, (gl, lab))
    for g in DATA:
        for n, it in enumerate(g['items'], 1):
            href = GFILE[g['g']] + '#c%d' % n
            chaps.setdefault(href, (g['g'], it['l']))
            for k, c in it['spk']:
                if k in OPS:
                    lines_of[k] = lines_of.get(k, 0) + c
    # 每章 → 干员出现次数（台词 + 立绘加权）
    opchap = defaultdict(dict)
    for g in DATA:
        for n, it in enumerate(g['items'], 1):
            href = GFILE[g['g']] + '#c%d' % n
            for k, c in it['spk']:
                if k in OPS:
                    opchap[k][href] = opchap[k].get(href, 0) + c
    for target, cnts in CHAPTER_OPS.items():
        info = target_info.get(target)
        if not info:
            continue
        href = info[2]
        for nm, c in cnts.items():
            if nm in OPS:
                opchap[nm][href] = opchap[nm].get(href, 0) + c * 10
    for g in MEM:
        for it in g['items']:
            for k, c in it['spk']:
                if k in OPS:
                    lines_of[k] = lines_of.get(k, 0) + c
    app = {}
    for nm, hs in opchap.items():
        lst = sorted(((chaps[h][0], chaps[h][1], h, c) for h, c in hs.items()), key=lambda x: -x[3])
        app[nm] = (lines_of.get(nm, 0), len(lst), lst)
    # 只在密录里出现的干员
    for nm in lines_of:
        if nm not in app:
            app[nm] = (lines_of[nm], 0, [])

    # 共演关系（关系网 + 干员页「常同场干员」）
    global RG_EDGES, PARTNERS
    RG_EDGES = relation.edges_of(DATA, OPS, min_shared=2, max_edges=6000)
    PARTNERS = relation.partners_of(RG_EDGES, app)
    print('共演边', len(RG_EDGES), flush=True)

    # 剧情页
    for i, g in enumerate(order):
        links = {}
        if i > 0:
            links['prev'] = (order[i - 1]['g'], GFILE[order[i - 1]['g']])
        if i + 1 < len(order):
            links['next'] = (order[i + 1]['g'], GFILE[order[i + 1]['g']])
        html = build_group(g, os.path.basename(GFILE[g['g']]), '../', TYPE_DIR[g['ty']], links, stamp)
        open(os.path.join(ROOT, GFILE[g['g']]), 'w', encoding='utf-8').write(html)
    print('剧情 groups', len(order), flush=True)

    # 分类目录页（放在 剧情/ 目录下，与导航一致）
    for ty in ('主线', '支线', '剧情'):
        d = TYPE_DIR[ty]
        html = build_type_index(ty, '../', [g for g in DATA if g['ty'] == ty], stamp)
        open(os.path.join(ROOT, '剧情', d + '.html'), 'w', encoding='utf-8').write(html)
    print('分类目录 done', flush=True)

    # 干员
    OPPAGES.update(app)
    open(os.path.join(ROOT, '干员', 'index.html'), 'w', encoding='utf-8').write(build_ops_index('../', app, stamp))
    for nm in app:
        open(os.path.join(ROOT, '干员', safe(nm) + '.html'), 'w', encoding='utf-8').write(
            build_op_page(nm, app, stamp))
    print('干员页', len(app), flush=True)

    # 密录
    open(os.path.join(ROOT, '密录', 'index.html'), 'w', encoding='utf-8').write(build_memory_index('../', stamp))
    for g in MEM:
        open(os.path.join(ROOT, '密录', safe(g['g']) + '.html'), 'w', encoding='utf-8').write(
            build_memory_page(g, '../', stamp))
    print('密录页', len(MEM), flush=True)

    # 敌人
    groups = OrderedDict()
    for e in ENEMIES:
        groups.setdefault(e['cat'] or '未分类', []).append(e)
    groups = OrderedDict(sorted(groups.items(), key=lambda kv: -len(kv[1])))
    open(os.path.join(ROOT, '敌人', 'index.html'), 'w', encoding='utf-8').write(build_enemy_index(groups, stamp))
    for cat, items in groups.items():
        open(os.path.join(ROOT, '敌人', en_slug(cat) + '.html'), 'w', encoding='utf-8').write(
            build_enemy_group(cat, items, stamp))
    print('敌人页', len(groups), flush=True)

    # 关卡
    open(os.path.join(ROOT, '关卡', 'index.html'), 'w', encoding='utf-8').write(build_stage_index(stamp))
    for ty in ('主线', '活动', '悖论模拟'):
        items = [s for s in STAGES if s['type'] == ty]
        open(os.path.join(ROOT, '关卡', ty + '.html'), 'w', encoding='utf-8').write(
            build_stage_page(ty, items, '../', stamp))
    print('关卡页', len(STAGES), flush=True)

    # 活动
    open(os.path.join(ROOT, '活动', 'index.html'), 'w', encoding='utf-8').write(build_activity_page(stamp))
    print('活动页', len(ACTS), flush=True)

    # 干员关系网（剧情共演）
    open(os.path.join(ROOT, '干员关系', 'index.html'), 'w', encoding='utf-8').write(
        relation.build(ROOT, stamp, app, OPSINFO, RG_EDGES, head, foot, safe, AVATARS))
    print('关系网节点', len({a for e in RG_EDGES for a in e[:2]}), '边', len(RG_EDGES), flush=True)

    # 剧情时间线
    open(os.path.join(ROOT, '时间线', 'index.html'), 'w', encoding='utf-8').write(
        timeline.build(ROOT, stamp, target_info, GFILE, prts, head, foot))
    print('时间线 done', flush=True)

    # 全文搜索
    open(os.path.join(ROOT, '搜索', 'index.html'), 'w', encoding='utf-8').write(build_search_page(stamp))
    print('search done', flush=True)

    # 首页
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(build_home(stamp, len(app)))
    print('home done', flush=True)


if __name__ == '__main__':
    main()
