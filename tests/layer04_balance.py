"""Seeded local Research Guardian balance smoke. Uses real game swaps and skill state.
Animation timers are shortened to speed testing; game rules remain unchanged.
Outcomes are exploratory rather than a statistical win-rate or balance claim.
No real user profile or production site is accessed.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,threading,http.server,socketserver,json
root=Path(os.environ.get("CODE_RED_ROOT",Path(__file__).resolve().parents[1]/"dist")).resolve()
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*a):pass
srv=socketserver.TCPServer(("127.0.0.1",0),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{srv.server_address[1]}"
pick="""()=>{
 const g=BreachBoard.getBoard(),b=BreachBoard.getBreachState(),q=new Set([...(b.modifier?.quarantine||[]),...(b.turnNumber%2===0&&b.modifier.bypassTurn!==b.turnNumber?b.modifier.unstable||[]:[])]),marks=[...(b.modifier?.quarantine||[]),...(b.modifier?.matrix||[]),...(b.modifier?.unstable||[])].map(k=>k.split(',').map(Number));
 let best=null;const pressure=b.isDuel?b.decay:b.trace;
 for(let r=0;r<6;r++)for(let c=0;c<6;c++)for(let [dr,dc] of [[1,0],[0,1]]){
   let nr=r+dr,nc=c+dc;if(nr>5||nc>5||q.has(r+','+c)||q.has(nr+','+nc))continue;
   let t=g[r][c];g[r][c]=g[nr][nc];g[nr][nc]=t;
   let runs=BreachBoard.findMatches(g,new Set([r+','+c,nr+','+nc]));
   if(runs.length){let x=BreachBoard.scoreMatchRuns(g,runs),raw=x.rawTypeCounts||{},adj=marks.filter(([mr,mc])=>x.cells.some(z=>Math.abs(mr-z.r)+Math.abs(mc-z.c)<=1)).length;
     let score=(raw.exploit||0)*2.8+(raw.payload||0)*(b.payloadCharge>=b.payloadRequired-3?3.9:2.0)+(raw.stealth||0)*(pressure>65?7:pressure>35?4:0.7)+(raw.zeroday||0)*5+adj*5+Math.max(...runs.map(x=>x.length))*0.5+x.shards*0.5;
     if(!best||score>best.score)best={score,a:{r,c},b:{r:nr,c:nc}};
   }g[nr][nc]=g[r][c];g[r][c]=t;
 }return best;
}"""
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--single-process','--no-zygote','--mute-audio'])
 page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
 page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 page.goto(url);page.locator('#boot-gate').click();page.wait_for_timeout(3000)
 page.locator('[data-hero-command="settings"]').click();page.locator('#ux-hints').uncheck();page.locator('#ux-motion').select_option('reduced');page.locator('#ux-performance').select_option('low');page.locator('#ux-settings-done').click()
 page.evaluate("(()=>{const f=window.setTimeout.bind(window);window.setTimeout=(fn,ms,...args)=>f(fn,Math.min(ms||0,25),...args)})()")
 for i,build in enumerate(['stealth','mesh','fortress']):
  page.evaluate("""build=>{let k=20270101;Math.random=()=>((k=(Math.imul(k,1664525)+1013904223)>>>0)/4294967296);let s=State.freshState();for(let n of Object.keys(s.nodes))s.nodes[n]='captured';for(let n of Object.keys(s.layers['02']))s.layers['02'][n]='captured';for(let n of Object.keys(s.layers['03']))s.layers['03'][n]='captured';for(let n of Object.keys(s.layers['04']))if(n!=='r8')s.layers['04'][n]='captured';s.skills={stealth:[1,0,0,0],mesh:[1,0,0,0],fortress:[1,0,0,0]};s.skills[build]=[1,1,1,1];s.master={stealth:'phantom',mesh:'swarm',fortress:'citadel'}[build];const id={stealth:'ghost_buffer',mesh:'chain_relay',fortress:'last_stand'}[build];s.mutations={owned:[id],active:id};s.audio=false;s.sp=2;State.save(s);showScreen('meshnet');Meshnet.switchLayer('04');openNodeScreen('r8');BreachBoard.startBreach();showScreen('breach')}""",build)
  print('RUN',build,flush=True)
  for t in range(1,65):
   status=page.evaluate('BreachBoard.getBreachState()')
   if status['ended']:break
   if build=='stealth' and not status['mutationUsed'] and status['decay']>=65:page.locator('#mutation-activate').click()
   move=page.evaluate(pick)
   if not move:print('NO MOVE',status,flush=True);break
   valid=page.evaluate("m=>{window._qaDone=false;return BreachBoard.attemptSwap(m.a,m.b,()=>window._qaDone=true)}",move)
   if not valid:print('INVALID',move,flush=True);break
   page.wait_for_function('window._qaDone===true||BreachBoard.getBreachState().ended',timeout=10000)
   status=page.evaluate("BreachBoard.getBreachState()")
   print(t,'hp',status['fwHp'],'decay',status['decay'],'phase',status['modifier']['phase'],flush=True)
   if status['ended']:break
  print('RESULT',build,page.evaluate('BreachBoard.getLastResult()'),flush=True)
  page.wait_for_timeout(200)
  if not page.evaluate('BreachBoard.getBreachState().ended'):page.evaluate('BreachBoard.endBreach("BAIL")')
 assert not errs,errs
 browser.close()
srv.shutdown()
