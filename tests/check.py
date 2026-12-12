#!/usr/bin/env python3
"""Usage: check.py app.html — runs the <script id="sim"> block of the app in Node."""
import re, subprocess, sys, tempfile, os
html = open(sys.argv[1], encoding='utf-8').read()
m = re.search(r'<script id="sim">(.*?)</script>', html, re.S)
if not m: sys.exit('FAILED: no <script id="sim"> block (pre-v2 file?)')
test = r'''
let bad=false;
for(const N of [16,40,80,105]){
 const h=[];for(let z=0;z<N;z++)for(let x=0;x<N;x++){const a=-2+x*4/(N-1),b=-2+z*4/(N-1);h.push(a,.35*(a*a+b*b),b)}
 const H=new Float32Array(h),o=H.slice(),s=MotionSim.create(H),p={mode:'flock',cohesion:65,speed:55,chaos:35,burst:60,auto:true,interval:1,disperse:6};
 let c=0,prev=0,i=0,worst=0,t=process.hrtime.bigint();
 while(c<3&&i<6000){MotionSim.step(s,p);i++;if(prev===4&&s.state===0){c++;for(let k=0;k<H.length;k++)worst=Math.max(worst,Math.abs(s.pos[k]-o[k]))}prev=s.state}
 const ms=Number(process.hrtime.bigint()-t)/1e6/i,ok=c===3&&worst===0&&H.every((v,k)=>v===o[k]);
 if(!ok)bad=true;
 console.log(ok?'PASSED':'FAILED','particles',s.n,'cycles',c,'maxError',worst,'ms/step',ms.toFixed(2));
}
if(MotionSim.poke){
 const h=[];for(let z=0;z<40;z++)for(let x=0;x<40;x++)h.push(x/10-2,0,z/10-2);
 for(const m of ['repel','attract','swirl']){const s=MotionSim.create(new Float32Array(h)),ray={o:[0,5,0],d:[0,-1,0]};
  for(let i=0;i<90;i++)MotionSim.poke(s,ray,m,.7,9);const moved=s.off.some(v=>v);
  for(let i=0;i<900;i++)MotionSim.poke(s,null,m,.7,9);
  const ok=moved&&s.off.every(v=>v===0)&&s.pos.every((v,k)=>v===s.home[k]);if(!ok)bad=true;console.log(ok?'PASSED':'FAILED','poke',m);}
}
process.exit(bad?1:0);
'''
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, 't.js'); open(f, 'w', encoding='utf-8').write(m.group(1) + test)
    sys.exit(subprocess.call(['node', f]))
