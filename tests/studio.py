#!/usr/bin/env python3
"""Studio and Game are separate products: neither loads the other. usage: studio.py [outdir]"""
import sys,os,re,threading,functools,http.server
from playwright.sync_api import sync_playwright
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/shots';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{srv.server_port}/';fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name)
read=lambda f:open(os.path.join(root,f),encoding='utf-8').read()
game,studio=read('index.html'),read('studio.html')
check(not re.search(r'id="(panel|surfType|spiroType|btnExport|btnGeometryExport)"',game),'Game page has no editor controls')
check(not re.search(r'voxel-(theme|found|story|lowq)|localStorage|id="(story|shapes)"|stage-loader',studio),'Studio shares no storage, story, shape list or game loader')
with sync_playwright() as p:
    for eng,args in (('chromium',['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']),('webkit',[])):
        try:b=getattr(p,eng).launch(args=args)
        except Exception as e:print('BLOCKED',eng,str(e).splitlines()[0]);continue
        for w,h,touch in ((1280,800,False),(390,844,True)):
            c=b.new_context(viewport={'width':w,'height':h},has_touch=touch);pg=c.new_page();errs=[];seen=[]
            pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
            pg.on('request',lambda r:r.url.startswith(base) and seen.append(r.url[len(base):]))
            pg.add_init_script("navigator.serviceWorker&&(navigator.serviceWorker.register=()=>Promise.resolve())")
            pg.goto(base+'studio.html');pg.wait_for_timeout(2000)
            if not pg.evaluate('!!window.__studio'):
                print('BLOCKED',eng,'WebGL2 / app start',errs);c.close();break
            tag=f'{eng} {w}x{h}'
            def formed():pg.wait_for_function('__studio.sim.state===0',timeout=90000)
            def panel():
                if touch:pg.tap('#panelToggle');pg.wait_for_timeout(500)
            check(pg.evaluate('__studio.sim.n')==1600,f'{tag} surface editor starts')
            panel()
            pg.select_option('#surfType','3');pg.locator('#grid').fill('24');pg.wait_for_timeout(800)
            check(pg.evaluate('__studio.sim.n')==576,f'{tag} surface parameters rebuild the shape')
            pg.locator('#speed').fill('80');check(pg.evaluate('__studio.motion.speed')==80,f'{tag} motion controls reach the simulation')
            pg.locator('#btnBurst').click();pg.wait_for_function('__studio.sim.state!==0',timeout=30000)
            pg.wait_for_timeout(1200);pg.screenshot(path=f'{out}/{eng}-{w}-burst.png')
            pg.locator('#btnReform').click();formed()
            check(pg.evaluate('__studio.sim.pos.every(Number.isFinite)'),f'{tag} burst and rebuild, finite')
            pg.locator('[data-tab=spiro]').click();pg.wait_for_timeout(1500)
            check(pg.evaluate('__studio.sim.n')==7280 and 'رز' in pg.inner_text('#hudName'),f'{tag} parametric tab')
            pg.screenshot(path=f'{out}/{eng}-{w}-spiro.png')
            if touch:pg.tap('#panelToggle');pg.wait_for_timeout(500)
            for button,suffix in (('#btnExport','.png'),('#btnGeometryExport','.stage-package.json')):
                with pg.expect_download(timeout=30000) as d:pg.locator(button).click()
                check(d.value.suggested_filename.endswith(suffix) and os.path.getsize(d.value.path())>10000,f'{tag} export {suffix}')
            check(not any(u.startswith(('index.html','story.html','game/','dance.html')) for u in seen),f'{tag} Studio loads nothing from other products {seen}')
            seen.clear();pg.goto(base+'index.html#s=0');pg.wait_for_timeout(2500)
            check(pg.evaluate('__studio.game.on') and not any(u.startswith(('studio.html','story.html','coral-studio.html')) for u in seen),f'{tag} Game starts without the Studio')
            check(not errs,f'{tag} no console errors {errs[:3]}');c.close()
        b.close()
srv.shutdown();sys.exit(1 if fail else 0)
