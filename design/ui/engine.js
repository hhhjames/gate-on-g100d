/* Shared state, picture pipeline and controls. The film tables come from the built firmware (9x9x9 nodes, Y/Cb/Cr). */
const W=960,H=640,$=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const FILMS=[
 {id:0, n:'Standard',      a:'STANDARD', b:'', br:'LUMIX',    iso:'',    t:'原厂',de:'相机原色，不加胶片',     c:['#3A4048','#FFFFFF','#FFD400']},
 {id:4, n:'Portra 400',    a:'PORTRA',   b:'400', br:'KODAK', iso:400,   t:'彩负',de:'肤色柔和，微微偏暖',   c:['#F3B61F','#241A3A','#5B3E96']},
 {id:10,n:'Gold 200',      a:'GOLD',     b:'200', br:'KODAK', iso:200,   t:'彩负',de:'金黄，像夏天傍晚',       c:['#F09A0A','#2A0E05','#C2261B']},
 {id:9, n:'Ektar 100',     a:'EKTAR',    b:'100', br:'KODAK', iso:100,   t:'彩负',de:'颜色浓，颗粒极细',       c:['#C8281E','#FFF3DC','#F6B21B']},
 {id:15,n:'Pro 400H',      a:'PRO',      b:'400H',br:'FUJIFILM',iso:400, t:'彩负',de:'清淡通透，偏青绿',       c:['#BFE3D0','#0B3B2C','#0E8F5B']},
 {id:20,n:'Superia 400',   a:'SUPERIA',  b:'400', br:'FUJIFILM',iso:400, t:'彩负',de:'阴影偏绿，随手拍',     c:['#0E7F4E','#F4FFF6','#F2D021']},
 {id:27,n:'Velvia 50',     a:'VELVIA',   b:'50',  br:'FUJIFILM',iso:50,  t:'反转',de:'风光首选，反差硬',       c:['#0A5C8A','#FFFFFF','#E5337A']},
 {id:34,n:'Classic Chrome',a:'CLASSIC',  b:'CHROME',br:'FUJIFILM',iso:200,t:'反转',de:'低饱和，纪实味道',       c:['#8D8676','#17140E','#E9E2CF']},
 {id:36,n:'Kodachrome 64', a:'KODACHROME',b:'64', br:'KODAK', iso:64,    t:'反转',de:'七十年代杂志的颜色',     c:['#E3A91C','#3A0F0A','#B3201A']},
 {id:67,n:'CineStill 800T',a:'CINESTILL',b:'800T',br:'CINESTILL',iso:800,t:'电影',de:'灯光片，夜里偏冷',       c:['#12303A','#EAF7F7','#E8432E']},
 {id:45,n:'Tri-X 400',     a:'TRI-X',    b:'400', br:'KODAK', iso:400,   t:'黑白',de:'反差大，街拍经典',       c:['#E8E4DA','#141414','#F0B400']},
 {id:44,n:'Acros 100',     a:'ACROS',    b:'100', br:'FUJIFILM',iso:100, t:'黑白',de:'颗粒细，黑得沉',         c:['#23262A','#F2F4F5','#8FA3AD']},
];
const TV=[30,60,125,250,500,1000,2000],AV=['1.7','2.0','2.8','4.0','5.6','8.0','11'],ISO=[100,200,400,800,1600,3200,6400];
const Q=[{k:'film',l:'胶片'},{k:'str',l:'强度',lo:0,hi:100,st:10,u:'%',d:100},{k:'wb',l:'冷暖',lo:-12,hi:12,st:1,d:0},{k:'con',l:'对比',lo:-50,hi:50,st:5,d:0},
 {k:'hi',l:'高光',lo:-50,hi:50,st:5,d:0},{k:'sh',l:'阴影',lo:-50,hi:50,st:5,d:0},{k:'sat',l:'饱和',lo:-50,hi:50,st:5,d:0},
 {k:'grain',l:'颗粒',v:['关','弱','标准','强'],d:1},{k:'soft',l:'柔光',v:['关','1/8','1/4','1/2'],d:0},{k:'hal',l:'红晕',v:['关','弱','强'],d:0}];
