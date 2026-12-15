"""Load an existing REAL run in Studio V5 and measure review coverage on loopback."""
from pathlib import Path
from threading import Thread
import argparse
import json
import sys
import webbrowser

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from run_v4 import Handler, Studio, ThreadingHTTPServer


def measure(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        candidates = sorted((Path.home() / 'Library/Caches/ms-playwright').glob(
            'chromium_headless_shell-*/*/chrome-headless-shell'))
        browser = pw.chromium.launch(executable_path=str(candidates[-1]) if candidates else None)
        try:
            page = browser.new_page()
            page.set_default_timeout(8000)
            page.goto(url)
            page.wait_for_selector('[data-v5row]')
            assert page.inner_text('#mode') == 'REAL / BTSD'
            page.click('[data-invest="episodes"]')
            count = page.locator('[data-ep]').count()
            assert count == 40 and page.locator('#t4Editor').count() == 1
            clicks = 0
            for i in range(count):
                if i:
                    page.locator(f'[data-ep="{i}"]').click()
                    clicks += 1
                assert page.evaluate('(i)=>document.querySelector("#epDetail h2").textContent === R.sample.sample[i]', i)
            page.click('[data-invest="batch"]')
            assert page.evaluate('''() => {
              const rows = [...document.querySelectorAll('[data-v5row]')];
              return rows.length===40 && rows.every((row,i) =>
                row.textContent.includes(R.sample.sample[i]) && row.querySelector('[data-v5save]'));
            }''')
            print(f'REAL BTSD · Inspector 1/{count} editor, {clicks} clicks. Batch {count}/{count}, 0 clicks to switch episodes.')
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path, help='Existing results/real/<run> directory')
    parser.add_argument('--measure', action='store_true')
    args = parser.parse_args()
    run = args.run.expanduser().resolve()
    sample = json.loads((run / 'sample40.json').read_text())
    if (run.parent.name != 'real' or sample['group_code'] != 'BTSD'
            or json.loads((run / 'summary.json').read_text())['mode'] != 'real'
            or sample != json.loads((ROOT / 'ket-qua/sample40.json').read_text())):
        parser.error('Expected the official BTSD REAL sample')
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        server.studio = Studio(run.parent.parent)
        url = f'http://127.0.0.1:{server.server_port}/?run=real/{run.name}&view=batch'
        if args.measure:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                measure(url)
            finally:
                server.shutdown()
                thread.join()
        else:
            print(url, flush=True)
            webbrowser.open(url)
            server.serve_forever()


if __name__ == '__main__':
    main()
