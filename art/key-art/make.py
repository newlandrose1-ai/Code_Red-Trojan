import http.server,threading,functools,base64,json,io
from playwright.sync_api import sync_playwright
from PIL import Image
from pathlib import Path
import os
# Redraws the key art from board.png and layouts.json into ./out. Needs Python Playwright and Pillow.
D=str(Path(__file__).resolve().parent);os.makedirs(D+"/out",exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=D,**k)
    def translate_path(s,x): return str(Path(D).parents[1]/"src/trojan/font.css") if x=="/font.css" else super().translate_path(x)
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),Q);threading.Thread(target=srv.serve_forever,daemon=True).start()
LAY=json.load(open(D+"/layouts.json"))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),args=["--use-gl=swiftshader","--enable-webgl","--ignore-gpu-blocklist"]);g=b.new_page();g.on("pageerror",lambda e:print("ERR",e));g.goto(f"http://127.0.0.1:{srv.server_port}/art.html")
    for n,(W,H,L) in LAY.items():
        d=g.evaluate("([W,H,L])=>make(W,H,2,L)",[W,H,L]);im=Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB");im.save(f"{D}/out/{n}@2x.png");im.resize((W,H),Image.LANCZOS).save(f"{D}/out/{n}.png",optimize=True);print(n,im.size)
    b.close()
