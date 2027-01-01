"""Browser checks for phase 5: bribing the firewall with banked Data, and the receipts.
Throwaway profile. Run after `npm run build`.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json, os, threading, http.server, socketserver

root = Path(os.environ.get("CODE_RED_ROOT", Path(__file__).resolve().parents[1] / "dist")).resolve()
shots = os.environ.get("CODE_RED_SCREENSHOTS")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=str(root), **kw)
    def log_message(self, *a): pass


srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_address[1]}"

SETUP = """
window.S=()=>BreachBoard.getBreachState();
window.begin=(id,captured=false)=>{const s=State.freshState(),L={b:'01',u:'02',c:'03',r:'04'}[id[0]];
 for(const k in s.nodes)s.nodes[k]='captured';for(const l in s.layers)for(const k in s.layers[l])s.layers[l][k]='captured';
 if(!captured)(L==='01'?s.nodes:s.layers[L])[id]='open';s.layer=4;s.audio=window.sound!==false;State.save(s);
 showScreen('meshnet');Meshnet.switchLayer(L);openNodeScreen(id);BreachBoard.startBreach();showScreen('breach')};
window.T={e:'exploit',s:'stealth',d:'data',p:'payload'};
window.grid=first=>BreachBoard.setBoard([first,'dpdpes','sesedp','pdpdse','esesdp','dpdpes'].map(r=>[...r].map(k=>({type:T[k]}))));
window.play=()=>{const B=BreachBoard,g=B.getBoard();for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [x,y] of [[r,c+1],[r+1,c]]){
 if(x>5||y>5||!B.swapAllowed({r,c},{r:x,c:y}))continue;[g[r][c],g[x][y]]=[g[x][y],g[r][c]];const ok=B.findMatches(g,new Set([r+','+c,x+','+y])).length;
 [g[r][c],g[x][y]]=[g[x][y],g[r][c]];if(ok){window._done=false;return B.attemptSwap({r,c},{r:x,c:y},()=>{window._done=true})}}return false};
