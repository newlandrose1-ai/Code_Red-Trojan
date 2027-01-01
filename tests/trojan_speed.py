"""Checks the game eases off on slow phones and leaves good ones alone. Needs `npm run build` first."""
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
    SPEED = "codered_terminal_speed_v1"; pace = lambda g: g.evaluate("[TROJAN.pace.q,TROJAN.pace.done]"); unset = {SPEED: "{"}
    feed = lambda g, ms: g.evaluate("ms=>{for(let i=0;i<50;i++)TROJAN.watchPace(typeof ms==='number'?ms:ms[TROJAN.pace.q])}", ms)
    def fresh(**k): g = start(extra=unset, **k); g.evaluate("TROJAN.pace.watch=false;TROJAN.pace.q&&TROJAN.setSpeed(0);TROJAN.pace.done=false;TROJAN.pace.first=0;TROJAN.pace.gaps.length=0"); return g
    # A good phone keeps the full picture.
    g = fresh(); [feed(g, 16.7) for _ in range(5)]; assert pace(g) == [0, False]; g.context.close()
    # A slow one steps down until it is smooth, remembers it, and plays fine there.
    g = fresh(); costs = [60, 40, 18, 12]; [feed(g, costs) for _ in range(6)]; assert pace(g)[0] == 2, pace(g); assert g.locator("#plain").count() == 1 and json.loads(g.evaluate("k=>localStorage.getItem(k)", SPEED))["q"] == 2
    tap(g, "NEW GAME"); ready(g); shot(g, "speed-2"); m = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); g.reload(); g.wait_for_function("window.TROJAN&&TROJAN.blocks"); assert g.evaluate("TROJAN.pace.q") >= 2; g.context.close()
    # Battery saver holds every step at 30 a second. Lowering the picture is no help, so it goes back to the best one.
    g = fresh(); [feed(g, 33.4) for _ in range(6)]; assert pace(g) == [0, True], pace(g); assert g.locator("#plain").count() == 0; g.context.close()
    # The lighter glass draws, and every step shows the same board.
    g = start(); tap(g, "NEW GAME"); ready(g)
    for q in (1, 2, 3, 0): g.evaluate("q=>TROJAN.setSpeed(q)", q); g.wait_for_timeout(300); shot(g, f"step-{q}"); m = g.evaluate("TROJAN.game.moves"); swipe(g, *g.evaluate("TROJAN.game.best()")); g.wait_for_function(f"TROJAN.game.moves==={m - 1}"); g.wait_for_function("!TROJAN.busy||TROJAN.scene==='menu'", timeout=40000)
    g.context.close(); assert not errs, errs; b.close()
print("trojan_speed PASS")
