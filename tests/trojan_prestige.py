"""Checks the 100 level run, prestige, its chevrons and colours, and old saves."""
import functools, http.server, json, os, threading, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
DIST = Path(__file__).resolve().parents[1] / "dist"; SHOTS = os.environ.get("CODE_RED_SCREENSHOTS")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(DIST)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}"; KEY = "codered_terminal_v1"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"), args=["--no-sandbox", "--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]); errs = []
    def start(w=390, h=844, save=None, calm=False, webgl=True, extra=None, ngx={"signedIn": False, "ngx": False}):
        ls = [{"name": k, "value": v} for k, v in {**({KEY: json.dumps(save)} if save else {}), "codered_terminal_speed_v1": json.dumps({"q": 0, "done": True, "at": 4e12}), **(extra or {})}.items()]
        c = b.new_context(viewport={"width": w, "height": h}, has_touch=True, reduced_motion="reduce" if calm else "no-preference", storage_state={"cookies": [], "origins": [{"origin": URL, "localStorage": ls}]})
        if not webgl: c.add_init_script("const o=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){return k==='webgl'?null:o.call(this,k,...a)}")
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); g.on("console", lambda m: errs.append(m.text) if m.type == "error" and ngx is not None else None)
        CORS = {"access-control-allow-origin": URL, "access-control-allow-credentials": "true"}
        ask = lambda r: r.abort() if ngx is None else r.fulfill(status=200, headers=CORS, content_type="application/json", body=json.dumps(ngx))
        g.route("**/*", lambda r: r.continue_() if r.request.url.startswith(URL) else ask(r) if r.request.url == "https://thefineline.io/api/entitlement" else errs.append("outside request " + r.request.url) or r.abort())
        g.goto(URL + "/terminal.html"); g.wait_for_function("window.TROJAN&&TROJAN.blocks"); return g
    words = lambda g: [x.get_attribute("aria-label") for x in g.locator("#taps button").all()]
    tap = lambda g, name: g.get_by_role("button", name=name, exact=True).click()
    ready = lambda g: g.wait_for_function("TROJAN.scene==='play'&&!TROJAN.busy", timeout=20000)
    saved = lambda g: json.loads(g.evaluate("k=>localStorage.getItem(k)", KEY) or "null")
    def shot(g, name):
        if SHOTS: g.screenshot(path=f"{SHOTS}/{name}.png")
    def drag(g, dy):
        g.mouse.move(200, 600 if dy < 0 else 200); g.mouse.down(); g.mouse.move(200, (600 if dy < 0 else 200) + dy, steps=8); g.mouse.up(); g.wait_for_timeout(700)
    def swipe(g, a, c):
        # Real pointer, aimed at the curved glass: find the screen spot that maps to the tile.
        xy = g.evaluate("""async i=>{const B=TROJAN.board,r=document.querySelector('#tube').getBoundingClientRect(),K=document.querySelector('#plain')?0:TROJAN.fx.bend;
          let tx=(B.x+(i%7+.5)*B.s)/r.width*2-1,ty=(B.y+((i/7|0)+.5)*B.s)/r.height*2-1,x=tx,y=ty;
          for(let k=0;k<8;k++){x=tx/((1+K*y*y)*(1+K*.1));y=ty/(1+K*.62*x*x)}return [r.left+(x+1)/2*r.width,r.top+(y+1)/2*r.height]}""", a)
        s = g.evaluate("TROJAN.board.s"); g.mouse.move(*xy); g.mouse.down(); g.mouse.move(xy[0] + (c - a == 1) * s * .7, xy[1] + (c - a == 7) * s * .7, steps=3); g.mouse.up()

    OUT, NO, YES = {"signedIn": False, "ngx": False}, {"signedIn": True, "ngx": False}, {"signedIn": True, "ngx": True}
    SAVE = lambda top, **k: {"v": 1, "top": top, "stars": {str(i): 2 for i in range(top)}, "score": 5, **k}
    asked = lambda g, want: g.wait_for_function("w=>document.querySelector('#say').textContent.includes(w)", arg=want, timeout=5000)
    gold = lambda g: g.evaluate("[0,1,2,3].map(TROJAN.goldOpen)")
    def rung(g, k, n): g.evaluate("n=>{TROJAN.map();TROJAN.ui.scroll=n*56}", n); g.wait_for_timeout(150); g.locator(f'[aria-label^="Gold rung {k + 1}"]').click()

    import re
    FULL = lambda n, **k: {**SAVE(n, **k), "stars": {str(i): 2 for i in range(1, n + 1)}}
    win = "()=>{const q=TROJAN.game;q.goals.forEach(x=>{x.n=1;x.left=0});TROJAN.hud.goals.forEach(x=>x.left=0);TROJAN.swap(...q.best())}"
    hot = lambda g: g.evaluate("document.querySelector('#case').style.getPropertyValue('--hot')")
    n = lambda g: g.evaluate("[TROJAN.prestige(),TROJAN.save.top]")
    has = lambda g, w: g.wait_for_function("w=>[...document.querySelectorAll('#taps button')].some(b=>b.ariaLabel===w)", arg=w, timeout=40000)

    # Beat level 100: you choose when to go round again. Nothing is lost if you close the game first.
    g = start(save=SAVE(100), ngx=NO); assert n(g) == [0, 100] and words(g)[0] == "CONTINUE"; green = hot(g); tap(g, "CONTINUE"); ready(g); g.evaluate(win); has(g, "PRESTIGE")
    assert words(g) == ["PRESTIGE", "REPLAY", "EXIT"], words(g); assert n(g) == [0, 100]; g.reload(); g.wait_for_function("window.TROJAN&&TROJAN.blocks"); g.wait_for_timeout(600); assert words(g) == ["PRESTIGE", "LEVELS", "SYSTEM"]
    score = saved(g)["score"]; tap(g, "PRESTIGE"); has(g, "LEVEL 1"); g.wait_for_timeout(900); shot(g, "prestige"); assert n(g) == [1, 101] and hot(g) != green
    d = saved(g); assert d["score"] == score and d["stars"]["100"] and d["top"] == 101; tap(g, "LEVEL 1"); ready(g); shot(g, "prestige-play"); assert g.evaluate("TROJAN.hud.n") == 101
    g.evaluate(win); has(g, "NEXT LEVEL"); assert n(g) == [1, 102]; g.evaluate("TROJAN.map()"); g.wait_for_timeout(300)
    assert [g.get_by_role("button", name=re.compile(f"^Level {i}(,|$)")).count() for i in (1, 2, 3)] == [1, 1, 0]; g.context.close()

    # An owner with rungs left is warned before they go. The next run has its own ten rungs, first one open.
    g = start(save=FULL(100, gold=2, goldStars={"0": 2, "1": 2}), ngx=YES); g.wait_for_timeout(400); tap(g, "PRESTIGE"); has(g, "NOT YET"); g.wait_for_timeout(600); shot(g, "prestige-warn"); assert n(g) == [0, 100]
    tap(g, "NOT YET"); g.wait_for_function("TROJAN.scene==='map'"); g.evaluate("TROJAN.ui.scroll=101*56"); g.wait_for_timeout(200); tap(g, "Prestige"); has(g, "NOT YET"); tap(g, "PRESTIGE"); has(g, "LEVEL 1"); assert n(g) == [1, 101]
    assert g.evaluate("[0,9,10,11,20].map(TROJAN.goldOpen)") == [False, False, True, False, False]; rung(g, 0, 10); ready(g); assert g.evaluate("TROJAN.hud.n") == 65546; g.evaluate(win); has(g, "NEXT LEVEL"); assert saved(g)["goldStars"]["10"]; g.context.close()

    # Saves from before prestige carry over: level 250 is prestige 2, level 50. So does a brand new one.
    g = start(save=SAVE(250)); assert n(g) == [2, 250] and words(g)[0] == "CONTINUE"; tap(g, "CONTINUE"); ready(g); assert g.evaluate("TROJAN.hud.n") == 250; g.context.close()
    g = start(save={"v": 1, "top": 0, "stars": {}, "score": 0}); assert n(g) == [0, 1] and words(g)[0] == "NEW GAME"; g.context.close()
    # Every chevron count fits on a small phone, and the very last run ends politely.
    for p in (1, 5, 12):
        g = start(320, 568, save=SAVE(p * 100 + 7)); g.wait_for_timeout(600); shot(g, f"rank-{p}"); g.evaluate("TROJAN.level(TROJAN.save.top)"); ready(g); shot(g, f"rank-{p}-play"); g.context.close()
    g = start(save=FULL(65500)); assert words(g)[0] == "THE END"; tap(g, "THE END"); g.wait_for_function("TROJAN.scene==='map'"); g.context.close()
    assert not errs, errs; b.close()
print("trojan_prestige PASS")
