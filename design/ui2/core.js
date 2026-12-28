/* Data, state, picture and controls. Film tables are 9x9x9 nodes (Y, Cb, Cr) as the camera holds them; cans are drawn by the firmware's can.c. */
const W=960,H=640,$=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const clamp=(v,a,b)=>v<a?a:v>b?b:v,mod=(a,n)=>(a%n+n)%n,sgn=v=>v>0?'+'+v:v<0?'\u2212'+(-v):'0',ms=t=>new Promise(r=>setTimeout(r,t));
const FILMS=DATA.looks.films,TAB={};for(const k in DATA.looks.tables)TAB[k]=Uint8Array.from(atob(DATA.looks.tables[k]),c=>c.charCodeAt(0));
FILMS.push({id:'0',n:'不加胶片',br:'',w:'',m:'',g:'',c:['#8A8F8C','#101312','#8A8F8C','#101312'],d:'相机原来的颜色',none:1});
const at=n=>FILMS.findIndex(f=>f.n==n),OFF=FILMS.length-1,LUTG='富士胶片模拟',GROUPS=['片门','彩负','反转','黑白','电影','创意','LUMIX',LUTG];
const TYPE={彩负:'彩色负片',反转:'反转片',黑白:'黑白',电影:'电影卷',创意:'创意',LUMIX:'相机风格'};
/* jp:1 = written into the JPEG only, live view cannot show it */
const ADJ=[{k:'str',l:'浓度',lo:0,hi:100,st:5,u:'%',d:100},{k:'wb',l:'冷暖',lo:-12,hi:12,st:1,d:0},{k:'con',l:'对比',lo:-50,hi:50,st:5,d:0},{k:'hi',l:'高光',lo:-50,hi:50,st:5,d:0},
 {k:'sh',l:'阴影',lo:-50,hi:50,st:5,d:0},{k:'sat',l:'饱和',lo:-100,hi:60,st:10,d:0},{k:'grain',l:'颗粒',v:['胶片默认','关','弱','标准','强'],d:0,jp:1},{k:'soft',l:'柔光',v:['关','1/8','1/4','1/2'],d:0,jp:1},{k:'hal',l:'光晕',v:['关','弱','强'],d:0,jp:1}];
