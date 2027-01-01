"""Checks NGX follows Portrait's answer and that old developer unlocks are gone.
Serves dist/ locally and fakes Portrait, so no real account or server is touched."""
import functools, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(os.environ.get('CODE_RED_ROOT', Path(__file__).resolve().parent.parent / 'dist')).resolve()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(root)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}/'
CORS = {'access-control-allow-origin': base[:-1], 'access-control-allow-credentials': 'true', 'access-control-allow-headers': 'content-type'}
def run(browser, name, answer, want, query='', storage=None, press_g=False):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}); page = ctx.new_page()
    errors, posts = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    def route(r):
        u = r.request.url
        if u.startswith(base): return r.continue_()
        if u.endswith('/api/entitlement'):
            return r.abort() if answer is None else r.fulfill(status=200, headers=CORS, content_type='application/json', body=json.dumps(answer))
        if u.endswith('/api/records'):
            if r.request.method == 'POST': posts.append(json.loads(r.request.post_data))
            return r.fulfill(status=200, headers=CORS, body='{}')
        r.abort()
    page.route('**/*', route)
    if storage: page.add_init_script(''.join(f'if(!localStorage.getItem({json.dumps(k)}))localStorage.setItem({json.dumps(k)},{json.dumps(v)});' for k, v in storage.items()))
    page.goto(base + query)
    page.wait_for_function("NGX.getState().status !== 'checking'")
    if press_g: page.keyboard.press('g')
    page.wait_for_timeout(1900)
    st = page.evaluate("({...NGX.getState(), active: NGX.isActive(), row: document.querySelector('#skills-ngx-row').textContent})")
    got = (st['status'], st['active'])
    label = {'owned': 'NGX — ON', 'not-owned': 'LOCKED', 'signed-out': 'SIGN IN', 'error': 'CHECK FAILED'}[want[0]]
    assert label in st['row'], (name, 'row text', st['row'])
    assert got == want, (name, got, want)
    assert not errors, (name, errors)
    assert bool(posts) == bool(answer and answer['signedIn']), (name, 'records posts', len(posts))
    print('ok  ', name, '|', st['row']); return page, ctx
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'), headless=True, args=['--no-sandbox', '--mute-audio'])
    out, no, yes = {'signedIn': False, 'ngx': False}, {'signedIn': True, 'ngx': False}, {'signedIn': True, 'ngx': True}
    run(b, 'signed out', out, ('signed-out', False))
    run(b, 'signed in, no NGX', no, ('not-owned', False))
    page, ctx = run(b, 'owner, NGX on by default', yes, ('owned', True))
    page.evaluate('NGX.toggleEnabled()'); page.reload(); page.wait_for_function("NGX.getState().status === 'owned'")
    assert page.evaluate('NGX.isActive()') is False; print('ok   owner turned it off, stays off after reload')
    run(b, 'Portrait unreachable', None, ('error', False))
    run(b, '?ngx=1 does nothing', out, ('signed-out', False), query='?ngx=1')
    run(b, 'old dev flag does nothing', out, ('signed-out', False), storage={'codered_ngx_dev': '1'})
    run(b, 'G key does nothing', out, ('signed-out', False), press_g=True)
    # an owner's saved breach must still be resumable once the answer arrives
    page, ctx = run(b, 'owner for resume check', yes, ('owned', True))
    def boot(): page.locator('#boot-gate').click(); page.wait_for_timeout(2900)
    boot(); page.locator('#ux-meshnet-command').click(); page.locator('.mesh-node[data-node-id="b1"]').click()
    page.locator('#node-breach-btn').click()
    page.wait_for_function("sessionStorage.getItem('codered_breach_checkpoint_v1')")
    page.reload(); page.wait_for_function("NGX.getState().status === 'owned'"); boot()
    page.locator('#ux-resume-command').click(timeout=5000)
    assert page.evaluate("document.querySelector('#app').dataset.screen") == 'breach'; print('ok   owner can resume a breach after reload')
    b.close()
print('PASSED NGX entitlement checks')
