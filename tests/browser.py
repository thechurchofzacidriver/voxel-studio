#!/usr/bin/env python3
"""Phone-sized smoke test (software GL: says nothing about real frame rate). usage: browser.py [outdir]"""
import sys,os,json,threading,functools,http.server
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
            pg.tap('#btnList');check(pg.is_visible('#sheet'),f'{eng} {w}x{h} sheet opens')
            if w==390:
                pg.screenshot(path=f'{out}/{eng}-sheet.png');pg.tap('#btnList')
                for i in (1,2,4,6,8):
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
                pg.tap('#btnList');pg.tap('#btnStudio');pg.wait_for_timeout(800);pg.screenshot(path=f'{out}/{eng}-studio.png')
                check(not pg.evaluate('__studio.game.on') and pg.evaluate('__studio.sim.n')==1600,f'{eng} back to studio')
                # Exercise the real Studio → JSON download path, then validate the
                # downloaded artifact rather than only testing a synthetic fixture.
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
                else:
                    check(False,f'{eng} real Studio geometry export button exists')
                pg.goto(url.split('#')[0]+'?x#s=2&m=1');pg.wait_for_timeout(1500)
                check(pg.evaluate('__studio.game.shape===2&&__studio.mood.i===1'),f'{eng} shared link restores shape+mood')
            else:
                pg.keyboard.press('Escape');pg.screenshot(path=f'{out}/{eng}-{w}x{h}.png')
            check(not errs,f'{eng} {w}x{h} no console errors {errs[:3]}');c.close()
        b.close()
srv.shutdown();sys.exit(1 if fail else 0)
