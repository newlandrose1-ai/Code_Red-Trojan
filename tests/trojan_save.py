"""Checks save codes, picking up mid-level, and losing the graphics. Needs `npm run build` first."""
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

    RUN = "codered_terminal_run_v1"; YES = {"signedIn": True, "ngx": True}
    SAVE = lambda top, **k: {"v": 1, "top": top, "stars": {str(i): 1 + i % 3 for i in range(top)}, "score": 5000, **k}
    again = lambda g: (g.reload(), g.wait_for_function("window.TROJAN&&TROJAN.blocks"), g.wait_for_timeout(400))
    state = lambda g: g.evaluate("(()=>{const q=TROJAN.game;return JSON.stringify([q.level.n,q.moves,q.score,q.enc,q.goals.map(x=>x.left),q.cells.map(t=>t&&[t.c,t.sp,t.lock])])})()")
    heads = lambda g: g.evaluate("document.querySelector('#say').textContent")
    box = lambda g: g.evaluate("document.querySelector('#code').value")
    def codes(g): g.evaluate("TROJAN.home()"); tap(g, "SYSTEM"); g.wait_for_function("document.querySelector('[aria-label=\"SAVE CODE\"]:not(textarea)')"); g.locator('button[aria-label="SAVE CODE"]').click(); g.wait_for_function("!document.querySelector('#code').hidden")

    # Close the game mid-explosion: the move stays spent and the board comes back exactly.
    g = start(save=SAVE(29)); tap(g, "CONTINUE"); ready(g); g.evaluate("TROJAN.home()"); assert words(g)[0] == "CONTINUE", "nothing to resume before the first move"
    tap(g, "CONTINUE"); ready(g); m = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); want = state(g)
    again(g); assert words(g)[0] == "RESUME", words(g); g.wait_for_timeout(500); shot(g, "resume"); tap(g, "RESUME"); ready(g); assert state(g) == want, "board changed"
    assert g.evaluate("TROJAN.hud.score===TROJAN.game.score&&TROJAN.hud.goals.every((q,i)=>q.left===TROJAN.game.goals[i].left)")
    for _ in range(2): m = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}||TROJAN.scene==='menu'"); g.wait_for_function("!TROJAN.busy||TROJAN.scene==='menu'", timeout=40000)
    # Close it the instant a level is won: the win still counts. Same for a loss.
    g.evaluate("TROJAN.level(29)"); ready(g); g.evaluate("()=>{const q=TROJAN.game;q.goals.forEach(x=>x.left=0);TROJAN.swap(...q.best())}"); g.wait_for_function("k=>{const r=JSON.parse(localStorage.getItem(k));return r&&r.left.every(x=>x===0)}", arg=RUN); assert saved(g) is None or saved(g)["top"] == 29
    again(g); tap(g, "RESUME"); g.wait_for_function("TROJAN.scene==='menu'&&document.querySelector('[aria-label=\"NEXT LEVEL\"]')", timeout=60000); assert saved(g)["top"] == 30 and g.evaluate("k=>localStorage.getItem(k)", RUN) is None
    g.evaluate("TROJAN.level(30)"); ready(g); g.evaluate("()=>{const q=TROJAN.game;q.moves=1;TROJAN.swap(...q.best())}"); g.wait_for_function("k=>{const r=JSON.parse(localStorage.getItem(k));return r&&r.moves===0}", arg=RUN)
    again(g); tap(g, "RESUME"); g.wait_for_function("document.querySelector('[aria-label=RETRY]')", timeout=30000); g.evaluate("TROJAN.home()"); assert words(g)[0] == "CONTINUE"; g.context.close()
    # Damaged or out-of-reach levels in progress are dropped, never crash, and never skip ahead.
    good = json.loads(want); run = lambda **k: json.dumps({"v": 1, "n": 29, "is": "x", "moves": 5, "score": 0, "enc": [], "left": [], "cells": [], **k})
    for junk in ("{", "null", run(), run(n=5000), run(n=65536), run(n=-1), run(n="a")):
        g = start(save=SAVE(29), extra={RUN: junk}); assert words(g)[0] == "CONTINUE", junk; g.context.close()
    # A gold level in progress only comes back for an owner.
    g = start(save=SAVE(21, gold=1, goldStars={"0": 2}), ngx=YES); g.wait_for_timeout(400); g.evaluate("TROJAN.level(65537)"); ready(g); m = g.evaluate("TROJAN.game.moves"); g.evaluate("TROJAN.swap(...TROJAN.game.best())"); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); kept = g.evaluate("k=>localStorage.getItem(k)", RUN)
    again(g); assert words(g)[0] == "RESUME"; tap(g, "RESUME"); ready(g); assert g.evaluate("TROJAN.game.level.gold"); g.context.close()
    g = start(save=SAVE(21, gold=1, goldStars={"0": 2}), extra={RUN: kept}); g.wait_for_timeout(500); assert words(g)[0] == "CONTINUE"; g.context.close()

    # The same after a prestige that skipped rungs: gold 1 of the new run is still remembered.
    g = start(save=SAVE(105), ngx=YES); g.wait_for_timeout(400); g.evaluate("TROJAN.level(TROJAN.GOLD_BASE+10)"); ready(g); m = g.evaluate("TROJAN.game.moves"); g.evaluate("TROJAN.swap(...TROJAN.game.best())"); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); again(g); assert words(g)[0] == "RESUME"; g.context.close()

    # Save codes: copy on one phone, load on another.
    g = start(save=SAVE(40, gold=3, goldStars={"0": 3, "1": 1, "2": 2})); g.context.grant_permissions(["clipboard-read", "clipboard-write"]); codes(g); g.wait_for_timeout(500); shot(g, "code")
    tap(g, "COPY CODE"); g.wait_for_function("document.querySelector('#say').textContent.includes('copied')"); code = g.evaluate("navigator.clipboard.readText()"); assert code.startswith("CR1.") and code == box(g); g.context.close(); print("code for level 40 is", len(code), "letters")
    g = start(save=SAVE(5)); codes(g); tap(g, "LOAD CODE"); g.wait_for_function("document.querySelector('#say').textContent.includes('nothing new')")
    for bad in ("", "hello", code[:-3], code[:20] + ("A" if code[20] != "A" else "B") + code[21:]):
        before = saved(g); g.locator("#code").fill(bad); tap(g, "LOAD CODE"); g.wait_for_function("document.querySelector('#say').textContent.includes('bad code')"); assert saved(g) == before, bad; g.evaluate("document.querySelector('#say').textContent=''")
    g.locator("#code").fill(code[:30] + "\n " + code[30:]); tap(g, "LOAD CODE"); g.wait_for_function("document.querySelector('#say').textContent.includes('level 40')"); d = saved(g)
    assert (d["top"], d["gold"], d["score"], d["stars"]["38"], d["goldStars"]["0"]) == (40, 3, 5000, 3, 3); assert g.evaluate("[0,1,2].map(TROJAN.goldOpen)") == [False] * 3, "a code must never unlock NGX"
    again(g); assert g.evaluate("TROJAN.save.top") == 40; tap(g, "CONTINUE"); ready(g); assert g.evaluate("TROJAN.hud.n") == 40 and g.evaluate("document.querySelector('#code').hidden"); g.context.close()
    # An older code never takes anything away. Copying still works where the clipboard is blocked.
    g = start(save=SAVE(90)); codes(g); g.locator("#code").fill(code); tap(g, "LOAD CODE"); g.wait_for_function("document.querySelector('#say').textContent.includes('loaded')"); assert saved(g)["top"] == 90 and saved(g)["gold"] == 3
    g.evaluate("()=>{navigator.clipboard.writeText=()=>Promise.reject(1)}"); g.evaluate("document.querySelector('#say').textContent=''"); tap(g, "COPY CODE"); g.wait_for_function("/copied|hold the box/.test(document.querySelector('#say').textContent)"); tap(g, "BACK"); g.wait_for_function("document.querySelector('#code').hidden"); g.context.close()
    # The phone keyboard shrinking the screen must not close the box or squash the menu.
    for w, h in ((320, 568), (390, 844)):
        g = start(w, h, save=SAVE(27), ngx=YES); g.wait_for_timeout(300); codes(g); g.wait_for_timeout(300); shot(g, f"code-{w}")
        r = g.evaluate("[document.querySelector('#code'),...document.querySelectorAll('#taps button')].map(e=>{const r=e.getBoundingClientRect();return [r.top,r.bottom]})"); assert all(a[1] <= c[0] + 1 for a, c in zip(r, r[1:])) and r[-1][1] <= h, (w, r)
        g.locator("#code").click(); g.set_viewport_size({"width": w, "height": h - 260}); g.wait_for_timeout(200); assert g.evaluate("document.activeElement.id") == "code"; g.set_viewport_size({"width": w, "height": h}); g.evaluate("document.activeElement.blur()"); g.context.close()

    # The phone takes the graphics away mid-level, then gives them back. The game stays visible and playable.
    g = start(save=SAVE(29)); tap(g, "CONTINUE"); ready(g); g.evaluate("window.L=document.querySelector('#glass').getContext('webgl').getExtension('WEBGL_lose_context');L.loseContext()"); g.wait_for_function("document.querySelector('#plain')")
    m = g.evaluate("TROJAN.game.moves"); shot(g, "no-graphics"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); g.wait_for_function("!TROJAN.busy||TROJAN.scene==='menu'", timeout=40000)
    g.evaluate("L.restoreContext()"); g.wait_for_function("!document.querySelector('#plain')"); g.wait_for_timeout(300); shot(g, "graphics-back"); m = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); g.context.close()
    assert not errs, errs; b.close()
print("trojan_save PASS")
