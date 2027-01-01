"""Browser checks for phase 6: cosmetic infection after a trace loss, purged by any win.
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
        if shots: page.screenshot(path=str(Path(shots) / f"infect-{name}.png"))
    def boot():
        page.locator("#boot-gate").click(); page.wait_for_timeout(800); ev(SETUP + ";window.sound=false")
    def fight(node, have=500):
        ev("n=>begin(n)", node); ev("d=>{S().dataEarned=d;S().fwHp=S().fwHpMax;BreachBoard.renderBreachHUD()}", have)
    def turn():
        assert ev("play()"); page.wait_for_function("_done||S().ended")

    save = lambda: ev("localStorage.getItem('codered_save_v1')")
    level = lambda: ev("BreachBoard.infection()")
    stored = lambda: ev("localStorage.getItem('codered_infection_v1')")
    def finish(outcome, node="b2", bribe=0):
        ev("([n,b])=>{begin(n);openNodeScreen(n);BreachBoard.startBreach(b);showScreen('breach')}", [node, bribe])
        ev("o=>BreachBoard.endBreach(o)", outcome); page.wait_for_function("getActiveScreen()==='result'")
    def tip(): return text("#screen-tip")
    overlay = lambda: ev("""(()=>{const e=document.getElementById('overlay-infection'),c=getComputedStyle(e);return c.display!=='none'&&Number(c.opacity)>0&&e.childElementCount})()""")

    page.goto(url)
    ev("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced',hints:false}))")
    page.reload(); boot()
    LABELS = """()=>{const o={};for(const s of ['hero','meshnet','node']){if(s==='node')openNodeScreen('b2');else showScreen(s);
      o[s]=[...document.querySelectorAll('#screen-'+s+' button')].filter(b=>b.offsetParent).map(b=>b.textContent.trim())}return o}"""

    # Clean to begin with. Quitting does not infect.
    finish("BAIL"); assert level() == 0 and stored() is None and not overlay()
    clean = ev(LABELS)  # no fight in progress, so no RESUME button
    print("ok   clean start")

    # One level per loss, three at most. The save is exactly what it would have been.
    before = None
    for want in (1, 2, 3, 3):
        finish("TRACED"); assert level() == want == int(stored())
        assert f"INFECTED {want}/3" in text("#ux-result-route"), text("#ux-result-route")
        assert "infect" not in save().lower()
        if before: assert save() == before
        before = save()
        page.wait_for_timeout(700); assert overlay() == [0, 16, 34, 60][want]; shot(f"result{want}")
        # Nothing you act on changes: button labels, prices, rewards.
        assert ev(LABELS) == clean, want
        ev("showScreen('hero')"); assert f"INFECTED {want}/3" in ev("document.getElementById('hero-eyebrow').textContent"); page.wait_for_timeout(350); shot(f"hero{want}")
        ev("openNodeScreen('b2')"); shown, label = text("#node-title"), page.locator("#node-title").get_attribute("aria-label")
        assert (shown == "PRINTER" and label is None) if want == 1 else (shown != "PRINTER" and label == "PRINTER"), (want, shown, label)
        assert sum(a != b for a, b in zip(shown, "PRINTER")) == [0, 0, 1, 3][want]
        page.wait_for_timeout(350); shot(f"node{want}")
        # The pixels stay in the page margins.
        out = ev("[...document.querySelectorAll('#overlay-infection i')].filter(i=>{const r=i.getBoundingClientRect();return !(r.right<=16||r.left>=innerWidth-16)}).length")
        assert out == 0, out
    print("ok   levels")

    # SITE 7 takes every second help line in the menus, never all of them.
    spoke = []
    for s in ("meshnet", "node", "meshnet", "node"):
        ev("s=>s==='node'?openNodeScreen('b2'):showScreen(s)", s); spoke.append(tip().startswith("SITE7: "))
        if spoke[-1]: assert tip().removeprefix("SITE7: ") in ev("CONFIG.SITE7.infected3")
    assert sorted(spoke) == [False, False, True, True], spoke
    # Fights are spotless.
    ev("begin('b2')"); assert overlay() is False and "TRACE" in tip() and text("#breach-node-name").startswith("PRINTER"); shot("fight")
    assert "NEXT: SCAN" in text("#breach-telegraph")
    # It survives a reload, and junk in the slot is ignored.
    page.reload(); page.wait_for_timeout(300); assert level() == 3; boot()
    for junk in ("9", "-2", "x", "1.5", ""):
        ev("j=>localStorage.setItem('codered_infection_v1',j)", junk); page.reload(); assert level() in (0, 3) and level() == (3 if junk == "9" else 0), (junk, level())
    print("ok   menus, fights, reload")

    # CRT off and low effects switch the pixels off.
    boot(); ev("localStorage.setItem('codered_infection_v1','3')"); page.reload(); boot(); page.wait_for_timeout(700)
    ev("showScreen('meshnet')"); assert overlay() == 60
    for key, value in (("uxCrt", "off"), ("uxPerformance", "low")):
        was = ev("k=>document.documentElement.dataset[k]", key)
        ev("([k,v])=>document.documentElement.dataset[k]=v", [key, value]); assert overlay() is False, key
        ev("([k,v])=>document.documentElement.dataset[k]=v", [key, was])
    assert ev("getComputedStyle(document.getElementById('overlay-infection'),'::after').display") == "none", "no tear with reduced motion"
    # Any win clears it: a replay, or one you paid for.
    for bribe in (0, 100):
        ev("localStorage.setItem('codered_infection_v1','3')"); page.reload(); boot(); assert level() == 3
        finish("WIN", bribe=bribe); assert level() == 0 and stored() is None and "INFECTION PURGED" in text("#ux-result-route")
        assert text("#result-site7").removeprefix("SITE7: ") in ev("p=>CONFIG.SITE7[p]", "bribeWin" if bribe else "purge"); shot("purged")
        ev("openNodeScreen('b2')"); assert text("#node-title") == "PRINTER" and page.locator("#node-title").get_attribute("aria-label") is None
        assert ev("document.getElementById('hero-eyebrow').textContent") == "SITE 7 // RESIDENT PROCESS"
    finish("WIN"); assert "PURGED" not in text("#ux-result-route")
    # Three levels fit a small phone.
    page.set_viewport_size({"width": 320, "height": 568})
    for _ in range(3): finish("TRACED")
    ev("showScreen('hero')"); page.wait_for_timeout(700); shot("320")
    assert ev("(()=>{const e=document.getElementById('hero-eyebrow'),r=document.createRange();r.selectNodeContents(e);const b=r.getBoundingClientRect();return b.left>=0&&b.right<=innerWidth&&b.height<30})()")
    print("ok   settings and purge")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 6 infection checks")
