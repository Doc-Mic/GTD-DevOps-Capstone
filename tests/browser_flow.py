"""Browser acceptance test against the fictional eight-row sample only."""
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

base = os.getenv('BASE_URL', 'http://127.0.0.1:8080')
email = uuid4().hex + '@example.test'
password = uuid4().hex
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={'width': 1366, 'height': 980})
    page.set_default_timeout(12000)
    page.goto(base)
    expect(page.get_by_text('Synthetic demonstration', exact=True)).to_be_visible()
    expect(page.locator('.metric').first).to_contain_text('8')
    page.get_by_role('button', name='Evaluate selection').click()
    expect(page.locator('.scores')).to_contain_text('2 of 2 correct')
    page.locator('#region').select_option(label='Alpha Region')
    page.locator('#end-year').select_option(label='2002')
    page.get_by_role('button', name='Apply filters').click()
    expect(page.locator('.report-header')).to_contain_text('Alpha Region')
    expect(page.locator('.measurements').first).to_contain_text('75%')
    expect(page.locator('.scores')).to_have_count(0)
    if os.getenv('SCREENSHOT_DIR'):
        out = Path(os.environ['SCREENSHOT_DIR'])
        out.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=str(out / 'comparison.png'), full_page=True)
    def click(label):
        page.get_by_role('button', name=label, exact=True).click()
    def credentials():
        page.get_by_label('Email', exact=True).fill(email)
        page.get_by_label('Password', exact=True).fill(password)
    click('Saved analyses')
    click('Register')
    credentials()
    click('Create account')
    click('Save current analysis')
    expect(page.locator('.detail')).to_contain_text('3 excluded')
    click('Sign out')
    click('Saved analyses')
    credentials()
    click('Sign in')
    page.locator('.entry').first.click()
    expect(page.locator('.detail')).to_contain_text('3 excluded')
    expect(page.locator('.detail')).to_contain_text('correct on held-out records')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    click('Sign out')
    expect(page.locator('.detail')).to_have_count(0)
    browser.close()
print('PASS: browser filters, registration, saved results, sign-in, history and mobile width.')
