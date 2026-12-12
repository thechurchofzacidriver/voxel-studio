#!/usr/bin/env python3
"""Dancer checks: every style's poses, page runs, sound, screenshots. usage: dance.py [outdir]"""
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
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    pg=b.new_context(viewport={'width':390,'height':760},has_touch=True).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type in('error','warning') and 'Failed to load' not in m.text and 'ReadPixels' not in m.text and errs.append(m.text))
    pg.goto(f'http://127.0.0.1:{srv.server_port}/dance.html');pg.wait_for_timeout(2500)
    print('cubes',pg.evaluate('__dance.n'))
    r=pg.evaluate("""(()=>{const m=new Float32Array(192),bad=[];for(const g of Dance.genres)for(let t=0;t<64;t+=.05){Dance.matrices(Dance.pose(g,t),Model.BONES,m);
      let ok=m.subarray(0,176).every(Number.isFinite),low=1e9;for(const [bn,x,z] of [[8,-.3,-.2],[8,-.3,.4],[10,.3,-.2],[10,.3,.4]])low=Math.min(low,m[bn*16+1]*x+m[bn*16+9]*z+m[bn*16+13]);
      if(!ok||low<-1e-4||low>.25){bad.push([g,t,low]);break;}}return {n:Dance.genres.length,bad}})()""")
    check(r['n']==8 and not r['bad'],f"8 styles, poses finite, feet on the floor {r['bad'][:2]}")
    pg.tap('#go');pg.wait_for_timeout(800)
    for g in [x['id'] for x in pg.evaluate('__dance.G')]:
        pg.evaluate(f"__dance.setGenre('{g}')");pg.wait_for_timeout(1400)
        v=max(pg.evaluate('__dance.rms()') for _ in range(8) if not pg.wait_for_timeout(120))
        check(v>2,f'{g}: sound plays (rms {v:.1f})')
        pg.evaluate("document.getElementById('toast').classList.remove('on')")
        pg.evaluate('__dance.view(0.25,1)');pg.evaluate('__dance.freeze({beat:9.3,text:0})');pg.wait_for_timeout(1400);pg.screenshot(path=f'{out}/{g}.png');pg.evaluate('__dance.freeze(null)')
    pg.evaluate("__dance.setGenre('house')");pg.evaluate('__dance.view(0,.36)');pg.evaluate("__dance.freeze({beat:0.02,text:0})");pg.wait_for_timeout(1500);pg.screenshot(path=f'{out}/close.png')
    for n,y in (('front',0),('back',3.14)):
        pg.evaluate(f'__dance.view({y},.8)');pg.wait_for_timeout(1300);pg.screenshot(path=f'{out}/{n}.png')
    pg.evaluate('__dance.view(0,1)');pg.evaluate("__dance.freeze({beat:0.02,text:1})");pg.wait_for_timeout(1300);pg.screenshot(path=f'{out}/text.png')
    check(pg.evaluate('__dance.gl.getError()')==0,'no GL error')
    a=pg.evaluate("""(()=>{const sr=22050,d=new Float32Array(sr*20),L=sr*60/126;for(let k=0;k*L+400<d.length;k++){const s=Math.floor(k*L+sr*.1);for(let i=0;i<400&&s+i<d.length;i++)d[s+i]=Math.sin(i*.3)*(1-i/400);}
      return __dance.analyse({sampleRate:sr,getChannelData:()=>d})})()""")
    check(abs(a['bpm']-126)<2,f"own-track tempo estimate: {a['bpm']:.1f}")
    pg.evaluate('__dance.freeze(null)');pg.tap('#dj');pg.tap('#cam');pg.tap('#calm');pg.tap('#calm');pg.tap('#hide');check(not pg.is_visible('#dock'),'UI hides');pg.mouse.click(195,300);check(pg.is_visible('#dock'),'tap brings UI back')
    pg.tap('#clip');pg.wait_for_function("document.getElementById('clip').textContent.includes('✓')",timeout=90000);check(True,'clip recorded')
    for w,h in ((360,640),(844,390)):
        pg.set_viewport_size({'width':w,'height':h});pg.wait_for_timeout(1500);pg.screenshot(path=f'{out}/{w}x{h}.png')
        box=pg.evaluate("(()=>{const r=document.getElementById('tools').getBoundingClientRect();return [r.left,r.right,r.bottom]})()");check(box[0]>=-1 and box[1]<=w+1 and box[2]<=h+1,f'{w}x{h} tools fit {box}')
    check(not errs,f'no page errors {errs[:4]}');b.close()
srv.shutdown();sys.exit(1 if fail else 0)
