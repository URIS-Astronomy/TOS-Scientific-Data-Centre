"""End-to-end browser fixture (desktop and mobile viewport)."""
import pathlib, subprocess, time
from playwright.sync_api import sync_playwright,expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
fixture=ROOT/'checks'/'fixture.fits'
subprocess.run(['python',str(ROOT/'checks'/'verify_science.py'),'--fixture',str(fixture)],check=True)
server=subprocess.Popen(['python','-m','http.server','8765','--bind','127.0.0.1','--directory',str(ROOT/'site')])
try:
    time.sleep(1)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8765/',wait_until='domcontentloaded')
        expect(page.get_by_role('button',name='Data vault')).to_be_visible()
        page.get_by_role('button',name='Data vault').click()
        expect(page.get_by_role('heading',name='Scientific data vault')).to_be_visible()
        page.get_by_role('button',name='Astro lab').click()
        expect(page.get_by_role('heading',name='ASTRO / LAB')).to_be_visible()
        page.locator('#standalone-lab input[type=file]').set_input_files(str(fixture))
        expect(page.locator('#standalone-lab .engine-status')).to_contain_text('READY /',timeout=240000)
        page.get_by_label('HDU / extension').select_option('6')
        page.get_by_role('button',name='Render image').click()
        expect(page.locator('#standalone-lab .science-image')).to_have_attribute('width','80',timeout=60000)
        expect(page.locator('#standalone-lab .engine-status')).to_contain_text('READY /',timeout=60000)
        page.get_by_label('HDU / extension').select_option('5')
        page.get_by_role('button',name='Plot selected columns').click()
        expect(page.locator('#standalone-lab .engine-status')).to_contain_text('READY /',timeout=60000)
        expect(page.locator('#standalone-lab')).to_contain_text('3 samples')
        page.get_by_label('HDU / extension').select_option('4')
        page.get_by_label('X pixel (0-based)').fill('20')
        page.get_by_label('Y pixel (0-based)').fill('20')
        page.get_by_role('button',name='Extract at selected pixel').click()
        expect(page.locator('#standalone-lab')).to_contain_text('3 samples',timeout=60000)
        page.get_by_label('HDU / extension').select_option('1')
        page.get_by_label('X pixel (0-based)').fill('20')
        page.get_by_label('Y pixel (0-based)').fill('20')
        page.get_by_label('1σ uncertainty HDU').select_option('2')
        page.get_by_label('Data quality mask HDU').select_option('3')
        page.get_by_role('button',name='Measure aperture').click()
        expect(page.locator('#standalone-lab pre').first).to_contain_text('"net_sum": 500',timeout=60000)
        assert not errors, errors
        browser.close()
        desktop=browser if False else p.chromium.launch(headless=True,args=['--no-sandbox'])
        page=desktop.new_page(viewport={'width':1440,'height':900})
        page.goto('http://127.0.0.1:8765/')
        expect(page.get_by_role('heading',name='Explore beyond the visible.')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        desktop.close()
finally:
    server.terminate()
    fixture.unlink(missing_ok=True)
