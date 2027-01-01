"""Plays the terminal version through its real buttons and real swipes. Needs `npm run build` first."""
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

    # Fresh start: three blocks, the original game's save left alone.
    OLD = '{"v":1,"data":77}'
    g = start(extra={"codered_save_v1": OLD}); g.wait_for_timeout(900); shot(g, "menu"); assert words(g) == ["NEW GAME", "LEVELS", "SYSTEM"]
    first = g.evaluate("JSON.stringify(TROJAN.blocks.map(b=>b.lines))")
    tap(g, "SYSTEM"); g.wait_for_function("document.querySelector('[aria-label=BACK]')"); tap(g, "SOUND: ON"); g.wait_for_function("document.querySelector('[aria-label=\"SOUND: OFF\"]')"); assert saved(g)["sound"] is False
    tap(g, "SOUND: OFF"); g.wait_for_function("document.querySelector('[aria-label=\"SOUND: ON\"]')"); tap(g, "BACK"); g.wait_for_function("document.querySelector('[aria-label=\"NEW GAME\"]')")
    assert g.evaluate("JSON.stringify(TROJAN.blocks.map(b=>b.lines))") != first, "menu code should change every time"

    # Play the first levels with swipes only, straight through NEXT LEVEL.
    tap(g, "NEW GAME"); ready(g); shot(g, "level-0"); turns = 0
    for n in range(3):
        for attempt in range(5):
            while g.evaluate("TROJAN.scene") == "play":
                before = g.evaluate("TROJAN.game.moves"); a, c = g.evaluate("TROJAN.game.best()"); swipe(g, a, c); turns += 1
                assert g.evaluate("TROJAN.game.moves") == before - 1 or g.wait_for_function(f"TROJAN.scene!=='play'||TROJAN.game.moves==={before - 1}", timeout=3000), "swipe missed"
                g.wait_for_function("TROJAN.scene!=='play'||!TROJAN.busy", timeout=40000)
                if g.evaluate("TROJAN.scene") == "play":
                    off = g.evaluate("(()=>{const q=TROJAN.game,v=TROJAN.view;return q.cells.filter((t,i)=>t&&!(v.get(t.id)&&v.get(t.id).tx===i%7&&v.get(t.id).ty===(i/7|0)&&v.get(t.id).c===t.c&&v.get(t.id).sp===t.sp&&v.get(t.id).lock===t.lock)).length+(v.size-q.cells.filter(Boolean).length)})()")
                    assert off == 0, ("screen and engine disagree", off)
                    assert g.evaluate("TROJAN.hud.goals.every((q,i)=>q.left===TROJAN.game.goals[i].left)") and g.evaluate("TROJAN.hud.score===TROJAN.game.score")
            if words(g)[0] == "NEXT LEVEL": break
            tap(g, "RETRY"); ready(g)
        assert words(g) == ["NEXT LEVEL", "REPLAY", "EXIT"] and saved(g)["top"] == n + 1 and saved(g)["stars"][str(n)] in (1, 2, 3)
        if n == 0: g.wait_for_timeout(700); shot(g, "won")
        tap(g, "NEXT LEVEL"); ready(g); assert g.evaluate("TROJAN.hud.n") == n + 1
    print("played 3 levels in", turns, "swipes"); assert g.evaluate("localStorage.getItem('codered_save_v1')") == OLD
    # A swap that does nothing costs nothing. Two taps work as well as a swipe.
    bad = g.evaluate("(()=>{const q=TROJAN.game;for(let i=0;i<62;i++)if(i%7<6&&q.cells[i]&&q.cells[i+1]&&!q.legal(i,i+1))return [i,i+1]})()"); m = g.evaluate("TROJAN.game.moves")
    swipe(g, *bad); g.wait_for_timeout(300); assert g.evaluate("TROJAN.game.moves") == m; ready(g)
    g.keyboard.press("ArrowRight"); g.keyboard.press("Escape"); g.wait_for_function("TROJAN.scene==='menu'"); assert words(g)[0] == "CONTINUE"
    g.reload(); g.wait_for_function("window.TROJAN&&TROJAN.blocks"); assert words(g)[0] == "CONTINUE" and g.evaluate("TROJAN.save.top") == 3; g.context.close()

    # Losing: retry, then a hand after the second loss.
    g = start(save={"v": 1, "top": 40, "stars": {str(i): 1 + i % 3 for i in range(40)}, "score": 9000}, calm=True)
    lose = "()=>{const q=TROJAN.game;q.moves=1;q.goals.forEach(x=>x.left=999);TROJAN.hud.goals.forEach(x=>x.left=999);TROJAN.swap(...q.best())}"
    tap(g, "CONTINUE"); ready(g); g.evaluate(lose); g.wait_for_function("TROJAN.scene==='menu'", timeout=30000); assert words(g) == ["RETRY", "LEVELS", "EXIT"]
    tap(g, "RETRY"); ready(g); g.evaluate(lose); g.wait_for_function("TROJAN.scene==='menu'", timeout=30000); assert words(g) == ["RETRY", "INJECT +5", "EXIT"]; g.wait_for_timeout(300); shot(g, "lost")
    tap(g, "INJECT +5"); ready(g); assert g.evaluate("TROJAN.game.moves") == 5; assert saved(g) is None or saved(g)["top"] == 40
    tap(g, "Quit to menu"); tap(g, "LEVELS"); g.wait_for_function("TROJAN.scene==='map'"); g.wait_for_timeout(300)
    assert g.get_by_role("button", name="Level 40", exact=True).count() == 1 and g.get_by_role("button", name="Level 41", exact=True).count() == 0
    drag(g, -500); assert g.evaluate("TROJAN.scene") == "map" and g.evaluate("TROJAN.ui.scroll") < 40 * 56 - 300, "map did not scroll"
    g.evaluate("TROJAN.ui.scroll=5*56"); g.wait_for_timeout(200); tap(g, "Level 5, 3 of 3"); ready(g); assert g.evaluate("TROJAN.hud.n") == 5; g.context.close()

    # Broken save, last level, no WebGL.
    g = start(save={"v": 1, "top": 9e9, "stars": "x", "score": -4}); assert g.evaluate("TROJAN.save.top") == 65535 or g.evaluate("TROJAN.save.top") == 0
    g.evaluate("TROJAN.level(65535)"); ready(g); g.context.close()
    g = start(webgl=False); assert g.locator("#plain").count() == 1; tap(g, "NEW GAME"); ready(g); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function("TROJAN.game.moves<TROJAN.game.level.moves"); g.context.close()

    # Sizes: menu blocks are big enough, on screen and apart. The board fits with room for the readout.
    for w, h in ((390, 844), (360, 740), (320, 568), (412, 915), (1280, 800)):
        g = start(w, h); g.wait_for_timeout(500); shot(g, f"menu-{w}")
        r = g.evaluate("""()=>{const t=document.querySelector('#tube').getBoundingClientRect();return [...document.querySelectorAll('#taps button')].map(e=>{const r=e.getBoundingClientRect();return [r.left-t.left,r.top-t.top,t.right-r.right,t.bottom-r.bottom,r.height]})}""")
        assert all(min(x[:4]) >= -1 and x[4] >= 64 for x in r), (w, r); assert all(r[i][1] + r[i][4] <= r[i + 1][1] + 1 for i in range(2)), ("blocks overlap", w, r)
        g.evaluate("TROJAN.level(29)"); ready(g); shot(g, f"play-{w}"); B = g.evaluate("[TROJAN.board.x,TROJAN.board.y,TROJAN.board.s,document.querySelector('#tube').clientWidth,document.querySelector('#tube').clientHeight]")
        print(w, h, "tile", B[2]); assert B[0] >= 3 and B[1] >= 130 and B[1] + B[2] * 9 + 54 <= B[4] and B[2] >= 36, B; g.context.close()
    assert not errs, errs; b.close()
print("trojan_smoke PASS")
