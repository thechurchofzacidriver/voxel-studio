#!/usr/bin/env python3
"""Play the story like a person: tap, hold, mash, resume, replay; the Story and the Game stay apart. usage: story_flow.py [outdir]"""
import sys,os,threading,functools,http.server
from playwright.sync_api import sync_playwright
import re
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/shots';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name,flush=True)
game=open(os.path.join(root,'index.html'),encoding='utf-8').read();story=open(os.path.join(root,'story.html'),encoding='utf-8').read()
check(not re.search(r'id="(story|tale)"|voxel-story|\bStory\.|\bTL\.',game),'Game carries no story code or storage')
check(set(re.findall(r"localStorage\.\w+\('([^']+)'",story))=={'voxel-story'},'Story uses only its own storage key')
check(not re.search(r'id="(shapes|sim)"|MathShapes|MotionSim|stage-loader',story),'Story carries no Game runtime')
for name in ('index','story','studio','dance','coral-studio'):
    src=open(os.path.join(root,name+'.html'),encoding='utf-8').read()
    links=re.findall(r'''(?:href=|location\.href=|window\.open\()["'](?:\./)?((?:index|story|studio|dance|coral-studio)\.html)''',src)
    check(not links,f'{name}.html links to no other product {links}')
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h in ((390,760),(844,390)):
        pg=b.new_context(viewport={'width':w,'height':h},has_touch=True).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));seen=[]
        pg.on('request',lambda r:'127.0.0.1' in r.url and seen.append(r.url.rsplit(f'{srv.server_port}/',1)[-1]))
        pg.add_init_script("navigator.serviceWorker&&(navigator.serviceWorker.register=()=>Promise.resolve())")
        pg.goto(f'http://127.0.0.1:{srv.server_port}/story.html');pg.wait_for_timeout(2000)
        S='__studio.story'
        check(pg.evaluate(S+'.i')==0,f'{w}x{h} first visit starts the story')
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
        check(not any(u.startswith(('index.html','game/','studio.html','dance.html')) for u in seen),f'{w}x{h} Story loads nothing from other products {seen}')
        pg.evaluate('__studio.goBeat(3)');pg.reload();pg.wait_for_timeout(1500)
        check(pg.evaluate(S+'.i')==3,f'{w}x{h} reload resumes where the reader left')
        pg.tap('#btnMute');check(not pg.evaluate('__studio.sound.on'),f'{w}x{h} sound can be turned off')
        pg.evaluate("localStorage.setItem('voxel-story','done')");pg.reload();pg.wait_for_function('!!window.__studio&&!!__studio.story')
        check(pg.evaluate(S+'.i')==0,f'{w}x{h} a finished story starts again from the beginning')
        pg.evaluate("localStorage.removeItem('voxel-story')");pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html');pg.wait_for_timeout(1500)
        check(pg.evaluate("__studio.game.on&&localStorage.getItem('voxel-story')===null"),f'{w}x{h} Game opens straight into play')
        check(not errs,f'{w}x{h} no page errors {errs[:3]}')
    b.close()
srv.shutdown();sys.exit(1 if fail else 0)