/* the bag, and on its hem ten words, two to a pocket */
const TABS=[{k:'bag',l:'片袋'},{k:'film',l:'胶片'},...ADJ],tabAt=k=>TABS.findIndex(t=>t.k==k);
const TV=[30,40,50,60,80,100,125,160,200,250,320,400,500,640,800,1000,1250,1600,2000],AV=['1.7','2.0','2.2','2.5','2.8','3.2','3.5','4.0','4.5','5.0','5.6','6.3','7.1','8.0'],ISO=[200,250,320,400,500,640,800,1000,1250,1600,2000,2500,3200];
const EDGES=[['none','无'],['gate','片门'],['sites','感光点'],['needle','指针'],['proof','小样'],['paper','放大纸'],['lcd','肩屏']];
/* name, choices, chosen, one line of help, 1 = not in the firmware yet */
const MENU=[
 {t:'画面',r:[['照片高精度',['关','开'],1,'照片改用软件精算，天空渐变更平滑。'],['胶片版本',['标准','二','三','四','五'],0,'同一款胶片的另外几种扫描。只有一种时，这一行不变。'],['胶片自带冷暖',['关','开'],1,'装上胶片时，带上它自己的白平衡偏移。'],['绿和品红',['0'],0,'正数偏绿，负数偏品红，两边各 12 格。'],['分色调整',['8 种颜色'],0,'每种颜色单独改饱和度和色相。'],['影调曲线',['相机默认','自定义'],0,'中间调、黑场和白场。对比、高光、阴影在包口上直接调。'],['叠加 LUT',['关','开'],0,'在胶片上再叠一个 LUT。平时一次只装一卷。']]},
 {t:'拍摄',r:[['每卷张数',['不限','36 张'],0,'选 36 张时，拍完一卷会提醒你换卷。',1],['取景那一行',['显示','不显示'],0,'选不显示，屏幕上就只剩照片。长按 DISP 照样打开片袋。'],['副厂镜头电子前帘',['关','开'],0,'让副厂电子镜头也能用电子前帘快门。'],['实时减光',['关','不限','ND4','ND8','ND16','ND32','ND64'],0,'多帧平均出长曝光。用 M 档，需要三脚架。'],['画幅框线',['关','2.39:1','2:1','1.85:1','16:9','4:3','1:1','4:5','9:16'],0,'只显示在屏幕上，不写进照片。'],['框外压暗',['关','20%','40%','60%','80%','全黑'],2,'把框线以外的部分变暗。'],['安全框',['关','90%','80%'],0,'拍视频时留出边缘。']]},
 {t:'录像',r:[['录制时长',['原厂限制','不限'],0,'去掉 4K 10 分钟和全高清 29 分 59 秒的限制。拔电池就恢复。'],['4:3 全高',['关','开'],0,'3328×2496，切换后进一次回放才生效。'],['同步扫描',['关','开'],0,'消除屏幕和灯光的条纹。'],['扫描频率',['50.0 Hz'],0,'24 到 1000 Hz，每次改 0.1 Hz。']]},
 {t:'界面',r:[['主题',['静'],0,'默认什么都不背，最干净，也最快。也可以换成片门 App 的六只包。',1],['边框',EDGES.map(e=>e[1]),0,'开了边框，照片会缩小一圈。平时建议不开。',1],['指示色',['青柠','琥珀','红'],0,'指针和选中的那一格用这个颜色。夜里用红色。',1],['小图',['4 张','2 张','不用'],1,'换胶片时旁边那几张小图。不够流畅就减少。',1],['换片动画',['关','开'],1,'半秒，半按快门随时打断。',1],['开机标志',['关','开'],1,'开机时亮一下 Gate，随后自己消失。'],['长按打开',['DISP','MENU','Fn1'],0,'短按仍是原来的功能。'],['触控',['关','开'],1,'关掉后只用按键和转盘。'],['语言',['中文','English'],0,'立即生效。']]},
 {t:'关于',r:[['片门 GATE',['手机上的暗房'],0,'',1],['这一格的配方',['扫码带走'],0,'',1],['胶片来源',['4 位作者'],0,'',1],['固件',['样稿'],0,''],['相机固件',['V1.5'],0,''],['快门数',['3,218'],0,''],['恢复默认设置',[''],0,'']]}];
const opt=n=>{for(const m of MENU)for(const r of m.r)if(r[0]==n)return r},FACT=new Map(MENU.flatMap(m=>m.r.map(r=>[r,r[2]])));
const dflt=(p,f)=>p.k=='str'&&f.st?Math.round(f.st/5)*5:p.d,fresh=f=>Object.fromEntries(ADJ.map(p=>[p.k,dflt(p,f)])),roll=(n,c)=>({f:at(n),x:fresh(FILMS[at(n)]),n:c});
const S={view:'live',tab:0,slot:0,slots:[roll('Portra 400',12),roll('经典负片 CN',27),roll('Chrome 25',4),roll('Neon Rain',18),roll('Tri-X 400',9)],grp:1,page:0,row:0,
 tv:9,av:7,iso:0,asp:'3:2',bd:'none',pa:'still',lamp:'night',acc:'lime',th:2,split:null,scene:'street',e:'',rec:0,tc:0,cmp:0,lit:0,half:0,dev:0,black:0,review:0,done:0,anim:'',dir:1};
const now=()=>S.slots[S.slot],F=()=>FILMS[now().f],A=()=>now().x,bw=f=>f.bw||f.g=='黑白'||/^(ACROS|Mono|L\.Mono)/.test(f.n),T=()=>TABS[S.tab].k;
const list=(g=S.grp)=>FILMS.map((f,i)=>i).filter(i=>FILMS[i].g==GROUPS[g]),val=(p,v)=>v===undefined||(p.v?!p.v[v]:v<p.lo||v>p.hi)?'':p.v?p.v[v]:p.u?v+p.u:sgn(v);
const tweak=s=>ADJ.filter(p=>s.x[p.k]!=dflt(p,FILMS[s.f])).map(p=>p.l+' '+val(p,s.x[p.k]));
const ev=()=>Math.log2(250/TV[S.tv]*Math.pow(4/parseFloat(AV[S.av]),2)*ISO[S.iso]/200),ev3=()=>Math.round(ev()*3)/3,evs=()=>{const v=ev3();return Math.abs(v)<.05?'0':(v>0?'+':'\u2212')+Math.abs(v).toFixed(1)};

