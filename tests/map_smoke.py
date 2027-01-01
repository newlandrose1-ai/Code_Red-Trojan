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

    # The other mapped layers: same checks. `locks` is what each panel holds back.
    US = [f"u{i}" for i in range(1, 9)]; CS = [f"c{i}" for i in range(1, 9)]; B8 = {n: "captured" for n in IDS}; U8 = {n: "captured" for n in US}
    load = "([s,b,l,u,me])=>{s=structuredClone(s);s.nodes=b;Object.assign(s.layers,l);s.layers[me]=u;State.save(s);return State.get().layers[me]}"
    for layer, ids, before, locks in (("02", US, {}, [({"u4"}, ["u6", "u7", "u8"])]), ("03", CS, {"02": U8}, [({"c2"}, ["c4"]), ({"c3"}, ["c5"]), ({"c6"}, ["c7", "c8"]), ({"c7"}, ["c8"])])):
        L = ids[0][0]
        for old_links in (None, [(a.replace("b", L), c.replace("b", L)) for a, c in OLD]):
            seen, todo = set(), [frozenset()]
            while todo:
                caps = todo.pop()
                if caps in seen: continue
                seen.add(caps)
                was = {n: "captured" if n in caps else "open" if old_links and (n == ids[0] or any(c == n and a in caps for a, c in old_links)) else "locked" for n in ids}
                now = g.evaluate(load, [fresh, B8, before, was, layer]); opened = [n for n in ids if (was if old_links else now)[n] == "open"]
                assert opened or len(caps) == 8, caps
                if old_links: assert all(now[n] == was[n] for n in ids if was[n] != "locked"), (was, now)
                else:
                    for need, held in locks: assert need <= caps or all(now[n] == "locked" for n in held), (caps, now)
                todo += [caps | {n} for n in opened]
            assert frozenset(ids) in seen; print(layer, "old saves" if old_links else "orders", len(seen))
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
    # The Mainframe lift: home, down to the basement, then up to the top floor.
    g.evaluate("Meshnet.switchLayer('03');showScreen('meshnet')"); car = lambda: float(g.locator("#meshnet-edges .wf-car").get_attribute("data-y")); home = car()
    for n, nxt in (("c1", "c2"), ("c2", "c4")): win(g, n); assert g.locator("#ux-result-next").get_attribute("data-node-id") == nxt, n
    g.locator("#ux-result-next").click(); scr(g, "meshnet"); g.wait_for_selector('#meshnet-edges .wf-gate.is-open[data-gate="down"]', state="attached"); g.wait_for_timeout(300)
    assert "translateY" in g.locator("#meshnet-edges .wf-car").get_attribute("style") and "BASEMENT LIFT OPEN" in g.locator("#toast").inner_text()
    if SHOTS: g.screenshot(path=f"{SHOTS}/map-lift.png")
    scr(g, "node"); g.evaluate("showScreen('meshnet')"); assert car() > home; win(g, "c4"); g.locator("#result-return-btn").click(); scr(g, "meshnet")
    assert "Top Lift shut" in g.locator("#screen-tip").inner_text(); win(g, "c6"); g.locator("#result-return-btn").click(); scr(g, "meshnet")
    g.wait_for_selector('#meshnet-edges .wf-gate.is-open[data-gate="up"]', state="attached"); g.wait_for_timeout(900); assert car() < home
    win(g, "c7"); win(g, "c8"); assert g.evaluate("Meshnet.isLayerUnlocked('04')")
    g.evaluate("Meshnet.switchLayer('04');openNodeScreen('r1')"); assert g.locator("#ux-node-device.is-scene").count() == 0
    g.evaluate("showScreen('meshnet')"); assert g.locator("#meshnet-edges .wf-world").count() == 0; g.context.close()
    # The mail chute reaches the top without the first lift trip.
    g = start(save={**fresh, "nodes": B8, "layers": {**fresh["layers"], "02": U8}}, motion="reduced")
    for n in ("c1", "c3", "c5", "c6"): win(g, n)
    g.evaluate("showScreen('meshnet')"); g.wait_for_timeout(900); assert car() < home and g.locator(".mesh-lock").count() == 1; g.context.close()

    # Reduced motion: no run, straight there, gate already open.
    g = start(motion="reduced")
    for n in ("b1", "b3", "b5", "b6"): win(g, n)
    g.locator("#result-return-btn").click(); scr(g, "meshnet"); assert g.locator("#meshnet-edges .wf-gate.is-open").count() == 1 and g.locator("#mesh-upload").is_hidden()
    g.locator("#ux-map-focus").click(); g.locator('.mesh-node[data-node-id="b7"]').click(); scr(g, "node"); g.context.close()

    # A save that opens on Layer 02 starts zoomed. One that opens on Layer 04, the old map, starts at FIT. Resuming a Bunker fight from it comes back to the zoomed Bunker.
    g = start(save={**fresh, "nodes": {n: "captured" for n in IDS}}); fit = "document.getElementById('meshnet-viewport').dataset.fit"
    g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "02" and g.evaluate(fit) == "false"
    g.evaluate("Meshnet.switchLayer('01')")
    g.evaluate("openNodeScreen('b2');BreachBoard.startBreach();showScreen('breach')"); g.wait_for_timeout(300); g.reload(); g.locator("#boot-gate").click()
    g.get_by_role("button", name="RESUME").first.click(); scr(g, "breach"); g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "01" and g.evaluate(fit) == "false"; g.context.close()

    g = start(save={**fresh, "nodes": B8, "layers": {**fresh["layers"], "02": U8, "03": {n: "captured" for n in CS}}})
    g.evaluate("showScreen('meshnet')"); assert g.evaluate("Meshnet.getActiveLayer()") == "04" and g.evaluate(fit) == "true"; g.context.close()

    # Small screens: every device on screen at FIT, 44px, no labels cut by the edge or touching.
    saves = {"01": None, "02": {**fresh, "nodes": B8}, "03": {**fresh, "nodes": B8, "layers": {**fresh["layers"], "02": U8}}}
    saves["04"] = {**saves["03"], "layers": {**saves["03"]["layers"], "03": {n: "captured" for n in CS}}}
    for w, h, layer in [(w, h, l) for w, h in ((390, 844), (360, 740), (320, 568)) for l in saves]:
        g = start(w, h, save=saves[layer])
        # Board ironwork: this layer's only, clear of the rows above and below, nothing pushed sideways.
        g.evaluate("l=>{showScreen('meshnet');openNodeScreen(({'01':'b','02':'u','03':'c','04':'r'})[l]+'1');BreachBoard.startBreach();showScreen('breach')}", layer); scr(g, "breach"); g.wait_for_timeout(250)
        f = g.evaluate("""()=>{const r=e=>e.getBoundingClientRect(),on=[...document.querySelectorAll('.board-iron')].filter(e=>getComputedStyle(e).display!=='none'),b=r(on[0]),s=document.getElementById('screen-breach');
          const btn=r(document.getElementById('cmd-ping')),pay=[...s.querySelectorAll('*')].find(e=>e.children.length===0&&e.textContent.trim()==='PAYLOAD').getBoundingClientRect();
          return {n:on.length,c:on[0].className.baseVal,left:b.left,right:innerWidth-b.right,above:b.top-btn.bottom,below:pay.top-b.bottom,wide:s.scrollWidth-s.clientWidth}}""")
        if SHOTS: g.screenshot(path=f"{SHOTS}/board-{layer}-{w}.png")
        print("board", layer, w, {k: round(v, 1) for k, v in f.items() if k not in "nc"})
        assert f["n"] == 1 and layer in f["c"] and f["left"] >= 0 and f["right"] >= 0 and f["above"] >= 0 and f["below"] >= 0 and f["wide"] <= 0, f
        if layer == "04": g.context.close(); continue
        g.evaluate("showScreen('hero')"); g.locator("#ux-meshnet-command").click(); scr(g, "meshnet"); g.wait_for_timeout(350)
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
