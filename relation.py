# -*- coding: utf-8 -*-
"""干员关系网：列表（移动优先）+ 中心星图（手机友好的关系图）。

build(root, stamp, app, opinfo, edges, head, foot, safe, avatar)
"""
import json, os
from collections import defaultdict

JOBS = ['先锋', '近卫', '重装', '狙击', '术师', '医疗', '辅助', '特种']
JCOL = {'先锋': '#d4574e', '近卫': '#c8792c', '重装': '#9a7b4f', '狙击': '#4f9d5d',
        '术师': '#8e6cb8', '医疗': '#4a86b8', '辅助': '#3fa08d', '特种': '#7f8a93'}


def edges_of(data, ops, min_shared=2, max_edges=6000):
    pair = defaultdict(int)
    for g in data:
        for it in g['items']:
            names = [k for k, c in it['spk'] if k in ops]
            names = list(dict.fromkeys(names))[:18]
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    a, b = names[i], names[j]
                    pair[(a, b) if a < b else (b, a)] += 1
    es = [(a, b, c) for (a, b), c in pair.items() if c >= min_shared]
    es.sort(key=lambda e: -e[2])
    return es[:max_edges]


def partners_of(edges, nodes, top=8):
    p = defaultdict(list)
    for a, b, w in edges:
        p[a].append((b, w))
        p[b].append((a, w))
    for k in p:
        p[k].sort(key=lambda x: -x[1])
        p[k] = p[k][:top]
    return p