/* ---- picture ---- */
const src={},pic=new ImageData(W,H),mk=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c},master=mk(W,H),work=mk(W,H),small=mk(208,139),thumbs=new Map();
function node(id,y,cb,cr,o){const t=TAB[id];if(!t){o[0]=y;o[1]=cb;o[2]=cr;return}
 const a=clamp(y/32,0,7.999),b=clamp(cb/32,0,7.999),c=clamp(cr/32,0,7.999),i=a|0,j=b|0,k=c|0,u=a-i,v=b-j,w=c-k;
 for(let ch=0;ch<3;ch++){let s=0;for(let m=0;m<8;m++){const p=m>>2,q=m>>1&1,r=m&1;s+=t[(((i+p)*9+j+q)*9+k+r)*3+ch]*(p?u:1-u)*(q?v:1-v)*(r?w:1-w)}o[ch]=s}}
function bake(N,id,x){const T=new Uint8ClampedArray(N*N*N*3),o=[0,0,0],g=Math.pow(2,clamp(ev(),-5,5)),st=x.str/100,f=v=>255*Math.min(1,Math.pow(Math.pow(v,2.2)*g,1/2.2));let n=0;
 for(let r=0;r<N;r++)for(let gg=0;gg<N;gg++)for(let b=0;b<N;b++){const R=f(r/(N-1)),G=f(gg/(N-1)),B=f(b/(N-1));
  let y=.299*R+.587*G+.114*B,cb=128+(B-y)/1.772,cr=128+(R-y)/1.402;node(id,y,cb,cr,o);y+=(o[0]-y)*st;cb+=(o[1]-cb)*st;cr+=(o[2]-cr)*st;
  const l=y/255,m=4*l*(1-l);cb-=x.wb*1.6*m;cr+=x.wb*1.4*m;y=128+(y-128)*(1+x.con/90);y+=x.hi*1.1*Math.max(0,l-.45)*(1-l)*4+x.sh*1.1*Math.max(0,.55-l)*l*4;
  const s=1+x.sat/100;cb=128+(cb-128)*s;cr=128+(cr-128)*s;T[n++]=y+1.402*(cr-128);T[n++]=y-.344*(cb-128)-.714*(cr-128);T[n++]=y+1.772*(cb-128)}return T}
function apply(T,N,s,d,grain){const k=(N-1)/255,NN=N*N;for(let p=0;p<s.length;p+=4){const r=s[p]*k,g=s[p+1]*k,b=s[p+2]*k,i=Math.min(r|0,N-2),j=Math.min(g|0,N-2),l=Math.min(b|0,N-2),u=r-i,v=g-j,w=b-l,q=(i*NN+j*N+l)*3,gr=grain?(Math.random()+Math.random()-1)*grain:0;
  for(let c=0;c<3;c++){const e=q+c,a00=T[e]+(T[e+3]-T[e])*w,a01=T[e+N*3]+(T[e+N*3+3]-T[e+N*3])*w,f=e+NN*3,a10=T[f]+(T[f+3]-T[f])*w,a11=T[f+N*3]+(T[f+N*3+3]-T[f+N*3])*w,x0=a00+(a01-a00)*v,x1=a10+(a11-a10)*v;d[p+c]=x0+(x1-x0)*u+gr}d[p+3]=255}}
