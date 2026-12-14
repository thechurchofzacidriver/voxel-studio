#!/usr/bin/env python3
"""Phone-sized smoke test (software GL: says nothing about real frame rate). usage: browser.py [outdir]"""
import sys,os,json,shutil,threading,functools,http.server
from playwright.sync_api import sync_playwright
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));out=sys.argv[1] if len(sys.argv)>1 else '/tmp/shots';os.makedirs(out,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/index.html#s=0';fail=0
def check(ok,name):
    global fail;fail+=not ok;print('PASSED' if ok else 'FAILED',name)
with sync_playwright() as p:
    for eng,args in (('chromium',['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']),('webkit',[])):
        try:b=getattr(p,eng).launch(args=args)
        except Exception as e:print('BLOCKED',eng,str(e).splitlines()[0]);continue
        for w,h in ((390,844),(360,640),(844,390)):
            c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,has_touch=True);pg=c.new_page();errs=[]
            pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
            pg.goto(url);pg.wait_for_timeout(2500)
            if not pg.evaluate('!!window.__studio'):
                print('BLOCKED',eng,'WebGL2 / app start',errs);c.close();break
            check(pg.evaluate('__studio.game.on'),f'{eng} {w}x{h} starts in play mode')
            box=pg.evaluate("(()=>{const r=document.getElementById('playbar').getBoundingClientRect();return [r.left,r.right,r.bottom]})()")
            check(box[0]>=0 and box[1]<=w and box[2]<=h,f'{eng} {w}x{h} playbar fits {box}')
            check(pg.evaluate("!document.querySelector('#themes,#btnMood,#bursts')"),f'{eng} {w}x{h} no design pickers for the player')
            pg.tap('#btnList');check(pg.is_visible('#sheet'),f'{eng} {w}x{h} sheet opens')
            check(pg.is_visible('#btnShare') and pg.locator('#stabs button').count()==4,f'{eng} {w}x{h} menu tabs and actions')
            if w==390:
                check(pg.evaluate("(()=>{const s=__studio,seen=new Set([s.game.shape]),total=s.shapes.filter(Boolean).length;for(let i=1;i<total;i++){s.morph();seen.add(s.game.shape);}const ok=seen.size===total&&!seen.has(1);s.morph(0);return ok})()"),f'{eng} next shape visits every shape once')
            if w==390:
                pg.screenshot(path=f'{out}/{eng}-sheet.png');pg.tap('#btnList')
                for i in (2,4,6,8):
                    pg.evaluate(f'__studio.morph({i})')
                    pg.wait_for_function("__studio.sim.state===0",timeout=90000);pg.wait_for_timeout(1500)
                    pg.screenshot(path=f'{out}/{eng}-shape{i}.png')
                    check(pg.evaluate("__studio.sim.pos.every(Number.isFinite)"),f'{eng} shape {i} formed, finite')
                # Recording is optional across browser engines. Skip only when the
                # required browser APIs/codecs are genuinely unavailable; if the
                # browser advertises support, a recording failure remains a failure.
                recording=pg.evaluate("""() => {
                    const apis=typeof window.MediaRecorder==='function' &&
                        typeof HTMLCanvasElement.prototype.captureStream==='function';
                    const codecs=apis ? ['video/mp4','video/webm;codecs=vp9,opus','video/webm']
                        .filter(t=>MediaRecorder.isTypeSupported(t)) : [];
                    return {apis,codecs};
                }""")
                if not recording['apis'] or not recording['codecs']:
                    print('SKIPPED',eng,'clip recording unsupported',recording)
                else:
                    pg.tap('#btnList');pg.tap('#btnClip')
                    pg.wait_for_function("document.getElementById('btnClip').textContent.includes('✓')",timeout=20000)
                    with pg.expect_download(timeout=30000) as dl:
                        pg.evaluate("Object.defineProperty(navigator,'canShare',{value:undefined,configurable:true})")
                        pg.tap('#btnClip')
                    check(os.path.getsize(dl.value.path())>10000,f'{eng} clip recorded ({dl.value.suggested_filename})')
                if not pg.is_visible('#btnShare'):
                    pg.tap('#btnList')  # clip recording closes the shape sheet
                with pg.expect_download(timeout=30000) as dl: pg.tap('#btnShare')
                check(os.path.getsize(dl.value.path())>10000,f'{eng} picture export')
                pg.goto(url.split('index.html')[0]+'studio.html');pg.wait_for_function('!!window.__studio&&!!__studio.sim');pg.wait_for_timeout(800)
                pg.screenshot(path=f'{out}/{eng}-studio.png')
                check(pg.evaluate('__studio.sim.n')==1600,f'{eng} Studio opens as its own page')
                # Exercise the real Studio → JSON download path, then validate the
                # downloaded artifact rather than only testing a synthetic fixture.
                for sel,value in (('#dPalette','forest'),('#dMood','3'),('#dBurst','heart')): pg.select_option(sel,value)
                if pg.locator('#btnGeometryExport').count():
                    with pg.expect_download(timeout=30000) as geometry_download:
                        pg.tap('#btnGeometryExport')
                    geometry_path=geometry_download.value.path()
                    try:
                        with open(geometry_path,encoding='utf-8') as geometry_file:
                            bundle=json.load(geometry_file)
                        files=bundle.get('files',{})
                        stage=files.get('stage.json',{})
                        geometry_ref=stage.get('geometry',{})
                        geometry_path_in_bundle=geometry_ref.get('asset')
                        geometry=files.get(geometry_path_in_bundle,{})
                        manifest=bundle.get('manifest',{}).get('files',[])
                        entries={entry.get('path'):entry for entry in manifest}
                        valid=(bundle.get('schema')=='voxel-stage-package' and
                               bundle.get('packageVersion')==1 and
                               stage.get('schema')=='voxel-stage' and
                               stage.get('schemaVersion')==1 and
                               isinstance(stage.get('stageId'),str) and
                               geometry_ref.get('geometryId')==geometry.get('geometryId') and
                               geometry.get('schema')=='voxel-geometry' and
                               geometry.get('formatVersion')==1 and
                               geometry.get('geometryId','').startswith('studio-') and
                               isinstance(geometry.get('points'),list) and len(geometry['points'])>0 and
                               isinstance(geometry.get('edges'),list) and
                               all(len(point.get('position',[]))==3 and
                                   all(isinstance(value,(int,float)) for value in point['position'])
                                   for point in geometry['points']) and
                               len(manifest)==2 and set(entries)==set(files) and
                               'stage.json' in entries and geometry_path_in_bundle in entries)
                    except (OSError,ValueError,TypeError,AttributeError):
                        valid=False
                    check(valid,f'{eng} real Studio stage package downloads and validates')
                    # The same downloaded file, opened by the Game through its file picker.
                    shutil.copy(geometry_path,f'{out}/{eng}.stage-package.json')
                    points=len(geometry['points'])
                    pg.goto(url);pg.wait_for_function('!!window.__studio&&!!__studio.game');pg.wait_for_timeout(800);base=pg.evaluate('__studio.sim.n')
                    pg.tap('#btnList')
                    with pg.expect_file_chooser() as chooser: pg.tap('#btnStage')
                    chooser.value.set_files(f'{out}/{eng}.stage-package.json')
                    pg.wait_for_function(f'__studio.game.stage&&__studio.sim.n==={points}',timeout=30000)
                    pg.wait_for_function('__studio.sim.state===0',timeout=90000);pg.wait_for_timeout(1500)
                    pg.screenshot(path=f'{out}/{eng}-stage.png')
                    check(pg.evaluate('__studio.sim.pos.every(Number.isFinite)'),f'{eng} game plays the Studio stage ({points} cubes)')
                    pg.tap('#btnBoom');pg.wait_for_timeout(1500)
                    check(pg.evaluate('__studio.sim.pos.every(Number.isFinite)'),f'{eng} stage explodes, finite')
                    check(pg.evaluate("__studio.palette.i===5&&!__studio.palette.auto&&__studio.mood.i===3&&__studio.motion.burstShape==='heart'"),f'{eng} stage design drives palette, mood and burst')
                    bad=f'{out}/bad.json';open(bad,'w').write('{broken')
                    pg.set_input_files('#stageFile',bad);pg.wait_for_timeout(800)
                    check(pg.evaluate(f'__studio.sim.n==={points}'),f'{eng} bad package is rejected, stage kept')
                    pg.tap('#btnShape');pg.wait_for_timeout(1000)
                    check(pg.evaluate(f'!__studio.game.stage&&__studio.sim.n==={base}&&__studio.sim.pos.every(Number.isFinite)'),f'{eng} next shape leaves the stage')
                    check(pg.evaluate("__studio.palette.auto&&__studio.motion.burstShape==='auto'"),f'{eng} leaving the stage restores automatic design')
                    # A package with a different cube count: a parametric curve exported by Studio.
                    pg.goto(url.split('index.html')[0]+'studio.html');pg.wait_for_function('!!window.__studio&&!!__studio.sim')
                    pg.tap('[data-tab=spiro]');pg.wait_for_timeout(1000)
                    with pg.expect_download(timeout=30000) as curve: pg.tap('#btnGeometryExport')
                    shutil.copy(curve.value.path(),f'{out}/{eng}-curve.json')
                    count=len(json.load(open(f'{out}/{eng}-curve.json',encoding='utf-8'))['files']['assets/geometry/studio-spiro-0.json']['points'])
                    pg.goto(url);pg.wait_for_function('!!window.__studio&&!!__studio.game');pg.wait_for_timeout(800)
                    base=pg.evaluate('__studio.sim.n')  # a reload may pick the other grid (voxel-lowq)
                    pg.set_input_files('#stageFile',f'{out}/{eng}-curve.json')
                    pg.wait_for_function(f'__studio.game.on&&__studio.sim.n==={count}',timeout=30000)
                    pg.wait_for_function('__studio.sim.state===0',timeout=90000);pg.wait_for_timeout(1500)
                    pg.screenshot(path=f'{out}/{eng}-curve.png')
                    check(count!=base and pg.evaluate('__studio.sim.pos.every(Number.isFinite)'),f'{eng} game resizes to {count} cubes from {base}')
                else:
                    check(False,f'{eng} real Studio geometry export button exists')
                pg.goto(url.split('#')[0]+'?x#s=2&m=1');pg.wait_for_timeout(1500)
                check(pg.evaluate('__studio.game.shape===2&&__studio.mood.i===1'),f'{eng} shared link restores shape+mood')
            else:
                pg.keyboard.press('Escape');pg.screenshot(path=f'{out}/{eng}-{w}x{h}.png')
            check(not errs,f'{eng} {w}x{h} no console errors {errs[:3]}');c.close()
        b.close()
srv.shutdown();sys.exit(1 if fail else 0)
