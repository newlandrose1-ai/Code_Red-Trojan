"""Browser checks for phase 4: PING, KILL and FLUSH, paid for with Data matched in the fight.
Throwaway profile. Run after `npm run build`.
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
    data = lambda: ev("S().dataEarned")
    types = lambda: ev("BreachBoard.getBoard().map(r=>r.map(t=>t.type))")
    def shot(name):
        if shots: page.screenshot(path=str(Path(shots) / f"data-{name}.png"))
    def boot():
        page.locator("#boot-gate").click(); page.wait_for_timeout(800); ev(SETUP + ";window.sound=false")
    def fight(node, have=500):
        ev("n=>begin(n)", node); ev("d=>{S().dataEarned=d;S().fwHp=S().fwHpMax;BreachBoard.renderBreachHUD()}", have)
    def turn():
        assert ev("play()"); page.wait_for_function("_done||S().ended")

    page.goto(url)
    ev("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced',hints:false}))")
    page.reload(); boot()
    cost = ev("CONFIG.COMMANDS"); save = lambda: ev("localStorage.getItem('codered_save_v1')")

    # The button row fits, with finger-sized targets, on every phone size we support.
    for w, h in ((390, 844), (360, 740), (320, 568)):
        page.set_viewport_size({"width": w, "height": h}); fight("r8")
        bad = ev("""[...document.querySelectorAll('.ux-breach-tools button')].filter(b=>{const r=b.getBoundingClientRect();
          return r.width<44||r.height<44||r.right>innerWidth||r.left<0||b.scrollWidth>b.clientWidth+1}).map(b=>b.id)""")
        assert not bad, (w, bad)
        a, b = (page.locator(s).bounding_box() for s in ("#breach-node-name", "#ux-turn-count"))
        assert a["x"] + a["width"] <= b["x"] + 1, (w, a, b)
        assert ev("(()=>{const e=document.getElementById('breach-node-name');return e.scrollWidth<=e.clientWidth})()"), (w, "node name cut off")
        shot(str(w))
    page.set_viewport_size({"width": 390, "height": 844})
    print("ok   layout")

    # Too poor: refused, told why, nothing taken, nothing changed.
    fight("b1", 3); before = ev("JSON.stringify(S())")
    for c in ("ping", "kill", "flush"):
        assert page.locator(f"#cmd-{c}").get_attribute("data-ready") == "false"
        page.locator(f"#cmd-{c}").click(); assert f"NEEDS {cost[c]['cost']} DATA. YOU HAVE 3" in text("#toast"), text("#toast")
    assert ev("JSON.stringify(S())") == before and page.locator("#breach-board[data-flush]").count() == 0
    print("ok   refusals")

    # PING tells the truth: compare it with what the firewall then does.
    fight("b6"); saved = save()
    page.locator("#cmd-ping").click(); assert data() == 500 - cost["ping"]["cost"] and text("#breach-data-text") == str(data())
    line = text("#breach-telegraph"); assert line.count("\n") == 1 and "THEN: " in line, line
    promised = [line.split("THEN: ")[1].split(", ")[i].split(" +")[0] for i in (0, 1)]; shot("ping")
    page.locator("#cmd-ping").click(); assert "STILL RUNNING" in text("#toast") and data() == 490
    for want in promised:
        ev("S().trace=0;S().fwHp=S().fwHpMax"); ev("grid('eesedp')"); turn()
        if ev("S().ended"): break
        assert text("#breach-telegraph").startswith("NEXT: " + want), (want, text("#breach-telegraph"))
    ev("S().trace=0;S().fwHp=S().fwHpMax"); ev("grid('eesedp')"); turn(); assert "THEN" not in text("#breach-telegraph")
    # It beats the Intercom's lie. Cold Trail's delay and Mirror are shown honestly. Duels do not charge.
    fight("b5"); ev("S().turnNumber=2;BreachBoard.renderBreachHUD()"); assert "?" in text("#breach-telegraph")
    page.locator("#cmd-ping").click(); assert "?" not in text("#breach-telegraph") and "NEXT IS TRUE" in text("#l3-modifier-status")
    fight("b2"); ev("Object.assign(S(),{firstMoveDelayTurns:1,queue:['scan','harden','traceSpike'],queueIndex:0,telegraphedMove:'scan'});BreachBoard.runCommand('ping')")
    assert "THEN: SCAN +" in text("#breach-telegraph") and text("#breach-telegraph").endswith("HARDEN"), text("#breach-telegraph")
    fight("r2"); ev("BreachBoard.runCommand('ping')"); assert "COPIES YOU, COPIES YOU" in text("#breach-telegraph")
    fight("b8"); page.locator("#cmd-ping").click(); assert data() == 500 and "ALREADY LIT" in text("#toast")
    print("ok   ping")

    # KILL stops exactly one firewall move, in both kinds of fight, and gets dearer.
    fight("b1"); ev("grid('eesedp');S().telegraphedMove='traceSpike'")
    page.locator("#cmd-kill").click(); assert "CANCELLED" in text("#breach-telegraph"); shot("kill")
    first = cost["kill"]["cost"]; assert data() == 500 - first and text("#cmd-kill small") == str(first + cost["kill"]["rise"])
    page.locator("#cmd-kill").click(); assert data() == 500 - first, "cannot pay twice for the same move"
    turn(); assert ev("S().ended||S().trace===0"), ev("S().trace")
    fight("b8"); ev("grid('eesedp')"); page.locator("#cmd-kill").click(); turn()
    assert ev("S().ended||S().decay===0"), ev("S().decay")
    print("ok   kill")

    # FLUSH: one row, no free match, a legal match left behind. Specials and sealed cells stay.
    for node in ("b1", "b8", "c3", "r8"):
        for row in range(6):
            fight(node); ev("window.q=S().modifier?.quarantine||[]")
            keep = ev("r=>BreachBoard.getBoard()[r].map((t,c)=>t.type==='zeroday'||q.includes(r+','+c))", row)
            was = types(); t0 = ev("S().turnNumber")
            page.locator("#cmd-flush").click(); assert page.locator("#cmd-flush").get_attribute("aria-pressed") == "true"
            assert data() == 500, "no charge until a row is picked"
            page.locator(f'.breach-tile[data-r="{row}"][data-c="2"]').click(force=True); now = types()  # sealed tiles are aria-disabled, but a finger still lands
            if now == was: assert data() == 500 and "NOTHING SPENT" in text("#toast"); continue
            assert data() == 500 - cost["flush"]["cost"]
            assert [r for i, r in enumerate(was) if i != row] == [r for i, r in enumerate(now) if i != row]
            assert all((a == b) == k for a, b, k in zip(was[row], now[row], keep)), (was[row], now[row], keep)
            assert ev("BreachBoard.findMatches(BreachBoard.getBoard()).length") == 0 and ev("S().turnNumber") == t0
            if node == "b8": assert ev("!!S().intendedFirewallSwap")
    fight("b1"); was = types(); page.locator("#cmd-flush").click(); page.wait_for_timeout(450)
    amber = "rgb(255, 190, 115)"
    assert ev("[getComputedStyle(document.getElementById('breach-board')).outlineColor,getComputedStyle(document.getElementById('cmd-flush')).backgroundColor]") == [amber, amber]
    shot("flush"); page.locator("#cmd-flush").click()
    assert types() == was and data() == 500 and "CANCELLED" in text("#toast")
    page.locator("#cmd-flush").click(); page.locator('.breach-tile[data-r="0"][data-c="0"]').focus(); page.keyboard.press("Escape")
    assert page.evaluate("getActiveScreen()") == "breach" and page.locator("#breach-board[data-flush]").count() == 0
    page.locator("#cmd-flush").click(); ev("showScreen('meshnet');showScreen('breach')"); assert page.locator("#breach-board[data-flush]").count() == 0
    print("ok   flush")

    # A reload keeps what you paid for and what you spent. The save never moves during a fight.
    fight("b6"); saved = save(); ev("BreachBoard.runCommand('ping')"); ev("BreachBoard.runCommand('kill')")
    assert save() == saved; left = data(); page.reload(); boot(); page.locator("#ux-resume-command").click()
    assert data() == left and "THEN: " in text("#breach-telegraph") and "CANCELLED" in text("#breach-telegraph")
    assert text("#cmd-kill small") == str(first + cost["kill"]["rise"])
    # A fight saved before this update has none of the new fields.
    page.reload(); boot()
    ev("()=>{const k='codered_breach_checkpoint_v1',c=JSON.parse(sessionStorage.getItem(k));delete c.breach.pingUntil;delete c.breach.commandUses;c.breach.telegraphCancelled=false;sessionStorage.setItem(k,JSON.stringify(c))}")
    page.evaluate("showScreen('hero')"); page.locator("#ux-resume-command").click()
    assert text("#cmd-kill small") == str(first) and "THEN" not in text("#breach-telegraph"); ev("BreachBoard.runCommand('kill')"); assert data() == left - first
    # Banked Data: spending only lowers this fight's haul.
    def banked(spend):
        fight("b1", 200)
        if spend: ev("BreachBoard.runCommand('kill')")
        ev("BreachBoard.endBreach('WIN')"); page.wait_for_function("getActiveScreen()==='result'"); return ev("State.get().data")
    full = banked(False); assert full - banked(True) == first
    print("ok   reload, old checkpoint and payout")

    # SITE 7 notices, including Mirror losing its place.
    for c in ("ping", "kill"):
        fight("b1"); ev("S().turnNumber=3;S().trace=0"); ev("c=>BreachBoard.runCommand(c)", c); ev("BreachBoard.siteTurn()")
        assert text("#screen-tip").removeprefix("SITE7: ") in ev("c=>CONFIG.SITE7[c]", c)
    fight("r2"); ev("S().turnNumber=3;S().fwHp=S().fwHpMax=9999;BreachBoard.setBoard(['sspssd','dpspee','sesedp','pdpdse','esesdp','dpdpes'].map(r=>[...r].map(k=>({type:T[k]}))))")
    ev("window._done=false;BreachBoard.attemptSwap({r:0,c:2},{r:1,c:2},()=>{window._done=true})"); page.wait_for_function("_done")
    said = text("#screen-tip").removeprefix("SITE7: "); assert said in ev("[...CONFIG.SITE7.mirrorSkip,...CONFIG.SITE7.warn,...CONFIG.SITE7.critical]"), said
    print("ok   SITE 7 reacts")
    fight("b1"); page.locator("#ux-breach-help").click(); shot("guide")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 4 data command checks")
