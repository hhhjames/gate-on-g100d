/* The optional borders. Each is drawn round the picture on one 960x640 canvas, neutral next to the photo, and each says something true.
   b = where the picture stands, t = 0..1 while something has just changed */
const GLY={0:[14,17,19,21,25,17,14],1:[4,12,4,4,4,4,14],2:[14,17,1,6,8,16,31],3:[30,1,1,14,1,1,30],4:[2,6,10,18,31,2,2],5:[31,16,30,1,1,17,14],6:[6,8,16,30,17,17,14],7:[31,1,2,4,8,8,8],8:[14,17,17,14,17,17,14],9:[14,17,17,15,1,2,12],
 F:[31,16,16,30,16,16,16],I:[14,4,4,4,4,4,14],S:[15,16,16,14,1,1,30],O:[14,17,17,17,17,17,14],'.':[0,0,0,0,0,12,12],'/':[1,1,2,4,8,16,16],'-':[0,0,0,31,0,0,0],'+':[0,4,4,31,4,4,0],':':[0,12,12,0,12,12,0],' ':[0,0,0,0,0,0,0]};   /* the 5x7 figures of the 片门 app */
const ACC={lime:'#D4FF3E',amber:'#FFB000',red:'#FF3B30'},INK='#EDF0E6',site=(r,c)=>r%2==0&&c%2==0?[255,90,75]:r%2==1&&c%2==1?[91,140,255]:[70,217,136];
const mixc=(a,b,t)=>`rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*t))})`,dot=(c,x,y,r,f)=>{c.fillStyle=f;c.beginPath();c.arc(x,y,r,0,7);c.fill()};
/* figures out of photosites: raw red, green and blue while they change, one ink when they stand, read out from the left */
function figures(c,s,x,y,u,k=1,off=0,ink=[237,240,230]){s=String(s);[...s].forEach((g,i)=>{const G=GLY[g]||GLY[' '];for(let r=0;r<7;r++)for(let q=0;q<5;q++){const X=x+(i*6+q)*u+u/2,Y=y+r*u+u/2,own=clamp(k*1.6-(i*5+q+r)/(s.length*5+7)*.6,0,1);if(G[r]>>4-q&1)dot(c,X,Y,u*.43,mixc(site(r,i*6+q),ink,own));else if(off)dot(c,X,Y,u*.36,`rgba(237,240,230,${off})`)}})}
const figW=(s,u)=>(String(s).length*6-1)*u;
const around=(c,b,col,r=0)=>{c.fillStyle=col;c.beginPath();c.rect(0,0,W,H);c.roundRect(b[0],b[1]?b[1]:-30,b[2],b[3]+(b[1]?0:30),r);c.fill('evenodd')};
/* sheet film is told apart in the dark by the notches in its edge: every film here has its own */
const CODES=Array.from({length:1024},(_,i)=>[0,1,2,3,4].map(k=>i>>2*k&3)).filter(d=>d.filter(v=>v).length>1&&d[0]);
let hist=null;const meterRows=()=>{const s=small.getContext('2d',{willReadFrequently:true});s.filter='none';s.globalAlpha=1;s.drawImage(master,0,0,104,70);const d=s.getImageData(0,0,104,70).data,h=[0,1,2].map(()=>Array(72).fill(0));let top=0;for(let p=0;p<d.length;p+=4){for(let k=0;k<3;k++)h[k][71-Math.min(71,d[p+k]*72/256|0)]++;if(Math.max(d[p],d[p+1],d[p+2])>251)top++}return{h:h.map(a=>{const m=[...a].sort((x,y)=>y-x)[5]||1;return a.map(v=>Math.pow(Math.min(1,v/m),.7))}),burnt:top/(104*70)>.015}};
const EDGE={
 gate(c,b){around(c,b,'#0B0C0B',14);c.strokeStyle='#30352F';c.lineWidth=1.5;c.beginPath();c.roundRect(b[0]-1.5,b[1]?b[1]-1.5:-30,b[2]+3,b[3]+(b[1]?3:31.5),15);c.stroke();
  const x=b[0]+b[2]+1;c.fillStyle='#0B0C0B';CODES[now().f*5%CODES.length].forEach((k,i)=>{const y=b[1]+54+i*27;c.beginPath();if(k==1){c.moveTo(x,y-9);c.lineTo(x-11,y);c.lineTo(x,y+9)}if(k==2)c.arc(x,y,9.5,Math.PI/2,Math.PI*1.5);if(k==3)c.roundRect(x-10,y-8,14,16,2);c.fill()})},
 sites(c,b,t){around(c,b,'#080A09');const n=Math.min(12,b[0]/8|0),rows=Math.round(b[3]/8),m=hist||(hist=meterRows()),e=ev3(),mid=rows/2,read=S.anim=='shot'&&t<.4?t/.4*rows:-9;
  for(let i=0;i<rows;i++)for(let j=0;j<n;j++){const y=b[1]+4+i*8,L=b[0]-5-j*8,R=b[0]+b[2]+5+j*8,h=m.h[i%2==0&&j%2==0?0:i%2&&j%2?2:1][i*72/rows|0]*n>j+.35,burnt=m.burnt&&i<2&&j<4,v=Math.abs(e)>.1&&j<3&&(e>0?i<mid&&i>=mid-e*3*4:i>=mid&&i<mid-e*3*4),line=Math.abs(i-read)<1.5,z=j<2&&(i==mid-.5||Math.abs(i-mid+.5)<1),k=S.anim?clamp(t*1.7-i/rows*.7,0,1):1;
   dot(c,L,y,2.5,line?INK:burnt?'#FF3B30':h?mixc(site(i,j),[176,182,172],k):'#171B18');dot(c,R,y,2.5,line?INK:v?ACC[S.acc]:z?'#B0B6AC':'#171B18')}
  if(S.rec&&S.tc%2==0)for(let i=0;i<4;i++)for(let j=0;j<4;j++)dot(c,b[0]+b[2]+5+j*8,b[1]+4+i*8,3,'#FF3B30')},
 needle(c,b){around(c,b,'#0A0B0A');const y0=b[1]+36,y1=b[1]+b[3]-36,lg=Math.log2,Y=(v,a,z)=>y0+(y1-y0)*(v-a)/(z-a),X0=b[0],X1=b[0]+b[2];c.textBaseline='middle';
  const put=(L,x,al,at,cur)=>L.forEach(v=>{const on=Math.abs(at(v)-cur)<14;c.font='600 19px "Barlow Condensed"';c.textAlign=al;c.fillStyle=on?INK:'#8A918A';c.fillText(v,x,at(v)+1)}),tick=(x,y,w)=>{c.fillStyle='#8A918A';c.fillRect(x,y-1,w,2)};
  const ty=v=>Y(-lg(v),-lg(4000),-lg(15)),ay=v=>Y(2*lg(v),2*lg(1.4),2*lg(22)),tv=ty(TV[S.rec?2:S.tv]),av=ay(parseFloat(AV[S.av]));
  put([4000,2000,1000,500,250,125,60,30,15],X0-11,'right',ty,tv);put(['1.4','2','2.8','4','5.6','8','11','16','22'],X1+11,'left',ay,av);for(let i=0;i<=24;i++){const y=y0+(y1-y0)*i/24;tick(X0-(i%3?5:8),y,i%3?3:6);tick(X1+2,y,i%3?3:6)}
  c.fillStyle=ACC[S.acc];for(const[x,y,d]of[[X0,tv,1],[X1,av,-1]]){c.beginPath();c.moveTo(x,y);c.lineTo(x-d*10,y-8);c.lineTo(x-d*10,y+8);c.fill()}},
 proof(c,b,t){around(c,b,'#0A0B0A');const s=now(),L=proofs(s),n=Math.min(36,s.n);for(let k=0;k<36;k++){const x=k<18?b[0]-43:b[0]+b[2]+4,y=3+k%18*32+(b[1]?Math.max(0,b[1]-18):0),im=L[k];if(k<n&&im){const fresh=k==n-1&&S.anim=='shot';c.globalAlpha=fresh?clamp(t*1.2,0,1):1;c.drawImage(im,x,y);c.globalAlpha=1;if(k==n-1){c.strokeStyle=ACC[S.acc];c.lineWidth=2;c.strokeRect(x-1.5,y-1.5,42,29)}}else{c.strokeStyle='#262B27';c.lineWidth=1;c.strokeRect(x+.5,y+.5,38,25)}}},
 paper(c,b){around(c,b,'#D9D6CE');let q=now().n*97+now().f*13;const r=()=>rnd(q++),X0=b[0],Y0=b[1],X1=X0+b[2],Y1=Y0+b[3],P=[],go=(ax,ay,bx,by,nx,ny)=>{const n=Math.hypot(bx-ax,by-ay)/7|0;let w=6+3*r();for(let i=0;i<=n;i++){w=clamp(w+(r()-.5)*2.4,4,11);const j=r()<.03?4*r():0;P.push([ax+(bx-ax)*i/n+nx*(w+j),ay+(by-ay)*i/n+ny*(w+j)])}};
  go(X0,Y0?Y0:-20,X0,Y1,-1,0);go(X0,Y1,X1,Y1,0,1);go(X1,Y1,X1,Y0?Y0:-20,1,0);if(Y0)go(X1,Y0,X0,Y0,0,-1);else P.push([X1,-30],[X0,-30]);c.fillStyle='#131211';c.beginPath();P.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.closePath();c.rect(X0,Y0,b[2],b[3]);c.fill('evenodd')},
 lcd(c,b){around(c,b,'#0A0B0A')}};
/* run a drawing for as long as something in it still moves */
function play(el,fn,len){const c=el.getContext('2d'),t0=performance.now(),f=()=>{if(!el.isConnected)return;const t=len?Math.min(1,(performance.now()-t0)/len):1;c.clearRect(0,0,el.width,el.height);fn(c,t);if(t<1)requestAnimationFrame(f)};f()}
