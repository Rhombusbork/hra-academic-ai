# 배포된 사이트가 열리고 화면이 그려지는지 본다: python3 app/test/check_live.py [URL]
import sys
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'https://rhombusbork.github.io/hra-academic-ai/'
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 740})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    r = pg.goto(URL); pg.wait_for_selector('#expected')
    exp = pg.text_content('#expected')
    pg.fill('#filename', r'C:\x\hra20_1조-기업실무(우리가 만드는 HRA).hwpx')
    good = '규칙에 맞아요' in pg.text_content('#result')
    print('status', r.status, '| 파일명 칸:', exp.strip()[:40], '| 경로 붙여넣기 통과:', good, '| JS 오류:', len(errs))
    b.close()
    sys.exit(0 if r.status == 200 and good and not errs else 1)
