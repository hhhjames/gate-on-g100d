/* The bags of the 片门 app: six themes, eighteen papers. Names, order, colours, title faces and the sign that says "here" are the app's own (StudioPaper.kt,
   BagDock); the fronts are its models, set again for this screen (export_bag.py). A front is one picture; the sunk bag shows cuts of it: [first row below the edge, rows]. The cake and the basket have a second one for that, without cherries and daisies:
   down there these are the sign. */
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),mixh=(a,b,t)=>{const x=hex(a),y=hex(b);return '#'+x.map((v,i)=>Math.round(v+(y[i]-v)*t).toString(16).padStart(2,'0')).join('')},lumh=h=>{const[r,g,b]=hex(h);return(.299*r+.587*g+.114*b)/255};
const LIP=518,HEM=566,COL=[112,296,480,664,848],wordX=i=>20+184*(i>>1)+46+92*(i&1);
/* z = how much larger the face is set, to look the same size; px = set in steps of its own cells; sign = its middle below the edge, side = it hangs left of the word */
const BAGS=[
 {k:'still',l:'静',f:'"Barlow"',z:1,cut:[],sign:0,p:[['still','什么都不背','#F1F1ED','#0A0B0A','#C63A00','#F3F4EF','#8D908A','#F3F4EF']]},
 {k:'leather',l:'皮口袋',f:'"Gate Old","Gate Song"',z:1.1,cut:[[-28,102]],sign:17,p:[['plain','米白配驼色','#EAE7DF','#070908','#FF4D00','#FFF3DC','#A66E3C'],['mist','雾蓝配红棕','#B4C3CC','#131A25','#9A3A22','#F9E4C4','#A5512F'],['sage','鼠尾草配墨绿','#AAB69E','#10170F','#8A3414','#F1E2C0','#35563B'],['rose','藕粉配酒红','#DDBBAF','#1E1013','#7A1F33','#F3D9B4','#6E1D2A']]},
 {k:'nylon',l:'摄影包',f:'"Gate Tall","Gate Bold"',z:1,cut:[[29,74]],sign:24,side:1,p:[['stone','石灰配炭灰','#D2D4D2','#101214','#C63A00','#F2F3F1','#55585B'],['sand','沙色配橄榄','#D8CBB3','#15130E','#A23A00','#F5F1E2','#67683F'],['lake','湖水配藏青','#A3BABD','#0C1619','#93300A','#EFF4F4','#38476B']]},
 {k:'light',l:'点阵',f:'"Gate Pixel"',z:1,px:12,cut:[],sign:0,p:[['prism','白场','#EDEEF1','#0A0B10','#B04A0E','#15161C','#15161C','#F3F3F8'],['void','暗场','#0D0E14','#050609','#FFB35C','#F3F3F8','#FFA552','#F3F3F8']]},
 {k:'satin',l:'首饰盒',f:'"Gate Garamond","Gate Song"',z:1.16,cut:[[-28,50],[53,52]],sign:12,p:[['blush','奶白配豆沙粉','#F1E6DC','#1B1113','#8C3A48','#54222B','#D0AC9F','#F0D6C8'],['lilac','雾紫配丁香','#DDD5E4','#15111C','#6A3D86','#3A2350','#B4A2C4','#E2D6F0'],['champagne','腮红配香槟','#E8CFCA','#1C1412','#8E3A40','#4B321A','#D3BD98','#F0DFC0']]},
 {k:'straw',l:'草编篮',f:'"Gate Hand","Gate Garamond"',z:1.08,cut:[[-28,102]],sign:11,p:[['gingham','奶油黄配蓝格','#EFE2BC','#15130D','#2A5B8C','#274A70','#7FA3CB','#F3E9D2'],['berry','嫩绿配草莓格','#D0DDC4','#10160F','#A8242C','#8E2229','#D35B5C','#F3E9D2'],['lemon','晴空配柠檬格','#BFD6E2','#0E161B','#8A4B00','#3D5A38','#E6C652','#F3E9D2']]},
 {k:'cake',l:'小蛋糕',f:'"Gate Round"',z:1,cut:[[-28,102]],sign:3,p:[['pistachio','樱花粉配开心果','#F6DEDB','#1A1312','#A32238','#4A2418','#C3D3A2','#FBEEDC'],['seasalt','奶油黄配海盐蓝','#F8EDCB','#14130E','#A32238','#3B2320','#AFCEDF','#FBEEDC'],['peach','薄荷配白桃','#D3E7DC','#0F1613','#A32238','#5A2219','#F2BFB0','#FBEEDC']]}];
