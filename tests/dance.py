#!/usr/bin/env python3
"""Dancer checks: poses finite and on the floor, page runs, screenshots. usage: dance.py [outdir]"""
import sys,os,threading,functools,http.server
from playwright.sync_api import sync_playwright
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/dance';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name,flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=b.new_context(viewport={'width':390,'height':760},has_touch=True).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{srv.server_port}/dance.html');pg.wait_for_timeout(1500)
    print('cubes',pg.evaluate('__dance.n'))
    check(pg.evaluate("""(()=>{const m=new Float32Array(192);for(const g of ['house','techno'])for(let t=0;t<96;t+=.05){Dance.matrices(Dance.pose(g,t),Model.BONES,m);
      if(!m.subarray(0,176).every(Number.isFinite))return false;
      let low=1e9;for(const [bn,x,z] of [[8,-.3,-.2],[8,-.3,.4],[10,.3,-.2],[10,.3,.4]]){const y=m[bn*16+1]*x+m[bn*16+9]*z+m[bn*16+13];low=Math.min(low,y);}
      if(low<-1e-4||low>.2)return false;}return true})()"""),'every pose finite, lowest sole on or just above the floor')
    pg.tap('#go');pg.wait_for_timeout(800)
    for name,o,view in (('front',{'beat':0.02,'text':0},0),('side',{'beat':0.02,'text':0},1.57),('back',{'beat':0.02,'text':0},3.14),('text',{'beat':0.02,'text':1},0),('h1',{'beat':1.5},.3),('h2',{'beat':9.25},-.3),('h3',{'beat':17.5},0),('t1',{'beat':0.5},.3),('t2',{'beat':8.05},-.2),('t3',{'beat':17.25},.2),('boom',{'beat':3,'boom':.6},0)):
        if name=='t1':pg.evaluate("__dance.setGenre('techno')")
        pg.evaluate(f'__dance.view({view},1)');pg.evaluate('o=>__dance.freeze(o)',o);pg.wait_for_timeout(1300);pg.screenshot(path=f'{out}/{name}.png')
    pg.evaluate('__dance.view(0,.42)');pg.evaluate("__dance.freeze({beat:0.02,text:0})");pg.wait_for_timeout(1300);pg.screenshot(path=f'{out}/close.png')
    a=pg.evaluate("""(()=>{const sr=22050,d=new Float32Array(sr*20),L=sr*60/126;for(let k=0;k*L+400<d.length;k++){const s=Math.floor(k*L+sr*.1);for(let i=0;i<400&&s+i<d.length;i++)d[s+i]=Math.sin(i*.3)*(1-i/400);}
      return __dance.analyse({sampleRate:sr,getChannelData:()=>d})})()""")
    check(abs(a['bpm']-126)<2,f"own-track tempo estimate on a 126 BPM click: {a['bpm']:.1f}")
    pg.evaluate('__dance.freeze(null)');pg.tap('#clip');pg.wait_for_function("document.getElementById('clip').textContent.includes('✓')",timeout=60000);check(True,'clip recorded')
    check(not errs,f'no page errors {errs[:3]}');b.close()
srv.shutdown();sys.exit(1 if fail else 0)