const TOOLS=[{k:'wave',l:'波形'},{k:'hist',l:'直方图'},{k:'fals',l:'伪色'},{k:'zeb',l:'斑马纹'},{k:'peak',l:'峰值'},{k:'guide',l:'画幅框'}];
/* p:1 = planned, not in the firmware yet */
const MENU=[
 {t:'拍摄',i:'cam',r:[['快门类型',['自动','电子前帘','电子'],0,'副厂电子镜头也能用电子前帘。'],['实时减光',['关','ND4','ND8','ND16','ND32','ND64'],0,'多帧平均出长曝光效果，需要三脚架。'],['多帧降噪',['关','4 张','8 张','16 张'],0,'静止画面连拍后平均。16 张时噪点降到四分之一。',1],['连拍速度',['高速','中速','低速'],1,'高速：电子快门每秒 10 张。'],['包围曝光',['关','±1','±2','±3'],0,'一次拍三张不同曝光。'],['自动 ISO 上限',['1600','3200','6400','12800'],2,'自动 ISO 不会超过这个数。']]},
 {t:'画面',i:'film',r:[['胶片',FILMS.map(f=>f.n),1,'转盘直接换片，画面同步变化。'],['强度',['0%','25%','50%','75%','100%'],4,'胶片效果的浓淡。'],['LUT',['关','PROVIA','VELVIA','V-709'],0,'可以和胶片叠加。'],['颗粒',['关','弱','标准','强'],1,'只写进 JPEG，不影响 RAW 和视频。'],['照片高精度色彩',['关','开'],0,'照片改用软件精算，天空渐变更平滑。每张多花一点时间。',1],['格调基底',['标准','V-Log L'],0,'“标准”适合直出。']]},
 {t:'视频',i:'vid',r:[['画幅',['16:9 裁切','4:3 全高','3:2','1:1','16:9 不裁切'],0,'4:3 已可用，其余在规划中。',1],['帧率',['24p','25p','30p'],0,'4K 最高 30p，这是硬件上限。'],['全高清码率',['28M','100M','200M 全帧内'],0,'使用机内自带的编码档位。',1],['录制时长',['原厂限制','不限'],1,'录到卡满或没电。'],['快门显示',['秒','角度'],0,'180° 等于帧率两倍的快门。',1],['同步扫描',['关','开'],0,'消除屏幕和灯光的条纹。']]},
 {t:'监看',i:'wav',r:[['波形',['关','开'],1,'从左到右显示画面每一列的亮度。',1],['直方图',['关','开'],0,'整幅画面的亮度分布。',1],['伪色',['关','开'],0,'用颜色标出曝光，按住键时显示。',1],['斑马纹',['关','95%','100%'],1,'快要过曝的地方出现斜纹。'],['峰值',['关','弱','强'],0,'标出合焦的边缘。'],['画幅框',['关','2.39:1','1:1','4:5','9:16'],1,'只在屏幕上显示，不写进文件。']]},
 {t:'机身',i:'cog',r:[['界面风格',['静','仪表','片匣','新 Lumix'],0,'随时切换，不用重启。',1],['语言',['中文','English'],0,'界面语言。'],['长按打开',['DISP','MENU','Fn1'],0,'长按哪个键打开 NOVA。'],['触控',['关','开'],1,'关掉后只用按键和转盘。'],['夜间模式',['关','开'],0,'界面整体变暗红，保护夜视。',1],['设置存到卡',['关','自动'],1,'换卡后也能恢复。']]},
 {t:'关于',i:'inf',r:[['版本',['下一代 预览'],0,'本页是样稿，还没有装进相机。'],['快门数',['3,218'],0,'示例数字。'],['开机次数',['412'],0,'示例数字。'],['相机固件',['V1.5'],0,'只支持这个版本。'],['内存余量',['41 KB'],0,'示例数字。'],['恢复原厂',['删掉卡上文件'],0,'删掉 G100DLDR.BIN 再开机，就不运行 NOVA。']]}];
