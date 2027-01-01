"""Research Facility regression: legacy unlock, live volatile/response rules,
route progression, boss phases, archives, mastery, evolution, checkpoint.
Prior captures and damage-to-gate fixtures isolate the new layer.
"""
import os,json,threading,http.server,socketserver,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ.get("CODE_RED_ROOT",Path(__file__).resolve().parents[1]/"dist")).resolve()
out=Path(os.environ.get("CODE_RED_SCREENSHOTS",tempfile.mkdtemp(prefix="codered-research-")));out.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
    def log_message(self,*a):pass
srv=socketserver.TCPServer(("127.0.0.1",0),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_address[1]}"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--mute-audio"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
    errors=[];page.on("pageerror",lambda e:(errors.append(str(e)),print("PAGE ERROR",str(e),flush=True)))
    def click(s):page.locator(s).click(timeout=8000)
    def screen(s):page.wait_for_function("s=>getActiveScreen()===s",arg=s,timeout=10000)
    def boot():click("#boot-gate");page.wait_for_timeout(2900);screen("hero")
    def st():return page.evaluate("State.get()")
    def bs():return page.evaluate("BreachBoard.getBreachState()")
    def cp():return page.evaluate("JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1'))")
    def snap(n):page.wait_for_timeout(260);page.screenshot(path=out/(n+".png"),scale="css");print(n,flush=True)
    def node(n,replay=False):
        click("#ux-map-fit");click(f'.mesh-node[data-node-id="{n}"]')
        if replay:click("#ux-map-replay")
        screen("node");click("#node-breach-btn");screen("breach")
    def win():r=page.evaluate('BreachBoard.endBreach("WIN")');screen("result");return r
    def return_map():click("#result-return-btn");screen("meshnet")
    def move(kind):
        page.evaluate("()=>{let k=20270101;Math.random=()=>((k=(Math.imul(k,1664525)+1013904223)>>>0)/4294967296)}")
        pair=page.evaluate("""kind=>{
          const b=BreachBoard.getBreachState(),m=b.modifier,marks=m.unstable.map(k=>k.split(',').map(Number));
          for(let t=0;t<60;t++){const g=BreachBoard.getBoard();
            for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [dr,dc] of [[0,1],[1,0]]){
              const nr=r+dr,nc=c+dc;if(nr>5||nc>5)continue;
              const blocked=(r,c)=>document.querySelector('.breach-tile[data-r="'+r+'"][data-c="'+c+'"]')?.getAttribute('aria-disabled')==='true';
              if(blocked(r,c)||blocked(nr,nc))continue;
              let a=g[r][c];g[r][c]=g[nr][nc];g[nr][nc]=a;
              const runs=BreachBoard.findMatches(g,new Set([r+','+c,nr+','+nc]));
              const res=runs.length?BreachBoard.scoreMatchRuns(g,runs):null;
              g[nr][nc]=g[r][c];g[r][c]=a;
              if(res&&(kind==='marker'?res.cells.some(cell=>marks.some(([mr,mc])=>Math.abs(mr-cell.r)+Math.abs(mc-cell.c)<=1)):
                res.primaryType===kind&&res.primarySize===3&&!res.rawTypeCounts.zeroday)){
                BreachBoard.renderBoard();return [{r,c},{r:nr,c:nc}];
              }
            }BreachBoard.generateBoard();BreachBoard.renderBoard();
          }return null;
        }""",kind)
        assert pair is not None,kind
        before=bs()["turnNumber"]
        for pos in pair:page.locator(f'.breach-tile[data-r="{pos["r"]}"][data-c="{pos["c"]}"]').tap(timeout=6000)
        page.wait_for_function("t=>BreachBoard.getBreachState().ended||JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1')||'null')?.breach.turnNumber>t",arg=before,timeout=20000)
    page.goto(url);boot()
    assert not page.evaluate('Meshnet.isLayerUnlocked("04")')
    click('[data-hero-command="settings"]');page.locator("#ux-crt").select_option("low");page.locator("#ux-motion").select_option("reduced");page.locator("#ux-intro").select_option("off");page.locator("#ux-fullscreen").uncheck();click("#ux-settings-done")
    # Legacy player who already beat Sentinel can enter Research without replay.
    page.evaluate("""()=>{const s=State.get();for(const k of Object.keys(s.nodes))s.nodes[k]='captured';for(const k of Object.keys(s.layers['02']))s.layers['02'][k]='captured';for(const k of ['c1','c2','c4','c6','c8'])s.layers['03'][k]='captured';s.layer=3;s.data=123;s.sp=18;s.virus.shape='prism';delete s.layers['04'];State.save(s)}""")
    assert st()["layer"]==4 and st()["layers"]["04"]["r1"]=="open" and st()["virus"]["shape"]=="prism"
    assert st()["data"]==123 and st()["sp"]==18
    click("#ux-meshnet-command");screen("meshnet");assert page.evaluate("Meshnet.getActiveLayer()")=="04"
    assert page.locator(".mesh-node").count()==8
    snap("01-research-map")
    # A v4 checkpoint from a replay of Sentinel, with no L04 layer map, still resumes.
    click("#mesh-entry-gate-btn");node("c8",True)
    legacy=page.evaluate("""()=>{const cp=JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1'));const key=JSON.parse(cp.profile);delete key.layers['04'];key.layer=3;cp.profile=JSON.stringify(key);return JSON.stringify(cp)}""")
    page.add_init_script("if(!sessionStorage.getItem('qa_old_l4')){sessionStorage.setItem('qa_old_l4','1');sessionStorage.setItem('codered_breach_checkpoint_v1',"+json.dumps(legacy)+")}")
    page.reload();boot();click("#ux-resume-command");screen("breach");assert bs()["nodeId"]=="c8"
    page.evaluate('BreachBoard.endBreach("BAIL")');screen("result");return_map();click("#mesh-next-layer-btn")
    assert page.evaluate("Meshnet.getActiveLayer()")=="04"
    node("r1");assert page.locator('[data-l4-unstable="open"]').count()==2
    snap("02-volatile-open")
    # Controlled empty player-turn fixture runs actual firewall and parity logic.
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    assert bs()["turnNumber"]==2 and page.locator('[data-l4-unstable="sealed"]').count()==2
    assert page.evaluate("BreachBoard.attemptSwap({r:2,c:2},{r:2,c:3})") is False
    assert bs()["turnNumber"]==2
    snap("03-volatile-sealed")
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    assert bs()["turnNumber"]==3 and page.locator('[data-l4-unstable="open"]').count()==2
    for _ in range(3):
        if not bs()["modifier"]["unstable"]:break
        move("marker")
    assert bs()["modifier"]["stabilized"]==2 and bs()["modifier"]["unstable"]==[]
    snap("04-stabilised")
    assert cp()["breach"]["modifier"]==bs()["modifier"]
    page.reload();boot();click("#ux-resume-command");screen("breach")
    assert bs()["modifier"]["stabilized"]==2
    assert win()["personalRecord"]["bonus"]==16
    return_map()
    assert st()["layers"]["04"]["r2"]==st()["layers"]["04"]["r3"]=="open"
    # A lucky cascade can contain a five-match that skips the firewall's queue, and then Mirror
    # does not adapt that turn. Start the fight again if so. A real break fails every attempt.
    def mirror(kind,want):
        move(kind);return bs()["telegraphedMove"]==want and bs()["modifier"]["response"]==kind
    for attempt in range(5):
        node("r2");page.evaluate("BreachBoard.getBreachState().fwHp=BreachBoard.getBreachState().fwHpMax=9999")
        if mirror("exploit","harden"):
            snap("05-mirror-harden")
            if mirror("payload","traceSpike"):break
        page.evaluate('BreachBoard.endBreach("BAIL")');screen("result");return_map()
    else:raise AssertionError("Mirror never adapted in five fights")
    snap("06-mirror-spike")
    win();return_map();node("r4");win();return_map();node("r6");win();return_map()
    assert st()["layers"]["04"]["r8"]=="open" and st()["layers"]["04"]["r3"]=="open"
    node("r8")
    snap("07-guardian-phase-one")
    page.evaluate("BreachBoard.applyDamageToFirewall(999,true)")
    assert bs()["fwHp"]==204
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    page.wait_for_function("BreachBoard.getBreachState().modifier.phase===2&&BreachBoard.getBreachState().turnNumber>=2",timeout=15000)
    assert bs()["modifier"]["matrix"] and bs()["modifier"]["unstable"]
    snap("08-guardian-phase-two")
    page.evaluate("BreachBoard.setDuelDecay(0);BreachBoard.applyDamageToFirewall(999,true)")
    assert bs()["fwHp"]==102
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    page.wait_for_function("BreachBoard.getBreachState().modifier.phase===3&&BreachBoard.getBreachState().turnNumber>=3",timeout=15000)
    assert bs()["modifier"]["matrix"] and bs()["modifier"]["quarantine"] and bs()["modifier"]["unstable"]
    snap("09-guardian-phase-three")
    page.evaluate("BreachBoard.setDuelDecay(0);BreachBoard.applyDamageToFirewall(999,true);BreachBoard.finalizePlayerTurn(()=>{})")
    screen("result");res=page.evaluate("BreachBoard.getLastResult()");assert res["evolutionUnlocked"] and res["evolutionName"]=="LATTICE" and res["sp"]==3
    click("#l3-result-archive")
    assert "GUARDIAN //" in page.locator('[data-archive-node="r8"]').inner_text()
    assert page.locator('[data-archive-node="c8"]').count()==1
    click("#global-back-btn");page.wait_for_timeout(250);click("#l3-result-evolution")
    assert not page.locator('[data-shape-id="lattice"]').is_disabled()
    click('[data-shape-id="lattice"]');assert st()["virus"]["shape"]=="lattice";snap("10-lattice")
    click("#customise-done-btn")
    page.reload();boot();assert st()["virus"]["shape"]=="lattice" and st()["layers"]["04"]["r8"]=="captured"
    click("#ux-meshnet-command");screen("meshnet");node("r8",True)
    sp=st()["sp"];res=win();assert res["replay"] and not res["evolutionUnlocked"] and res["sp"]==0 and st()["sp"]==sp
    return_map()
    for w,h in [(320,568),(844,390),(390,844),(1440,900)]:
        page.set_viewport_size({"width":w,"height":h});page.wait_for_timeout(350);snap(f"11-layout-{w}x{h}")
        assert page.locator(".mesh-node").count()==8
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    print("PASSED Research Facility: legacy migration, volatile parity/matches, predictive response, route, three boss phases, archive, mastery, Lattice and layout",flush=True)
    browser.close()
srv.shutdown()
