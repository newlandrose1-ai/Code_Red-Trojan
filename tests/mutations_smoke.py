"""Exercise mutation unlocks, equip, real board turns, guards, checkpoint and respec.
Controlled pressure/board fixtures isolate each effect without touching player data.
"""
import os, threading, http.server, socketserver, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ.get("CODE_RED_ROOT",Path(__file__).resolve().parents[1]/"dist")).resolve()
out=Path(os.environ.get("CODE_RED_SCREENSHOTS",tempfile.mkdtemp(prefix="codered-mutations-")));out.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
    def log_message(self,*a):pass
srv=socketserver.TCPServer(("127.0.0.1",0),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_address[1]}"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),headless=True,
      args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--mute-audio"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
    errors=[];page.on("pageerror",lambda e:(errors.append(str(e)),print("PAGE ERROR",str(e),flush=True)))
    def click(s):page.locator(s).click(timeout=8000)
    def screen(s):page.wait_for_function("s=>getActiveScreen()===s",arg=s,timeout=10000)
    def boot():click("#boot-gate");page.wait_for_timeout(2900);screen("hero")
    def st():return page.evaluate("State.get()")
    def bs():return page.evaluate("BreachBoard.getBreachState()")
    def cp():return page.evaluate("JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1'))")
    def snap(n):page.wait_for_timeout(200);page.screenshot(path=out/(n+".png"),scale="css");print(n,flush=True)
    def skill():
        click('[data-hero-command="skills"]')
        if page.locator("#mutation-panel").get_attribute("open") is None:click("#mutation-summary")
    def branch(i):
        click(f'.skills-pip[data-branch-idx="{i}"]');page.wait_for_timeout(450)
    def equip(id,buy=True):
        target=f'[data-mutation-action="{id}"]'
        sp=st()["sp"]
        if buy:click(target);assert st()["sp"]==sp-3 and id in st()["mutations"]["owned"]
        click(target);assert st()["mutations"]["active"]==id
    def back():
        click("#global-back-btn");page.wait_for_timeout(300);screen("hero")
    def start(n):
        page.evaluate("()=>{showScreen('meshnet');Meshnet.switchLayer('03')}")
        page.evaluate("n=>openNodeScreen(n)",n);screen("node")
        assert page.locator("#mutation-loadout").is_visible()
        click("#node-breach-btn");screen("breach")
        assert bs()["mutation"]==st()["mutations"]["active"] and not bs()["mutationUsed"]
    def end():
        page.evaluate('BreachBoard.endBreach("BAIL");showScreen("hero")');screen("hero")
    def fire():
        click("#mutation-activate");assert bs()["mutationUsed"] and page.locator("#mutation-activate").is_disabled()
        assert cp()["breach"]["mutationUsed"]
    page.goto(url);boot()
    click('[data-hero-command="settings"]');page.locator("#ux-crt").select_option("low");page.locator("#ux-motion").select_option("reduced");page.locator("#ux-intro").select_option("off");page.locator("#ux-fullscreen").uncheck();click("#ux-settings-done")
    skill();assert page.locator('[data-mutation-action="ghost_buffer"]').is_disabled();back()
    # Existing v1 state, with three masters and captures, prior to mutation fields.
    page.evaluate("""()=>{const s=State.get();for(const k of Object.keys(s.nodes))s.nodes[k]='captured';for(const k of Object.keys(s.layers['02']))s.layers['02'][k]='captured';s.layers['03'].c1='captured';s.layers['03'].c2='captured';s.layers['03'].c3='captured';s.layers['03'].c4='captured';s.layers['03'].c6='captured';s.skills={stealth:[1,1,1,1],mesh:[1,1,1,1],fortress:[1,1,1,1]};s.master='phantom';s.sp=30;delete s.mutations;State.save(s)}""")
    assert st()["mutations"]=={"owned":[],"active":None}
    skill();branch(0);equip("ghost_buffer");snap("01-stealth-mutations");back()
    assert page.locator(".hero-mutation-glyph").count()==1
    start("c1");assert page.locator("#mutation-activate").is_disabled()
    page.evaluate("BreachBoard.getBreachState().trace=35;BreachBoard.renderBreachHUD()")
    turn=bs()["turnNumber"];fire();assert bs()["trace"]==17 and bs()["turnNumber"]==turn
    snap("02-ghost-buffer-spent")
    page.reload();boot();click("#ux-resume-command");screen("breach")
    assert bs()["mutationUsed"] and bs()["trace"]==17 and page.locator("#mutation-activate").is_disabled();end()
    skill();branch(0);equip("null_signal");back();start("c8")
    # Cold Trail and Phantom now cover the first duel swaps, so Null Signal waits its turn.
    assert page.locator("#mutation-activate").is_disabled() and bs()["phantomCancelFirst"]
    page.evaluate("()=>{const b=BreachBoard.getBreachState();b.firstMoveDelayTurns=0;b.phantomCancelFirst=false;BreachBoard.renderBreachHUD()}")
    fire();assert bs()["telegraphCancelled"] and bs()["firewallSwapCancelled"]
    t=bs()["turnNumber"];page.evaluate("BreachBoard.finalizePlayerTurn(()=>{})")
    assert bs()["turnNumber"]==t+1 and not bs()["firewallSwapCancelled"] and bs()["mutationUsed"]
    end()
    skill();branch(1);equip("overclock");assert st()["master"]=="swarm";snap("03-mesh-mutations");back();start("c1")
    t=bs()["turnNumber"];fire();assert bs()["payloadCharge"]==3 and bs()["turnNumber"]==t;end()
    skill();branch(1);equip("chain_relay");back();start("c1")
    # Run real deterministic player swaps until a cascade occurs. Fast animation
    # timers only, no alteration of matcher, gravity, scoring or turn logic.
    page.evaluate("""()=>{let k=20270101;Math.random=()=>((k=(Math.imul(k,1664525)+1013904223)>>>0)/4294967296);window._qaOriginalTimer=window.setTimeout;const f=window.setTimeout.bind(window);window.setTimeout=(fn,ms,...args)=>f(fn,Math.min(ms||0,20),...args);BreachBoard.generateBoard()}""")
    for _ in range(16):
        if bs()["mutationUsed"] or bs()["ended"]:break
        moved=page.evaluate("""()=>{const g=BreachBoard.getBoard();for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [dr,dc] of [[1,0],[0,1]]){let nr=r+dr,nc=c+dc;if(nr>5||nc>5)continue;let t=g[r][c];g[r][c]=g[nr][nc];g[nr][nc]=t;let good=BreachBoard.findMatches(g,new Set([r+','+c,nr+','+nc])).length;g[nr][nc]=g[r][c];g[r][c]=t;if(good){window._done=false;return BreachBoard.attemptSwap({r,c},{r:nr,c:nc},()=>window._done=true);}}return false}""")
        assert moved
        page.wait_for_function("window._done===true||BreachBoard.getBreachState().ended",timeout=10000)
    assert bs()["mutationUsed"] and bs()["metrics"]["maxChain"]>=2,bs()
    snap("04-chain-relay-fired");page.evaluate("window.setTimeout=window._qaOriginalTimer");end()
    skill();branch(2);equip("phase_anchor");snap("05-fortress-mutations");back();start("c8")
    before=len(bs()["modifier"]["matrix"]);released=bs()["modifier"]["released"];fire()
    assert len(bs()["modifier"]["matrix"])==before-1 and bs()["modifier"]["released"]==released
    page.set_viewport_size({"width":320,"height":568})
    snap("06-compact-active-mutation")
    tile=page.locator('.breach-tile[data-r="5"][data-c="5"]')
    tile.scroll_into_view_if_needed();assert tile.is_in_viewport() if hasattr(tile,"is_in_viewport") else tile.is_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.set_viewport_size({"width":390,"height":844});end()
    skill();branch(2);equip("last_stand");back();start("c1")
    page.evaluate("""()=>{const b=BreachBoard.getBreachState();b.trace=b.traceCapacity-1;b.telegraphedMove='scan';b.firstMoveDelayTurns=0;b.phantomCancelFirst=false;BreachBoard.finalizePlayerTurn(()=>{})}""")
    assert bs()["mutationUsed"] and bs()["trace"]==int(bs()["traceCapacity"]*.8) and not bs()["ended"]
    snap("07-last-stand")
    page.evaluate("""()=>{const b=BreachBoard.getBreachState();b.trace=b.traceCapacity-1;b.telegraphedMove='scan';BreachBoard.finalizePlayerTurn(()=>{})}""")
    screen("result");assert page.evaluate("BreachBoard.getLastResult().outcome")=="TRACED"
    page.evaluate("showScreen('hero')");start("c8")
    # Duel's actual opponent swap + cascades go through the second lethal guard.
    page.evaluate("BreachBoard.getBreachState().firstMoveDelayTurns=0;BreachBoard.setDuelDecay(124);BreachBoard.finalizePlayerTurn(()=>window._duelDone=true)")
    page.wait_for_function("window._duelDone===true||BreachBoard.getBreachState().ended",timeout=15000)
    assert bs()["mutationUsed"] and bs()["decay"]==100 and not bs()["ended"],bs()
    end();skill();branch(2)
    # Refund 3 masters × 8 SP + 6 mutations × 3 SP. No repeat payouts.
    owned=st()["mutations"]["owned"];assert len(owned)==6
    sp=st()["sp"];click("#skills-reset-btn");click("#skills-reset-btn")
    assert st()["sp"]==sp+42 and st()["mutations"]=={"owned":[],"active":None} and st()["master"] is None,(sp,st())
    back();page.reload();boot();assert st()["mutations"]=={"owned":[],"active":None} and st()["sp"]==sp+42
    assert not errors,errors
    print("PASSED six mutation paths, guard conditions, checkpoint, unique equipment, respec and reload",flush=True)
    browser.close()
srv.shutdown()
