"""Loads a real save from the live build of 1 January 2027 and checks nothing is lost.
Also checks the help line beside Back and the NEXT NODE button. Needs dist/."""
import functools, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
here = Path(__file__).resolve().parent
root = Path(os.environ.get('CODE_RED_ROOT', here.parent / 'dist')).resolve()
shots = os.environ.get('CODE_RED_SCREENSHOTS')
save = json.loads((here / 'fixtures/live-save-2027-01-01.json').read_text())
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(root)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}/'
TIP = """() => { const t=document.querySelector('#screen-tip'), r=document.createRange(); r.selectNodeContents(t);
  const a=r.getBoundingClientRect(), hit=(s)=>{const e=document.querySelector(s); if(!e||!e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))return false; const b=e.getBoundingClientRect(); return b.width>0&&a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom;};
  return {text:t.textContent, inside:a.left>=0&&a.right<=innerWidth&&a.top>=0, overlaps:['#global-back-btn','#global-breadcrumb','#hud'].filter(hit)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'), headless=True, args=['--no-sandbox', '--mute-audio'])
    for w, h in ((390, 844), (360, 740), (320, 568)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True); g = ctx.new_page(); errors = []
        g.on('pageerror', lambda e: errors.append(str(e)))
        g.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        g.add_init_script('if(!localStorage.getItem("codered_save_v1"))localStorage.setItem("codered_save_v1",%s)' % json.dumps(json.dumps(save)))
        def boot(): g.locator('#boot-gate').click(); g.wait_for_timeout(2900)
        def tip(name):
            g.wait_for_timeout(900)
            if shots: g.screenshot(path=f"{shots}/{w}-{name}.png")
            t = g.evaluate(TIP); assert t['text'] and t['inside'] and not t['overlaps'], (w, name, t)
        g.goto(base); boot()
        st = g.evaluate('State.get()')
        for k in ('data', 'sp', 'shards', 'nodes', 'skills', 'master', 'snippets', 'audio', 'virus'): assert st[k] == save[k], (k, st[k], save[k])
        assert st['layers']['02'] == save['layers']['02'], st['layers']['02']
        assert set(st['layers']['03'].values()) == {'locked'} == set(st['layers']['04'].values())
        g.locator('#ux-meshnet-command').click(); tip('map')
        g.evaluate("openNodeScreen('u3')"); tip('node'); g.locator('#node-breach-btn').click(); tip('breach')
        g.evaluate('BreachBoard.endBreach("WIN")'); tip('result')
        top, nav = g.evaluate("['.result-card','#global-nav'].map((q,i)=>document.querySelector(q).getBoundingClientRect()[i?'bottom':'top'])"); assert top >= nav, (w, 'result card under header', top, nav)
        nxt = g.locator('#ux-result-next'); assert nxt.is_visible(); want = nxt.get_attribute('data-node-id'); label = nxt.inner_text()
        assert g.evaluate('id=>State.get().layers["02"][id]', want) == 'open'
        nxt.tap(); g.wait_for_function("getActiveScreen()==='node'"); assert g.locator('#screen-node').get_attribute('data-node-id') == want
        g.locator('#node-breach-btn').click(); g.wait_for_function("getActiveScreen()==='breach'"); g.wait_for_timeout(300)
        g.evaluate('BreachBoard.endBreach("TRACED")'); g.wait_for_function("getActiveScreen()==='result'")
        assert nxt.is_hidden() and g.locator('#ux-result-retry').is_visible()
        for panel in ('skills', 'vault'): g.evaluate('n=>showPanel(n)', panel); tip(panel)
        before = g.evaluate('State.get()'); g.reload(); boot(); after = g.evaluate('State.get()')
        assert before == after, 'progress changed after reload'
        assert not errors, errors
        print('ok  ', f'{w}x{h}', 'live save intact, reload intact,', label); ctx.close()
    b.close()
print('PASSED live save, help line and next node checks')
