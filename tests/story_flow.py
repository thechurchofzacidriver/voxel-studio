#!/usr/bin/env python3
"""Play the story like a person: tap, hold, mash, skip, replay, idle peek. usage: story_flow.py [outdir]"""
import sys,os,threading,functools,http.server
from playwright.sync_api import sync_playwright
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/shots';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name,flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h in ((390,760),(844,390)):
        pg=b.new_context(viewport={'width':w,'height':h},has_touch=True).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html');pg.wait_for_timeout(2000)
        S='__studio.story'
        check(pg.evaluate(S+'.on'),f'{w}x{h} first visit opens the story')
        pg.wait_for_function(S+'.t>1.3',timeout=30000);pg.mouse.click(w/2,h*.45)
        check(pg.evaluate(S+'.i')==1,'tap advances')
        if w<500:
            pg.evaluate('__studio.goBeat(4)');pg.mouse.move(w/2,h*.45);pg.mouse.down();pg.wait_for_function(S+'.i===5',timeout=60000);pg.mouse.up();check(True,'hold advances')
            pg.evaluate('__studio.goBeat(10)')
            for k in range(6): pg.mouse.click(w/2,h*.45);pg.wait_for_timeout(250)
            check(pg.evaluate(S+'.i')==11,'six knocks break the cage')
            pg.evaluate('__studio.goBeat(2)');pg.wait_for_function(S+'.nudge>0',timeout=60000);check(True,'idle player gets a signal: '+pg.evaluate(S+'.shown'))
            pg.evaluate('__studio.goBeat(17)');pg.wait_for_function(S+'.t>1.3',timeout=30000);pg.mouse.click(w/2,h*.45)
            check(pg.evaluate(S+'.dream')==1,'ending opens endless dreams')
            for k in range(3):
                pg.wait_for_function(S+'.age>3.5',timeout=60000);pg.screenshot(path=f'{out}/dream{k}.png');pg.mouse.click(w/2,h*.45)
            check(pg.evaluate(S+'.dream')>=4,'new pictures keep coming')
        else:
            pg.evaluate('__studio.goBeat(5)');pg.wait_for_function(S+'.age>8',timeout=90000);pg.screenshot(path=f'{out}/landscape.png')
        pg.tap('#btnSkip');pg.wait_for_timeout(500);check(not pg.evaluate(S+'.on') and pg.is_visible('#playbar'),'skip to free play')
        if w<500:
            pg.wait_for_function('__studio.sim.state===0',timeout=120000);pg.evaluate(S+'.freeIdle=24.5');pg.wait_for_function(S+'.on&&'+S+'.peek',timeout=30000)
            pg.wait_for_function(S+'.age>3.5',timeout=60000);pg.screenshot(path=f'{out}/peek.png');pg.mouse.click(w/2,h*.45);check(not pg.evaluate(S+'.on'),'idle peek appears and leaves on touch')
            pg.tap('#btnList');pg.tap('#btnTale');check(pg.evaluate(S+'.on&&'+S+'.i===0'),'story can be replayed');pg.tap('#btnSkip')
            pg.reload();pg.wait_for_timeout(1500);check(not pg.evaluate(S+'.on'),'finished story does not reopen')
        check(not errs,f'{w}x{h} no page errors {errs[:3]}')
    b.close()
srv.shutdown();sys.exit(1 if fail else 0)
