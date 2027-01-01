"""Renders every sound without speakers and checks each one is heard, none distort, and OFF means off."""
import functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
JS = """async quiet=>{
  const R=22050,gap=2.2;let c=new OfflineAudioContext(1,R*2,R);window.AudioContext=function(){return c};
  const probe=await import('/src/trojan/sfx.js?names');const names=Object.keys(probe.SFX).concat('breath');
  c=new OfflineAudioContext(1,Math.ceil(names.length*gap*R),R);const m=await import('/src/trojan/sfx.js?'+quiet);if(quiet)m.setSound(false);m.unlock();
  names.forEach((n,i)=>c.suspend(i*gap+.05).then(()=>{if(n==='breath')m.setStrain(1);else m.SFX[n](n==='match'?8:3,4);c.resume()}));
  const d=(await c.startRendering()).getChannelData(0);
  return names.map((n,i)=>{const a=d.subarray(Math.ceil((i*gap+.05)*R),Math.floor((i+1)*gap*R));let peak=0;for(const x of a)peak=Number.isFinite(x)?Math.max(peak,Math.abs(x)):99;return [n,peak]})}"""
with sync_playwright() as p:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE")); g = b.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e))); g.goto(f"http://127.0.0.1:{srv.server_port}/package.json")
    for n, peak in g.evaluate(JS, 0): assert (0.03 if n not in ("key",) else 0.005) < peak < 0.95, (n, peak)
    assert all(peak == 0 for _, peak in g.evaluate(JS, 1)), "SOUND: OFF still makes noise"
    assert not errs, errs; b.close()
print("trojan_sound PASS")