RG_CSS = """
.wrap{max-width:72rem!important}
/* 工具条 */
.rgbar{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;padding:.55rem 0 .55rem;
 border-bottom:1px solid var(--line)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:10px;overflow:hidden;flex:none}
.seg button{border:0;background:var(--card);color:var(--mute);padding:.38rem .8rem;font-size:.86rem;
 cursor:pointer;font-family:inherit}
.seg button+button{border-left:1px solid var(--line)}
.seg button.on{background:var(--acc);color:#fff}
#rgq{flex:1;min-width:8rem;padding:.42rem .7rem;border:1px solid var(--line);border-radius:10px;
 background:var(--card);color:var(--fg);font-size:.9rem;font-family:inherit}
#rgq:focus{outline:2px solid var(--acc);outline-offset:1px}
#rgstat{color:var(--mute);font-size:.75rem;white-space:nowrap}
/* 职业筛选 */
.jobs{display:flex;gap:.32rem;flex-wrap:wrap;padding:.55rem 0 .2rem}
.jobs button{display:inline-flex;align-items:center;gap:.3rem;border:1px solid var(--line);
 background:var(--card);color:var(--fg);border-radius:99px;padding:.22rem .55rem;font-size:.76rem;
 cursor:pointer;font-family:inherit}
.jobs button i{width:.55rem;height:.55rem;border-radius:50%;display:inline-block}
.jobs button.on{background:var(--acc);border-color:var(--acc);color:#fff}
.jobs button.on i{background:#fff!important}
/* 列表 */
.jgh{display:flex;align-items:center;gap:.45rem;margin:1.1rem 0 .2rem;font-size:.92rem}
.jgh i{width:.6rem;height:.6rem;border-radius:50%;display:inline-block}
.jgh small{color:var(--mute);font-weight:400;font-size:.74rem}
.rgcard{display:flex;gap:.65rem;padding:.55rem 0;border-bottom:1px solid var(--line);align-items:flex-start}
.rgcard img{width:2.5rem;height:2.5rem;border-radius:50%;background:var(--line);flex:none;object-fit:cover}
.rgcard .bd{flex:1;min-width:0}
.rgcard .top{display:flex;align-items:center;gap:.4rem;flex-wrap:wrap}
.rgcard .nm{font-weight:600;font-size:.95rem;text-decoration:none;color:var(--fg)}
.rgcard .nm:hover{color:var(--acc)}
.rgcard .job{font-size:.7rem;color:#fff;padding:.02rem .4rem;border-radius:99px;line-height:1.6}
.rgcard .l{color:var(--mute);font-size:.74rem}
.rgcard .pp{margin-top:.18rem;font-size:.8rem;color:var(--mute);display:flex;flex-wrap:wrap;
 gap:.3rem .5rem;align-items:baseline}
.rgcard .pp em{font-style:normal;color:var(--mute);font-size:.74rem}
.rgcard .pp a{color:var(--fg);text-decoration:none;border-bottom:1px dotted var(--line)}
.rgcard .pp a:hover{color:var(--acc);border-color:var(--acc)}
.rgcard .pp b{font-weight:600;color:var(--acc);font-size:.72rem}
#rgempty{color:var(--mute);font-size:.86rem;padding:1rem .2rem}
/* 中心星图 */
#rgstar{position:relative;height:64vh;min-height:400px;border:1px solid var(--line);
 border-radius:12px;overflow:hidden;background:radial-gradient(circle at 50% 38%,#171a21 0%,#0c0d11 100%);
 touch-action:none;user-select:none;-webkit-user-select:none}
#rgstar.dragging{cursor:grabbing}
#rglinks{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#rgcenter{position:absolute;left:50%;top:42%;transform:translate(-50%,-50%);z-index:3;
 display:flex;flex-direction:column;align-items:center;text-align:center;pointer-events:none;max-width:60%}
#rgcenter .cav{width:66px;height:66px;border-radius:50%;overflow:hidden;
 border:3px solid rgba(255,255,255,.3);box-shadow:0 6px 22px rgba(0,0,0,.45);background:#20242c;margin-bottom:.35rem}
#rgcenter .cav img{width:100%;height:100%;object-fit:cover;display:block}
#rgcenter .cnm{pointer-events:auto;color:#fff;font-weight:700;font-size:1.05rem;text-decoration:none;
 text-shadow:0 1px 6px rgba(0,0,0,.75)}
#rgcenter .cnm:hover{color:var(--acc)}
#rgcenter .cjob{margin-top:.22rem;font-size:.68rem;color:#fff;padding:.02rem .5rem;border-radius:99px;
 pointer-events:auto;text-decoration:none;display:inline-block}
#rgcenter .cst{color:#9aa1ad;font-size:.68rem;margin-top:.24rem;text-shadow:0 1px 4px rgba(0,0,0,.6);
 letter-spacing:.01em;white-space:nowrap}
#rgcenter.compact .cst{display:none}
#rgcenter.compact .cav{width:46px;height:46px;border-width:2px}
#rgcenter.compact .cnm{font-size:.92rem}
#rgcenter .cav,#rgcenter .cnm{transition:width .18s,height .18s,font-size .18s}
#rgnodes .pn b{font-size:var(--pns,.76rem)}
#rgnodes .pn em{font-size:calc(var(--pns,.76rem) * .9)}
.rgtools2{position:absolute;right:.55rem;top:.55rem;display:flex;flex-direction:column;gap:.3rem;z-index:4}
.rgtools2 button{width:2.2rem;height:2.2rem;border-radius:10px;border:1px solid #2c313b;
 background:rgba(26,29,36,.92);color:#cfd3da;font-size:.95rem;cursor:pointer;font-family:inherit}
.rgtools2 button:hover{color:#fff;border-color:#4a5160}
#rgnodes .pn{position:absolute;transform:translate(-50%,-50%);z-index:2;display:flex;flex-direction:column;
 align-items:center;gap:.12rem;background:transparent;border:0;cursor:pointer;padding:.15rem;font-family:inherit}
#rgnodes .pn .pav{display:block;border-radius:50%;overflow:hidden;border:2px solid rgba(255,255,255,.32);
 background:#20242c;box-shadow:0 3px 12px rgba(0,0,0,.4);transition:transform .16s}
#rgnodes .pn .pav img{width:100%;height:100%;object-fit:cover;display:block}
#rgnodes .pn b{color:#eceae5;font-size:.76rem;font-weight:600;max-width:6.2rem;overflow:hidden;
 text-overflow:ellipsis;white-space:nowrap;text-shadow:0 1px 4px rgba(0,0,0,.85)}
#rgnodes .pn em{font-style:normal;color:#ffcf9c;font-size:.68rem;background:rgba(0,0,0,.45);
 border-radius:99px;padding:.02rem .42rem}
#rgnodes .pn:active .pav{transform:scale(.94)}
#rgmore{position:absolute;left:.6rem;right:.6rem;bottom:.55rem;text-align:center;color:#8a90a0;
 font-size:.72rem;z-index:2;pointer-events:none}
.rgback{position:absolute;left:.55rem;top:.55rem;z-index:4}
.rgback button{border:1px solid #2c313b;background:rgba(26,29,36,.92);color:#cfd3da;border-radius:99px;
 padding:.3rem .75rem;font-size:.78rem;cursor:pointer;font-family:inherit}
.rgback button:hover{color:#fff;border-color:#4a5160}
.rghint{color:var(--mute);font-size:.75rem;padding:.5rem 0 0;line-height:1.6}
@media(max-width:600px){
 #rgstar{height:58vh;min-height:360px}
 #rgcenter .cav{width:64px;height:64px}
 #rgnodes .pn b{font-size:.72rem;max-width:5.2rem}
}
"""