const S={style:'A',view:'live',film:1,str:100,wb:0,con:0,hi:0,sh:0,sat:0,grain:1,soft:0,hal:0,tv:3,av:3,iso:1,e:0,q:0,tool:0,wave:1,hist:0,fals:0,zeb:0,peak:0,guide:0,tab:0,row:0,rec:0,tc:308,scene:'street'};
const clamp=(v,a,b)=>v<a?a:v>b?b:v,mod=(a,n)=>(a%n+n)%n,sgn=v=>v>0?'+'+v:v<0?'\u2212'+(-v):'0';
const ev=()=>Math.log2(250/TV[S.tv]*Math.pow(4/parseFloat(AV[S.av]),2)*ISO[S.iso]/200);
const evs=()=>{const v=Math.round(ev()*3)/3;return Math.abs(v)<.05?'±0.0':(v>0?'+':'\u2212')+Math.abs(v).toFixed(1)};
const EXPO=()=>[{l:'快门',v:'1/'+TV[S.tv],i:S.tv,n:TV.length,k:'tv'},{l:'光圈',v:'F'+AV[S.av],i:S.av,n:AV.length,k:'av'},{l:'ISO',v:''+ISO[S.iso],i:S.iso,n:ISO.length,k:'iso'},{l:'测光',v:evs(),i:clamp(3+ev(),0,6),n:7,k:''}];
const qv=(p,d=0)=>{if(p.k=='film')return FILMS[mod(S.film+d,FILMS.length)].n;if(p.v){const i=S[p.k]+d;return p.v[i]||''}const v=S[p.k]+d*p.st;return v<p.lo||v>p.hi?'':p.u?v+p.u:sgn(v)};
const qpos=p=>p.k=='film'?S.film/(FILMS.length-1):p.v?S[p.k]/(p.v.length-1):(S[p.k]-p.lo)/(p.hi-p.lo);

/* ---- picture ---- */
const b64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),TAB={};for(const k in DATA.films)TAB[k]=b64(DATA.films[k]);
const src={},pic=new ImageData(W,H),master=document.createElement('canvas'),plain=document.createElement('canvas');master.width=plain.width=W;master.height=plain.height=H;
const small=document.createElement('canvas');small.width=208;small.height=139;let thumbs=[],thumbKey='';
function film(id,y,cb,cr,o){const t=TAB[id];if(!t){o[0]=y;o[1]=cb;o[2]=cr;return}
 const a=clamp(y/32,0,7.999),b=clamp(cb/32,0,7.999),c=clamp(cr/32,0,7.999),i=a|0,j=b|0,k=c|0,u=a-i,v=b-j,w=c-k;
 for(let ch=0;ch<3;ch++){let s=0;for(let m=0;m<8;m++){const p=m>>2,q=m>>1&1,r=m&1;s+=t[(((i+p)*9+j+q)*9+k+r)*3+ch]*(p?u:1-u)*(q?v:1-v)*(r?w:1-w)}o[ch]=s}}
function bake(N,id,st,x){const T=new Uint8ClampedArray(N*N*N*3),o=[0,0,0],g=Math.pow(2,clamp(x.ev,-5,5)),f=v=>255*Math.min(1,Math.pow(Math.pow(v,2.2)*g,1/2.2));let n=0;
 for(let r=0;r<N;r++)for(let gg=0;gg<N;gg++)for(let b=0;b<N;b++){const R=f(r/(N-1)),G=f(gg/(N-1)),B=f(b/(N-1));
  let y=.299*R+.587*G+.114*B,cb=128+(B-y)/1.772,cr=128+(R-y)/1.402;film(id,y,cb,cr,o);y+=(o[0]-y)*st;cb+=(o[1]-cb)*st;cr+=(o[2]-cr)*st;
  const l=y/255,m=4*l*(1-l);cb-=x.wb*1.5*m;cr+=x.wb*1.3*m;y=128+(y-128)*(1+x.con/90);y+=x.hi*1.1*Math.max(0,l-.45)*(1-l)*4+x.sh*1.1*Math.max(0,.55-l)*l*4;
  const s=1+x.sat/60;cb=128+(cb-128)*s;cr=128+(cr-128)*s;T[n++]=y+1.402*(cr-128);T[n++]=y-.344*(cb-128)-.714*(cr-128);T[n++]=y+1.772*(cb-128)}return T}
function apply(T,N,s,d,grain){const k=(N-1)/255,NN=N*N;for(let p=0;p<s.length;p+=4){const r=s[p]*k,g=s[p+1]*k,b=s[p+2]*k,i=Math.min(r|0,N-2),j=Math.min(g|0,N-2),l=Math.min(b|0,N-2),u=r-i,v=g-j,w=b-l,q=(i*NN+j*N+l)*3;
  const gr=grain?(Math.random()+Math.random()-1)*grain:0;
  for(let c=0;c<3;c++){const e=q+c,a00=T[e]+(T[e+3]-T[e])*w,a01=T[e+N*3]+(T[e+N*3+3]-T[e+N*3])*w,f=e+NN*3,a10=T[f]+(T[f+3]-T[f])*w,a11=T[f+N*3]+(T[f+N*3+3]-T[f+N*3])*w,x0=a00+(a01-a00)*v,x1=a10+(a11-a10)*v;d[p+c]=x0+(x1-x0)*u+gr}d[p+3]=255}}
