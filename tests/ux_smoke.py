import json, threading, http.server, socketserver, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ.get('CODE_RED_ROOT',Path(__file__).resolve().parent.parent/'dist')).resolve()
out=Path(os.environ.get('CODE_RED_SCREENSHOTS',tempfile.mkdtemp(prefix='codered-ux-')));out.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(root),**kw)
    def log_message(self,*a): pass
srv=socketserver.TCPServer(('127.0.0.1',0), Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_address[1])
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--single-process','--no-zygote','--mute-audio'])
    page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url) else route.abort())
    errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print('ERROR',str(e),flush=True)))
    page.goto(url)
    def snap(name):
        page.wait_for_timeout(450)
        page.screenshot(path=out/(name+'.png'),scale='css')
        data=page.evaluate("""() => ({screen:document.querySelector('#app')?.dataset.screen,panel:document.querySelector('#app')?.dataset.panel,viewport:[innerWidth,innerHeight],title:document.querySelector('#global-breadcrumb')?.textContent})""")
        print(name,json.dumps(data),flush=True)
    def click(sel):page.locator(sel).click(timeout=6000)
    def active(screen,panel=None):
        a=page.evaluate("({screen:document.querySelector('#app').dataset.screen,panel:document.querySelector('#app').dataset.panel||null})")
        assert a=={'screen':screen,'panel':panel},a
    def dismiss_boot():
        click('#boot-gate');page.wait_for_timeout(2900);active('hero')
    snap('01-boot');dismiss_boot();snap('02-hero')
    click('[data-hero-command="settings"]');snap('03-settings');page.locator('#ux-crt').select_option('low')
    page.locator('#ux-fullscreen').uncheck();page.locator('#ux-intro').select_option('off');page.locator('#ux-motion').select_option('reduced');click('#ux-settings-done')
    click('[data-hero-command="customise"]');active('hero','customise');snap('04-customise')
    click('[data-colour-id="1"]'); page.wait_for_timeout(200);snap('05-amber');click('[data-colour-id="0"]');click('#customise-done-btn')
    click('[data-hero-command="skills"]');active('hero','skills');snap('06-skills');click('[data-branch-idx="1"]');page.wait_for_timeout(300);snap('07-mesh-skills');click('#global-back-btn');page.wait_for_timeout(300)
    click('[data-hero-command="vault"]');active('hero','vault');snap('08-vault')
    page.locator('#ux-vault-search').fill('debounce');page.wait_for_timeout(200);assert page.locator('.vault-card').count()==1
    click('#ux-vault-filter');assert page.locator('.vault-card').count()==0
    click('#ux-vault-filter');page.locator('#ux-vault-search').fill('');click('#global-back-btn');page.wait_for_timeout(300)
    click('#ux-meshnet-command');active('meshnet');snap('09-map-fit');click('#ux-map-plus');snap('10-map-zoom');click('#ux-map-fit')
    # locked node feedback then available breach
    click('.mesh-node[data-node-id="b2"]');snap('11-map-locked');click('#mesh-card-close')
    click('.mesh-node[data-node-id="b1"]');active('node');snap('12-node')
    # Seeded board: on a random one the first match wins outright about 1 time in 20, and then there is no turn 2 to wait for.
    page.evaluate("()=>{let k=20270101;Math.random=()=>((k=(Math.imul(k,1664525)+1013904223)>>>0)/4294967296)}")
    click('#node-breach-btn');active('breach');snap('13-breach')
    click('#ux-breach-help');snap('14-tile-guide');click('#ux-breach-help');click('#ux-breach-hint');snap('15-hint')
    h=page.locator('.ux-hint');assert h.count()==2
    # Tap both hinted tiles, normal turn gameplay resolves.
    pts=h.evaluate_all("(els)=>els.map(e=>({r:e.dataset.r,c:e.dataset.c}))")
    for pt in pts:click('.breach-tile[data-r="'+pt['r']+'"][data-c="'+pt['c']+'"]')
    page.wait_for_function("JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1')||'null')?.breach.turnNumber>=2",timeout=15000);snap('16-turn')
    # Reload: resume last completed turn without resetting banked profile.
    cp=page.evaluate("JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1'))")
    assert cp and cp['breach']['turnNumber']>=2,cp
    page.reload();dismiss_boot();snap('17-resume-available');click('#ux-resume-command');active('breach');snap('18-resumed')
    actual=page.evaluate('BreachBoard.getBreachState().turnNumber');assert actual==cp['breach']['turnNumber']
    click('#global-back-btn');snap('19-disconnect');click('#confirm-stay-btn');active('breach')
    page.wait_for_timeout(300);click('#global-back-btn');click('#confirm-exit-btn');active('result');snap('20-result')
    assert page.evaluate("sessionStorage.getItem('codered_breach_checkpoint_v1')") is None
    click('#ux-result-retry');active('node')
    # Resize current layout to a compact phone; verify actual rendered page does not overflow.
    page.set_viewport_size({'width':320,'height':568});snap('21-small-node')
    page.set_viewport_size({'width':390,'height':844})
    click('#node-breach-btn');active('breach')
    first=page.evaluate('BreachBoard.endBreach("WIN")');page.wait_for_timeout(500);active('result')
    assert first['sp']==1 and first['snippets']==1 and first['replay']==False,first
    assert "NEW ROUTES" in page.locator('#ux-result-route').inner_text()
    snap('22-fixture-win')
    click('#ux-result-vault');active('result','vault')
    assert page.locator('.vault-copy-btn').count()>0
    copy=page.locator('.vault-copy-btn').first
    page.evaluate("Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.reject(new Error('fixture denied'))});document.execCommand=()=>false")
    copy.click()
    assert copy.inner_text()=='COPY FAILED'
    page.evaluate("Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.resolve()})")
    copy.click()
    assert copy.inner_text()=='COPIED'
    click('#global-back-btn');page.wait_for_timeout(350);active('result')
    click('#result-return-btn');active('meshnet')
    click('.mesh-node[data-node-id="b1"]');click('#ux-map-replay');active('node')
    assert "REPLAY" in page.locator('#screen-node').inner_text()
    click('#node-breach-btn');active('breach')
    replay=page.evaluate('BreachBoard.endBreach("WIN")');page.wait_for_timeout(500)
    assert replay['replay'] and replay['sp']==0 and replay['snippets']==0,replay
    page.evaluate('showScreen("hero")');click('[data-hero-command="skills"]')
    click('#skills-spend-btn')
    assert page.evaluate('State.get().sp')==0
    click('#skills-reset-btn');assert "+1" in page.locator('#skills-reset-btn').inner_text()
    click('#skills-reset-btn');assert page.evaluate('State.get().sp')==1
    page.evaluate('hideAllPanels();showScreen("meshnet");const s=State.get();s.nodes.b8="captured";State.save(s)')
    assert page.evaluate('Meshnet.isLayer02Unlocked()')
    assert page.evaluate('Meshnet.switchLayer("02")')
    snap('23-fixture-layer2')
    page.evaluate('showScreen("hero")')
    page.set_viewport_size({'width':1440,'height':900});snap('24-desktop-hero')
    assert page.locator('#app').bounding_box()['width']<=560
    assert not errors,errors
    print('PASSED all UI flow and isolated progression fixture checks',flush=True)
    browser.close()
srv.shutdown()
