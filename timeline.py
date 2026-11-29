# -*- coding: utf-8 -*-
"""剧情时间线页面生成器（列表 + 思维导图双视图，移动优先）

用法：由 render2.py 调用 build(root, stamp, target_info, gfile, prts, head, foot)
"""
import json, os

TL_CSS = """
.wrap{max-width:72rem!important}
/* ---- 顶部工具条 ---- */
.tlbar{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;padding:.55rem 0 .6rem;
 border-bottom:1px solid var(--line);margin-bottom:.2rem}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:10px;overflow:hidden;flex:none}
.seg button{border:0;background:var(--card);color:var(--mute);padding:.38rem .8rem;font-size:.86rem;
 cursor:pointer;font-family:inherit}
.seg button+button{border-left:1px solid var(--line)}
.seg button.on{background:var(--acc);color:#fff}
#tlq{flex:1;min-width:8rem;padding:.42rem .7rem;border:1px solid var(--line);border-radius:10px;
 background:var(--card);color:var(--fg);font-size:.9rem;font-family:inherit}
#tlq:focus{outline:2px solid var(--acc);outline-offset:1px}
#tlstat{color:var(--mute);font-size:.75rem;white-space:nowrap}
/* ---- 列表视图 ---- */
#tllist{padding-bottom:2rem}
.era{border:1px solid var(--line);border-radius:12px;background:var(--card);margin:.65rem 0;overflow:hidden}
.era>summary{cursor:pointer;padding:.72rem .9rem;display:flex;justify-content:space-between;
 align-items:baseline;gap:.6rem;font-weight:700;font-size:.98rem;list-style:none}
.era>summary::-webkit-details-marker,.cent>summary::-webkit-details-marker,
.per>summary::-webkit-details-marker{display:none}
.era>summary .arw{color:var(--mute);font-size:.8rem;transition:transform .15s}
.era[open]>summary .arw{transform:rotate(90deg)}
.era>summary small{font-weight:400;color:var(--mute);font-size:.76rem;margin-left:auto;white-space:nowrap}
.cent{border-top:1px solid var(--line)}
.cent>summary{cursor:pointer;padding:.6rem .9rem;font-size:.9rem;font-weight:600;list-style:none;
 display:flex;justify-content:space-between;gap:.5rem;background:var(--bg)}
.cent>summary small{font-weight:400;color:var(--mute);font-size:.74rem}
.cent[open]>summary{color:var(--acc)}
.per{border-top:1px dashed var(--line)}
.per>summary{cursor:pointer;padding:.5rem .9rem .5rem 1.5rem;font-size:.86rem;color:var(--mute);
 list-style:none;display:flex;justify-content:space-between;gap:.5rem}
.per[open]>summary{color:var(--fg)}
.per>summary small{font-size:.72rem;opacity:.8}
.evc{padding:.55rem .9rem .6rem 1.5rem;border-left:2px solid var(--line);margin:.15rem .9rem .6rem 1.05rem}
.evc .dt{color:var(--acc);font-weight:600;font-size:.76rem;letter-spacing:.02em}
.evc p{margin:.1rem 0 .4rem;font-size:.92rem;line-height:1.65}
.chips{display:flex;flex-wrap:wrap;gap:.32rem}
.chips a{font-size:.78rem;padding:.2rem .5rem;border:1px solid var(--line);border-radius:8px;
 text-decoration:none;color:var(--fg);background:var(--bg);line-height:1.5}
.chips a:hover{border-color:var(--acc);color:var(--acc)}
.chips a.grp{border-style:dashed;color:var(--mute)}
.chips a.ext{border-style:dotted;color:var(--mute);font-size:.74rem}
#tlres .crumb{font-size:.72rem;color:var(--mute);margin-bottom:.1rem}
#tlempty{color:var(--mute);font-size:.86rem;padding:1rem .2rem}
/* ---- 导图视图 ---- */
#tlview{position:relative;height:74vh;min-height:380px;border:1px solid var(--line);border-radius:12px;
 overflow:hidden;touch-action:none;cursor:grab;background:
 radial-gradient(circle at 18% 12%,rgba(176,71,47,.06),transparent 55%),var(--bg)}
#tlview.drag{cursor:grabbing}
#tlstage{position:absolute;left:0;top:0;transform-origin:0 0;will-change:transform}
#tledge{position:absolute;left:0;top:0;overflow:visible;pointer-events:none}
#tledge path{fill:none;stroke:var(--line);stroke-width:1.4}
#tledge path.d1{stroke:#c9b9a4;stroke-width:2}
#tledge path.d2{stroke:#d8c9b4;stroke-width:1.8}
html[data-theme="dark"] #tledge path,html[data-theme="black"] #tledge path{stroke:#3a3733}
#tlnodes{position:absolute;left:0;top:0}
.n{position:absolute;box-sizing:border-box;border-radius:9px;border:1px solid var(--line);
 background:var(--card);color:var(--fg);font-size:.8rem;line-height:1.34;padding:.28rem .55rem;
 cursor:pointer;user-select:none;overflow:hidden;transition:border-color .12s,box-shadow .12s;
 display:flex;flex-direction:column;justify-content:center}
.n:hover{border-color:var(--acc);box-shadow:0 2px 10px rgba(0,0,0,.08);z-index:3}
.n .lb{overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.n .tm{font-style:normal;color:var(--acc);font-size:.7rem;font-weight:600;display:block;
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.n.hascx{padding-right:1.2rem}
.n .ct{position:absolute;right:.3rem;bottom:.1rem;font-size:.62rem;color:var(--mute)}
.n .cx{position:absolute;right:.12rem;top:50%;transform:translateY(-50%);width:1.1rem;height:1.1rem;
 border:0;background:transparent;color:var(--mute);font-size:.72rem;cursor:pointer;padding:0;
 border-radius:50%;line-height:1}
.n .cx:hover{background:var(--sel);color:var(--acc)}
.n-root{background:var(--acc);color:#fff;border-color:transparent;font-weight:700;font-size:.86rem}
.n-era{background:var(--sel);border-color:var(--acc);font-weight:700;font-size:.84rem}
.n-cent{background:var(--card);font-weight:600;color:var(--mute)}
.n-per{border-width:1.5px;border-color:#c9b9a4;font-weight:600}
html[data-theme="dark"] .n-per,html[data-theme="black"] .n-per{border-color:#4a4640}
.n-ev{background:var(--card)}
.n-ch{border-left:3px solid var(--acc);background:var(--bg);font-size:.78rem}
.n-grp{border-style:dashed;color:var(--mute)}
.n-ext{border-style:dotted;color:var(--mute);font-size:.74rem}
.n.hit{border-color:#e0a92e;box-shadow:0 0 0 2px #e0a92e}
.n.sel{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc)}
#tlzoom{position:absolute;right:.7rem;bottom:.9rem;display:flex;flex-direction:column;gap:.35rem}
#tlzoom button{width:2.4rem;height:2.4rem;border-radius:10px;border:1px solid var(--line);
 background:var(--card);color:var(--fg);font-size:1rem;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.08)}
#tlhint{position:absolute;left:.7rem;bottom:.7rem;font-size:.72rem;color:var(--mute);
 background:rgba(127,127,127,.08);padding:.25rem .5rem;border-radius:8px;max-width:72%}
#tlbar2 .hint{color:var(--mute);font-size:.74rem}
@media(max-width:600px){
 .tlbar{padding:.45rem 0}
 .seg button{padding:.34rem .6rem;font-size:.8rem}
 #tlstat{width:100%;text-align:right;font-size:.72rem}
 #tlview{height:68vh;min-height:340px}
 #tlhint{display:none}
 .erc p{font-size:.9rem}
}
"""

