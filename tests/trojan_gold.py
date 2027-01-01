"""Checks the NGX gold ladder with a fake Portrait, so no real account is touched. Needs `npm run build` first."""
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

    # No NGX: the ladder is locked, whatever the address bar or the save says. The free game carries on around it.
    for answer, word in ((OUT, "SIGN IN"), (NO, "GET NGX"), (None, "CHECK AGAIN")):
        g = start(save=SAVE(30, gold=3, goldStars={"0": 3}), ngx=answer, extra={"codered_ngx_dev": "1"}); g.wait_for_timeout(400)
        assert gold(g) == [False] * 4, (answer, gold(g)); rung(g, 0, 10); g.wait_for_function("w=>document.querySelector(`[aria-label='${w}']`)", arg=word, timeout=5000)
        assert "BACK" in words(g) and g.evaluate("TROJAN.scene") == "menu"; g.wait_for_timeout(500)
        if word == "GET NGX": shot(g, "ngx-info")
        tap(g, "BACK"); g.wait_for_function("TROJAN.scene==='map'"); g.evaluate("TROJAN.home()"); tap(g, "SYSTEM"); g.wait_for_function("document.querySelector('[aria-label=BACK]')"); assert words(g) == ["SOUND: ON", "SHAKE: ON", "SAVE CODE", "BACK"]; g.context.close()

    # A brand new owner: the first rung is open at once and offered on the main menu. The second still has to be earned.
    g = start(ngx=YES); g.wait_for_function("document.querySelector('[aria-label=\"GOLD LEVEL\"]')"); g.wait_for_timeout(600); shot(g, "new-owner")
    assert words(g) == ["NEW GAME", "GOLD LEVEL", "LEVELS", "SYSTEM"] and gold(g) == [True, False, False, False]
    rung(g, 1, 20); assert g.evaluate("TROJAN.scene") == "map" and "beat level 20" in g.evaluate("TROJAN.ui.note"); g.evaluate("TROJAN.home()")
    win = "()=>{const q=TROJAN.game;q.goals.forEach(x=>{x.n=1;x.left=0;if(x.type==='score')x.n=1});TROJAN.hud.goals.forEach(x=>x.left=0);TROJAN.swap(...q.best())}"
    tap(g, "GOLD LEVEL"); ready(g); assert g.evaluate("document.querySelector('#case').classList.contains('gold')") and g.evaluate("TROJAN.game.cells.filter(t=>t&&t.c===6).length") == 1
    # Swipe a gold tile into a match: everything in it turns gold, then breaks.
    g.evaluate("""()=>{const q=TROJAN.game,set=(i,c)=>{const t=q.cells[i],v=TROJAN.view.get(t.id);t.c=v.c=c;t.lock=v.lock=t.sp=v.sp=0};q.cells.forEach((t,i)=>{if(t)set(i,(i%7+(i/7|0)*2)%4)});set(30,4);set(31,4);set(25,6);q.goals[0].n=99999;q.goals[0].left=TROJAN.hud.goals[0].left=99999;}""")
    swipe(g, 25, 32); g.wait_for_timeout(560); gilt = g.evaluate("[...TROJAN.view.values()].filter(v=>v.gildAt).length"); shot(g, "gold-match"); assert gilt >= 3, gilt; ready(g)
    for _ in range(4):
        before = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={before - 1}"); g.wait_for_function("!TROJAN.busy", timeout=40000)
        assert g.evaluate("TROJAN.hud.goals.every((q,i)=>q.left===TROJAN.game.goals[i].left)") and g.evaluate("TROJAN.hud.score===TROJAN.game.score"), "readout and engine disagree"
    g.evaluate(win); g.wait_for_function("TROJAN.scene==='menu'", timeout=40000); assert words(g) == ["NEXT LEVEL", "MAP", "REPLAY"], words(g); asked(g, "next rung: beat level 20"); g.wait_for_timeout(600); shot(g, "gold-won")
    d = saved(g); assert d["gold"] == 1 and d["goldStars"]["0"] in (1, 2, 3) and d["top"] == 1 and gold(g) == [True, False, False, False]; g.evaluate("TROJAN.home()"); assert "GOLD LEVEL" not in words(g); g.evaluate("TROJAN.level(1)"); ready(g)
    assert g.evaluate("TROJAN.hud.n") == 1 and not g.evaluate("document.querySelector('#case').classList.contains('gold')"); g.context.close()
    # Beating the main level beside the next rung offers it on the win screen. No gold in the main level itself.
    g = start(save=SAVE(20, gold=1, goldStars={"0": 2}), ngx=YES); g.wait_for_timeout(400); g.evaluate("TROJAN.level(20)"); ready(g); assert not g.evaluate("TROJAN.game.cells.some(t=>t&&t.c===6)")
    g.evaluate(win); g.wait_for_function("TROJAN.scene==='menu'", timeout=40000); assert words(g) == ["NEXT LEVEL", "GOLD LEVEL", "EXIT"], words(g); assert gold(g) == [True, True, False, False]; tap(g, "GOLD LEVEL"); ready(g); assert g.evaluate("TROJAN.hud.n") == 65537; g.context.close()
    # Losing a gold level, then the climb order, the off switch, and it all surviving a reload.
    g = start(save=SAVE(40, gold=1, goldStars={"0": 2}), ngx=YES, calm=True); g.wait_for_timeout(400); assert gold(g) == [True, True, False, False]
    rung(g, 2, 30); assert "climb gold 2 first" in g.evaluate("TROJAN.ui.note"); rung(g, 1, 20); ready(g); assert g.evaluate("TROJAN.hud.n") == 65537
    g.evaluate("()=>{const q=TROJAN.game;q.moves=1;q.goals.forEach(x=>{x.left=1e6;if(x.type==='score')x.n=1e6});TROJAN.swap(...q.best())}"); g.wait_for_function("TROJAN.scene==='menu'", timeout=40000); assert words(g) == ["RETRY", "LEVELS", "EXIT"]
    g.evaluate("TROJAN.home()"); tap(g, "SYSTEM"); g.wait_for_function("document.querySelector(\"[aria-label='NGX: ON']\")"); tap(g, "NGX: ON"); g.wait_for_function("document.querySelector(\"[aria-label='NGX: OFF']\")"); assert gold(g) == [False] * 4
    g.evaluate("TROJAN.map()"); g.wait_for_timeout(200); assert g.locator('[aria-label^="Gold"]').count() == 0; g.reload(); g.wait_for_function("window.TROJAN&&TROJAN.blocks"); g.wait_for_timeout(400); assert gold(g) == [False] * 4 and g.evaluate("TROJAN.save.gold") == 1; g.context.close()

    # Small phones: the map and a gold level both fit, four blocks fit in SYSTEM.
    for w, h in ((320, 568), (360, 740), (412, 915)):
        g = start(w, h, save=SAVE(27, gold=2, goldStars={"0": 3, "1": 1}), ngx=YES); g.wait_for_timeout(400); g.evaluate("TROJAN.map()"); g.wait_for_timeout(400); shot(g, f"map-{w}")
        r = g.evaluate("()=>{const t=document.querySelector('#tube').getBoundingClientRect();return [...document.querySelectorAll('#taps button')].map(e=>{const r=e.getBoundingClientRect();return [e.ariaLabel,r.left-t.left,r.top-t.top,t.right-r.right,t.bottom-r.bottom,r.left,r.top,r.right,r.bottom]})}")
        assert all(min(x[1:5]) >= -1 for x in r), (w, r); assert not [(a[0], c[0]) for k, a in enumerate(r) for c in r[k + 1:] if min(a[7], c[7]) - max(a[5], c[5]) > 1 and min(a[8], c[8]) - max(a[6], c[6]) > 1], ("map buttons overlap", w)
        g.evaluate("TROJAN.level(TROJAN.GOLD_BASE+2)"); ready(g); shot(g, f"gold-{w}"); g.evaluate("TROJAN.home()"); tap(g, "SYSTEM"); g.wait_for_function("document.querySelectorAll('#taps button').length===5"); g.wait_for_timeout(500); shot(g, f"system-{w}")
        r = g.evaluate("()=>{const t=document.querySelector('#tube').getBoundingClientRect();return [...document.querySelectorAll('#taps button')].map(e=>{const r=e.getBoundingClientRect();return [r.top,r.bottom,t.bottom]})}"); assert all(a[1] <= c[0] + 1 for a, c in zip(r, r[1:])) and r[-1][1] <= r[-1][2], (w, r); g.context.close()
    assert not errs, errs; b.close()
print("trojan_gold PASS")