RG_BODY = """
<div class="rgbar">
  <div class="seg" id="rgseg"><button data-v="list">列表</button><button data-v="map">关系图</button></div>
  <input id="rgq" type="search" placeholder="搜索干员直达星图中心">
  <span id="rgstat"></span>
</div>
<div class="jobs" id="rgjobs"></div>
<div id="rglist"></div>
<div id="rgmap" hidden>
  <div id="rgstar">
    <svg id="rglinks"></svg>
    <div id="rgcenter"></div>
    <div id="rgnodes"></div>
    <div id="rgmore"></div>
    <div class="rgtools2">
      <button id="rgzin" type="button" title="放大（少而大）">＋</button>
      <button id="rgzout" type="button" title="缩小（多而小）">－</button>
      <button id="rgzreset" type="button" title="恢复默认">⤢</button>
    </div>
    <div class="rgback" id="rgback" hidden><button id="rgbackbtn" type="button">← 返回</button></div>
  </div>
  <div class="rghint">双指捏合 / 滚轮 / ＋－ 缩放：<em style="color:var(--acc)">缩得越小，同场搭档显示得越多</em> ·
   点搭档头像换到中心 · <em style="color:var(--acc)">数字</em> = 两人同场章节次数 · 点中心名字进档案页 · 搜索框直达任意干员</div>
</div>
"""