_TL_BODY = """
<div class="tlbar" id="tlbar2">
  <div class="seg" id="tlseg"><button data-v="list">列表</button><button data-v="map">导图</button></div>
  <input id="tlq" type="search" placeholder="搜索：年份 / 日期 / 事件 / 章节">
  <span id="tlstat"></span>
  <span class="hint" id="tlhint2"></span>
</div>
<div id="tllist"></div>
<div id="tlres" hidden></div>
<div id="tlmap" hidden>
  <div id="tlview">
    <div id="tlstage"><svg id="tledge"></svg><div id="tlnodes"></div></div>
    <div id="tlzoom">
      <button data-z="1" title="放大">＋</button>
      <button data-z="-1" title="缩小">－</button>
      <button data-act="fit" title="适应屏幕">⤢</button>
    </div>
    <div id="tlhint">拖动平移 · 双指 / 滚轮缩放 · 点节点跳转 · 点 ▸ 展开</div>
  </div>
  <div class="tlbar" style="border:0;padding:.5rem 0 0">
    <button class="btn" data-act="open">展开到年份</button>
    <button class="btn" data-act="close">折叠</button>
    <button class="btn" data-act="all">全部展开</button>
    <button class="btn" data-act="fit">适应屏幕</button>
  </div>
</div>
"""

