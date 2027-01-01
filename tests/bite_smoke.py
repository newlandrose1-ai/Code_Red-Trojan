"""Browser checks for the phase 2 rules: Layer 01 device traits, duel skills,
pressure, checkpoints and the hint. Throwaway profile. Run after `npm run build`.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os, threading, http.server, socketserver

root = Path(os.environ.get("CODE_RED_ROOT", Path(__file__).resolve().parents[1] / "dist")).resolve()
shots = os.environ.get("CODE_RED_SCREENSHOTS")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=str(root), **kw)
    def log_message(self, *a): pass


srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_address[1]}"

SETUP = """
window.begin=(id,skills={},master=null)=>{const s=State.freshState(),L={b:'01',u:'02',c:'03',r:'04'}[id[0]];
 for(const k in s.nodes)s.nodes[k]='captured';for(const l in s.layers)for(const k in s.layers[l])s.layers[l][k]='captured';
 (L==='01'?s.nodes:s.layers[L])[id]='open';
 s.skills=Object.assign({stealth:[0,0,0,0],mesh:[0,0,0,0],fortress:[0,0,0,0]},skills);s.master=master;s.layer=Number(L);s.audio=false;State.save(s);
 showScreen('meshnet');Meshnet.switchLayer(L);openNodeScreen(id);BreachBoard.startBreach();showScreen('breach');return BreachBoard.getBreachState()};
window.T={e:'exploit',s:'stealth',d:'data',p:'payload'};
// Checkerboard with no matches. Any row can be replaced by a test.
window.grid=(rows={})=>{const base=['esesdp','dpdpes','sesedp','pdpdse','esesdp','dpdpes'];
 BreachBoard.setBoard(base.map((r,i)=>[...(rows[i]||r)].map(k=>({type:T[k]}))))};
