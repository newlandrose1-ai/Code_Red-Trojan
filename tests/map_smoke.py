"""Bunker map test: gate rules, every capture order, old saves, travel, layout. Needs `npm run build` first."""
import functools, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
DIST = Path(__file__).resolve().parents[1] / "dist"; SHOTS = os.environ.get("CODE_RED_SCREENSHOTS")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(DIST)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}"; IDS = [f"b{i}" for i in range(1, 9)]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"), args=["--no-sandbox"]); errs = []
    def start(w=390, h=844, save=None, **prefs):
        ls = [{"name": "codered_ux_v1", "value": json.dumps({"intro": "off", **prefs})}]
        if save: ls.append({"name": "codered_save_v1", "value": json.dumps(save)})
        c = b.new_context(viewport={"width": w, "height": h}, storage_state={"cookies": [], "origins": [{"origin": URL, "localStorage": ls}]})
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e)))
        g.route("**/*", lambda r: r.continue_() if r.request.url.startswith(URL) else r.abort())
        g.goto(URL); g.locator("#boot-gate").click(); g.wait_for_function("getActiveScreen()==='hero'"); return g
    nodes = lambda g: g.evaluate("State.get().nodes"); scr = lambda g, n: g.wait_for_function(f"getActiveScreen()==='{n}'")
    def win(g, node):
        g.evaluate("n=>{openNodeScreen(n);BreachBoard.startBreach();showScreen('breach');BreachBoard.endBreach('WIN')}", node); scr(g, "result")
    g = start(); fresh = g.evaluate("State.freshState()")

    # Every order a player can capture in: never stuck, and the last two always wait for the Radio Desk.
    seen, todo, stuck = set(), [frozenset()], 0
    while todo:
        caps = todo.pop()
        if caps in seen: continue
        seen.add(caps)
        st = g.evaluate("c=>{const s=State.freshState();c.forEach(k=>s.nodes[k]='captured');State.save(s);return State.get().nodes}", list(caps))
        opened = [n for n in IDS if st[n] == "open"]
        assert opened or len(caps) == 8, caps
        if "b6" not in caps: assert st["b7"] == st["b8"] == "locked", caps
        if "b7" not in caps: assert st["b8"] == "locked", caps
        todo += [caps | {n} for n in opened]
    assert frozenset(IDS) in seen; print("orders", len(seen))

    # Old saves: the old links opened devices this map would not. Nothing captured or open is taken away.
    OLD = [("b1","b2"),("b1","b3"),("b2","b4"),("b2","b5"),("b3","b4"),("b3","b5"),("b4","b6"),("b4","b7"),("b5","b6"),("b5","b7"),("b6","b8"),("b7","b8")]
    seen, todo = set(), [frozenset()]
    while todo:
        caps = todo.pop()
        if caps in seen: continue
        seen.add(caps)
        old = {n: "captured" if n in caps else "open" if n == "b1" or any(c == n and a in caps for a, c in OLD) else "locked" for n in IDS}
        new = g.evaluate("([s,n])=>{s.nodes=n;State.save(s);return State.get().nodes}", [fresh, old])
        assert all(new[n] == old[n] for n in IDS if old[n] != "locked"), (old, new)
        todo += [caps | {n} for n in IDS if old[n] == "open"]
    print("old saves", len(seen))

    # The Suburb: same checks. Doorbell, Router and Cable Box wait for the Garage Door, and old saves lose nothing.
    US = [f"u{i}" for i in range(1, 9)]; B8 = {n: "captured" for n in IDS}
    load = "([s,b,u])=>{s=structuredClone(s);s.nodes=b;s.layers['02']=u;State.save(s);return State.get().layers['02']}"
    for old_links in (None, [(a.replace("b", "u"), c.replace("b", "u")) for a, c in OLD]):
        seen, todo = set(), [frozenset()]
        while todo:
            caps = todo.pop()
            if caps in seen: continue
            seen.add(caps)
            was = {n: "captured" if n in caps else "open" if old_links and (n == "u1" or any(c == n and a in caps for a, c in old_links)) else "locked" for n in US}
            now = g.evaluate(load, [fresh, B8, was]); opened = [n for n in US if (was if old_links else now)[n] == "open"]
            assert opened or len(caps) == 8, caps
            if old_links: assert all(now[n] == was[n] for n in US if was[n] != "locked"), (was, now)
            elif "u4" not in caps: assert now["u6"] == now["u7"] == now["u8"] == "locked", caps
            todo += [caps | {n} for n in opened]
        assert frozenset(US) in seen; print("suburb", "old saves" if old_links else "orders", len(seen))
    g.context.close()
    g = start(save={**fresh, "nodes": dict(zip(IDS, ["captured", "captured", "open", "captured", "open", "open", "open", "locked"]))})
    assert nodes(g)["b7"] == "open"; g.evaluate("showScreen('meshnet')"); assert g.locator(".mesh-lock").count() == 0; g.context.close()

    # Play it: shut gate explains itself, then the long way round opens it.
    g = start(); g.locator("#ux-meshnet-command").click(); scr(g, "meshnet")
    assert "Pick an open node" in g.locator("#screen-tip").inner_text()
    g.locator("#ux-map-fit").click(); g.locator(".mesh-lock").click(); assert "SHUT" in g.locator("#toast").inner_text()
    g.locator('.mesh-node[data-node-id="b7"]').click(); assert "TAKE THE RADIO DESK" in g.locator("#ux-mesh-card-info").inner_text(); g.locator("#mesh-card-close").click()
    win(g, "b1"); g.locator("#result-return-btn").click(); scr(g, "meshnet"); assert "Trace its amber cable" in g.locator("#screen-tip").inner_text()
    for n, nxt in (("b1", "b2"), ("b2", "b4"), ("b4", "b6")):
        win(g, n); assert g.locator("#ux-result-next").get_attribute("data-node-id") == nxt, n
    g.evaluate("document.getElementById('ux-map-focus').click()"); g.locator("#ux-result-next").click(); scr(g, "meshnet")
    g.wait_for_function("!document.getElementById('mesh-upload').hidden"); g.wait_for_timeout(250)
    assert "UPLOADING" in g.locator("#mesh-upload").inner_text() and g.locator(".wf-head").count() == 1
    if SHOTS: g.screenshot(path=f"{SHOTS}/map-upload.png")
    scr(g, "node"); assert "RADIO DESK" in g.locator("#node-title").inner_text().upper()
    win(g, "b6"); assert g.locator("#ux-result-next").get_attribute("data-node-id") == "b7"
    g.locator("#ux-result-next").click(); scr(g, "meshnet"); g.wait_for_timeout(500)
    assert "OVERRIDE" in g.locator("#mesh-upload").inner_text() and g.locator("#meshnet-edges .wf-gate.is-open").count() == 0
    if SHOTS: g.screenshot(path=f"{SHOTS}/map-override.png")
    g.wait_for_selector("#meshnet-edges .wf-gate.is-open", state="attached"); g.wait_for_timeout(250)
    if SHOTS: g.screenshot(path=f"{SHOTS}/map-open.png")
    scr(g, "node"); assert "RADAR" in g.locator("#node-title").inner_text().upper()
    # Tap skips a run. Leaving the map mid-run stops it.
    g.evaluate("showScreen('meshnet')"); g.locator("#ux-map-fit").click(); g.locator('.mesh-node[data-node-id="b3"]').click()
    g.wait_for_function("!document.getElementById('mesh-upload').hidden"); g.mouse.click(195, 600); scr(g, "node"); assert "CAMERA" in g.locator("#node-title").inner_text().upper()
    g.evaluate("showScreen('meshnet')"); g.locator('.mesh-node[data-node-id="b7"]').click(); g.evaluate("showScreen('hero')"); g.wait_for_timeout(1900)
    assert g.evaluate("getActiveScreen()") == "hero" and g.locator("#mesh-upload").is_hidden()
    win(g, "b7"); win(g, "b8"); assert g.evaluate("Meshnet.isLayer02Unlocked()"); g.evaluate("Meshnet.switchLayer('02');showScreen('meshnet')")
    assert g.locator("#meshnet-edges .wf-world").count() == 1 and g.locator(".mesh-node").count() == 8
    for n, nxt in (("u1", "u2"), ("u2", "u5"), ("u5", "u4"), ("u4", "u6")):
        g.evaluate("n=>openNodeScreen(n)", n); assert g.locator("#ux-node-device .wf-view").count() == 1
        win(g, n); assert g.locator("#ux-result-next").get_attribute("data-node-id") == nxt, n; assert g.locator("#result-scene").is_visible()
        if n == "u5" and SHOTS: g.wait_for_timeout(400); g.screenshot(path=f"{SHOTS}/map-result.png")
    g.locator("#ux-result-next").click(); scr(g, "meshnet"); g.wait_for_selector("#meshnet-edges .wf-gate.is-open", state="attached"); g.wait_for_timeout(300)
    assert "ROLLER DOOR OPEN" in g.locator("#toast").inner_text()
    if SHOTS: g.screenshot(path=f"{SHOTS}/map-roller.png")
    scr(g, "node"); assert "DOORBELL" in g.locator("#node-title").inner_text().upper()
    win(g, "u6"); win(g, "u8"); assert g.evaluate("Meshnet.isLayerUnlocked('03')")
    g.evaluate("Meshnet.switchLayer('03');openNodeScreen('c1')"); assert g.locator(".wf-view").count() <= 1 and g.locator("#ux-node-device.is-scene").count() == 0
    g.evaluate("showScreen('meshnet')"); assert g.locator("#meshnet-edges .wf-world").count() == 0; g.context.close()

    # Reduced motion: no run, straight there, gate already open.
    g = start(motion="reduced")
    for n in ("b1", "b3", "b5", "b6"): win(g, n)
    g.locator("#result-return-btn").click(); scr(g, "meshnet"); assert g.locator("#meshnet-edges .wf-gate.is-open").count() == 1 and g.locator("#mesh-upload").is_hidden()
    g.locator("#ux-map-focus").click(); g.locator('.mesh-node[data-node-id="b7"]').click(); scr(g, "node"); g.context.close()

    # A save that opens on Layer 02 starts zoomed. One that opens on Layer 03, the old map, starts at FIT. Resuming a Bunker fight from it comes back to the zoomed Bunker.
    g = start(save={**fresh, "nodes": {n: "captured" for n in IDS}}); fit = "document.getElementById('meshnet-viewport').dataset.fit"
    g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "02" and g.evaluate(fit) == "false"
    g.evaluate("Meshnet.switchLayer('01')")
    g.evaluate("openNodeScreen('b2');BreachBoard.startBreach();showScreen('breach')"); g.wait_for_timeout(300); g.reload(); g.locator("#boot-gate").click()
    g.get_by_role("button", name="RESUME").first.click(); scr(g, "breach"); g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "01" and g.evaluate(fit) == "false"; g.context.close()

    g = start(save={**fresh, "nodes": B8, "layers": {**fresh["layers"], "02": {n: "captured" for n in US}}})
    g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "03" and g.evaluate(fit) == "true"; g.context.close()

    # Small screens: every device on screen at FIT, 44px, no labels cut by the edge or touching.
    for w, h, layer in ((390, 844, "01"), (360, 740, "01"), (320, 568, "01"), (390, 844, "02"), (360, 740, "02"), (320, 568, "02")):
        g = start(w, h, save={**fresh, "nodes": B8} if layer == "02" else None); g.locator("#ux-meshnet-command").click(); scr(g, "meshnet"); g.wait_for_timeout(350)
        if SHOTS: g.screenshot(path=f"{SHOTS}/map-zoom-{layer}-{w}.png")
        g.locator("#ux-map-fit").click()
        r = g.evaluate("""()=>{const q=s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return [e.textContent,r.left,r.top,r.right,r.bottom]});
          const v=document.getElementById('meshnet-viewport').getBoundingClientRect();return {v:[v.left,v.top,v.right,v.bottom],n:q('.mesh-node'),l:q('.mesh-node-label'),g:q('.mesh-lock').map(x=>[x[0],x[1]+8,x[2]+14,x[3]-8,x[4]-14])}}""")
        if SHOTS: g.screenshot(path=f"{SHOTS}/map-fit-{layer}-{w}.png")
        v = r["v"]; hit = lambda a, c: a[1] < c[3] and c[1] < a[3] and a[2] < c[4] and c[2] < a[4]
        bad = [x for x in r["n"] + r["l"] if x[1] < v[0] or x[3] > v[2] or x[2] < v[1] or x[4] > v[3]]
        both = [(a[0], c[0]) for i, a in enumerate(r["n"]) for c in r["n"][i+1:] if hit(a, c)] + [(a[0], c[0]) for i, a in enumerate(r["l"]) for c in r["l"][i+1:] + r["g"] if hit(a, c)]
        print(layer, w, "cut", bad, "touching", both); assert not bad and not both; g.context.close()
    assert not errs, errs; b.close()
print("map_smoke PASS")
