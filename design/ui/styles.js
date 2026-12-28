/* Four directions, five screens each. Everything sits on a fixed 960x640 grid: the camera's own panel. */
const X=(l,t,w,h,c,s='',extra='')=>`<div class="${c}" style="left:${l}px;top:${t}px;width:${w}px;${h?`height:${h}px;`:''}${s}" ${extra}>`;
const fitText=(t,w,max)=>{const c=small.getContext('2d');c.font='800 100px "Barlow Condensed XB"';return Math.min(max,Math.floor(w/c.measureText(t).width*100))};
const F=()=>FILMS[S.film],MR=()=>MENU[S.tab].r,plan=r=>r[4]?'<em>规划</em>':'';
const STYLES={

/* A — one thing at a time, nothing behind the text but the picture */
A:{
 live:()=>pw(0,0,960,640)+`<i class="top"></i><i class="bot"></i><div class="hd"><span>${F().n}</span><span class="r">RAW<i></i>412<i></i>${bat()}</span></div>
  <div class="ex">${EXPO().map((p,i)=>`<button data-do="e:${i}" class="${i==S.e?'on':''}${i==3?' ro':''}"><small>${p.l}</small><b>${p.v}</b></button>`).join('')}</div>`,
 quick:()=>{const p=Q[S.q],big=p.k=='film',n=big?FILMS.length:p.v?p.v.length:(p.hi-p.lo)/p.st+1,cur=Math.round(qpos(p)*(n-1));
  return pw(0,0,960,640)+`<i class="bot tall"></i><div class="val${big?' nm':''}"><span>${qv(p,-1)}</span><b>${qv(p)}</b><span>${qv(p,1)}</span></div>
  <div class="rule">${Array.from({length:n},(_,i)=>`<i class="${i==cur?'on':''}${(p.lo<0&&i==(n-1)/2)?' mid':''}"></i>`).join('')}</div>
  <div class="names" style="transform:translateX(${480-60-S.q*120}px)">${Q.map((q,i)=>`<button data-do="q:${i}" class="${i==S.q?'on':''}">${q.l}</button>`).join('')}</div>`},
 film:()=>pw(0,0,960,640)+`<i class="side"></i><i class="bot"></i><div class="big"><small>${F().br}${F().iso?' · ISO '+F().iso:''}</small><b>${F().n}</b><span>${F().de}</span></div>
  <div class="ls">${FILMS.map((f,i)=>`<button data-do="f:${i}" class="${i==S.film?'on':''}">${f.n}</button>`).join('')}</div>`,
 mon:()=>pw(0,0,960,540,1)+guide(0,0,960,540)+fkey(0,516,960)+`<div class="mt"><span data-do="rec:1"><i class="dot${S.rec?' on':''}"></i><b class="tc">${tcs()}</b></span><span>1/${TV[S.tv]}</span><span>F${AV[S.av]}</span><span>ISO ${ISO[S.iso]}</span><span>4K 24p</span><span>1:12</span></div>
  ${S.wave?`<canvas class="scope free" data-kind="wave" width="380" height="150" style="left:28px;top:${S.fals?352:366}px"></canvas>`:''}${S.hist?`<canvas class="scope free" data-kind="hist" width="240" height="150" style="left:692px;top:${S.fals?352:366}px"></canvas>`:''}
  <div class="tl">${TOOLS.map((t,i)=>`<button data-do="t:${i}" class="${S[t.k]?'act':''}${i==S.tool?' on':''}">${t.l}</button>`).join('')}</div>`,
 menu:()=>`<div class="tabs">${MENU.map((m,i)=>`<button data-do="m:${i}" class="${i==S.tab?'on':''}">${m.t}</button>`).join('')}</div>
  <div class="rows">${MR().map((r,i)=>`<button data-do="r:${i}" class="${i==S.row?'on':''}"><span>${r[0]}${plan(r)}</span><b>${r[1][r[2]]}</b></button>`).join('')}</div><p class="hp">${MR()[S.row][3]}</p>`},

/* B — instrument: the picture is never covered, readings live around it */
B:{
 top:()=>`<div class="cells"><div><small>模式</small><b>M</b></div><div><small>驱动</small><b>单张</b></div><div><small>对焦</small><b>AFS</b></div><div><small>白平衡</small><b>5500K</b></div><div><small>画质</small><b>RAW+F</b></div><div class="w"><small>电量 · 剩余张数</small><b>75% <u>412</u></b></div></div>`,
 live:()=>STYLES.B.top()+pw(0,64,720,480)+`<div class="col"><div class="sc"><small>波形</small><canvas class="scope" data-kind="wave" width="240" height="168"></canvas></div><div class="sc"><small>直方图</small><canvas class="scope" data-kind="hist" width="240" height="106"></canvas></div>
  <div class="lk" data-do="go:film"><small>胶片</small><b>${F().n}</b><span>强度 <u>${S.str}%</u></span><span>颗粒 <u>${Q[7].v[S.grain]}</u></span></div></div>
  <div class="exb">${EXPO().map((p,i)=>`<button data-do="e:${i}" class="${i==S.e?'on':''}${i==3?' ro':''}"><small>${p.l}</small><b>${p.v}</b><i><u style="left:${p.i/(p.n-1)*100}%"></u></i></button>`).join('')}</div>`,
 quick:()=>{const p=Q[S.q];return STYLES.B.top()+pw(0,64,720,480)+`<div class="col li">${Q.map((q,i)=>`<button data-do="q:${i}" class="${i==S.q?'on':''}"><span>${q.l}</span><b>${qv(q)}</b></button>`).join('')}</div>
  <div class="fad"><div><small>${p.l}</small><b>${qv(p)}</b></div><div class="tr">${Array.from({length:21},(_,i)=>`<i class="${i%5?'':'l'}"></i>`).join('')}<u style="left:${qpos(p)*100}%"></u></div></div>`},
 film:()=>{const o=clamp(S.film-5,0,2);return STYLES.B.top()+pw(0,64,720,480)+`<div class="col li">${FILMS.slice(o,o+10).map((f,i)=>`<button data-do="f:${i+o}" class="${i+o==S.film?'on':''}"><span>${f.n}</span><b>${f.t}</b></button>`).join('')}</div>
  <div class="cmp">${[-2,-1,0,1,2].map(d=>{const i=mod(S.film+d,FILMS.length);return `<button data-do="f:${i}" class="${d?'':'on'}"><canvas class="th" data-i="${i}" width="144" height="96"></canvas></button>`}).join('')}<div><small>${F().t}</small><span>${F().de}</span></div></div>`},
 mon:()=>`<div class="cells mon"><div class="rc${S.rec?' on':''}" data-do="rec:1"><b class="tc">${tcs()}</b></div><div><small>帧率</small><b>23.98</b></div><div><small>快门</small><b>1/${TV[S.tv]}</b></div><div><small>光圈</small><b>F${AV[S.av]}</b></div><div><small>ISO</small><b>${ISO[S.iso]}</b></div><div class="w"><small>电量 · 可录</small><b>75% <u>1:12</u></b></div></div>`+pw(0,64,720,405,1)+guide(0,64,720,405)+fkey(0,445,720)+
  `<div class="col bt">${TOOLS.map((t,i)=>`<button data-do="t:${i}" class="${S[t.k]?'act':''}${i==S.tool?' on':''}"><i></i>${t.l}</button>`).join('')}</div>
  <div class="deck"><div><small>波形</small><canvas class="scope" data-kind="wave" data-ink="${S.wave?'150,240,190':'60,66,72'}" width="470" height="138"></canvas></div><div><small>直方图</small><canvas class="scope" data-kind="hist" data-ink="${S.hist?'220,228,234':'60,66,72'}" width="246" height="138"></canvas></div></div>`,
 menu:()=>`<div class="bt2">${MENU.map((m,i)=>`<button data-do="m:${i}" class="${i==S.tab?'on':''}">${m.t}</button>`).join('')}</div><div class="tb">${MR().map((r,i)=>`<button data-do="r:${i}" class="${i==S.row?'on':''}"><u>${S.tab+1}.${i+1}</u><span>${r[0]}${plan(r)}</span><b>${r[1][r[2]]}</b></button>`).join('')}</div><p class="ft">${MR()[S.row][3]}</p>`},

/* C — film box: the packaging colours and the contact sheet do the talking */
C:{
 v:()=>{const c=F().c;return `<style>.sC{--bg:${c[0]};--ink:${c[1]};--ac:${c[2]}}</style>`},
 perf:(x,n=11)=>`<div class="pf" style="left:${x}px">${'<i></i>'.repeat(n)}</div>`,
 frame:()=>STYLES.C.v()+STYLES.C.perf(0)+STYLES.C.perf(902)+pw(66,0,828,552),
 live:()=>STYLES.C.frame()+`<div class="edge"><span class="no">${F().a} ${F().b}</span>${EXPO().map((p,i)=>`<button data-do="e:${i}" class="${i==S.e?'on':''}${i==3?' ro':''}">${p.v}</button>`).join('')}<span class="no r">▷ 12</span></div>`,
 quick:()=>{const p=Q[S.q];return STYLES.C.frame()+`<div class="flap"><div class="bx"><small>${F().br}</small><b>${F().a}</b><u>${F().b}</u></div><div class="ed"><div class="tb1">${Q.map((q,i)=>`<button data-do="q:${i}" class="${i==S.q?'on':''}">${q.l}</button>`).join('')}</div>
  <div class="vv"><b class="${p.k=='film'?'nm':''}">${qv(p)}</b><div class="seg">${Array.from({length:21},(_,i)=>`<i class="${(p.lo<0?(i>=Math.min(10,Math.round(qpos(p)*20))&&i<=Math.max(10,Math.round(qpos(p)*20))):i<=Math.round(qpos(p)*20))?'on':''}"></i>`).join('')}</div></div></div></div>`},
 film:()=>STYLES.C.v()+`<div class="sheet">${[0,1,2].map(r=>`<div class="strip"><div class="h">${'<i></i>'.repeat(17)}</div><div class="fr">${[0,1,2,3].map(c=>{const i=r*4+c;return `<button data-do="f:${i}"><canvas class="th" data-i="${i}" width="154" height="103"></canvas><span>${i+1}<b>${FILMS[i].n}</b></span>${i==S.film?`<svg viewBox="0 0 170 122"><path d="M9 12C48 5 120 7 162 9c3 34 1 70-2 104-50 4-104 3-151-1C5 80 6 42 10 6"/></svg>`:''}</button>`}).join('')}</div><div class="h">${'<i></i>'.repeat(17)}</div></div>`).join('')}</div>
  <div class="box"><small>${F().br}</small><b style="font-size:${fitText(F().a,230,112)}px">${F().a}</b><u>${F().b}</u><p>${F().de}</p><div class="ln"><span>${F().t}</span><span>强度 ${S.str}%</span></div></div>`,
 mon:()=>STYLES.C.v()+`<div class="slate"><div class="zz"></div><div class="fl"><div data-do="rec:1" class="${S.rec?'rec':''}"><small>时间码</small><b class="tc">${tcs()}</b></div><div><small>卷</small><b>A001</b></div><div><small>条</small><b>12</b></div><div><small>帧率</small><b>24</b></div><div><small>快门</small><b>1/${TV[S.tv]}</b></div><div><small>ISO</small><b>${ISO[S.iso]}</b></div></div></div>`+
  STYLES.C.perf(0)+STYLES.C.perf(902)+pw(66,104,828,466,1)+guide(66,104,828,466)+fkey(66,546,828)+`${S.wave?'<canvas class="scope bk" data-kind="wave" data-ink="255,190,90" width="300" height="130" style="left:84px;top:420px"></canvas>':''}${S.hist?'<canvas class="scope bk" data-kind="hist" data-ink="255,190,90" width="220" height="130" style="left:656px;top:420px"></canvas>':''}
  <div class="tk">${TOOLS.map((t,i)=>`<button data-do="t:${i}" class="${S[t.k]?'act':''}${i==S.tool?' on':''}">${t.l}</button>`).join('')}</div>`,
 menu:()=>{const cs=[1,5,3,9,8,10].map(i=>FILMS[i].c),c=cs[S.tab];return `<style>.sC{--bg:${c[0]};--ink:${c[1]};--ac:${c[2]}}</style><div class="dv">${MENU.map((m,i)=>`<button data-do="m:${i}" class="${i==S.tab?'on':''}" style="background:${cs[i][0]};color:${cs[i][1]}">${m.t}</button>`).join('')}</div>
  <div class="cd"><div class="ct"><b>${MENU[S.tab].t}</b><span>${MR()[S.row][3]}</span></div>${MR().map((r,i)=>`<button data-do="r:${i}" class="${i==S.row?'on':''}"><span>${r[0]}${plan(r)}</span><b>${r[1][r[2]]}</b></button>`).join('')}</div>`}},

/* D — the next Lumix: familiar layout, large touch targets, one yellow */
D:{
 side:()=>`<div class="sb">${[['quick','sli','快调'],['film','film','选片'],['mon','wav','监看'],['menu','men','菜单']].map(b=>`<button data-do="go:${b[0]}" class="${S.view==b[0]?'on':''}">${ico(b[1],34)}<span>${b[2]}</span></button>`).join('')}</div>`,
 live:()=>pw(0,0,960,640)+`<div class="bar"><b class="md">M</b><span>${F().n}</span><span>5500K</span><span>AFS</span><span>RAW+F</span><span class="r">412 ${bat(40)}</span></div>${STYLES.D.side()}
  <div class="af"></div><div class="exd">${EXPO().map((p,i)=>`<button data-do="e:${i}" class="${i==S.e?'on':''}${i==3?' ro':''}"><small>${p.l}</small><b>${p.v}</b></button>`).join('')}</div>`,
 quick:()=>{const p=Q[S.q];return pw(0,0,960,640)+`<div class="qp"><div class="sl"><b>${p.l}</b><div><i style="${p.lo<0?`left:${Math.min(.5,qpos(p))*100}%;right:${(1-Math.max(.5,qpos(p)))*100}%`:`left:0;right:${(1-qpos(p))*100}%`}"></i><u style="left:${qpos(p)*100}%"></u></div><b class="v">${qv(p)}</b></div>
  <div class="gr">${Q.map((q,i)=>`<button data-do="q:${i}" class="${i==S.q?'on':''}"><small>${q.l}</small><b>${qv(q)}</b></button>`).join('')}</div></div>`},
 film:()=>{const g=['原厂','彩负','反转','电影','黑白'],o=S.film>7?4:0;return `<div class="seg2">${g.map(t=>`<button data-do="f:${FILMS.findIndex(f=>f.t==t)}" class="${t==F().t?'on':''}">${t}</button>`).join('')}<u>${S.film+1} / ${FILMS.length}</u></div><div class="cards">${FILMS.slice(o,o+8).map((f,i)=>`<button data-do="f:${i+o}" class="${i+o==S.film?'on':''}"><canvas class="th" data-i="${i+o}" width="216" height="144"></canvas><b>${f.n}</b><small>${f.de}</small></button>`).join('')}</div>`},
 mon:()=>pw(0,50,960,540,1)+guide(0,50,960,540)+fkey(0,566,838)+`<div class="bar v"><b class="rcd${S.rec?' on':''}" data-do="rec:1"><i></i><span class="tc">${tcs()}</span></b><span>4K 24p</span><span>100M</span>${S.guide?'<span>2.39:1</span>':''}<span class="r">1:12 ${bat(40)}</span></div>
  ${S.wave?'<canvas class="scope rd" data-kind="wave" width="340" height="150" style="left:20px;top:400px"></canvas>':''}${S.hist?'<canvas class="scope rd" data-kind="hist" width="240" height="150" style="left:376px;top:400px"></canvas>':''}
  <div class="tg">${TOOLS.map((t,i)=>`<button data-do="t:${i}" class="${S[t.k]?'act':''}${i==S.tool?' on':''}">${t.l}</button>`).join('')}</div><div class="exl"><span>1/${TV[S.tv]}</span><span>F${AV[S.av]}</span><span>ISO ${ISO[S.iso]}</span><span>5500K</span></div>`,
 menu:()=>`<div class="rail">${MENU.map((m,i)=>`<button data-do="m:${i}" class="${i==S.tab?'on':''}">${ico(m.i,38)}<span>${m.t}</span></button>`).join('')}</div>
  <div class="mm">${MR().map((r,i)=>`<button data-do="r:${i}" class="${i==S.row?'on':''}"><span>${r[0]}${plan(r)}</span><b>${r[1][r[2]]}</b></button>`).join('')}</div>
  <div class="ph"><canvas class="th" data-i="${S.film}" width="208" height="139"></canvas><b>${MR()[S.row][0]}</b><p>${MR()[S.row][3]}</p><div>${MR()[S.row][1].length>1&&MR()[S.row][1].length<7?MR()[S.row][1].map((v,i)=>`<i class="${i==MR()[S.row][2]?'on':''}">${v}</i>`).join(''):''}</div></div>`}};