/* the grain that belongs to a film, by its speed */
const own=f=>f.none?0:+f.m>=800?17:+f.m>=400?9:0;
let shown='';small.getContext('2d',{willReadFrequently:true});
function expose(){const s=src[S.scene];if(!s)return;const x=S.cmp?{...fresh(FILMS[OFF]),str:0}:A(),key=[S.scene,ev().toFixed(2),now().f,S.cmp,S.review?Math.random():0,...Object.values(x)].join();if(key==shown)return;shown=key;
 apply(bake(25,F().id,x),25,s.d,pic.data,S.review?[own(F()),0,9,17,28][x.grain]:0);const c=master.getContext('2d');c.globalCompositeOperation='source-over';c.globalAlpha=1;c.filter='none';c.putImageData(pic,0,0);
 if(S.review&&x.soft){work.getContext('2d').drawImage(master,0,0);c.filter='blur(13px)';c.globalCompositeOperation='screen';c.globalAlpha=[0,.16,.28,.44][x.soft];c.drawImage(work,0,0)}
 if(S.review&&x.hal){const z=small.getContext('2d',{willReadFrequently:true});z.drawImage(master,0,0,208,139);const i=z.getImageData(0,0,208,139),d=i.data;for(let p=0;p<d.length;p+=4){const v=clamp((Math.max(d[p],d[p+1],d[p+2])-205)*5,0,255);d[p]=v;d[p+1]=v*.22;d[p+2]=v*.1}z.putImageData(i,0,0);c.filter='blur(9px)';c.globalCompositeOperation='screen';c.globalAlpha=[0,.4,.75][x.hal];c.drawImage(small,0,0,W,H)}
 c.filter='none';c.globalAlpha=1;c.globalCompositeOperation='source-over'}
function thumb(i,x=fresh(FILMS[i])){const key=[S.scene,ev().toFixed(2),i,...Object.values(x)].join();let t=thumbs.get(key);if(!t){if(thumbs.size>240)thumbs.clear();t=mk(150,100);const im=new ImageData(150,100);apply(bake(13,FILMS[i].id,x),13,src[S.scene].t,im.data,0);t.getContext('2d').putImageData(im,0,0);thumbs.set(key,t)}return t}

/* ---- controls, as in the firmware that is on the camera now: dial or left/right change, up/down next item, front dial next group,
   Fn1 back to the default, SET done, Fn2 undo everything, DISP full menu. New: holding DISP shows the picture without film. ---- */
let busy=0,hot=0,skip=null,lamp=0;const glow=()=>{S.lit=1;clearTimeout(lamp);lamp=setTimeout(()=>{S.lit=2;S.bd=='lcd'&&S.view=='live'&&draw();lamp=setTimeout(()=>S.lit=0,1200)},3000)};
const touch=k=>{S.e=k;clearTimeout(hot);hot=setTimeout(()=>{S.e='';S.view=='live'&&draw()},1400)},copy=()=>JSON.stringify([S.slot,S.slots]);
function openPanel(k){S.seen={};S.view='panel';S.tab=tabAt(k);S.keep=copy();S.was=[S.slot,now().f];S.e='';S.anim='open';enter()}
function toTab(i){const was=T();S.tab=mod(i,TABS.length);S.anim=was==T()?'':was=='bag'?'sink':T()=='bag'?'rise':'tab';enter()}
function enter(){if(T()=='film'){const g=GROUPS.indexOf(F().g);if(g>=0)S.grp=g}}
function undo(){[S.slot,S.slots]=JSON.parse(S.keep)}
function put(i){const s=now(),o=JSON.parse(S.keep)[1][S.slot];if(s.f==i)return;S.slots[S.slot]=i==o.f?o:{f:i,x:fresh(FILMS[i]),n:0}}
function group(d,end){if(F().g==GROUPS[S.grp])S.seen[S.grp]=now().f;S.grp=mod(S.grp+d,GROUPS.length);const L=list();put(end?L[end>0?0:L.length-1]:S.seen[S.grp]??L[0]);S.grpOn=1;clearTimeout(S.gt);S.gt=setTimeout(()=>{S.grpOn=0;draw()},1500)}
function step(d){const k=T();S.dir=d;S.anim='go';
 if(k=='bag')S.slot=mod(S.slot+d,5);
 else if(k=='film'){const L=list(),p=L.indexOf(now().f);if(p<0)put(L[d>0?0:L.length-1]);else if(p+d<0||p+d>=L.length)group(d,d);else put(L[p+d])}
 else{const p=ADJ.find(p=>p.k==k);A()[k]=p.v?clamp(A()[k]+d,0,p.v.length-1):clamp(A()[k]+d*p.st,p.lo,p.hi)}}