TL_JS = """
<script>
(function(){
var R = window.TL;
var esc = function(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); };
var list = document.getElementById('tllist'), res = document.getElementById('tlres'),
    stat = document.getElementById('tlstat'), seg = document.getElementById('tlseg'),
    q = document.getElementById('tlq'), mapbox = document.getElementById('tlmap');

/* ================= 列表视图 ================= */
function cntCh(n){ var c = 0; (function w(x){ if(x.t==='ch'||x.t==='grp') c++; if(x.c) x.c.forEach(w); })(n); return c; }
function cntEv(n){ var c = 0; (function w(x){ if(x.t==='ev') c++; if(x.c) x.c.forEach(w); })(n); return c; }

function chips(n){
  var out = [];
  (n.c||[]).forEach(function(k){
    if(!k.h) return;
    var cls = k.t === 'grp' ? ' class="grp"' : (k.t === 'ext' ? ' class="ext"' : '');
    var tgt = k.t === 'ext' ? ' target="_blank" rel="noopener"' : '';
    out.push('<a'+cls+' href="'+k.h+'"'+tgt+'>'+esc(k.n)+'</a>');
  });
  return out.length ? '<div class="chips">'+out.join('')+'</div>' : '';
}
function evCard(ev, crumb){
  return '<div class="evc">' + (crumb ? '<div class="crumb">'+esc(crumb)+'</div>' : '') +
    (ev.tm ? '<div class="dt">'+esc(ev.tm)+'</div>' : '') +
    '<p>'+esc(ev.n)+'</p>' + chips(ev) + '</div>';
}
function makePer(per){
  var d = document.createElement('details'); d.className = 'per';
  var s = document.createElement('summary');
  s.innerHTML = '<span>'+esc(per.n)+'</span><small>'+(per.c||[]).length+' 个事件 · '+cntCh(per)+' 篇</small>';
  d.appendChild(s);
  var box = document.createElement('div');
  box.className = 'perb';
  (per.c||[]).forEach(function(ev){ box.insertAdjacentHTML('beforeend', evCard(ev, '')); });
  d.appendChild(box);
  return d;
}
function makeCent(cent){
  var d = document.createElement('details'); d.className = 'cent';
  var s = document.createElement('summary');
  s.innerHTML = '<span>'+esc(cent.n)+'</span><small>'+(cent.c||[]).length+' 个年份 · '+cntCh(cent)+' 篇</small>';
  d.appendChild(s);
  var box = document.createElement('div'); box.className = 'centb';
  (cent.c||[]).forEach(function(per){ box.appendChild(makePer(per)); });
  d.appendChild(box);
  return d;
}
function buildList(){
  var frag = document.createDocumentFragment();
  (R.c||[]).forEach(function(era){
    var d = document.createElement('details'); d.className = 'era';
    var s = document.createElement('summary');
    s.innerHTML = '<span><span class="arw">›</span> '+esc(era.n)+'</span>'+
      '<small>'+cntEv(era)+' 个事件 · '+cntCh(era)+' 篇剧情</small>';
    d.appendChild(s);
    var box = document.createElement('div'); box.className = 'erab';
    d.appendChild(box);
    d._built = false;
    var cents = era.c || [];
    var flat = (cents.length === 1 && (cents[0].c||[]).length === 1) ? cents[0].c[0] : null;
    d.addEventListener('toggle', function(){
      if(d.open && !d._built){
        d._built = true;
        if(flat){
          (flat.c||[]).forEach(function(ev){ box.insertAdjacentHTML('beforeend', evCard(ev, '')); });
        } else {
          cents.forEach(function(cent){ box.appendChild(makeCent(cent)); });
        }
      }
    });
    frag.appendChild(d);
  });
  list.innerHTML = '';
  list.appendChild(frag);
}

/* ================= 搜索 ================= */
function searchAll(v){
  var out = [], cap = 200;
  (R.c||[]).forEach(function(era){
    (era.c||[]).forEach(function(cent){
      (cent.c||[]).forEach(function(per){
        (per.c||[]).forEach(function(ev){
          if(out.length >= cap) return;
          var hay = era.n + ' ' + cent.n + ' ' + per.n + ' ' + (ev.n||'') + ' ' + (ev.tm||'');
          (ev.c||[]).forEach(function(k){ hay += ' ' + (k.n||''); });
          if(hay.toLowerCase().indexOf(v) >= 0){
            out.push({ev:ev, crumb:era.n+' · '+cent.n+' · '+per.n});
          }
        });
      });
    });
  });
  return out;
}
function showSearch(v){
  if(!v){ res.hidden = true; res.innerHTML = ''; list.hidden = false; stat.textContent = STAT; return; }
  var hits = searchAll(v);
  list.hidden = true; res.hidden = false;
  if(!hits.length){ res.innerHTML = '<div id="tlempty">没有匹配「'+esc(q.value.trim())+'」的事件</div>'; stat.textContent = '0 项'; return; }
  res.innerHTML = hits.map(function(h){ return evCard(h.ev, h.crumb); }).join('');
  stat.textContent = '匹配 '+hits.length+' 项' + (hits.length >= 200 ? '（仅显示前 200）' : '');
}

/* ================= 导图视图 ================= */
var W = [180,168,150,160,350,330], H = [40,42,36,34,47,32], GX = 48, GAP = 6;
var view = document.getElementById('tlview'), stage = document.getElementById('tlstage'),
    nodes = document.getElementById('tlnodes'), svg = document.getElementById('tledge');
var hid = 0, prepDone = false, mapReady = false;

function prep(n, d, par){
  n.id = ++hid; n.d = d; n.par = par || null;
  if(typeof n.o !== 'number') n.o = d <= 2 ? 1 : 0;
  n.cnt = 0;
  if(n.c){ for(var i=0;i<n.c.length;i++){ prep(n.c[i], d+1, n); n.cnt += n.c[i].cnt || 0; } }
  if(n.t !== 'ev' && n.t !== 'ch' && n.t !== 'grp' && n.t !== 'ext' && !n.cnt && n.c) n.cnt = n.c.length;
  return n.cnt;
}
var TOTAL_LEAF = 0;
function leaves(n){ if(!n.c || !n.c.length) return (n.t==='ch'||n.t==='grp') ? 1 : 0;
  var s=0; for(var i=0;i<n.c.length;i++) s+=leaves(n.c[i]); return s; }
function opened(n){ return !!(n.c && n.c.length && n.o); }
function measure(n){
  if(!opened(n)) return H[n.d] + GAP;
  var s = 0;
  for(var i=0;i<n.c.length;i++) s += measure(n.c[i]);
  n.sp = s;
  return Math.max(H[n.d] + GAP, s);
}
function place(n, x, y0){
  var tot = measure(n);
  n.px = x + W[n.d]/2; n.py = y0 + tot/2;
  if(opened(n)){
    var yy = y0;
    for(var i=0;i<n.c.length;i++){ var c=n.c[i]; place(c, x + W[n.d] + GX, yy); yy += measure(c); }
  }
  return tot;
}
function visible(n){ if(!n.par) return true; return opened(n.par) && visible(n.par); }
function box(n){ return {x:n.px - W[n.d]/2, y:n.py - H[n.d]/2, w:W[n.d], h:H[n.d]}; }
function edgePath(a, b, dcls){
  var x1 = a.px + W[a.d]/2, y1 = a.py, x2 = b.px - W[b.d]/2, y2 = b.py, mx = (x1 + x2)/2;
  return '<path class="'+dcls+'" d="M'+x1+','+y1+' C'+mx+','+y1+' '+mx+','+y2+' '+x2+','+y2+'"/>';
}
var z = 1, pan = {x:40,y:20};
function applyT(){ stage.style.transform = 'translate('+pan.x+'px,'+pan.y+'px) scale('+z+')'; }
function setZ(nz, cx, cy){
  nz = Math.max(0.12, Math.min(2.6, nz));
  if(cx==null){ cx = view.clientWidth/2; cy = view.clientHeight/2; }
  pan.x = cx - (cx - pan.x) * nz / z;
  pan.y = cy - (cy - pan.y) * nz / z;
  z = nz; applyT();
}
function draw(){
  measure(R); place(R, 0, 0);
  var frag = [], edges = [], maxX = 0, maxY = 0;
  (function walk(n){
    if(!visible(n)) return;
    var b = box(n);
    maxX = Math.max(maxX, b.x + b.w); maxY = Math.max(maxY, b.y + b.h);
    if(n.par){ edges.push(edgePath(n.par, n, 'd' + Math.min(5, n.d))); }
    var cls = 'n n-' + n.t + (n.hit ? ' hit' : '') + (n.sel ? ' sel' : '') + ((n.c && n.c.length) ? ' hascx' : '');
    var html = '';
    if(n.tm) html += '<i class="tm">' + esc(n.tm) + '</i>';
    html += '<span class="lb">' + esc(n.n) + '</span>';
    if(n.c && n.c.length) html += '<button class="cx" data-cx="1">' + (opened(n) ? '▾' : '▸') + '</button>';
    if(n.cnt && n.d < 4) html += '<span class="ct">' + n.cnt + ' 篇</span>';
    var ttl = (n.tm ? n.tm + ' ' : '') + n.n + (n.cnt ? '（' + n.cnt + ' 篇剧情）' : '');
    frag.push('<div class="' + cls + '" data-id="' + n.id + '" title="' + esc(ttl) + '" style="left:' +
      b.x + 'px;top:' + b.y + 'px;width:' + b.w + 'px;height:' + b.h + 'px">' + html + '</div>');
    if(opened(n)) for(var i=0;i<n.c.length;i++) walk(n.c[i]);
  })(R);
  nodes.innerHTML = frag.join('');
  nodes.style.width = (maxX + 40) + 'px'; nodes.style.height = (maxY + 40) + 'px';
  svg.setAttribute('width', maxX + 40); svg.setAttribute('height', maxY + 40);
  svg.innerHTML = edges.join('');
}
var BYID = {};
function fit(){
  var vw = view.clientWidth, vh = view.clientHeight;
  if(!vw) return;
  var cw = parseFloat(nodes.style.width) || 600, ch = parseFloat(nodes.style.height) || 400;
  z = Math.min(vw/(cw+20), vh/(ch+20), 1.1);
  if(vw < 700 && z < 0.52) z = 0.52;   /* 手机上别把字缩成蚂蚁 */
  pan.x = Math.max(10, (vw - cw*z)/2); pan.y = Math.max(10, (vh - ch*z)/2);
  applyT();
}
function openTo(dep){ (function w(n){ n.o = (!!n.c && n.d < dep) ? 1 : 0; if(n.c) n.c.forEach(w); })(R); draw(); }
function focusNode(n){
  if(!n) return;
  z = Math.max(z, 0.55);
  pan.x = view.clientWidth/2 - n.px*z; pan.y = view.clientHeight/2 - n.py*z;
  applyT(); n.sel = 1; draw();
}
function mapInit(){
  if(prepDone) { draw(); fit(); return; }
  prepDone = true;
  prep(R, 0, null);
  TOTAL_LEAF = leaves(R);
  (function map(n){ BYID[n.id] = n; if(n.c) n.c.forEach(map); })(R);
  var narrow = window.matchMedia('(max-width:860px)').matches;
  openTo(narrow ? 2 : 3);
  setTimeout(fit, 20);
}
function clearHits(){ (function w(n){ n.hit = 0; if(n.c) n.c.forEach(w); })(R); }
function mapSearch(v){
  clearHits();
  if(!v){ draw(); return; }
  var hits = [], cap = 80;
  (function w(n){
    if((n.n && String(n.n).toLowerCase().indexOf(v) >= 0) || (n.tm && String(n.tm).toLowerCase().indexOf(v) >= 0)){
      if(hits.length < cap){ n.hit = 1; hits.push(n); }
      var p = n.par; while(p){ p.o = 1; p = p.par; }
    }
    if(n.c) n.c.forEach(w);
  })(R);
  draw();
  var last = hits[0] || null;
  if(last) focusNode(last);
  stat.textContent = hits.length ? ('匹配 ' + hits.length + ' 项') : '没有匹配';
}

/* 导图交互 */
var drag = null, moved = 0, pinch = null, pts = {};
view.addEventListener('pointerdown', function(e){
  pts[e.pointerId] = {x:e.clientX, y:e.clientY};
  if(e.target.closest('.n') || e.target.closest('#tlzoom')) return;
  try{ view.setPointerCapture(e.pointerId); }catch(err){}
  drag = {x:e.clientX, y:e.clientY, px:pan.x, py:pan.y}; moved = 0;
  view.classList.add('drag');
});
view.addEventListener('pointermove', function(e){
  if(pts[e.pointerId]) pts[e.pointerId] = {x:e.clientX, y:e.clientY};
  var ks = Object.keys(pts);
  if(ks.length === 2){
    var a = pts[ks[0]], b = pts[ks[1]];
    var d = Math.hypot(a.x-b.x, a.y-b.y), mx = (a.x+b.x)/2, my = (a.y+b.y)/2;
    if(pinch){
      var r = view.getBoundingClientRect();
      setZ(z * (d/pinch.d), mx - r.left, my - r.top);
      pan.x += mx - pinch.mx; pan.y += my - pinch.my; applyT();
    }
    pinch = {d:d, mx:mx, my:my}; drag = null; return;
  }
  if(!drag) return;
  var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  moved = Math.max(moved, Math.abs(dx) + Math.abs(dy));
  pan.x = drag.px + dx; pan.y = drag.py + dy; applyT();
});
function endDrag(e){
  if(e && e.pointerId != null) delete pts[e.pointerId];
  drag = null; pinch = null; view.classList.remove('drag');
}
view.addEventListener('pointerup', endDrag);
view.addEventListener('pointercancel', endDrag);
view.addEventListener('wheel', function(e){
  e.preventDefault();
  var r = view.getBoundingClientRect();
  setZ(z * (e.deltaY < 0 ? 1.12 : 0.89), e.clientX - r.left, e.clientY - r.top);
}, {passive:false});
nodes.addEventListener('click', function(e){
  var el = e.target.closest('.n'); if(!el) return;
  if(moved > 6) return;
  var n = BYID[+el.dataset.id]; if(!n) return;
  if(e.target.closest('.cx') && n.c && n.c.length){ n.o = opened(n) ? 0 : 1; n.hit = 0; draw(); return; }
  if(n.t === 'ev' && n.c && n.c.length === 1 && n.c[0].h && !e.shiftKey){ location.href = n.c[0].h; return; }
  if(n.h){ location.href = n.h; return; }
  if(n.c && n.c.length){ n.o = opened(n) ? 0 : 1; draw(); }
});
view.addEventListener('click', function(e){
  var b = e.target.closest('#tlzoom button'); if(!b) return;
  if(b.dataset.z) setZ(z * (b.dataset.z === '1' ? 1.2 : 0.83));
  else if(b.dataset.act) act(b.dataset.act);
});
function act(a){
  if(a === 'fit') fit();
  else if(a === 'open') openTo(3);
  else if(a === 'close') openTo(1);
  else if(a === 'all') openTo(6);
}
mapbox.addEventListener('click', function(e){
  var b = e.target.closest('button'); if(b && b.dataset.act) act(b.dataset.act);
});

/* ================= 视图切换 ================= */
var STAT = '';
function setView(v, save){
  var isList = v !== 'map';
  var hasQ = !!q.value.trim();
  list.hidden = !isList || hasQ;
  res.hidden = isList || !hasQ;
  mapbox.hidden = isList;
  Array.prototype.forEach.call(seg.querySelectorAll('button'), function(b){
    b.classList.toggle('on', (b.dataset.v === 'map') !== isList);
  });
  if(!isList){ mapInit(); if(q.value.trim()) mapSearch(q.value.trim().toLowerCase()); }
  if(save !== false) { try{ localStorage.setItem('tl_view', isList ? 'list' : 'map'); }catch(err){} }
  if(!q.value.trim()) stat.textContent = STAT;
}
var timer = null;
q.addEventListener('input', function(){
  clearTimeout(timer);
  timer = setTimeout(function(){
    var v = q.value.trim().toLowerCase();
    var isMap = !mapbox.hidden;
    if(isMap) mapSearch(v); else showSearch(v);
  }, 160);
});
q.addEventListener('keydown', function(e){ if(e.key === 'Escape'){ q.value = ''; showSearch(''); } });
seg.addEventListener('click', function(e){
  var b = e.target.closest('button'); if(b) setView(b.dataset.v);
});

/* ================= 启动 ================= */
STAT = (window.TL_CH || 0) + ' 篇剧情 · ' + (window.TL_EV || 0) + ' 个时间事件';
stat.textContent = STAT;
buildList();
var saved = null;
try{ saved = localStorage.getItem('tl_view'); }catch(err){}
var narrow = window.matchMedia('(max-width:860px)').matches;
setView(saved || (narrow ? 'list' : 'map'), false);
window.addEventListener('resize', function(){ if(!mapbox.hidden) fit(); });
})();
</script>
"""