window.play=(a,b)=>{window._done=false;return BreachBoard.attemptSwap({r:a[0],c:a[1]},{r:b[0],c:b[1]},()=>{window._done=true})};
window.S=()=>BreachBoard.getBreachState();
"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"), args=["--no-sandbox", "--mute-audio"])
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def boot():
        page.locator("#boot-gate").click()
        page.wait_for_timeout(800)
        page.evaluate(SETUP)

    page.goto(url)
    page.evaluate("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced',hints:false}))")
    page.reload()
    boot()
    ev = page.evaluate
    text = lambda sel: page.locator(sel).inner_text()
    def shot(name):
        if shots: page.screenshot(path=str(Path(shots) / f"bite-{name}.png"))
    def turn(n): ev("n=>{S().turnNumber=n;BreachBoard.renderBreachHUD();BreachBoard.renderBoard()}", n)
    status = lambda: text("#l3-modifier-status")

    # Every Layer 01 node explains itself before the fight.
    dossiers = ev("CONFIG.LAYERS['01'].nodes.map(n=>n.dossier)")
    assert all(dossiers) and len(set(dossiers)) == 8
    ev("begin('b1')"); assert not page.locator("#l3-modifier-status").is_visible()

    # Printer: previewed, then locked, both by rule and on screen.
    ev("begin('b2')"); turn(2); assert "ROW 4 LOCKS NEXT TURN" in status(), status()
    assert ev("BreachBoard.swapAllowed({r:3,c:0},{r:3,c:1})")
    turn(3); assert "ROW 4 LOCKED" in status(); shot("jam")
    assert page.locator('.breach-tile[data-jammed="true"]').count() == 6
    assert not ev("BreachBoard.swapAllowed({r:3,c:0},{r:2,c:0})") and ev("BreachBoard.swapAllowed({r:0,c:0},{r:0,c:1})")
    before = ev("S().turnNumber"); assert ev("play([3,0],[3,1])") is False and ev("S().turnNumber") == before
    turn(4); assert page.locator('.breach-tile[data-jammed="true"]').count() == 0
    print("ok   Printer")

    # Camera: leading with the same type twice costs 10, a new type costs nothing.
    def lead(last):
        ev("l=>{begin('b3');S().traitLast=l;S().telegraphCancelled=true;grid({0:'eesedp'})}", last)
        # (0,2)<->(0,3) makes three exploits. Read trace before cascades and the firewall resolve.
        assert ev("play([0,2],[0,3])"); page.wait_for_function("S().traitLast==='exploit'&&S().fwHp<S().fwHpMax||window._done")
        return ev("document.getElementById('ux-combat-log').textContent")
    ev("window.logs=[];new MutationObserver(()=>logs.push(document.getElementById('ux-combat-log').textContent)).observe(document.getElementById('ux-combat-log'),{childList:true,characterData:true,subtree:true})")
    for last, expected in (("stealth", False), ("exploit", True)):
        ev("logs.length=0"); lead(last); page.wait_for_function("window._done")
        assert ev("logs.some(t=>t.includes('MOTION SEEN'))") == expected, (last, ev("logs"))
    ev("begin('b3');S().traitLast='data';BreachBoard.renderBreachHUD()"); assert "DATA AGAIN = +10" in status()
    print("ok   Camera")

    # Intercom: says so when it lies, and the real move still lands.
    ev("begin('b5')"); assert "NEXT: SCAN" in text("#breach-telegraph") and "?" not in text("#breach-telegraph")
    ev("S().telegraphedMove='traceSpike'"); turn(2)
    line = text("#breach-telegraph"); assert "SCAN" in line and line.endswith("?") and "LYING" in status(), line
    shot("crosstalk")
    ev("BreachBoard.executeFirewallMove()"); assert ev("S().trace") == round(18 * ev("S().traceGainMult"))
    print("ok   Intercom")

    # Radio Desk shield, Radar sweep and Blast Door lockdown.
    ev("begin('b6');S().telegraphedMove='harden';BreachBoard.executeFirewallMove()"); assert ev("S().fwShield") == 12
    ev("begin('b7')"); turn(1); assert "COLUMN 4" in status() and page.locator('.breach-tile[data-swept="true"]').count() == 6
    shot("sweep")
    for column, hit in ((4, False), (1, True)):
        # Three exploits across columns 1-3. Turn 1 sweeps column 4, turn 3 sweeps column 2.
        ev("logs.length=0"); ev("t=>{begin('b7');S().turnNumber=t;S().telegraphCancelled=true;grid({0:'eesedp'})}", 1 if column == 4 else 3)
        assert ev("play([0,2],[0,3])"); page.wait_for_function("window._done")
        assert ev("logs.some(t=>t.includes('SWEEP HIT'))") == hit, (column, ev("logs"))
    ev("begin('b8')"); assert "×1.00" in status() and "TURN 4" in status(); turn(4); assert "×1.25" in status() and "TURN 7" in status()
    shot("lockdown")
    print("ok   Radio Desk, Radar, Blast Door")

    # The hint avoids punished matches while a safe one exists.
    for _ in range(25):
        ev("begin('b7')"); page.locator("#ux-breach-hint").click()
        bad = ev("""()=>{const B=BreachBoard,cells=[...document.querySelectorAll('.ux-hint')].map(e=>({r:+e.dataset.r,c:+e.dataset.c}));
        const cols=(a,b)=>{const g=B.getBoard().map(r=>r.slice());[g[a.r][a.c],g[b.r][b.c]]=[g[b.r][b.c],g[a.r][a.c]];const u=B.findMatches(g,new Set([a.r+','+a.c,b.r+','+b.c]));return u.length?B.scoreMatchRuns(g,u).cells.map(z=>z.c):null};
        if(!cols(...cells).includes(3))return false;
        for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [x,y] of [[r+1,c],[r,c+1]]){if(x>5||y>5)continue;const k=cols({r,c},{r:x,c:y});if(k&&!k.includes(3))return true}return false}""")
        assert not bad, "hint walked into the sweep"
    print("ok   hint")

    # Skills in duels.
    base = ev("begin('b8').traceGainMult")
    assert abs(ev("begin('b8',{stealth:[1,0,0,0]}).traceGainMult") - base * .85) < 1e-9
    ev("begin('b8',{fortress:[1,0,0,0]})"); page.wait_for_function("document.getElementById('breach-decay-text').textContent==='DECAY 0/125'")
    assert ev("BreachBoard.setDuelDecay(110)") == 110 and ev("S().decayTier") == 3
    ev("begin('b8',{stealth:[1,1,1,1]},'phantom')")
    for label in ("DELAYED", "CANCELLED"):
        assert label in text("#breach-telegraph"), text("#breach-telegraph")
        assert page.locator(".is-fw-intent").count() == 0
        ev("BreachBoard.executeFirewallDuelTurn()"); assert ev("S().decay") == 0
    assert "RAISES DECAY" in text("#breach-telegraph") and page.locator(".is-fw-intent").count() == 2

    def shield(skills, master=None, node="u4"):
        ev("([n,k,m])=>{begin(n,k,m);for(let i=0;;i++){if(i>3000)throw Error('no data board');const g=BreachBoard.generateBoard(),w=BreachBoard.pickFirewallDuelSwap(g),c=g.map(r=>r.slice());[c[w.a.r][w.a.c],c[w.b.r][w.b.c]]=[c[w.b.r][w.b.c],c[w.a.r][w.a.c]];const u=BreachBoard.findFirewallMatches(c);if(u.length&&u.every(x=>x.type==='data'))break}window._d=false;BreachBoard.executeFirewallDuelTurn(()=>{window._d=true})}", [node, skills, master])
        ev("window.peak=0;window._i=setInterval(()=>{peak=Math.max(peak,S().fwShield)},5)")
        page.wait_for_function("_d||S().ended"); ev("clearInterval(_i)"); return ev("peak")
    # On a board where the firewall's best move is a data match: 3+ tiles, two shield each.
    first = shield({}); assert first >= 6 and first <= 24, first
    assert 3 <= shield({"fortress": [0, 1, 0, 0]}) <= 24
    assert shield({"fortress": [1, 1, 1, 1]}, "citadel") == 0
    assert shield({}, None, "b4") == 0, "Layer 01 duels stay shield free"
    ev("begin('b6',{fortress:[1,1,1,1]},'citadel')"); assert ev("S().queue.includes('weakScan')&&!S().queue.includes('harden')")
    print("ok   duel skills")

    # One firewall turn can never do more than 40, however lucky the cascade.
    worst = 0
    for _ in range(12):
        ev("begin('r8');S().traceGainMult=50;window._d=false;BreachBoard.executeFirewallDuelTurn(()=>{window._d=true})")
        page.wait_for_function("_d||S().ended"); assert not ev("S().ended"); worst = max(worst, ev("S().decay"))
    assert worst == 40, worst
    print("ok   no one-turn kills")

    # Checkpoints: a trait fight resumes, and one saved before this update still loads.
    ev("sessionStorage.clear();begin('b3');State.save(State.load?State.load():State.get())"); ev("BreachBoard.startBreach()"); key = "codered_breach_checkpoint_v1"
    saved = ev("k=>sessionStorage.getItem(k)", key); assert '"trait":"watch"' in saved
    for legacy in (False, True):
        page.reload()
        # Edit after the reload: the game saves again as the page closes.
        if legacy:
            ev("""k=>{const c=JSON.parse(sessionStorage.getItem(k)),b=c.breach;for(const f of ['trait','traitLast','traitBypass','decayCapacity'])delete b[f];b.traceGainMult=1;b.fwHp=40;sessionStorage.setItem(k,JSON.stringify(c))}""", key)
        boot()
        page.locator("#ux-resume-command").click(); page.wait_for_timeout(500)
        assert ev("S().nodeId") == "b3" and ev("S().trait||null") == (None if legacy else "watch")
        assert page.locator("#l3-modifier-status").is_visible() != legacy
        if not legacy: ev("""()=>{const k='codered_breach_checkpoint_v1';if(!sessionStorage.getItem(k))throw Error('checkpoint gone')}""")
    print("ok   checkpoints")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 2 rule checks")
