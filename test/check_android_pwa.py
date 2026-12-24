# 안드로이드 폰처럼 열어 PWA 설치 조건을 본다: python3 app/test/check_android_pwa.py [URL]
# 에뮬레이터 대신 Chromium의 기기 흉내(Pixel 7)와 CDP 설치 가능 검사를 쓴다.
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'https://rhombusbork.github.io/hra-academic-ai/'
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(**p.devices['Pixel 7'])
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('#expected')
    sw = pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active).catch(() => false)")
    cdp = ctx.new_cdp_session(pg)
    inst = cdp.send('Page.getInstallabilityErrors').get('installabilityErrors', [])
    man = cdp.send('Page.getAppManifest')
    wide = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    # 오프라인으로 다시 열기
    ctx.set_offline(True); pg.reload(); off = pg.is_visible('#expected'); ctx.set_offline(False)
    res = {'서비스워커': sw, '설치 오류': [e['errorId'] for e in inst], '매니페스트 오류': len(man.get('errors', [])),
           '가로 넘침': wide, '오프라인 열림': off, 'JS 오류': len(errs)}
    print(json.dumps(res, ensure_ascii=False))
    b.close()
    sys.exit(0 if sw and not inst and not wide and off and not errs else 1)