RG_JS = r"""<script>
(function(){
var D = window.RG, JCOL = window.JCOL;
var N = D.nodes, E = D.edges, jobs = D.jobs;
var list = document.getElementById('rglist'), mapbox = document.getElementById('rgmap'),
    stat = document.getElementById('rgstat'), q = document.getElementById('rgq'),
    seg = document.getElementById('rgseg'), jobsBox = document.getElementById('rgjobs');
var esc = function(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); };
var byName = {}, job = '', qv = '';

for (var i = 0; i < N.length; i++) byName[N[i].n] = N[i];

/* 全量邻接（星图用，比 node.p 的 top-N 更全） */
var adj = [];
for (var i = 0; i < N.length; i++) adj.push([]);
for (var e = 0; e < E.length; e++) {
  adj[E[e][0]].push([E[e][1], E[e][2]]);
  adj[E[e][1]].push([E[e][0], E[e][2]]);
}
for (var i = 0; i < N.length; i++) adj[i].sort(function(a, b){ return b[1] - a[1]; });

/* ================= 列表视图 ================= */
function cardHTML(n){
  var pp = (n.p || []).slice(0, 5).map(function(pp2){
    var o = byName[pp2[0]];
    var nm = o ? '<a href="' + o.h + '">' + esc(pp2[0]) + '</a>'
               : '<span>' + esc(pp2[0]) + '</span>';
    return nm + ' <b>' + pp2[1] + '</b>';
  }).join(' · ');
  var av = n.a ? '<img src="../images/avatar/' + n.a + '" alt="" loading="lazy">'
               : '<img alt="" style="visibility:hidden">';
  return '<div class="rgcard" data-n="' + esc(n.n) + '">' + av +
    '<div class="bd"><div class="top">' +
      '<a class="nm" href="' + n.h + '">' + esc(n.n) + '</a>' +
      (n.j ? '<span class="job" style="background:' + (JCOL[n.j] || '#8a8f99') + '">' + esc(n.j) + '</span>' : '') +
      '<span class="l">' + n.l + ' 句 · ' + (n.p || []).length + ' 位同场</span>' +
    '</div>' +
    (pp ? '<div class="pp"><em>常同场</em>' + pp + '</div>' : '') +
    '</div></div>';
}
function renderList(){
  var groups = {};
  N.forEach(function(n){
    var hay = n.n + ' ' + (n.p || []).map(function(x){ return x[0]; }).join(' ');
    if (qv && hay.toLowerCase().indexOf(qv) < 0) return;
    if (job && n.j !== job) return;
    var k = n.j || '其他';
    (groups[k] = groups[k] || []).push(n);
  });
  var order = jobs.concat(['其他']);
  var out = [], total = 0;
  order.forEach(function(j){
    var arr = groups[j]; if (!arr || !arr.length) return;
    total += arr.length;
    out.push('<h3 class="jgh"><i style="background:' + (JCOL[j] || '#8a8f99') + '"></i>' +
             esc(j) + '<small>' + arr.length + ' 位</small></h3>');
    arr.forEach(function(n){ out.push(cardHTML(n)); });
  });
  list.innerHTML = out.length ? out.join('') : '<div id="rgempty">没有匹配的干员</div>';
  stat.textContent = (qv || job) ? ('匹配 ' + total + ' 位') : (N.length + ' 位干员 · ' + E.length + ' 条共演');
}

/* ================= 中心星图 ================= */
var star = document.getElementById('rgstar'), svg = document.getElementById('rglinks'),
    centerBox = document.getElementById('rgcenter'), nodeBox = document.getElementById('rgnodes'),
    moreBox = document.getElementById('rgmore'), backBox = document.getElementById('rgback'),
    backBtn = document.getElementById('rgbackbtn');
var focus = 0, hist = [];
var zoom = 1, ZMIN = 0.3, ZMAX = 1.6; /* 1 = 默认 8 位；越小同场搭档显示越多 */

function partnersOf(i){
  var out = [];
  for (var k = 0; k < adj[i].length; k++) {
    var o = adj[i][k][0], w = adj[i][k][1];
    if (job && N[o].j !== job) continue;
    out.push([o, w]);
  }
  return out;
}
function starRender(){
  var w = star.clientWidth, h = star.clientHeight;
  if (!w) return;
  var cx = w / 2, cy = h * 0.42;
  var all = partnersOf(focus);
  /* 缩放决定显示人数：z=1 → 8 位，捏得越小显示越多 */
  var show = Math.min(all.length, Math.max(8, Math.round(8 / zoom)));
  var per = zoom < 0.5 ? 14 : 10;                 /* 每环人数 */
  var rings = Math.max(1, Math.ceil(show / per));
  var ps = all.slice(0, show);
  var n0 = N[focus];
  var av = n0.a ? '<img src="../images/avatar/' + n0.a + '" alt="" loading="lazy">' : '';
  centerBox.innerHTML =
    '<div class="cav">' + av + '</div>' +
    '<a class="cnm" href="' + n0.h + '" title="进入档案页">' + esc(n0.n) + '</a>' +
    (n0.j ? '<a class="cjob" style="background:' + (JCOL[n0.j] || '#8a8f99') + '" href="' + n0.h + '">' + esc(n0.j) + '</a>' : '') +
    (rings === 1 ? '<div class="cst">' + n0.l + ' 句 · ' + adj[focus].length + ' 位同场</div>' : '');
  centerBox.classList.toggle('compact', rings > 1);
  var maxW = 1;
  ps.forEach(function(x){ if (x[1] > maxW) maxW = x[1]; });
  /* 椭圆环：ry 受上下留白约束，保证不压中心卡片、不顶出边框 */
  var kScale = Math.max(0.42, Math.pow(zoom, 0.75));   /* 节点随缩放变小 */
  var rx = Math.max(92, w / 2 - 76);
  var ry = Math.max(104, Math.min(h * 0.30, cy - 40, h - cy - 70));
  var html = '', lines = [];
  for (var i = 0; i < ps.length; i++) {
    var x = ps[i], o = N[x[0]];
    var ring = Math.floor(i / per), k = i % per;
    var cnt = Math.min(per, show - ring * per);
    var kr = rings === 1 ? 1 : (0.68 + 0.32 * ring / (rings - 1));
    /* 每环错开起始角，避免相邻环节点沿半径堆叠 */
    var ang = (-90 + (k + (ring % 2 ? 0.5 : 0.25)) * 360 / cnt) * Math.PI / 180;
    var nx = Math.round(cx + Math.cos(ang) * rx * kr);
    var ny = Math.round(cy + Math.sin(ang) * ry * kr);
    lines.push({x1: cx, y1: cy, x2: nx, y2: ny, c: JCOL[o.j] || '#8a8f99',
                w: 1.2 + 2.8 * (x[1] / maxW)});
    var size = Math.round(Math.max(26, (46 + 14 * Math.sqrt(x[1] / maxW)) * kScale));
    var fs = (0.76 * Math.max(0.62, kScale)).toFixed(2);
    html += '<button class="pn" data-i="' + x[0] + '" type="button" title="换到中心 · 同场 ' + x[1] + ' 章" ' +
      'style="left:' + nx + 'px;top:' + ny + 'px">' +
      '<span class="pav" style="width:' + size + 'px;height:' + size + 'px">' +
      (o.a ? '<img src="../images/avatar/' + o.a + '" alt="" loading="lazy">' : '') + '</span>' +
      '<b style="font-size:' + fs + 'rem">' + esc(o.n) + '</b>' +
      '<em style="font-size:' + (0.9 * fs).toFixed(2) + 'rem">' + x[1] + ' 章</em></button>';
  }
  nodeBox.innerHTML = html;
  nodeBox.style.setProperty('--pns', (0.76 * Math.max(0.62, kScale)).toFixed(2) + 'rem');
  svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
  var s = '';
  for (var i = 0; i < lines.length; i++) {
    var L = lines[i];
    s += '<line x1="' + L.x1 + '" y1="' + L.y1 + '" x2="' + L.x2 + '" y2="' + L.y2 +
         '" stroke="' + L.c + '" stroke-width="' + L.w.toFixed(1) + '" stroke-linecap="round" opacity="0.7"/>';
  }
  svg.innerHTML = s;
  moreBox.textContent = '当前显示 ' + show + ' / ' + all.length + ' 位同场搭档 · ' +
    (rings > 1 ? rings + ' 环 · ' : '') + '捏合 / 滚轮 / ＋－ 继续缩放';
  backBox.hidden = !hist.length;
  if (hist.length) backBtn.textContent = '← 返回 ' + N[hist[hist.length - 1]].n;
  stat.textContent = '中心：' + n0.n + ' · ' + adj[focus].length + ' 位同场';
}
var lastPinch = 0;
nodeBox.addEventListener('click', function(e){
  if (Date.now() - lastPinch < 400) return;   /* 捏合结束的误点击不换中心 */
  var b = e.target.closest('.pn'); if (!b) return;
  var i = +b.dataset.i;
  hist.push(focus); if (hist.length > 24) hist.shift();
  focus = i; starRender();
});
backBtn.addEventListener('click', function(){
  if (hist.length) { focus = hist.pop(); starRender(); }
});

/* ================= 缩放：双指捏合 / 滚轮 / ＋－ ================= */
function setZoom(z){
  zoom = Math.max(ZMIN, Math.min(ZMAX, z));
  starRender();
}
document.getElementById('rgzin').onclick = function(){ setZoom(zoom * 1.25); };
document.getElementById('rgzout').onclick = function(){ setZoom(zoom / 1.25); };
document.getElementById('rgzreset').onclick = function(){ setZoom(1); };
star.addEventListener('wheel', function(e){
  e.preventDefault();
  setZoom(zoom * (e.deltaY < 0 ? 1.12 : 0.89));
}, {passive: false});
/* 双指捏合：pointer 事件统一处理，两指间距比例 → 缩放 */
var pdown = {}, pinch0 = null, z0 = 1;
star.addEventListener('pointerdown', function(e){
  pdown[e.pointerId] = {x: e.clientX, y: e.clientY};
  if (Object.keys(pdown).length === 2) {
    var ids = Object.keys(pdown);
    var a = pdown[ids[0]], b = pdown[ids[1]];
    pinch0 = Math.hypot(a.x - b.x, a.y - b.y) || 1;
    z0 = zoom;
  }
});
star.addEventListener('pointermove', function(e){
  if (!(e.pointerId in pdown)) return;
  pdown[e.pointerId] = {x: e.clientX, y: e.clientY};
  var ids = Object.keys(pdown);
  if (ids.length === 2 && pinch0) {
    lastPinch = Date.now();
    var a = pdown[ids[0]], b = pdown[ids[1]];
    var d = Math.hypot(a.x - b.x, a.y - b.y);
    setZoom(z0 * d / pinch0);
  }
});
function pclear(e){ delete pdown[e.pointerId]; if (Object.keys(pdown).length < 2) pinch0 = null; }
star.addEventListener('pointerup', pclear);
star.addEventListener('pointercancel', pclear);
star.addEventListener('pointerleave', pclear);

/* ================= 筛选 / 搜索 / 切换 ================= */
jobsBox.innerHTML = '<button data-j="" class="on"><i style="background:#6f747e"></i>全部</button>' +
  jobs.map(function(j){ return '<button data-j="' + j + '"><i style="background:' +
    (JCOL[j] || '#8a8f99') + '"></i>' + j + '</button>'; }).join('');
jobsBox.addEventListener('click', function(e){
  var b = e.target.closest('button'); if (!b) return;
  job = b.dataset.j;
  var all = jobsBox.querySelectorAll('button');
  for (var i = 0; i < all.length; i++) all[i].classList.toggle('on', all[i] === b);
  renderList();
  if (!mapbox.hidden) starRender();
});
function egoSearch(){
  if (!qv) { starRender(); return; }
  var hit = -1;
  for (var i = 0; i < N.length; i++) if (N[i].n.toLowerCase() === qv) { hit = i; break; }
  if (hit < 0) for (var j = 0; j < N.length; j++) if (N[j].n.toLowerCase().indexOf(qv) >= 0) { hit = j; break; }
  if (hit >= 0) {
    if (hit !== focus) { hist.push(focus); if (hist.length > 24) hist.shift(); focus = hit; }
    starRender();
  } else {
    stat.textContent = '没有找到「' + q.value.trim() + '」';
  }
}
var timer = null;
q.addEventListener('input', function(){
  clearTimeout(timer);
  timer = setTimeout(function(){
    qv = q.value.trim().toLowerCase();
    renderList();
    if (!mapbox.hidden) egoSearch();
  }, 140);
});
q.addEventListener('keydown', function(e){
  if (e.key !== 'Enter') return;
  for (var i = 0; i < N.length; i++) if (N[i].n.toLowerCase().indexOf(qv) >= 0) {
    if (!mapbox.hidden) { qv = N[i].n.toLowerCase(); egoSearch(); }
    else location.href = N[i].h;
    return;
  }
});
function setView(v, save){
  var isList = v !== 'map';
  list.hidden = !isList;
  mapbox.hidden = isList;
  Array.prototype.forEach.call(seg.querySelectorAll('button'), function(b){
    b.classList.toggle('on', (b.dataset.v === 'map') !== isList);
  });
  if (!isList) starRender();
  if (save !== false) { try { localStorage.setItem('rg_view', isList ? 'list' : 'map'); } catch (err) {} }
}
seg.addEventListener('click', function(e){
  var b = e.target.closest('button'); if (b) setView(b.dataset.v);
});
window.addEventListener('resize', function(){ if (!mapbox.hidden) starRender(); });

/* ================= 启动 ================= */
renderList();
var saved = null;
try { saved = localStorage.getItem('rg_view'); } catch (err) {}
var narrow = window.matchMedia('(max-width:860px)').matches;
/* #focus=名字 → 直达星图中心（干员页「在关系网中查看」深链） */
var deep = null, hloc = decodeURIComponent(location.hash || '');
if (hloc.indexOf('#focus=') === 0) {
  var fn = hloc.slice(7);
  for (var di = 0; di < N.length; di++) if (N[di].n === fn) { deep = di; break; }
}
if (deep !== null) { focus = deep; hist = []; setView('map', false); }
else setView(saved || (narrow ? 'list' : 'map'), false);
})();
</script>
"""