const lum=(d,p)=>.299*d[p]+.587*d[p+1]+.114*d[p+2];
function expose(){const s=src[S.scene];if(!s)return;const x={ev:ev(),wb:S.wb,con:S.con,hi:S.hi,sh:S.sh,sat:S.sat};
 apply(bake(25,FILMS[S.film].id,S.str/100,x),25,s.d,pic.data,[0,7,15,26][S.grain]);
 const c=master.getContext('2d');c.globalCompositeOperation='source-over';c.globalAlpha=1;c.filter='none';c.putImageData(pic,0,0);
 if(S.soft){c.filter='blur(13px)';c.globalCompositeOperation='screen';c.globalAlpha=[0,.16,.28,.44][S.soft];plain.getContext('2d').drawImage(master,0,0);c.drawImage(plain,0,0)}
 if(S.hal){const z=small.getContext('2d',{willReadFrequently:true});z.drawImage(master,0,0,208,139);const i=z.getImageData(0,0,208,139);for(let p=0;p<i.data.length;p+=4){const m=Math.max(i.data[p],i.data[p+1],i.data[p+2]),v=clamp((m-205)*5,0,255);i.data[p]=v;i.data[p+1]=v*.22;i.data[p+2]=v*.1}z.putImageData(i,0,0);c.filter='blur(9px)';c.globalCompositeOperation='screen';c.globalAlpha=[0,.4,.75][S.hal];c.drawImage(small,0,0,W,H)}
 c.filter='none';c.globalAlpha=1;c.globalCompositeOperation='source-over';
 plain.getContext('2d').drawImage(master,0,0);
 const key=S.scene+S.tv+S.av+S.iso;if(key!=thumbKey){thumbKey=key;const x0={ev:ev(),wb:0,con:0,hi:0,sh:0,sat:0};thumbs=FILMS.map(f=>{const t=document.createElement('canvas');t.width=208;t.height=139;const i=new ImageData(208,139);apply(bake(13,f.id,1,x0),13,s.t,i.data,0);t.getContext('2d').putImageData(i,0,0);return t})}}
const FC=[[2.5,'#7B2FBE','全黑'],[10,'#2C6BE0','很暗'],[38,'',''],[45,'#38B55B','18% 灰'],[52,'',''],[58,'#F08BB4','肤色'],[80,'',''],[94,'#C9C24A','偏亮'],[98.5,'#F5E400','接近过曝'],[101,'#E8261C','过曝']];
function marks(){if(S.view!='mon'||!(S.fals||S.zeb||S.peak))return;const c=master.getContext('2d',{willReadFrequently:true}),im=c.getImageData(0,0,W,H),d=im.data,L=new Float32Array(W*H);for(let i=0;i<L.length;i++)L[i]=lum(d,i*4)/2.55;
 const rgb=h=>[1,3,5].map(o=>parseInt(h.substr(o,2),16)),band=FC.map(b=>[b[0],b[1]&&rgb(b[1])]);
 for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const i=y*W+x,p=i*4,l=L[i];
  if(S.fals){const b=band.find(b=>l<b[0])||band[9],g=l*2.55;d[p]=b[1]?b[1][0]:g;d[p+1]=b[1]?b[1][1]:g;d[p+2]=b[1]?b[1][2]:g}
  if(S.zeb&&l>=93&&((x+y)>>2)%4<2)d[p]=d[p+1]=d[p+2]=20;
  if(S.peak&&Math.abs(L[i+1]-L[i-1])+Math.abs(L[i+W]-L[i-W])>38){d[p]=255;d[p+1]=60;d[p+2]=40}}c.putImageData(im,0,0)}
