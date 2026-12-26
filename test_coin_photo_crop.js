// The coin is located in a large photo so it is sent at full resolution.
const fs=require('fs'),assert=require('node:assert/strict');
const s=fs.readFileSync('coin-photo.js','utf8');
const detect=eval('('+s.slice(s.indexOf('function detectCoinCircle'),s.indexOf('(() => {'))+')');
const W=180,H=240;
const image=f=>{const g=new Float32Array(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++)g[y*W+x]=f(x,y);return g};
// Small bimetallic coin (outer ring + inner core): the OUTER edge must win.
for(const [cx,cy,r] of [[92,88,20],[60,150,30],[90,120,75]]){
  const c=detect(image((x,y)=>{const d=Math.hypot(x-cx,y-cy);return d<r*0.7?90:d<r?130:190}),W,H);
  assert.ok(c,`coin r=${r} not found`);
  assert.ok(Math.hypot(c.x-cx,c.y-cy)<=3&&Math.abs(c.r-r)<=3,JSON.stringify(c));
}
// Nothing round: the whole photo is sent, never a random piece of it.
assert.equal(detect(image(()=>180),W,H),null);
assert.equal(detect(image((x,y)=>x>40&&x<140&&y>60&&y<190?80:200),W,H),null);
assert.equal(detect(image(x=>x+20),W,H),null);
console.log('coin photo crop: OK');