function dial(d){if(S.rec)return;const k=S.e=='iso'?'iso':'tv',L={tv:TV,iso:ISO}[k];S.dir=d;S.anim='go';S[k]=clamp(S[k]+d,0,L.length-1);touch(k)}
function iris(d){if(S.rec)return;S.dir=d;S.anim='go';S.av=clamp(S.av+d,0,AV.length-1);touch('av')}
/* the gate draws together to where the can stands, shows what is loaded, and opens from there on the new picture. A half press cuts it short */
async function finish(){const same=S.was[1]==now().f;if(same||!opt('换片动画')[2]){S.view='live';return draw()}
 busy=1;const cut=new Promise(r=>skip=r);let on=1;const run=async()=>{S.from=T()=='bag'?COL[S.slot]:480;S.gate='shut';draw();await ms(140);if(!on)return;S.view='live';S.gate='seam';draw();await ms(130);if(!on)return;S.gate='open';draw();await ms(270)};await Promise.race([run(),cut]);on=0;skip=null;busy=0;S.gate='';S.view='live';draw()}
/* the photo is worked out behind the picture; whatever is pressed meanwhile acts at once */
async function shoot(){if(skip){skip();await ms(0)}if(busy)return;S.view='live';S.e='';busy=1;S.half=0;S.black=1;draw();await ms(80);S.black=0;const s=now(),x=s.x,limit=opt('每卷张数')[2];s.n++;proof(s);S.anim='shot';
 const soft=opt('照片高精度')[2]||x.grain>1||x.soft||x.hal;S.dev=soft?1:0;draw();busy=2;const cut=new Promise(r=>skip=r);let on=1;const run=async()=>{if(!soft)return ms(700);await ms(1500);if(!on)return;S.dev=0;S.review=1;draw();await ms(900)};await Promise.race([run(),cut]);on=0;skip=null;S.dev=S.review=0;busy=0;if(limit&&s.n>=36){S.done=1;s.n=36}draw()}
