// Pure puzzle rules. usage: node tests/check_puzzles.js
const fs=require('fs'),path=require('path'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const m={exports:{}};new Function('module',html.match(/<script id="puzzles">([\s\S]*?)<\/script>/)[1])(m);const P=m.exports,n=2704;
for(const L of P.LEVELS){const o=P.startOrder(L.bands);assert(!P.solvedOrder(o));assert.deepStrictEqual([...o].sort((a,b)=>a-b),[...Array(L.bands).keys()]);
 assert(L.off>L.tol*3,'start must be far from the answer');
 const g=P.cascade(n,o,-1);assert.strictEqual(g.home.length,3*n);assert(g.home.every(Number.isFinite));}
/* from the target eye every scattered cube projects onto its flat position */
const yaw=.55,pitch=.2,D=7,a=P.angle(n,yaw,pitch,D,false),f=P.angle(n,yaw,pitch,D,true);
const eye=[D*Math.cos(pitch)*Math.sin(yaw),D*Math.sin(pitch),D*Math.cos(pitch)*Math.cos(yaw)];
for(let i=0;i<n;i++){const u=[0,1,2].map(k=>a.home[3*i+k]-eye[k]),v=[0,1,2].map(k=>f.home[3*i+k]-eye[k]),d=(u[0]*v[0]+u[1]*v[1]+u[2]*v[2])/Math.hypot(...u)/Math.hypot(...v);assert(d>1-1e-6,'cube '+i);}
assert(P.aimError(yaw+2*Math.PI,pitch,{yaw,pitch})<1e-9);
console.log('PASSED puzzle rules');
