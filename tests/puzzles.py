#!/usr/bin/env python3
"""Phone-sized puzzle flow (software GL). usage: puzzles.py [outdir]"""
import sys,os,threading,functools,http.server
from playwright.sync_api import sync_playwright
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/shots';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name)
with sync_playwright() as p:
    for eng,args in (('chromium',['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']),('webkit',[])):
        exe=os.environ.get('CHROME') if eng=='chromium' else None
        try:b=getattr(p,eng).launch(args=args,executable_path=exe)
        except Exception as e:print('BLOCKED',eng,str(e).splitlines()[0]);continue
        pg=b.new_context(viewport={'width':390,'height':700},device_scale_factor=2,has_touch=True).new_page();errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html#s=0');pg.wait_for_timeout(2500)
        if not pg.evaluate('!!window.__studio'):print('BLOCKED',eng,'app start',errs);b.close();continue
        def settle():pg.wait_for_function('__studio.sim.state===0',timeout=120000);pg.wait_for_timeout(1500)
        pg.tap('#btnPuzzle');check(pg.is_visible('#pmenu') and pg.locator('#plist button').nth(1).is_disabled(),f'{eng} second puzzle starts locked')
        pg.locator('#plist button').nth(0).tap();settle();pg.screenshot(path=f'{out}/{eng}-cascade-start.png')
        # solve by real taps: put band s into slot s
        k=pg.evaluate('__studio.puzzle.now.order.length')
        def slot_y(s):
            return pg.evaluate("""s=>{const r=document.getElementById('c').getBoundingClientRect(),d=__studio.puzzle.now.dist,n=__studio.puzzle.now.order.length;
              const y=1.7-(s+.5)*3.4/n;return r.top+r.height*(.5-y/(2*d*Math.tan(50*Math.PI/360)))}""",s)
        for s in range(k):
            o=pg.evaluate('__studio.puzzle.now.order')
            if o[s]!=s:
                pg.touchscreen.tap(195,slot_y(s));pg.wait_for_timeout(300);pg.touchscreen.tap(195,slot_y(o.index(s)));pg.wait_for_timeout(300)
        check(pg.evaluate('__studio.puzzle.now.solved'),f'{eng} cascade solved by tapping')
        check(pg.evaluate("__studio.puzzle.now.id==='cascade'"),f'{eng} solving tap does not skip ahead')
        pg.wait_for_selector('#next',state='visible',timeout=10000);check(True,f'{eng} next puzzle offered');settle();pg.screenshot(path=f'{out}/{eng}-cascade-solved.png')
        pg.tap('#btnBoom');pg.wait_for_timeout(1800);check(pg.evaluate('__studio.sim.state!==0'),f'{eng} solved scene is a playground')
        pg.tap('#next');settle();check(pg.evaluate("__studio.puzzle.now.id==='angle'&&!__studio.puzzle.now.solved"),f'{eng} angle puzzle unlocked')
        pg.screenshot(path=f'{out}/{eng}-angle-start.png')
        # drag to the hidden view
        y,pt,ty,tp=pg.evaluate("(()=>{const t=__studio.puzzle.now.target;return [t.yaw-.9,t.pitch+.225,t.yaw,t.pitch]})()")
        pg.mouse.move(250,400);pg.mouse.down();pg.mouse.move(250-(ty-y)/.006,400+(tp-pt)/.006,steps=12);pg.mouse.up()
        check(pg.evaluate('__studio.puzzle.now.solved'),f'{eng} angle solved by dragging');settle();pg.screenshot(path=f'{out}/{eng}-angle-solved.png')
        pg.tap('#btnShape');check(pg.evaluate('!__studio.puzzle.now'),f'{eng} next shape leaves the puzzle')
        check(pg.evaluate('__studio.puzzle.solved===2'),f'{eng} progress kept');check(not errs,f'{eng} no page errors {errs}');b.close()
sys.exit(1 if fail else 0)