function scope(cv){const c=cv.getContext('2d'),big=[cv.width,cv.height],w=cv.width>>1,h=cv.height>>1,s=plain.getContext('2d',{willReadFrequently:true}).getImageData(0,0,W,H).data,ink=(cv.dataset.ink||'230,236,240').split(',').map(Number),im=c.createImageData(w,h),pad=3,hh=h-pad*2-1;c.clearRect(0,0,...big);
 if(cv.dataset.kind=='wave'){const n=new Float32Array(w*h);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const v=pad+(1-lum(s,(y*W+x)*4)/255)*hh,r=v|0,q=r*w+(x*w/W|0);n[q]+=1-v+r;n[q+w]+=v-r}const m=H*W/w/hh*2.6;for(let i=0;i<n.length;i++){im.data[i*4]=ink[0];im.data[i*4+1]=ink[1];im.data[i*4+2]=ink[2];im.data[i*4+3]=Math.min(255,Math.pow(n[i]/m,.75)*235)}const t=document.createElement('canvas');t.width=w;t.height=h;t.getContext('2d').putImageData(im,0,0);c.imageSmoothingQuality='high';c.drawImage(t,0,0,...big)
  c.fillStyle='rgba(255,255,255,.22)';for(const v of[0,.5,1])c.fillRect(0,(pad+(1-v)*hh)*2|0,big[0],1)}
 else{const n=new Float32Array(w);for(let y=0;y<H;y+=4)for(let x=0;x<W;x+=4)n[Math.min(w-1,lum(s,(y*W+x)*4)/256*w|0)]++;for(let k=0;k<2;k++)for(let i=1;i<w-1;i++)n[i]=(n[i-1]+n[i]+n[i+1])/3;const m=[...n].sort((a,b)=>b-a)[w*.03|0]||1;c.fillStyle=`rgba(${ink},.85)`;for(let i=0;i<w;i++){const v=Math.min(1,n[i]/m)*hh*2;c.fillRect(i*2,big[1]-6-v,2,v)}c.fillStyle='rgba(255,255,255,.3)';c.fillRect(0,big[1]-6,big[0],1)}}

/* ---- drawing ---- */
const ICON={cam:'M4 9h5l2-3h10l2 3h5v16H4zM16 12a5 5 0 1 0 .01 0',film:'M5 5h22v22H5zM10 5v22M22 5v22M5 11h5M5 16h5M5 21h5M22 11h5M22 16h5M22 21h5',vid:'M4 9h17v14H4zM21 14l7-4v12l-7-4',wav:'M4 22c3 0 3-12 6-12s3 14 6 14 3-18 6-18 3 10 6 10',cog:'M16 11a5 5 0 1 0 .01 0M16 4v4M16 24v4M4 16h4M24 16h4M7.5 7.5l3 3M21.5 21.5l3 3M24.500 7.5l-3 3M10.500 21.5l-3 3',inf:'M16 4a12 12 0 1 0 .01 0M16 14v8M16 9.500v1',sli:'M5 9h13M24 9h3M21 6v6M5 16h4M15 16h12M12 13v6M5 23h11M22 23h5M19 20v6',men:'M5 9h22M5 16h22M5 23h22',eye:'M3 16s5-9 13-9 13 9 13 9-5 9-13 9S3 16 3 16M16 12a4 4 0 1 0 .01 0'};
const ico=(n,s=32,w=2)=>`<svg width="${s}" height="${s}" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"><path d="${ICON[n]}"/></svg>`;
const bat=(w=44)=>`<svg width="${w}" height="${w*.5}" viewBox="0 0 44 22"><rect x="1" y="1" width="38" height="20" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><rect x="5" y="5" width="22" height="12" fill="currentColor"/><rect x="40" y="7" width="3" height="8" fill="currentColor"/></svg>`;
const tcs=()=>{const f=S.tc,p=n=>String(n).padStart(2,'0');return `${p(f/86400|0)}:${p((f/1440|0)%60)}:${p((f/24|0)%60)}:${p(f%24)}`};
const pw=(x,y,w,h,wide)=>`<canvas class="pic" style="left:${x}px;top:${y}px" width="${w}" height="${h}" data-wide="${wide?1:0}"></canvas>`;
const guide=(x,y,w,h)=>{if(!S.guide)return'';const g=w/2.39,b=(h-g)/2;return `<i class="gd" style="left:${x}px;top:${y}px;width:${w}px;height:${b}px;border-bottom:2px solid #fff"></i><i class="gd" style="left:${x}px;top:${y+h-b}px;width:${w}px;height:${b}px;border-top:2px solid #fff"></i>`};
const fkey=(x,y,w)=>S.fals?`<div class="fk" style="left:${x}px;top:${y}px;width:${w}px">${FC.map(b=>`<b style="background:${b[1]||'#777'}">${b[2]}</b>`).join('')}</div>`:'';
function paint(root,style){root.className='lcd s'+style;root.innerHTML=STYLES[style][S.view]();
 $$('.pic',root).forEach(c=>{const x=c.getContext('2d'),w=c.dataset.wide=='1';x.drawImage(master,0,w?50:0,W,w?540:H,0,0,c.width,c.height)});
 $$('.th',root).forEach(c=>{const t=thumbs[c.dataset.i];t&&c.getContext('2d').drawImage(t,0,0,c.width,c.height)});$$('.scope',root).forEach(scope)}
