"""Check real Chromium manifest/installability and service worker at production URL scope.
This is not a physical Android WebAPK install test.
"""
import pathlib,tempfile,threading,http.server,json
from playwright.sync_api import sync_playwright,expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    pathlib.Path(tmp,'TOS-Scientific-Data-Centre').symlink_to(ROOT/'site',target_is_directory=True)
    from functools import partial
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),partial(http.server.SimpleHTTPRequestHandler,directory=tmp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/TOS-Scientific-Data-Centre/'
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            ctx=browser.new_context(viewport={'width':820,'height':1180})
            page=ctx.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url,wait_until='domcontentloaded')
            page.wait_for_function("navigator.serviceWorker.controller !== null",timeout=30000)
            expect(page.locator('#build-status')).to_contain_text('worker 5.5',timeout=15000)
            expect(page.locator('#build-status')).to_contain_text('192x192, 512x512')
            cdp=ctx.new_cdp_session(page)
            manifest=cdp.send('Page.getAppManifest')
            print('Manifest errors:',json.dumps(manifest.get('errors',[])))
            assert not any(e.get('critical') for e in manifest.get('errors',[])),manifest
            result=cdp.send('Page.getInstallabilityErrors')
            print('Chromium installability:',json.dumps(result))
            assert not result.get('installabilityErrors'),result
            for w,h in [(390,844),(820,1180),(1280,800)]:
                page.set_viewport_size({'width':w,'height':h})
                expect(page.locator('.mission-nav button[data-view=weather]')).to_be_visible()
                page.locator('.mission-nav button[data-view=weather]').click()
                expect(page.locator('#weather-studio')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
                page.locator('.mission-nav button[data-view=overview]').click()
            # Exercise real cache, not a fake installation event.
            ctx.set_offline(True)
            page.reload(wait_until='domcontentloaded')
            expect(page.locator('.mission-nav button[data-view=weather]')).to_be_visible()
            page.locator('.mission-nav button[data-view=weather]').click()
            expect(page.locator('#weather-studio')).to_be_visible()
            assert not errors,errors
            ctx.set_offline(False)
            page.goto(url+'?build=55&view=weather',wait_until='domcontentloaded')
            expect(page.locator('#weather-studio')).to_be_visible()
            browser.close()
    finally:
        server.shutdown()
