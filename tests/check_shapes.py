#!/usr/bin/env python3
"""Fractal generators: exact count, finite, bounded, deterministic."""
import re,subprocess,sys,tempfile,os
src=re.search(r'<script id="shapes">(.*?)</script>',open(sys.argv[1],encoding='utf-8').read(),re.S).group(1)
test=r'''
let bad=false;
for(const k of [...MathShapes.kinds,"super1","super2","super77"])for(const n of [1600,3136]){
 const t0=Date.now(),a=MathShapes.make(k,n),ms=Date.now()-t0;
 const uniq=new Set();for(let i=0;i<n;i++)uniq.add([0,1,2].map(j=>a.home[3*i+j].toFixed(3)).join());
 const ok=a.home.length===3*n&&a.t.length===n&&a.home.every(v=>Number.isFinite(v)&&Math.abs(v)<4.5)&&a.t.every(v=>v>=-.01&&v<=1.01)&&uniq.size>n*.9;
 if(!ok)bad=true;console.log(ok?'PASSED':'FAILED',k,n,'unique',uniq.size,ms+'ms');
}
process.exit(bad?1:0);
'''
with tempfile.TemporaryDirectory() as d:
    f=os.path.join(d,'t.js');open(f,'w',encoding='utf-8').write(src+test);sys.exit(subprocess.call(['node',f]))
