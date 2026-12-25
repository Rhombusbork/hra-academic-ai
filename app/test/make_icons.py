# icon.svg → icon-192.png, icon-512.png
import pathlib
from playwright.sync_api import sync_playwright
app = pathlib.Path(__file__).resolve().parent.parent
svg = (app / 'icon.svg').read_text()
with sync_playwright() as p:
    b = p.chromium.launch()
    for n in (192, 512):
        pg = b.new_page(viewport={'width': n, 'height': n})
        pg.set_content(f'<style>body{{margin:0}}svg{{width:{n}px;height:{n}px;display:block}}</style>{svg}')
        pg.screenshot(path=str(app / f'icon-{n}.png'), omit_background=True)
    b.close()
