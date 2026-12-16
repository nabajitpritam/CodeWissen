"""Optional visual smoke test after generating the demo with README flags."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as session:
    browser = session.chromium.launch( )
    page = browser.new_page(viewport=dict(width=1440,height=900))
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(Path('wissen-report/index.html').resolve().as_uri())
    page.locator('.node.active').wait_for(timeout=3000)
    page.screenshot(path='docs/studio.png')
    for tab in ['Impact','Calls','Coupling','Snapshot','Findings']:
        page.locator('nav button',has_text=tab).click()
        assert page.locator('#view').inner_text()
    page.locator('#view button',has_text='BOUNDARY').click()
    assert 'discounts.py' in page.locator('#detail').inner_text()
    page.keyboard.press('/')
    page.keyboard.type('reserve')
    assert page.locator('#files button').count()==1
    page.keyboard.press('Escape')
    page.locator('#files button',has_text='currency').click()
    page.locator('nav button',has_text='Impact').click()
    assert 'api → checkout → pricing → currency' in page.locator('#view').inner_text() or 'api → checkout → ledger → currency' in page.locator('#view').inner_text()
    for width in [390,768,1280]:
        page.set_viewport_size(dict(width=width,height=800))
        page.locator('nav button',has_text='Map').click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors, errors
    browser.close()
    print('Chromium smoke passed')
