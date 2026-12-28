/* QR code, byte mode, level L, versions 1 to 5 (one block, up to 106 bytes), fixed mask: small enough to be written again in C for the camera. */
function qr(text){const D=[...new TextEncoder().encode(text)],CAP=[19,34,55,80,108],EC=[7,10,15,20,26];let v=0;while(D.length+2>CAP[v])v++;const cap=CAP[v],ec=EC[v],n=21+4*v;
 const bits=[];const put=(x,l)=>{for(let i=l-1;i>=0;i--)bits.push(x>>i&1)};put(4,4);put(D.length,8);D.forEach(b=>put(b,8));put(0,Math.min(4,cap*8-bits.length));while(bits.length%8)bits.push(0);
 const data=[];for(let i=0;i<bits.length;i+=8)data.push(parseInt(bits.slice(i,i+8).join(''),2));for(let p=0;data.length<cap;p++)data.push(p%2?17:236);
 const E=[],L=[];for(let i=0,x=1;i<255;i++){E[i]=x;L[x]=i;x<<=1;if(x>255)x^=285}const mul=(a,b)=>a&&b?E[(L[a]+L[b])%255]:0;let g=[1];for(let i=0;i<ec;i++){const h=[...g,0];g.forEach((c,j)=>h[j+1]^=mul(c,E[i]));g=h}
 const r=[...data,...Array(ec).fill(0)];for(let i=0;i<cap;i++){const c=r[i];if(c)g.forEach((q,j)=>r[i+j]^=mul(q,c))}const all=[...data,...r.slice(cap)],M=Array.from({length:n},()=>Array(n).fill(null));
 const eye=(y,x)=>{for(let a=-1;a<8;a++)for(let b=-1;b<8;b++)if(M[y+a]&&x+b>=0&&x+b<n)M[y+a][x+b]=a>=0&&a<7&&b>=0&&b<7&&(a%6==0||b%6==0||a>1&&a<5&&b>1&&b<5)?1:0};eye(0,0);eye(0,n-7);eye(n-7,0);
 if(v){const c=n-7;for(let a=-2;a<3;a++)for(let b=-2;b<3;b++)M[c+a][c+b]=Math.max(Math.abs(a),Math.abs(b))!=1?1:0}
 for(let i=8;i<n-8;i++)M[6][i]=M[i][6]=i%2?0:1;const mask=0;let f=(1<<3|mask)<<10;for(let i=14;i>9;i--)if(f>>i&1)f^=0x537<<i-10;f=((1<<3|mask)<<10|f)^0x5412;
 for(let i=0;i<15;i++){const b=f>>i&1;if(i<6)M[i][8]=b;else if(i<8)M[i+1][8]=b;else M[n-15+i][8]=b;if(i<8)M[8][n-1-i]=b;else if(i<9)M[8][7]=b;else M[8][14-i]=b}M[n-8][8]=1;
 let k=0;for(let c=n-1,up=1;c>0;c-=2,up^=1){if(c==6)c--;for(let i=0;i<n;i++){const y=up?n-1-i:i;for(const x of[c,c-1])if(M[y][x]===null){const b=k<all.length*8?all[k>>3]>>7-k%8&1:0;k++;M[y][x]=b^((y+x)%2==0?1:0)}}}return M}
