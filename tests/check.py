#!/usr/bin/env python3
"""Check the demo page in headless Chromium with several browser identities.

Usage:
    python3 -m http.server 8000          # in the repository root
    python3 tests/check.py [BASE_URL]     # default http://127.0.0.1:8000/

Needs Playwright for Python with Chromium (pip install playwright,
playwright install chromium). Headless Chromium never fires
beforeinstallprompt and does not emulate display-mode, so both are simulated:
a fake event with prompt() and userChoice, and an overridden matchMedia.
Only the user agent changes between runs, so this checks the page's own
logic, not the behaviour of Safari, Firefox or a real phone.
"""
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000/'

# name: (user agent, mobile, expected start of the first step)
AGENTS = {
    'iphone-safari': ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 '
                      '(KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1', True, 'Tippen Sie auf Teilen'),
    'iphone-edge': ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 '
                    '(KHTML, like Gecko) Version/18.0 EdgiOS/141.0.3537.71 Mobile/15E148 Safari/605.1.15',
                    True, 'Tippen Sie auf das Menü'),
    'iphone-chrome': ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 '
                      '(KHTML, like Gecko) CriOS/141.0.7390.96 Mobile/15E148 Safari/604.1',
                      True, 'Tippen Sie in der Adresszeile'),
    'android-chrome': ('Mozilla/5.0 (Linux; Android 15; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/141.0.0.0 Mobile Safari/537.36', True, 'Öffnen Sie das Menü des Browsers'),
    'desktop-chrome': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/141.0.0.0 Safari/537.36', False, 'Öffnen Sie das Menü des Browsers'),
    'desktop-edge': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                     'Chrome/141.0.0.0 Safari/537.36 Edg/141.0.3537.71', False, 'Öffnen Sie das Menü des Browsers'),
    'desktop-safari': ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '
                       'Version/18.5 Safari/605.1.15', False, 'Wählen Sie in der Menüleiste Ablage'),
    'desktop-firefox': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
                        False, 'Firefox legt Websites'),
}

FAKE_PROMPT = """() => {
  const e = new Event('beforeinstallprompt', {cancelable: true});
  e.prompt = () => { window.__prompted = (window.__prompted || 0) + 1; };
  e.userChoice = Promise.resolve({outcome: 'dismissed'});
  window.__prevented = !window.dispatchEvent(e);
}"""

STANDALONE = """(() => { const original = window.matchMedia.bind(window);
  window.matchMedia = q => q.includes('display-mode: standalone')
    ? {matches: true, media: q, addEventListener() {}, removeEventListener() {}} : original(q); })()"""

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def context(browser, name):
    ua, mobile, _ = AGENTS[name]
    size = {'width': 390, 'height': 844} if mobile else {'width': 1400, 'height': 900}
    return browser.new_context(user_agent=ua, viewport=size, is_mobile=mobile, has_touch=mobile)


with sync_playwright() as p:
    browser = p.chromium.launch()

    for name, (_, _, first_step) in AGENTS.items():
        ctx = context(browser, name)
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(BASE, wait_until='networkidle')
        if name == 'android-chrome':
            cdp = ctx.new_cdp_session(page)
            check('installable (Page.getInstallabilityErrors empty)',
                  cdp.send('Page.getInstallabilityErrors')['installabilityErrors'] == [])
            check('manifest without errors', cdp.send('Page.getAppManifest').get('errors') == [])
        button = page.locator('[data-homescreen]')
        check(f'{name}: button visible', button.is_visible())
        button.click()
        page.wait_for_timeout(300)
        dialog = page.locator('dialog.ath-dialog')
        check(f'{name}: instructions open', dialog.evaluate('d => d.open'))
        steps = dialog.locator('li').all_inner_texts()
        check(f'{name}: first step "{first_step}"', bool(steps) and steps[0].startswith(first_step))
        box = dialog.bounding_box()
        page.mouse.click(box['x'] + 6, box['y'] + box['height'] / 2)
        page.wait_for_timeout(100)
        check(f'{name}: tap inside the box keeps it open', dialog.evaluate('d => d.open'))
        page.mouse.click(5, 5)
        page.wait_for_timeout(100)
        check(f'{name}: tap outside closes it', not dialog.evaluate('d => d.open'))
        check(f'{name}: no script errors', errors == [])
        ctx.close()

    # Chromium's install offer, simulated: the button opens the browser dialog
    for name in ('android-chrome', 'desktop-chrome'):
        ctx = context(browser, name)
        page = ctx.new_page()
        page.goto(BASE, wait_until='networkidle')
        page.evaluate(FAKE_PROMPT)
        page.locator('[data-homescreen]').click()
        page.wait_for_timeout(200)
        check(f'{name}: event intercepted', page.evaluate('window.__prevented'))
        check(f'{name}: browser dialog opened', page.evaluate('window.__prompted || 0') == 1)
        check(f'{name}: own instructions not shown', page.locator('dialog.ath-dialog').count() == 0)
        page.locator('[data-homescreen]').click()
        page.wait_for_timeout(200)
        check(f'{name}: second click shows instructions', page.locator('dialog.ath-dialog').evaluate('d => d.open'))
        page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
        page.wait_for_timeout(100)
        check(f'{name}: appinstalled hides the button', not page.locator('[data-homescreen]').is_visible())
        ctx.close()

    # started as an app: no button
    for name, script in (('android-chrome', STANDALONE),
                         ('iphone-safari', "Object.defineProperty(navigator, 'standalone', {get: () => true})")):
        ctx = context(browser, name)
        ctx.add_init_script(script)
        page = ctx.new_page()
        page.goto(BASE, wait_until='networkidle')
        check(f'{name} as app: no button', not page.locator('[data-homescreen]').is_visible())
        ctx.close()

    browser.close()

print(f'\n{len(failures)} failed' if failures else '\nall checks passed')
sys.exit(1 if failures else 0)
