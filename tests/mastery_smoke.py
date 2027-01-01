"""Local browser fixture coverage for mastery records, rewards and persistence."""
import os, json, threading, http.server, socketserver, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ.get("CODE_RED_ROOT",Path(__file__).resolve().parents[1]/"dist")).resolve()
out=Path(os.environ.get("CODE_RED_SCREENSHOTS",tempfile.mkdtemp(prefix="codered-mastery-")));out.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
    def log_message(self,*a):pass
srv=socketserver.TCPServer(("127.0.0.1",0),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_address[1]}"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),headless=True,
        args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--mute-audio"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    def screen(s):page.wait_for_function("s=>getActiveScreen()===s",arg=s,timeout=10000)
    def click(s):page.locator(s).click(timeout=7000)
    def snap(name):page.wait_for_timeout(250);page.screenshot(path=out/(name+".png"),scale="css");print(name,flush=True)
    def start_node(id,replay=False):
        click("#ux-map-fit");click(f'.mesh-node[data-node-id="{id}"]')
        if replay:click("#ux-map-replay")
        screen("node")
        click("#node-breach-btn");screen("breach")
    def finish(turns,trace,chain,match,outcome="WIN",released=None):
        data={"turnNumber":turns,"trace":trace,"metrics":{"maxChain":chain,"maxMatch":match}}
        if released is not None:data["released"]=released
        r=page.evaluate("""([x,outcome])=>{const bs=BreachBoard.getBreachState();if(x.released!==undefined){bs.modifier.released=x.released;delete x.released;}Object.assign(bs,x);return BreachBoard.endBreach(outcome)}""",[data,outcome])
        screen("result");return r
    page.goto(url);click("#boot-gate");page.wait_for_timeout(2900);screen("hero")
    click('[data-hero-command="settings"]');page.locator("#ux-crt").select_option("low");page.locator("#ux-motion").select_option("reduced");page.locator("#ux-intro").select_option("off");page.locator("#ux-fullscreen").uncheck();click("#ux-settings-done")
    # Seed previous captures without a record field, as in the first L03 release.
    page.evaluate("""()=>{const s=State.get();for(const k of Object.keys(s.nodes))s.nodes[k]='captured';for(const k of Object.keys(s.layers['02']))s.layers['02'][k]='captured';delete s.records;s.sp=15;State.save(s)}""")
    assert page.evaluate("Object.keys(State.get().records).length") == 0
    click("#ux-meshnet-command");screen("meshnet")
    start_node("c1")
    # Simulate an in-progress checkpoint made by preview v1, before records/metrics.
    legacy_cp=page.evaluate("""()=>{const cp=JSON.parse(sessionStorage.getItem('codered_breach_checkpoint_v1')),old=JSON.parse(cp.profile);delete old.records;delete old.mutations;delete old.layers["04"];delete cp.breach.metrics;delete cp.breach.mutation;delete cp.breach.mutationUsed;cp.profile=JSON.stringify(old);return JSON.stringify(cp)}""")
    page.add_init_script("if(!sessionStorage.getItem('qa_legacy_cp_injected')){sessionStorage.setItem('codered_breach_checkpoint_v1',"+json.dumps(legacy_cp)+");sessionStorage.setItem('qa_legacy_cp_injected','1')}")
    page.reload();click("#boot-gate");page.wait_for_timeout(2900);screen("hero")
    click("#ux-resume-command");screen("breach")
    assert page.evaluate("BreachBoard.getBreachState().nodeId")=="c1"
    r=finish(8,18,3,4)
    assert r["personalRecord"]["bonus"]==12 and r["data"]==34+12,r
    assert r["sp"]==1 and not r["replay"]
    assert r["personalRecord"]["record"]["mastered"]
    snap("01-mastery-awarded")
    click("#record-result-open")
    assert page.locator('[data-record-node="c1"]').count()==1 and "MASTERED" in page.locator('[data-record-node="c1"]').inner_text()
    snap("02-records")
    page.locator("#ux-vault-search").fill("Reception")
    assert page.locator(".mastery-record-card").count()==1
    page.locator("#ux-vault-search").fill("")
    click("#ux-vault-filter");assert page.locator(".mastery-record-card").count()==1
    click("#ux-vault-filter")
    page.get_by_role("button",name="L01",exact=True).click()
    assert page.locator('[data-record-node="b1"]').count()==1
    page.get_by_role("button",name="L03",exact=True).click()
    assert page.locator(".mastery-record-card").count()==8
    click("#global-back-btn");page.wait_for_timeout(300);click("#result-return-btn");screen("meshnet")
    assert "mastery complete" in page.locator('.mesh-node[data-node-id="c1"]').get_attribute("aria-label")
    start_node("c1",True)
    r2=finish(6,10,4,5)
    assert r2["replay"] and r2["personalRecord"]["bonus"]==0 and r2["data"]==34 and r2["sp"]==0,r2
    rec=page.evaluate("State.get().records.c1")
    assert rec["clears"]==2 and rec["bestTurns"]==6 and rec["bestChain"]==4 and rec["bestMatch"]==5 and rec["mastered"],rec
    snap("03-replay-personal-best")
    click("#result-return-btn");screen("meshnet")
    start_node("c2");no=finish(14,45,1,3,released=1)
    assert no["personalRecord"]["bonus"]==0 and not no["personalRecord"]["record"]["mastered"]
    click("#result-return-btn");screen("meshnet")
    start_node("c2",True);yes=finish(14,45,1,3,released=2)
    assert yes["personalRecord"]["bonus"]==12 and yes["sp"]==0
    snap("04-replay-earned-mastery")
    click("#result-return-btn");screen("meshnet")
    start_node("c3");lost=finish(10,100,2,3,"TRACED",released=2)
    assert lost["personalRecord"] is None and not page.evaluate("State.get().records.c3")
    click("#result-return-btn");screen("meshnet")
    start_node("c3");bail=finish(3,0,1,3,"BAIL")
    assert bail["personalRecord"] is None and not page.evaluate("State.get().records.c3")
    page.reload();click("#boot-gate");page.wait_for_timeout(2900);screen("hero")
    assert page.evaluate("State.get().records.c1.clears") == 2
    assert page.evaluate("State.get().records.c2.mastered") is True
    assert page.evaluate("State.get().records.c1.bestTurns") == 6
    click('[data-hero-command="vault"]');page.get_by_role("button",name="RECORDS 2",exact=True).click()
    page.set_viewport_size({"width":320,"height":568});snap("05-compact-records")
    assert not errors,errors
    print("PASSED mastery first-clear and replay, one-time awards, failures, search, filters and reload",flush=True)
    browser.close()
srv.shutdown()
