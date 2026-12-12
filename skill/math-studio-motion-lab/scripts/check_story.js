/* every scene returns exactly n finite cubes */
const fs=require('fs'),h=fs.readFileSync(process.argv[2]||__dirname+'/../assets/math-studio-voxel-v8.html','utf8');
const Story=new Function(h.match(/<script id="story">([\s\S]*?)<\/script>/)[1].replace(/if\(typeof module.*$/m,'')+';return Story;')();
let bad=0;const names=Object.keys(Story.SCENES);
for(const n of [1600,3136])for(const s of names)for(const seed of s==='dream'?[1,2,3,4,5,6]:[1]){
 const c=Story.compose(s,n,seed);let ok=c.x.length===n;for(let i=0;i<n;i++)if(![c.x[i],c.y[i],c.z[i],c.r[i],c.s[i]].every(Number.isFinite)||!(c.s[i]>0))ok=false;
 if(!ok){bad++;console.log('FAILED',s,n,seed);}}
for(const b of Story.BEATS)if(!Story.SCENES[b.s]||!b.say.length){bad++;console.log('FAILED beat',b.s);}
console.log(bad?'FAILED':'PASSED',names.length,'scenes,',Story.BEATS.length,'beats');process.exit(bad?1:0);