window.seen=[];new MutationObserver(l=>l.forEach(m=>m.addedNodes.forEach(n=>n.dataset&&seen.push(n)))).observe(document.getElementById('ux-combat-log'),{childList:true});
window.lines=kind=>seen.filter(n=>!kind||n.dataset.kind===kind).map(n=>n.textContent);
"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"), args=["--no-sandbox", "--mute-audio"])
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    ev = page.evaluate
    text = lambda sel: page.locator(sel).inner_text()
    bank = lambda: ev("State.get().data")
    types = lambda: ev("BreachBoard.getBoard().map(r=>r.map(t=>t.type))")
    def shot(name):
        if shots: page.screenshot(path=str(Path(shots) / f"bribe-{name}.png"))
    def boot():
        page.locator("#boot-gate").click(); page.wait_for_timeout(800); ev(SETUP + ";window.sound=false")
    def fight(node, have=500):
        ev("n=>begin(n)", node); ev("d=>{S().dataEarned=d;S().fwHp=S().fwHpMax;BreachBoard.renderBreachHUD()}", have)
    def turn():
        assert ev("play()"); page.wait_for_function("_done||S().ended")

    saved = lambda: ev("JSON.parse(localStorage.getItem('codered_save_v1'))")
    def visit(node, have=1000, captured=False, keep=False):
        ev("""([id,have,captured,keep])=>{const old=State.get().bribes;begin(id,captured);BreachBoard.endBreach('BAIL')
          ;const s=State.get();s.data=have;if(keep)s.bribes=old;State.save(s)}""", [node, have, captured, keep])
        page.wait_for_function("getActiveScreen()==='result'"); ev("n=>{showScreen('meshnet');openNodeScreen(n)}", node)
    def finish(outcome):
        ev("o=>BreachBoard.endBreach(o)", outcome); page.wait_for_function("getActiveScreen()==='result'")
    said = lambda sel="#result-site7": text(sel).removeprefix("SITE7: ")

    page.goto(url)
    ev("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced',hints:false}))")
    # A save from before bribes, with money in it, loads intact and has no receipts.
    page.reload(); boot()
    ev("begin('b1')"); old = saved(); old.pop("bribes"); old["data"] = 777
    # Plant each save before the game opens. It saves on page close, which would overwrite a later write.
    def load(save):
        ctx = browser.new_context(storage_state={"cookies": [], "origins": [{"origin": url, "localStorage": [{"name": "codered_save_v1", "value": json.dumps(save)}]}]})
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
        tab = ctx.new_page(); tab.goto(url); state = tab.evaluate("State.get()"); ctx.close(); return state
    now = load(old); got = now.pop("bribes")
    assert got == {"nodes": {}, "spent": 0, "last": None} and now == old, (got, now, old)
    # Broken or hand-edited receipts are cleaned up, not crashed on.
    assert load({**old, "bribes": {"nodes": {"b1": 2.9, "zz": 4, "b2": -3, "b3": "x"}, "spent": -5, "last": "zz"}})["bribes"] == {"nodes": {"b1": 2}, "spent": 0, "last": "b1"}
    for junk in ("x", 5, [], {"nodes": None}): assert load({**old, "bribes": junk})["bribes"]["nodes"] == {}
    print("ok   old and broken saves")

    # Layout on every phone size, armed and not.
    for w, h in ((390, 844), (360, 740), (320, 568)):
        page.set_viewport_size({"width": w, "height": h}); visit("c8", 5000)
        for armed in (False, True):
            if armed: page.locator("#node-bribe-btn").click()
            page.wait_for_timeout(350)  # the card slides in
            bad = ev("""['node-breach-btn','node-bribe-btn','node-bribe-note'].filter(i=>{const e=document.getElementById(i),r=e.getBoundingClientRect();
              return r.left<0||r.right>innerWidth||e.scrollWidth>e.clientWidth+1||(i!=='node-bribe-note'&&r.height<44)})""")
            assert not bad, (w, armed, bad)
            page.locator("#node-bribe-note").scroll_into_view_if_needed()
            # Scrolled content must not show through the header.
            assert ev("""(()=>{const s=document.getElementById('screen-node'),b=document.getElementById('global-breadcrumb').getBoundingClientRect().bottom;
              return s.scrollTop>0&&s.getBoundingClientRect().top+parseFloat(getComputedStyle(s).clipPath.match(/[0-9.]+/)[0])>=b})()"""), w
            shot(f"{w}-{armed}")
    page.set_viewport_size({"width": 390, "height": 844})
    print("ok   layout")

    # Too poor: told why, cannot arm, cannot be charged.
    visit("b1", 99); page.locator("#node-bribe-btn").click(force=True)
    assert "NEEDS 100 DATA. YOU HAVE 99" in text("#toast") and text("#node-breach-btn") == "INITIATE BREACH"
    page.locator("#node-breach-btn").click(); assert bank() == 99 and ev("S().bribed") is None
    # Arming is free and reversible. Leaving forgets it.
    visit("b1"); page.locator("#node-bribe-btn").click(); assert text("#node-breach-btn") == "PAY 100 DATA + BREACH" and bank() == 1000
    page.locator("#node-bribe-btn").click(); assert text("#node-breach-btn") == "INITIATE BREACH"
    page.locator("#node-bribe-btn").click(); ev("showScreen('meshnet');openNodeScreen('b1')"); assert text("#node-breach-btn") == "INITIATE BREACH"
    page.locator("#node-breach-btn").click(); assert bank() == 1000 and ev("S().bribed") is None
    plain = ev("S().traceGainMult")
    print("ok   refusals and second thoughts")

    # Paid once, even on a double tap, written to the save at once, and it does what it says.
    visit("b1"); page.locator("#node-bribe-btn").click()
    ev("()=>{const b=document.getElementById('node-breach-btn');b.click();b.click()}")
    assert bank() == 900 and saved()["data"] == 900 and saved()["bribes"] == {"nodes": {"b1": 1}, "spent": 100, "last": "b1"}, saved()["bribes"]
    assert abs(ev("S().traceGainMult") - plain * .67) < 1e-9
    log = text("#ux-combat-log"); assert "> bribe bunker_pc .. -100 DATA" in log and "RECEIPT 0001 FILED" in log, log
    fit = """(()=>{const l=document.getElementById('ux-combat-log');return l.firstElementChild.getBoundingClientRect().top>=l.getBoundingClientRect().top+5})()"""
    assert ev(fit), "first shell line is cut"
    page.wait_for_timeout(2600); shot("fight"); shown = int(text("#breach-telegraph").split("+")[1].split()[0])
    ev("S().fwHp=S().fwHpMax=9999;grid('eedsed')"); ev("S().queue=['scan','scan','scan']")
    ev("BreachBoard.finalizePlayerTurn(()=>{})"); assert ev("S().trace") == shown == 5, (ev("S().trace"), shown)
    # A reload keeps the bribe and does not charge again.
    visit("b6"); page.locator("#node-bribe-btn").click(); page.locator("#node-breach-btn").click()
    gain, cash = ev("S().traceGainMult"), bank(); page.reload(); boot(); page.locator("#ux-resume-command").click()
    assert bank() == cash == 900 and ev("S().traceGainMult") == gain and ev("S().bribed") == 100
    print("ok   payment")

    # No refunds, no records, no mastery. The campaign still moves on.
    finish("BAIL"); assert bank() == 900 and said() in ev("CONFIG.SITE7.bribeBail")
    visit("c1", 1000); page.locator("#node-bribe-btn").click(); assert text("#node-breach-btn") == "PAY 150 DATA + BREACH"
    page.locator("#node-breach-btn").click(); finish("WIN"); s = saved()
    assert s["layers"]["03"]["c1"] == "captured" and "c1" not in s["records"] and "NO RECORD SET" in text("#ux-result-route")
    assert s["data"] == 850 + 34 and said() in ev("CONFIG.SITE7.bribeWin"), s["data"]; shot("win")
    visit("c1", 1000); page.locator("#node-breach-btn").click(); finish("WIN"); assert "c1" in saved()["records"]
    visit("b1"); page.locator("#node-bribe-btn").click(); page.locator("#node-breach-btn").click(); finish("TRACED"); assert said() in ev("CONFIG.SITE7.bribeTraced")
    print("ok   no refunds, no records")

    # Dearer each time on the same device, normal elsewhere, double at a gate. Receipts stay for good.
    visit("b1", 5000, keep=True); assert text("#node-bribe-btn") == "BRIBE FIREWALL · 200 DATA" and "1 receipt on file. 100 data." in text("#node-receipts"), text("#node-receipts")
    page.locator("#node-bribe-btn").click(); page.locator("#node-breach-btn").click(); assert bank() == 4800
    assert [ev("i=>BreachBoard.bribePrice(Object.values(CONFIG.LAYERS).flatMap(l=>l.nodes).find(n=>n.id===i))", n) for n in ("b1", "b2", "b8", "r8")] == [300, 100, 200, 360]
    page.reload(); boot(); assert saved()["bribes"] == {"nodes": {"b1": 2}, "spent": 300, "last": "b1"}
    fill = lambda pool: [l.replace("{n}", "2").replace("{spent}", "300").replace("{where}", "bunker pc").replace("{turn}", "9") for l in ev("p=>CONFIG.SITE7[p]", pool)]
    heard = set()
    for _ in range(4):
        visit("b2", keep=True); page.locator("#node-breach-btn").click(); finish("WIN"); heard.add(said() in fill("receipt"))
    assert heard == {True, False}, heard
    visit("b2", keep=True); page.locator("#node-breach-btn").click(); idle = []
    for t in (5, 9, 13, 17):
        ev("t=>{S().turnNumber=t;S().trace=0;BreachBoard.siteTurn()}", t); idle.append(said("#screen-tip") in fill("receipt"))
    assert sorted(idle) == [False, False, True, True], idle
    print("ok   prices and receipts")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 5 bribe checks")