def build(root, stamp, app, opinfo, edges, head, foot, safe, avatar=None):
    avatar = avatar or {}
    nodes, idx = [], {}
    used = set()
    for a, b, w in edges:
        used.add(a); used.add(b)
    names = [nm for nm in app if nm in used]
    names.sort(key=lambda nm: -app[nm][0])
    pt = partners_of(edges, names, top=6)
    for nm in names:
        inf = opinfo.get(nm, {})
        idx[nm] = len(nodes)
        nodes.append({'n': nm, 'l': app[nm][0], 'j': inf.get('职业', '') or '',
                      'c': inf.get('所属国家', '') or '', 'r': inf.get('稀有度', ''),
                      'cb': JCOL.get(inf.get('职业', ''), '#8a8f99'),
                      'a': avatar.get(nm, ''),
                      'p': [[k, w] for k, w in pt.get(nm, [])],
                      'h': '../干员/%s.html' % safe(nm)})
    es = [[idx[a], idx[b], w] for a, b, w in edges if a in idx and b in idx]
    jobs = [j for j in JOBS if any(n['j'] == j for n in nodes)]
    data = {'nodes': nodes, 'edges': es, 'jobs': jobs,
            'stat': {'n': len(nodes), 'e': len(es)}}
    os.makedirs(os.path.join(root, '干员关系'), exist_ok=True)
    old = os.path.join(root, '干员关系', 'graph.js')
    if os.path.exists(old):
        os.remove(old)
    js = '<script>\n' + 'window.RG=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    js += 'window.JCOL=' + json.dumps(JCOL, ensure_ascii=False) + ';\n</script>\n'
    page = head('干员关系网 · 明日方舟', '../', '干员关系/index.html')
    page = page.replace('</head>', '<style>' + RG_CSS + '</style></head>', 1)
    return page + RG_BODY + js + RG_JS + foot('../', stamp)