const PAPERS=BAGS.flatMap(b=>b.p.map(([id,l,day,night,mark,foil,tone,dusk])=>({id,l,day,night,mark,foil,tone,b,dusk:dusk||mixh(foil,'#9A8464',b.k=='leather'?.24:.13)})));
/* the default theme: no bag at all. Five cans stand on the lower edge of the picture, under them always the same row of words */
const still=w=>w.b.k=='still',WORDX=i=>80+80*i;
/* everything a page needs to know about the bag that is worn */
const worn=()=>{const p=PAPERS.find(p=>p.id==S.pa),night=S.lamp=='night',gd=night?p.night:p.day,pale=lumh(gd)>.5,ink=pale?'#23211E':'#EDF0E6';return{...p,night,gd,pale,ink,mute:mixh(ink,gd,.36),hair:mixh(ink,gd,.86),foilNow:night?p.dusk:p.foil,mark:pale?p.mark:ACC[S.acc],glows:p.id=='void'||night,front:DATA.bag.f[p.id+(night?'_night':'_day')],low:DATA.bag.f[p.id+(night?'_low_night':'_low_day')],sign:DATA.bag.m[p.b.k+(night?'_night':'_day')],soft:!night&&/satin|straw|cake/.test(p.b.k)}};
const TF=(b=worn().b)=>b.f+','+ZH;
/* a title in the face of the bag: as large as there is room for; too long for one line, it breaks where a word ends, late rather than early, so that the speed stands by itself (max2 = largest size on two lines) */
const setT=(t,max,w,min=0,max2=max)=>{const b=worn().b,snap=v=>b.px?Math.max(b.px*2,Math.floor(v/b.px+.02)*b.px):v,one=(s,m=max)=>snap(fit1(s,m*b.z,w,TF(b),500));let z=one(t);cx.font=`500 ${z}px ${TF(b)}`;
 if(min&&(z<min*b.z||cx.measureText(t).width>w+1)){const cut=[...t].map((c,i)=>i).filter(i=>t[i]==' ');if(cut.length)return cut.map(i=>[t.slice(0,i),t.slice(i+1)]).map(L=>[Math.min(...L.map(s=>one(s,max2))),L]).reduce((a,x)=>x[0]>=a[0]*.9?x:a)}return[z,[t]]};
const title=(t,max,w,c='nm')=>`<b class="${c}" style="font-size:${setT(t,max,w)[0]}px">${t}</b>`;
const stamp=(t,x,y,max,w,cls='',go='')=>{const[z,L]=setT(t,max,w,max*.78);if(L.length>1&&/straw|cake/.test(worn().b.k))y-=9;return `<${go?`button data-do="${go}"`:'span'} class="wd ${cls}" style="left:${x}px;top:${y}px;font-size:${z}px;line-height:${Math.round(z*(L.length>1?1.02:1.2))}px">${L.join('<br>')}</${go?'button':'span'}>`};

/* ---- the theme of light: no picture at all, everything is set out of dots by the program, one warm lamp on the page ---- */
const FOUR=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5],order8=(x,y)=>(FOUR[(y&3)*4+(x&3)]*4+FOUR[(y>>2&1)*8+(x>>2&1)*2]/4+.5)/64;
const WARM=[[255,241,218],[255,211,154],[255,165,82],[228,102,44],[158,59,30]],WARMW=[[232,138,51],[221,118,40],[201,103,42],[176,128,104],[160,148,144]],warmth=(k,g)=>{const L=g?WARM:WARMW,x=clamp(k,0,.999)*(L.length-1),i=x|0;return L[i].map((v,c)=>v+(L[i+1][c]-v)*(x-i))};
const foldL=(x,y,t)=>1-Math.abs(Math.sin(x*.021+t*.31+1.7*Math.sin(y*.026-t*.19))+Math.sin(y*.033-t*.23+1.4*Math.sin(x*.015+t*.13)));
/* the ground: a plain band whose upper edge comes apart into dots; on it a sheet of particles that moves in waves, brightest where the lamp hangs */
function field(c,w,top,h,lampX,lampY,t,deep){const g=w.glows,px=4,ink=g?[198,200,210]:[74,76,86],s=hex(w.gd);c.fillStyle=w.gd;c.fillRect(0,top,960,h);
 for(let y=-6;y<0;y++)for(let x=0;x<240;x++)if((y+7)/7>order8(x,y&7))c.fillRect(x*px,top+y*px,px,px);
 for(let j=0;j<deep;j++){const z=j/(deep-1||1),n=z*z,y0=top+4+46*(.04+.92*n),spread=.94+.36*z,lift=3+5*n;for(let i=0;i<96;i++){const u=i/95*2-1,wave=Math.sin(u*3.1+t*.62+z*2.2)*.55+Math.sin(u*6.7-t*.47+z*4.1)*.28+Math.sin((u+z)*11+t*.9)*.12,x=480+u*spread*480,y=y0-wave*lift*.7;if(x<-4||x>964)continue;
  const crest=wave*.5+.5,gl=foldL(x*.43,y*.43,t),far=clamp(Math.hypot((x-lampX)*.72,(y-lampY)*2.2)/330-.10-.26*gl,0,1),k=crest+.22*gl,m=warmth(far*.8,g).map((v,q)=>v+(ink[q]-v)*clamp(far*1.25,0,1)),a=clamp(.24+.8*k,.1,1),d=k>.74?6:k>.34?4:2;c.fillStyle=`rgb(${m.map((v,q)=>Math.round(s[q]+(v-s[q])*a))})`;c.fillRect(Math.floor(x/2)*2,Math.floor(y/2)*2,d,d)}}}