/* the little prints of a roll, for the border made of them */
const prints=new Map(),rnd=n=>{let t=Math.imul(n^n>>>15,1|n);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
/* one shot from the picture on screen, or k from the sample photos for the shots taken before */
function proof(s,k){let L=prints.get(s);if(!L)prints.set(s,L=[]);const t=mk(39,26),c=t.getContext('2d');c.imageSmoothingQuality='high';if(!k)c.drawImage(master,0,0,39,26);else{const o=S.scene,z=.34+.5*rnd(k*31+7),x=(1-z)*rnd(k*17+3),y=(1-z)*rnd(k*13+5);S.scene=['street','landscape','portrait'][(k*7+S.slot)%3];const h=thumb(s.f,s.x);S.scene=o;c.drawImage(h,x*150,y*100,z*150,z*100,0,0,39,26)}L[(k||s.n)-1]=t}
function proofs(s){for(let k=1;k<=Math.min(36,s.n);k++)if(!prints.get(s)?.[k-1])proof(s,k);return prints.get(s)||[]}
/* the bags, one after another: the bag at the foot of the page changes while the dial turns */
function bags(d){S.pa=PAPERS[mod(PAPERS.findIndex(p=>p.id==S.pa)+d,PAPERS.length)].id;S.dir=d}
function theme(d){const k=BAGS.findIndex(b=>b.p.some(p=>p[0]==S.pa));S.pa=BAGS[mod(k+d,BAGS.length)].p[0][0];S.dir=d}
function reset(){for(const m of MENU)for(const r of m.r)r[2]=FACT.get(r);S.bd='none';S.th=2;S.acc='lime';S.pa='still';S.lamp='night';S.split='ok'}
function menuGo(d){const r=MENU[S.page].r[S.row];if(r[0]=='主题'){S.kept=[S.pa,S.lamp];S.view='bags';S.anim='rise';return}
 if(r[0]=='恢复默认设置'){if(typeof S.split!='number')S.split=40;else S.split=clamp(S.split-8*d,-40,40);return}if(r[1].length<2)return;r[2]=mod(r[2]+d,r[1].length);({边框:v=>S.bd=EDGES[v][0],小图:v=>S.th=[4,2,0][v],指示色:v=>S.acc=['lime','amber','red'][v]})[r[0]]?.(r[2])}
function toPage(i){S.page=i;S.row=0;S.split=null}
function toMenu(){S.view='menu';S.row=0;S.split=null}
function act(a){glow();if(busy){const s=skip,b=busy;if(s){s();if(b==2||a=='REC')ms(0).then(()=>busy||act(a))}return}const v=S.view;S.anim='';S.done=0;S.gate='';
 if(a=='SHOT')return shoot();
 if(a=='REC'){S.rec^=1;S.view='live';S.tc=0;S.e=''}
 else if(a=='HOLD'){if(v=='live'&&!S.rec)openPanel('bag')}
 else if(v=='live'){if(a=='+'||a=='-')dial(a=='+'?1:-1);else if(a=='F+'||a=='F-')iris(a=='F+'?1:-1);else if(a=='U'&&!S.rec)touch('iso')}
 else if(v=='panel'){
  if(a=='+'||a=='R'||a=='-'||a=='L')step(a=='+'||a=='R'?1:-1);else if(a=='F+'||a=='F-')T()=='film'?(S.dir=a=='F+'?1:-1,S.anim='grp',group(S.dir)):step(a=='F+'?1:-1);
  else if(a=='U'||a=='D')toTab(S.tab+(a=='D'?1:-1));
  else if(a=='SET')return finish();
  else if(a=='FN1'){const k=T(),p=ADJ.find(p=>p.k==k);if(p)A()[k]=dflt(p,F());else if(k=='film')put(OFF);else if(k=='bag')A()&&Object.assign(A(),fresh(F()))}
  else if(a=='FN2'){undo();S.view='live'}else if(a=='DISP')toMenu()}
 else if(v=='bags'){if(a=='+'||a=='R')bags(1);else if(a=='-'||a=='L')bags(-1);else if(a=='U'||a=='D')theme(a=='D'?1:-1);else if(a=='F+'||a=='F-')S.lamp=S.lamp=='night'?'day':'night';else if(a=='SET'||a=='DISP'){S.view='menu';S.anim='sink'}else if(a=='FN2'){[S.pa,S.lamp]=S.kept;S.view='menu'}}
 else if(v=='menu'){const m=MENU[S.page],half=typeof S.split=='number';if(a=='SET'&&half){if(Math.abs(S.split)<5)reset();else S.split=40;return draw()}if(a!='+'&&a!='-'&&a!='L'&&a!='R')S.split=null;if(a=='U'||a=='D')S.row=mod(S.row+(a=='D'?1:-1),m.r.length);else if(a=='F+'||a=='F-')toPage(mod(S.page+(a=='F+'?1:-1),MENU.length));else if(a=='+'||a=='R'||a=='SET')menuGo(1);else if(a=='-'||a=='L')menuGo(-1);else if(a=='FN2'||a=='DISP')S.view='live'}
 draw()}
function tap(e){const t=e.target.closest('[data-do]');if(busy)return;glow();if(!t){if(S.view=='panel'||S.view=='bags')act('SET');return}const[k,v]=t.dataset.do.split(':');S.anim='';
 if(k=='open'){if(S.rec)return;openPanel('bag')}
 else if(k=='e'){if(S.e==v)S.e='';else touch(v)}
 else if(k=='c'){for(let i=0;i<Math.abs(v);i++)step(Math.sign(v))}
 else if(k=='g'){S.dir=Math.sign(+v-S.grp);if(+v!=S.grp){S.anim='grp';group(+v-S.grp)}}
 else if(k=='groups'){S.grpOn=1;clearTimeout(S.gt);S.gt=setTimeout(()=>{S.grpOn=0;draw()},4000)}
 else if(k=='t'){if(S.tab==+v)return act('SET');toTab(+v)}
 else if(k=='menu')toMenu();
 else if(k=='p')S.pa=v;
 else if(k=='n')S.lamp=v;
 else if(k=='s'){if(S.slot==+v)return act('SET');S.dir=Math.sign(+v-S.slot);S.slot=+v;S.anim='go'}
 else if(k=='m')toPage(+v);
 else if(k=='r'){if(S.row==+v)menuGo(1);else S.row=+v}draw()}