let need=0,late=0;
function menusync(){for(const m of MENU)for(const r of m.r){const v={胶片:S.film,强度:Math.round(S.str/25),颗粒:S.grain,界面风格:'ABCD'.indexOf(S.style),波形:S.wave,直方图:S.hist,伪色:S.fals,斑马纹:S.zeb,峰值:S.peak,画幅框:S.guide}[r[0]];if(v!==undefined&&(v?1:0)!=(r[2]?1:0)||['胶片','强度','颗粒','界面风格'].includes(r[0]))r[2]=v}}
function draw(){menusync();cancelAnimationFrame(need);need=requestAnimationFrame(()=>{expose();marks();paint($('#main .lcd'),S.style);clearTimeout(late);late=setTimeout(()=>$$('.pick .lcd').forEach(l=>paint(l,l.dataset.s)),90);sync()})}

/* ---- controls ---- */
function step(d){if(S.view=='live'||S.view=='mon'){const k=S.view=='mon'?'tv':['tv','av','iso'][S.e],n={tv:TV,av:AV,iso:ISO}[k].length;S[k]=clamp(S[k]+d,0,n-1)}
 else if(S.view=='quick'){const p=Q[S.q];if(p.k=='film')S.film=mod(S.film+d,FILMS.length);else if(p.v)S[p.k]=clamp(S[p.k]+d,0,p.v.length-1);else S[p.k]=clamp(S[p.k]+d*p.st,p.lo,p.hi)}
 else if(S.view=='film')S.film=mod(S.film+d,FILMS.length);else{S.tab=mod(S.tab+d,MENU.length);S.row=0}}
function rowval(d){const r=MENU[S.tab].r[S.row];r[2]=mod(r[2]+d,r[1].length);if(r[0]=='胶片')S.film=r[2];if(r[0]=='强度')S.str=r[2]*25;if(r[0]=='颗粒')S.grain=r[2];if(r[0]=='界面风格')S.style='ABCD'[r[2]];const t={波形:'wave',直方图:'hist',伪色:'fals',斑马纹:'zeb',峰值:'peak',画幅框:'guide'}[r[0]];if(t)S[t]=r[2]?1:0}
function act(a){const v=S.view,cols={C:4,D:4}[S.style]||1;
 if(a=='+')step(1);else if(a=='-')step(-1);else if(a=='FN1')S.view=v=='quick'?'live':'quick';else if(a=='FN2')S.view='live';else if(a=='MENU')S.view=v=='menu'?'live':'menu';
 else if(a=='DISP')S.view=v=='mon'?'live':'mon';else if(a=='REC'){S.rec^=1;if(S.rec)S.view='mon'}
 else if(v=='live'){if(a=='L'||a=='R')S.e=mod(S.e+(a=='R'?1:-1),3);if(a=='U')step(1);if(a=='D')step(-1);if(a=='SET')S.view='quick'}
 else if(v=='quick'){if(a=='L'||a=='R')S.q=mod(S.q+(a=='R'?1:-1),Q.length);if(a=='U')step(1);if(a=='D')step(-1);if(a=='SET')S.view='live'}
 else if(v=='film'){if(a=='L')S.film=mod(S.film-1,FILMS.length);if(a=='R')S.film=mod(S.film+1,FILMS.length);if(a=='U')S.film=mod(S.film-cols,FILMS.length);if(a=='D')S.film=mod(S.film+cols,FILMS.length);if(a=='SET')S.view='live'}
 else if(v=='mon'){if(a=='L'||a=='U')S.tool=mod(S.tool-1,6);if(a=='R'||a=='D')S.tool=mod(S.tool+1,6);if(a=='SET')S[TOOLS[S.tool].k]^=1}
 else if(v=='menu'){if(a=='U')S.row=mod(S.row-1,6);if(a=='D')S.row=mod(S.row+1,6);if(a=='R'||a=='SET')rowval(1);if(a=='L')rowval(-1)}
 draw()}
function tap(e){const t=e.target.closest('[data-do]');if(!t)return;const[k,v]=t.dataset.do.split(':');
 if(k=='e')S.e=Math.min(2,+v);if(k=='q')S.q=+v;if(k=='f'){if(S.film==+v)S.view='live';S.film=+v}if(k=='t'){S.tool=+v;S[TOOLS[v].k]^=1}if(k=='m'){S.tab=+v;S.row=0}if(k=='r'){if(S.row==+v)rowval(1);S.row=+v}if(k=='go')S.view=v;if(k=='rec')S.rec^=1;draw()}
