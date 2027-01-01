"""Browser checks for phase 3: shell log, SITE 7's lines, exit codes and the hum.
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
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),
                                args=["--no-sandbox", "--mute-audio", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    ev = page.evaluate
    text = lambda sel: page.locator(sel).inner_text()
    def shot(name):
        if shots: page.screenshot(path=str(Path(shots) / f"voice-{name}.png"))
    def boot():
        page.locator("#boot-gate").click(); page.wait_for_timeout(800); ev(SETUP)

    page.goto(url)
    # An existing player's settings have no hum entry. It should default to on.
    ev("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced',hints:false}))")
    page.reload(); boot()

    # Every line is short enough, and fits beside BACK on the narrowest phone.
    pools = ev("(()=>{const {maxChars,nodes,...p}=CONFIG.SITE7;return [maxChars,[...Object.values(nodes),...Object.values(p).flat()]]})()")
    limit, every = pools
    # Worst case for the receipt lines: the longest device name and big numbers.
    longest = max(ev("Object.values(CONFIG.LAYERS).flatMap(l=>l.nodes.map(n=>n.name.toLowerCase()))"), key=len)
    every = [t.replace("{turn}", "88").replace("{n}", "888").replace("{spent}", "88888").replace("{where}", longest) for t in every]
    assert all(0 < len(t) <= limit for t in every), [t for t in every if len(t) > limit]
    assert len(set(every)) == len(every)
    assert ev("Object.keys(CONFIG.SITE7.nodes).every(id=>Object.values(CONFIG.LAYERS).some(l=>l.nodes.some(n=>n.id===id)))")
    page.set_viewport_size({"width": 320, "height": 568}); ev("window.sound=false;begin('b1')")
    tall = ev("""lines=>{const t=document.getElementById('screen-tip'),c=document.getElementById('global-breadcrumb').getBoundingClientRect().top,bad=[];
      for(const l of lines){BreachBoard.siteSay(l);const r=document.createRange();r.selectNodeContents(t);const b=r.getBoundingClientRect();if(b.bottom>c+1||b.top<0||b.right>innerWidth)bad.push([l,b.bottom,c])}return bad}""", every)
    assert not tall, tall
    shot("320")
    page.set_viewport_size({"width": 390, "height": 844})
    print(f"ok   {len(every)} lines fit at 320px")

    # Turn one is real help. SITE 7 takes the line over after it, then hands it back.
    ev("seen.length=0;begin('b6')")
    lines = ev("lines()"); assert "TRACE" in text("#screen-tip")
    assert lines[0] == "> connect radio_desk .. OK", lines
    hp = ev("S().fwHp"); ev("S().telegraphedMove='scan';grid('eesedp')")
    assert ev("play()"); page.wait_for_function("_done")
    cmd = ev("lines('cmd')")[1]; assert cmd.startswith("> inject exploit x3 .. 12 DMG"), cmd
    assert any(t.startswith("< SCAN .. +") and t.endswith("TRACE") for t in ev("lines('fw')")), ev("lines()")
    assert text("#screen-tip") == "SITE7: nobody has used this channel since 1987."
    assert page.locator("#ux-combat-log > div").count() == 3
    box = ev("(()=>{const l=document.getElementById('ux-combat-log'),a=l.getBoundingClientRect(),b=l.lastElementChild.getBoundingClientRect();return [b.bottom<=a.bottom,a.height]})()")
    assert box[0] and box[1] == 62, box
    assert ev("getComputedStyle(document.querySelector('#ux-combat-log [data-kind=site7]')).textTransform") == "none"
    shot("turn")
    # Long lines drop whole older lines, so nothing is ever half cut.
    page.set_viewport_size({"width": 320, "height": 568})
    ev("begin('c8');for(const l of CONFIG.SITE7.warn)BreachBoard.siteSay(l)")
    assert ev("(()=>{const l=document.getElementById('ux-combat-log');return l.firstElementChild.getBoundingClientRect().top>=l.getBoundingClientRect().top+5})()")
    page.set_viewport_size({"width": 390, "height": 844})
    ev("showScreen('meshnet')"); assert "SITE7" not in text("#screen-tip")
    print("ok   shell log and help line")

    # At most one SITE 7 line a turn, and it never disturbs the game's dice or the save.
    for node in ("b1", "b8", "c8"):
        ev("n=>begin(n)", node); counts = []
        save = ev("localStorage.getItem('codered_save_v1')")
        for _ in range(8):
            if ev("S().ended"): break
            ev("seen.length=0"); ev("S().fwHp=S().fwHpMax=9999;BreachBoard.setDuelDecay(0);S().trace=0")
            if not ev("play()"): break
            page.wait_for_function("_done||S().ended"); counts.append(len(ev("lines('site7')")))
        assert counts and max(counts) <= 1 and counts[0] == 1, (node, counts)
        if not ev("S().ended"): assert ev("localStorage.getItem('codered_save_v1')") == save
    # One synchronous block, so background flicker effects cannot add rolls of their own.
    assert ev("""()=>{begin('b1');const R=Math.random;let rolls=0;Math.random=()=>{rolls++;return R()};
      for(let t=2;t<12;t++){S().turnNumber=t;S().trace=t*8;BreachBoard.siteTurn()}Math.random=R;return rolls}""") == 0
    ev("begin('b1');S().turnNumber=5;S().trace=80;BreachBoard.siteTurn()"); shot("critical")
    assert ev("CONFIG.SITE7.critical").count(text("#screen-tip").removeprefix("SITE7: ")) == 1
    ev("begin('b1',true);S().turnNumber=2;BreachBoard.siteTurn()"); assert text("#screen-tip").removeprefix("SITE7: ") in ev("CONFIG.SITE7.replay")
    print("ok   one line a turn, no dice or save touched")

    for node, outcome, code, pool in (("b1", "WIN", "EXIT 0 // NODE OWNED", "win"), ("b8", "WIN", "EXIT 0 // NODE OWNED", "winExit"),
                                      ("b1", "TRACED", "EXIT 137 // KILLED BY TRACE", "traced"), ("b8", "TRACED", "EXIT 137 // KILLED BY DECAY", "traced"),
                                      ("b1", "BAIL", "EXIT 130 // STOPPED BY USER", "bail")):
        ev("n=>begin(n)", node); ev("o=>BreachBoard.endBreach(o)", outcome); page.wait_for_timeout(450)
        assert text("#result-exit") == code, text("#result-exit")
        assert text("#result-site7").removeprefix("SITE7: ") in ev("p=>CONFIG.SITE7[p]", pool)
        assert text("#result-title") == {"WIN": "BREACH COMPLETE", "TRACED": "SIGNAL LOST" if node == "b8" else "TRACE DETECTED", "BAIL": "DISCONNECTED"}[outcome]
        page.wait_for_timeout(900 if shots else 0); shot(f"exit-{node}-{outcome.lower()}")
    print("ok   exit codes")

    # Hum: measure what actually reaches the output.
    LEVEL = """async r=>{const h=BreachBoard.hum,s=S();s.trace=r;BreachBoard.renderBreachHUD();await new Promise(x=>setTimeout(x,1900));
      if(!h.nodes)return null;const c=h.nodes.out.context,a=c.createAnalyser();a.fftSize=8192;h.nodes.out.connect(a);await new Promise(x=>setTimeout(x,500));
      const d=new Float32Array(8192);let sum=0,peak=0;for(let i=0;i<5;i++){a.getFloatTimeDomainData(d);for(const v of d){sum+=v*v;peak=Math.max(peak,Math.abs(v))}await new Promise(x=>setTimeout(x,120))}
      h.nodes.out.disconnect(a);return {state:c.state,rms:Math.sqrt(sum/(5*8192)),peak,apart:h.nodes.b.detune.value-h.nodes.a.detune.value}}"""
    ev("window.sound=true;begin('b1')")
    calm, hot = ev(LEVEL, 0), ev(LEVEL, 90)
    assert calm["state"] == "running" and calm["rms"] > .005, calm
    assert hot["rms"] > calm["rms"] * 1.8 and hot["apart"] > 120 > 20 > calm["apart"] and hot["peak"] < .6, (calm, hot)
    assert ev("BreachBoard.hum.shrieked")
    print(f"ok   hum: calm {calm['rms']:.3f}, near death {hot['rms']:.3f}, {hot['apart']:.0f} cents apart")
    ev("showScreen('hero')"); assert ev("BreachBoard.hum.nodes") is None
    page.locator('[data-hero-command="settings"]').click(); assert page.locator("#ux-hum").is_checked()
    page.locator("#ux-hum").uncheck(); shot("settings"); page.locator("#ux-settings-done").click()
    ev("begin('b1')"); assert ev("BreachBoard.hum.nodes") is None
    page.reload(); boot(); ev("begin('b1')"); assert ev("BreachBoard.hum.nodes") is None
    ev("showScreen('hero')"); page.locator('[data-hero-command="settings"]').click(); page.locator("#ux-hum").check(); page.locator("#ux-settings-done").click()
    ev("begin('b1')"); assert ev("!!BreachBoard.hum.nodes")
    ev("SFX.toggleMute()") if ev("typeof SFX!=='undefined'") else page.evaluate("State.get().audio=false;BreachBoard.hum.update()")
    assert ev("BreachBoard.hum.nodes") is None, "mute must stop the hum"
    print("ok   hum switch, mute and leaving the fight")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 3 voice checks")