def build(root, stamp, target_info, gfile, prts, head, foot):
    """target_info: {章节标题: (组名, 标签, href)}; gfile: {组名: 相对路径}"""
    tree = json.load(open('chrono.json', encoding='utf-8'))
    era_nodes = []
    ev_count = 0
    chap_hrefs = set()

    def ch(t, lab):
        info = target_info.get(t)
        if not info:
            return None
        chap_hrefs.add(info[2])
        return {'n': lab or info[1], 't': 'ch', 'h': '../' + info[2], 'g': info[0]}

    for era in tree['tree']:
        e = {'n': era['n'], 't': 'era', 'c': []}
        for cent in era['ch']:
            c = {'n': cent['n'] or '总览', 't': 'cent', 'c': []}
            for per in cent['pd']:
                p = {'n': per['n'] or '时间点', 't': 'per', 'c': []}
                for ev in per['ev']:
                    node = {'n': ev['x'], 't': 'ev', 'c': []}
                    if ev.get('t'):
                        node['tm'] = ev['t']
                    kids = []
                    for t, lab in ev.get('l', []):
                        k = ch(t, lab)
                        if k:
                            kids.append(k)
                    for s in ev.get('s', []):
                        if s[0] == 'g' and s[1] in gfile:
                            kids.append({'n': '《%s》整组' % s[1], 't': 'grp', 'h': '../' + gfile[s[1]]})
                        elif s[0] == 'e':
                            kids.append({'n': s[2] or s[1], 't': 'ext', 'h': prts(s[1])})
                    if not kids:
                        continue
                    node['c'] = kids
                    ev_count += 1
                    p['c'].append(node)
                if p['c']:
                    c['c'].append(p)
            if c['c']:
                e['c'].append(c)
        if e['c']:
            era_nodes.append(e)

    data = {'n': '泰拉时间线', 't': 'root', 'c': era_nodes}
    os.makedirs(os.path.join(root, '时间线'), exist_ok=True)
    old = os.path.join(root, '时间线', 'timeline.js')
    if os.path.exists(old):
        os.remove(old)

    js = '<script>\nwindow.TL=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    js += 'window.TL_EV=' + str(ev_count) + ';\n'
    js += 'window.TL_CH=' + str(len(chap_hrefs)) + ';\n</script>\n'

    page = head('剧情时间线 · 明日方舟', '../', '时间线/index.html')
    page = page.replace('</head>', '<style>' + TL_CSS + '</style></head>', 1)
    return page + _TL_BODY + js + TL_JS + foot('../', stamp)
