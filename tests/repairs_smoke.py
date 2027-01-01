"""Browser checks for the phase 1 repairs: Skills layout, duel decay readout,
duel tip, screen-reader trace text and unique Vault snippets.
Uses a throwaway browser profile. Run after `npm run build`.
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

# Plays the legal swap that clears the most tiles of one type.
PLAY = """type=>{const B=BreachBoard,g=B.getBoard(),s=B.getBreachState();if(s.ended)return false;const q=new Set(s.modifier?.quarantine||[]);let o=[];
for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(const [dr,dc] of [[0,1],[1,0]]){const a=r+dr,d=c+dc;if(a>5||d>5||q.has(r+','+c)||q.has(a+','+d))continue;
const t=g[r][c];g[r][c]=g[a][d];g[a][d]=t;const u=B.findMatches(g,new Set([r+','+c,a+','+d]));
if(u.length)o.push({v:B.scoreMatchRuns(g,u).rawTypeCounts[type]||0,a:{r,c},b:{r:a,c:d}});g[a][d]=g[r][c];g[r][c]=t}
o.sort((x,y)=>y.v-x.v);window._done=false;return o.length>0&&B.attemptSwap(o[0].a,o[0].b,()=>{window._done=true})}"""
OVERLAPS = """()=>{const box=e=>e.getBoundingClientRect(),hit=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
const bad=[],cards=[...document.querySelectorAll('#panel-skills .skill-node-card')];
if(cards.length!==4)bad.push('cards '+cards.length);
cards.forEach((c,i)=>{cards.slice(i+1).forEach(d=>{if(hit(box(c),box(d)))bad.push(c.innerText+' x '+d.innerText)});
if(c.scrollHeight>c.clientHeight+1||c.scrollWidth>c.clientWidth+1)bad.push('clipped '+c.innerText);
const k=box(document.getElementById('skills-canvas')),b=box(c);if(b.top<k.top||b.bottom>k.bottom)bad.push('outside '+c.innerText)});
const nav=['global-back-btn','screen-tip','global-breadcrumb'].map(i=>document.getElementById(i)).filter(e=>e&&e.textContent.trim());
for(const q of ['.skills-title','.skills-sp-pill'])for(const n of nav)if(hit(box(document.querySelector('#panel-skills '+q)),box(n)))bad.push(q+' x '+n.id);
const d=box(document.getElementById('skills-detail')),copy=document.querySelector('.skills-detail-copy'),t=box(copy);if(t.top<d.top+4||t.bottom>d.bottom-4)bad.push('detail text over border');
const spend=box(document.getElementById('skills-spend-btn'));if(spend.bottom>innerHeight)bad.push('spend button off screen');
return bad}"""


def shot(page, name):
    if shots: page.screenshot(path=str(Path(shots) / f"{name}.png"))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"), args=["--no-sandbox", "--mute-audio"])
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.evaluate("localStorage.setItem('codered_ux_v1',JSON.stringify({intro:'off',motion:'reduced'}))")
    page.reload()
    page.locator("#boot-gate").click()
    page.wait_for_function("document.getElementById('global-nav')&&!document.querySelector('#boot-gate:not(.is-hidden)')")
    page.wait_for_timeout(400)

    for w, h in ((390, 844), (360, 740), (320, 568)):
        page.set_viewport_size({"width": w, "height": h})
        for branch in range(3):
            page.evaluate("showPanel('skills')")
            page.locator(f'.skills-pip[data-branch-idx="{branch}"]').click()
            page.wait_for_timeout(600)
            bad = page.evaluate(OVERLAPS)
            shot(page, f"skills-{w}-{branch}")
            assert not bad, (w, h, branch, bad)
        page.evaluate("showScreen('hero')")
        print(f"ok   skills layout {w}x{h}")

    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("""window.said=[];new MutationObserver(l=>l.forEach(m=>said.push(m.target.textContent||''))).observe(document.body,{subtree:true,childList:true,characterData:true});
    window.start=id=>{const s=State.freshState();for(const k in s.nodes)s.nodes[k]=k===id?'open':'captured';s.audio=false;State.save(s);openNodeScreen(id);BreachBoard.startBreach();showScreen('breach')}""")

    page.evaluate("start('b2')")
    assert "TRACE" in page.locator("#screen-tip").inner_text()
    assert not page.locator("#breach-decay-track").is_visible() and page.locator("#fw-trace-bar").locator("..").is_visible()
    # Trace is only read out when a stealth match does no damage, so play on until one does.
    for _ in range(20):
        page.evaluate("()=>{const s=BreachBoard.getBreachState();s.fwHp=s.fwHpMax=9999;s.trace=40}")
        if not page.evaluate(PLAY, "stealth"): page.evaluate("BreachBoard.generateBoard();BreachBoard.renderBoard()"); continue
        page.wait_for_function("window._done||BreachBoard.getBreachState().ended")
        page.wait_for_timeout(450)
        said = page.evaluate("said")
        if any("of 100" in x for x in said): break
    assert any("of 100" in t for t in said), "no trace announcement heard"
    assert not any("undefined" in t or "NaN" in t for t in said)
    print("ok   trace announcements")
    page.evaluate("BreachBoard.getBreachState().ended||BreachBoard.endBreach('BAIL')")
    page.wait_for_timeout(400)

    page.evaluate("start('b4')")
    tip = page.locator("#screen-tip").inner_text()
    assert "DECAY" in tip and "TRACE" not in tip, tip
    assert page.locator("#breach-decay-track").is_visible()
    assert page.locator("#breach-decay-text").inner_text() == "DECAY 0/100"
    for value in (40, 80):
        page.evaluate("v=>BreachBoard.setDuelDecay(v)", value)
        page.wait_for_timeout(500)
        ratio = page.evaluate("()=>{const b=document.getElementById('breach-decay-bar'),r=b.getBoundingClientRect(),t=b.parentElement.getBoundingClientRect();return r.width/t.width}")
        assert abs(ratio - value / 100) < .03, ratio
        # High decay deliberately corrupts labels for a moment, so wait for the clean text.
        page.wait_for_function("v=>document.getElementById('breach-decay-text').textContent==='DECAY '+v+'/100'", arg=value)
        assert page.evaluate("document.getElementById('breach-decay-bar').classList.contains('is-high')") == (value >= 75)
        colour = page.evaluate("getComputedStyle(document.getElementById('breach-decay-bar')).backgroundColor.match(/[0-9]+/g).map(Number)")
        assert colour[0] > 200 and colour[1] < 120, f"danger bar must be red, got {colour}"
        shot(page, f"duel-{value}")
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(200)
    shot(page, "duel-320")
    print("ok   duel decay readout and tip")

    snippets = page.evaluate("CONFIG.VAULT.snippets.map(s=>[s.id,s.title,s.lang,s.code])")
    assert [s[0] for s in snippets] == [f"s{i}" for i in range(1, 35)], "snippet ids must stay stable for saves"
    for field in (1, 3):
        assert len({s[field].lower() for s in snippets}) == 34
    assert not [s[1] for s in snippets if "clamp" in s[1].lower()][1:]
    result = page.evaluate("""async()=>{const g=id=>CONFIG.VAULT.snippets.find(s=>s.id===id).code,f=(id,n)=>Function(g(id)+';return '+n)();let n=0;
    return [f('s13','shuffle')([1,2,3,4]).sort().join(),f('s17','query')({a:1,b:null,c:'x y'}),await f('s18','poll')(()=>++n>2,1),await f('s18','poll')(()=>false,1,2),JSON.stringify(f('s34','countBy')(['a','b','a'],x=>x))]}""")
    assert result == ["1,2,3,4", "a=1&c=x+y", True, False, '{"a":2,"b":1}'], result
    print("ok   34 unique snippets, replacements run")
    assert not errors, errors
    browser.close()
srv.shutdown()
print("PASSED phase 1 repair checks")
