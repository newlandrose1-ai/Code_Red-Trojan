"""Layer 03 isolated browser regression. Uses only localhost and a fresh profile.

Actual game swaps exercise defence marking and checkpoint recovery. Controlled
fixtures advance earlier campaign nodes and boss health; they are not a
claim that every battle has been played from a fresh campaign to completion.
"""
import json, threading, http.server, socketserver, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(os.environ.get("CODE_RED_ROOT",Path(__file__).resolve().parents[1]/"dist")).resolve()
out=Path(os.environ.get("CODE_RED_SCREENSHOTS",tempfile.mkdtemp(prefix="codered-layer03-")))
out.mkdir(parents=True,exist_ok=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(root),**kwargs)
    def log_message(self,*args): pass

srv=socketserver.TCPServer(("127.0.0.1",0),Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_address[1]}"

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),
        headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--mute-audio"])
    ctx=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True)
    page=ctx.new_page()
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
    errors=[]
    page.on("pageerror",lambda e:(errors.append(str(e)),print("PAGE ERROR",str(e),flush=True)))
    def click(s):page.locator(s).click(timeout=7000)
    def snap(name):
        page.wait_for_timeout(300)
        page.screenshot(path=out/(name+".png"),scale="css")
        print(name,page.evaluate("({screen:getActiveScreen(),panel:getActivePanel(),layer:Meshnet.getActiveLayer(),size:[innerWidth,innerHeight]})"),flush=True)
    def state():return page.evaluate("State.get()")
    def bs():return page.evaluate("BreachBoard.getBreachState()")
    def checkpoint():return page.evaluate("JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1'))")
    def screen(name):page.wait_for_function("(s)=>getActiveScreen()===s",arg=name,timeout=12000)
    def boot():
        click("#boot-gate")
        page.wait_for_timeout(2900);screen("hero")
    def node(n):
        click("#ux-map-fit");click(f'.mesh-node[data-node-id="{n}"]');screen("node")
    def begin():
        page.evaluate("()=>{let k=20270101;Math.random=()=>((k=(Math.imul(k,1664525)+1013904223)>>>0)/4294967296)}")
        click("#node-breach-btn");screen("breach")
    def fixture_win():
        r=page.evaluate('BreachBoard.endBreach("WIN")');screen("result")
        assert r["outcome"]=="WIN",r
        return r
    def map_return():
        click("#result-return-btn");screen("meshnet")
    def wait_turn(before):
        page.wait_for_function("t=>BreachBoard.getBreachState().ended||JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1')||'null')?.breach.turnNumber>t",arg=before,timeout=20000)
    def play_pair(pair):
        before=bs()["turnNumber"]
        for pos in pair:
            page.locator(f'.breach-tile[data-r="{pos["r"]}"][data-c="{pos["c"]}"]').tap(timeout=6000)
        wait_turn(before)
    def find_marker_move(kind):
        # Deterministic fixture search for a real legal player swap whose result
        # contains a cell adjacent to a marker. We use the game's own matcher.
        return page.evaluate("""kind=>{
          const b=BreachBoard.getBreachState(),q=new Set(b.modifier.quarantine),marks=b.modifier[kind].map(k=>k.split(',').map(Number));
          for(let tries=0;tries<40;tries++){
            const g=BreachBoard.getBoard();
            for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [dr,dc] of [[1,0],[0,1]]){
              const nr=r+dr,nc=c+dc;if(nr>5||nc>5||q.has(r+','+c)||q.has(nr+','+nc))continue;
              let t=g[r][c];g[r][c]=g[nr][nc];g[nr][nc]=t;
              const runs=BreachBoard.findMatches(g,new Set([r+','+c,nr+','+nc]));
              g[nr][nc]=g[r][c];g[r][c]=t;
              if(runs.some(run=>run.cells.some(cell=>marks.some(([mr,mc])=>Math.abs(mr-cell.r)+Math.abs(mc-cell.c)<=1)))){
                BreachBoard.renderBoard();return [{r,c},{r:nr,c:nc}];
              }
            }
            BreachBoard.generateBoard();
          }return null;
        }""",kind)
    page.goto(url);boot()
    assert not page.evaluate('Meshnet.isLayerUnlocked("03")')
    assert not page.evaluate('Meshnet.switchLayer("03")')
    click('[data-hero-command="settings"]')
    page.locator("#ux-crt").select_option("low")
    page.locator("#ux-fullscreen").uncheck()
    page.locator("#ux-intro").select_option("off")
    page.locator("#ux-motion").select_option("reduced")
    click("#ux-settings-done")
    click('[data-hero-command="customise"]')
    assert page.locator('[data-shape-id="prism"]').is_disabled()
    click("#customise-done-btn")
    # Actual prior save format has no 03 map. Seed only predecessor captures.
    old=page.evaluate("""()=>{
      const s=structuredClone(State.get());s.data=123;s.sp=9;s.shards=1;s.audio=false;
      s.skills.stealth=[1,0,0,0];s.virus={shape:'vortex',colour:1};
      for(const n of ['b1','b2','b4','b6','b8'])s.nodes[n]='captured';
      for(const n of ['u1','u3','u5','u7'])s.layers['02'][n]='captured';
      s.layer=2;delete s.layers['03'];return s;
    }""")
    # Fresh load with exact legacy save injected before existing app code.
    page.add_init_script("localStorage.setItem('codered_save_v1',"+json.dumps(json.dumps(old))+");")
    page.reload();boot()
    migrated=state()
    assert migrated["data"]==123 and migrated["sp"]==9 and migrated["skills"]["stealth"][0]==1 and migrated["virus"]==old["virus"],migrated
    assert migrated["layers"]["03"]["c1"]=="locked"
    assert migrated["layers"]["02"]["u8"]=="open"
    # Remove always-on init fixture for later reloads by using a fresh page
    # with the same real saved state only; user profile isn't touched.
    page.evaluate("State.save(State.get())")
    # add_init_script cannot be removed; open a new isolated page in same context.
    ctx=page.context
    new=ctx.new_page();new.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
    new.on("pageerror",lambda e:(errors.append(str(e)),print("PAGE ERROR",str(e),flush=True)))
    page.close()
    page=new;page.goto(url);boot()
    assert state()["data"]==123
    click("#ux-meshnet-command");screen("meshnet")
    assert page.evaluate("Meshnet.getActiveLayer()")=="02"
    node("u8");begin()
    r=fixture_win();assert r["newLayerId"]=="03" and not r["replay"]
    assert state()["layers"]["03"]["c1"]=="open"
    assert state()["layer"]==3
    snap("01-layer-unlocked");click("#l3-result-next");screen("meshnet")
    assert page.evaluate("Meshnet.getActiveLayer()")=="03"
    assert page.locator(".mesh-node").count()==8
    snap("02-mainframe-fit")
    click("#mesh-entry-gate-btn");assert page.evaluate("Meshnet.getActiveLayer()")=="02"
    click("#mesh-next-layer-btn");assert page.evaluate("Meshnet.getActiveLayer()")=="03"
    node("c1");snap("03-reception");begin()
    r=fixture_win();assert r["archiveRecovered"];map_return()
    assert state()["layers"]["03"]["c2"]==state()["layers"]["03"]["c3"]=="open"
    node("c2");begin()
    assert page.locator('[data-l3-matrix="true"]').count()==2
    snap("04-shield-matrix")
    # Reduction: a 20-point direct damage event becomes 13 while markers exist.
    before=bs()["fwHp"];page.evaluate("BreachBoard.applyDamageToFirewall(20,true)")
    assert bs()["fwHp"]==before-13
    pair=find_marker_move("matrix");assert pair is not None
    play_pair(pair)
    assert bs()["modifier"]["released"]>=1
    assert bs()["metrics"]["maxChain"]>=1 and bs()["metrics"]["maxMatch"]>=3
    assert len(bs()["modifier"]["matrix"])<2
    snap("05-matrix-cleared")
    fixture_win();map_return()
    node("c3");begin()
    m=bs()["modifier"];assert len(m["quarantine"])==2
    assert page.locator('[data-l3-quarantine="true"]').count()==2
    snap("06-quarantine")
    before=bs()["turnNumber"]
    blocked=page.evaluate("BreachBoard.attemptSwap({r:2,c:2},{r:2,c:3})")
    assert blocked is False and bs()["turnNumber"]==before
    click("#ux-breach-hint")
    assert page.locator('.ux-hint[data-l3-quarantine="true"]').count()==0
    pair=find_marker_move("quarantine");assert pair is not None
    play_pair(pair)
    assert bs()["modifier"]["released"]>=1
    assert len(bs()["modifier"]["quarantine"])<2
    cp=checkpoint();assert cp and cp["breach"]["modifier"]==bs()["modifier"]
    page.reload();boot();click("#ux-resume-command");screen("breach")
    assert bs()["modifier"]==cp["breach"]["modifier"]
    assert bs()["metrics"]==cp["breach"]["metrics"]
    snap("07-modifier-resumed")
    fixture_win();map_return()
    # Traverse one of two actual routes to the exit; the other stays optional.
    for id in ["c4","c6","c7"]:
        node(id);begin();fixture_win();map_return()
    assert state()["layers"]["03"]["c5"]=="open" and state()["layers"]["03"]["c8"]=="open"
    node("c8");snap("08-sentinel-dossier");begin()
    assert bs()["modifier"]["phase"]==1
    snap("09-sentinel-phase-one")
    # Controlled damage fixtures exercise the live game's real phase gates and
    # duel turn callback, rather than bypassing them through endBreach.
    page.evaluate("BreachBoard.applyDamageToFirewall(999,true)")
    assert bs()["fwHp"]==184
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    page.wait_for_function("BreachBoard.getBreachState().modifier.phase===2&&BreachBoard.getBreachState().turnNumber>=2",timeout=15000)
    assert bs()["modifier"]["quarantine"]
    snap("10-sentinel-phase-two")
    page.evaluate("BreachBoard.setDuelDecay(0);BreachBoard.applyDamageToFirewall(999,true)")
    assert bs()["fwHp"]==92
    page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    page.wait_for_function("BreachBoard.getBreachState().modifier.phase===3&&BreachBoard.getBreachState().turnNumber>=3",timeout=15000)
    assert bs()["modifier"]["matrix"] and bs()["modifier"]["quarantine"]
    snap("11-sentinel-phase-three")
    page.evaluate("BreachBoard.setDuelDecay(0);BreachBoard.applyDamageToFirewall(999,true);BreachBoard.finalizePlayerTurn(()=>{})")
    screen("result");r=page.evaluate("BreachBoard.getLastResult()")
    assert r["evolutionUnlocked"] and r["archiveRecovered"] and not r["replay"],r
    assert state()["layers"]["03"]["c8"]=="captured"
    snap("12-campaign-clear")
    click("#l3-result-archive");assert page.locator('[data-archive-node="c8"]').inner_text().find("SENTINEL //")>=0
    snap("13-archive")
    page.locator("#ux-vault-search").fill("never outside")
    assert page.locator('[data-archive-node="c8"]').count()==1
    page.locator("#ux-vault-search").fill("")
    click("#global-back-btn");page.wait_for_timeout(250)
    click("#l3-result-evolution")
    assert not page.locator('[data-shape-id="prism"]').is_disabled()
    click('[data-shape-id="prism"]')
    assert state()["virus"]["shape"]=="prism"
    snap("14-prism")
    click("#customise-done-btn")
    page.reload();boot()
    assert state()["virus"]["shape"]=="prism" and state()["layers"]["03"]["c8"]=="captured"
    click("#ux-meshnet-command");screen("meshnet")
    assert page.evaluate("Meshnet.getActiveLayer()")=="04"
    click("#mesh-entry-gate-btn");assert page.evaluate("Meshnet.getActiveLayer()")=="03"
    click("#ux-map-fit");click('.mesh-node[data-node-id="c8"]');click("#ux-map-replay");screen("node");begin()
    oldsp=state()["sp"]
    page.evaluate("""()=>{const s=State.get();s.snippets=CONFIG.VAULT.snippets.map(x=>x.id);s.shards=2;State.save(s);BreachBoard.getBreachState().shardsEarned=3;}""")
    r=fixture_win()
    assert r["snippets"]==0 and r["shardsConverted"]==0 and state()["shards"]==5,r
    assert r["replay"] and not r["evolutionUnlocked"] and not r["archiveRecovered"] and r["sp"]==0 and state()["sp"]==oldsp
    click("#result-return-btn");screen("meshnet")
    for w,h in [(320,568),(844,390),(390,844),(1440,900)]:
        page.set_viewport_size({"width":w,"height":h});snap(f"15-layout-{w}x{h}")
        assert page.locator("#app").bounding_box()["width"]<=min(w,560)
    assert not errors,errors
    print("PASSED Layer 03 migration, live modifier swaps, phase gates, reward/replay, archive, evolution and layout checks",flush=True)
    browser.close()
srv.shutdown()