/* light from under the word that is chosen: a site either lights up or it does not */
function glowAt(c,w,x0,y0,top,bottom,skip){for(let iy=Math.floor(top/6);iy<bottom/6;iy++)for(let ix=0;ix<160;ix++){const x=ix*6+3,y=iy*6+3;if(skip.some(r=>x>r[0]&&x<r[1]&&y>r[2]&&y<r[3]))continue;const d=Math.hypot(Math.max(0,Math.abs(x-x0)-30),(y-y0)*1.2);if(d>120)continue;const i=Math.exp(-d/34)*1.05-.03;if(i<=order8(ix,iy))continue;c.fillStyle=`rgb(${warmth(d/110,w.glows).map(Math.round)})`;c.fillRect(x-1,y-1,3,3)}}
/* a can in one ink: every cell of two pixels is on or off. No picture is needed for it: a cylinder, three bands as light or dark as the film's own colours, and the speed in pixels */
const DOTS=new Map(),SHEET=new Image;SHEET.src=DATA.cans;
function dotcan(i,g){const key=i+(g?'n':'d');let o=DOTS.get(key);if(o)return o;const f=FILMS[i],s=mk(56,131),c=s.getContext('2d',{willReadFrequently:true}),t=mk(56,40),q=t.getContext('2d',{willReadFrequently:true}),B=f.lut?['#17181B','','#DCCDB4']:f.c,num=(f.lut?[...f.n].slice(0,2).join(''):f.m||f.w.slice(0,4)||'\u2013').replace(/[^0-9A-Z\u4e00-\u9fff\u2013]/g,''),big=num.length<4;
 q.textAlign='center';q.textBaseline='alphabetic';q.imageSmoothingEnabled=false;const l=mk(56,40),z=l.getContext('2d');z.font='12px "Gate Pixel"';z.textAlign='left';z.fillText(num,2,14);const w=Math.ceil(z.measureText(num).width),k=big?2:Math.min(2,50/w);q.drawImage(l,1,3,w+1,12,Math.round(28-w*k/2),2,(w+1)*k,k==2?24:18);const ink=q.getImageData(0,0,56,40).data;
 const lum=h=>Math.pow(lumh(h),1.1),top=lum(B[0]),mid=f.lut?.78:Math.max(.86,lum(B[2])),d=c.createImageData(56,131),R=26,E=5,Y0=25,Y1=104,on=g?[243,243,248]:[21,22,28],off=g?[13,14,20]:[238,239,242];
 const shade=u=>u<-.86?.45:u<-.62?.72:u<-.34?1.18:u<.25?.92:u<.62?.74:u<.88?.56:.4;
 for(let y=0;y<131;y++)for(let x=0;x<56;x++){const u=(x-27.5)/R,b=Math.abs(u)>1?0:E*Math.sqrt(1-u*u),p=(y*56+x)*4;let v=-1;
  if(Math.abs(u)<=1&&y>=Y0&&y<=Y1+b){const h=(y-b-Y0)/(Y1-Y0);if(h<.075)v=y-b-Y0<1.2?.98:.5*shade(u);else if(h>.955)v=.55*shade(u);else{const base=h<.30?top:h<.335?.02:h<.76?mid:h<.795?.02:top;v=(.06+.94*base)*shade(u);const r=Math.round(y-b-Y0-.37*(Y1-Y0));if(r>=0&&r<30&&ink[(r*56+x)*4+3]>110)v=0}}
  const e=Math.hypot(u,(y-Y0)/E);if(e<=1.03)v=e>.90?.98:e>.74?.3:Math.hypot(u/.36,(y-Y0+.5)/2.1)<1?0:.62-.2*u;if(Math.abs(x-27.5)<8&&y>=Y0-8&&y<Y0)v=y<Y0-6?.75:.08;
  if(v<0)continue;const lit=v>order8(x,y),C=lit==g?on:off;d.data[p]=C[0];d.data[p+1]=C[1];d.data[p+2]=C[2];d.data[p+3]=255}
 c.putImageData(d,0,0);o=mk(112,262);const O=o.getContext('2d');O.imageSmoothingEnabled=false;O.drawImage(s,0,0,112,262);DOTS.set(key,o);return o}
