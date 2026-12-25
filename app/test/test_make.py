# 「새 기수 데이터 만들기」(make.html) 헤드리스 테스트: python3 app/test/test_make.py → "PASS n/n"
# 브라우저에서 pdf.js+Pyodide로 만든 JSON이 PC의 framework/build.py 결과와 같은지(20기), 메일 절을 뺀 변형 v5에서 그 절만 빠짐으로 뜨는지.
# CDN(pdf.js, Pyodide)을 쓰므로 인터넷이 필요해요.
import filecmp, functools, http.server, json, pathlib, subprocess, sys, threading
from playwright.sync_api import sync_playwright

app = pathlib.Path(__file__).resolve().parent.parent
root = app.parent
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(app))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/'
results = []

def ok(name, cond, extra=''):
    results.append(bool(cond))
    print(('ok   ' if cond else 'FAIL ') + name + (f'  ({extra})' if extra and not cond else ''))

for f in ('build.py', 'defaults.json'):
    ok(f'app/py/{f} = framework/{f}', filecmp.cmp(app / 'py' / f, root / 'framework' / f, shallow=False))

def pc_build(src, ov):
    out = pathlib.Path('/tmp') / f'make_ref_{src.name}.json'
    args = [sys.executable, str(root / 'framework/build.py'), str(src), '--out', str(out)]
    if ov: args += ['--override', str(ov)]
    subprocess.run(args, capture_output=True, check=True)
    return json.loads(out.read_text(encoding='utf-8'))

def browser_build(pg, src, ov):
    pg.goto(BASE + 'make.html')
    pg.set_input_files('#src', sorted(str(p) for p in src.iterdir() if p.suffix in ('.pdf', '.txt', '.md')))
    if ov: pg.set_input_files('#ov', str(ov))
    pg.click('#go')
    pg.wait_for_selector('#out:not([hidden])', timeout=180000)
    with pg.expect_download() as d:
        pg.click('#save')
    return json.loads(pathlib.Path(d.value.path()).read_text(encoding='utf-8')), pg

def same(label, a, b):
    for k in ('cohort', 'period', 'class_weekday', 'teams'):
        ok(f'{label} {k}', a[k] == b[k], f'{a[k]} vs {b[k]}')
    ok(f'{label} 마감 규칙', {k: v['offset'] for k, v in a['deadline_rules'].items()} == {k: v['offset'] for k, v in b['deadline_rules'].items()})
    ok(f'{label} 파일명 틀', {k: v['template'] for k, v in a['filenames'].items()} == {k: v['template'] for k, v in b['filenames'].items()})
    ok(f'{label} 받는 곳', sorted(a['mail']['to']) == sorted(b['mail']['to']))
    ca, cb = {c['date']: c for c in a['classes']}, {c['date']: c for c in b['classes']}
    ok(f'{label} 수업 {len(cb)}번', ca == cb, f'브라우저 {len(ca)}, 다른 날 {sorted(set(ca) ^ set(cb))[:3] or [d for d in cb if ca.get(d) != cb[d]][:3]}')
    ok(f'{label} 빠짐 목록', sorted(a['report']['missing']) == sorted(b['report']['missing']), f"{a['report']['missing']} vs {b['report']['missing']}")

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(accept_downloads=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    src, ov = root / '원본/20기', root / 'framework/cohorts/20/override.yml'
    a, pg = browser_build(pg, src, ov)
    same('20기', a, pc_build(src, ov))
    ok('20기 경영서 -5는 override로', a['deadline_rules']['경영서']['source'] == 'override')
    v5 = root / '원본/변형/v5'
    if v5.exists():
        a, pg = browser_build(pg, v5, None)
        same('v5', a, pc_build(v5, root / 'framework/cohorts/none.yml'))
        ok('v5 빠짐에 받는 곳', any('mail to' in x for x in a['report']['missing']))
        ok('v5 화면 「빠짐」 열림', pg.locator('#rep-missing').get_attribute('open') is not None)
    pg.set_viewport_size({'width': 360, 'height': 800})
    pg.screenshot(path='/tmp/make_360.png', full_page=True)
    ok('가로 스크롤 없음(360px)', pg.evaluate('document.documentElement.scrollWidth <= 360'))
    ok('페이지 오류 없음', not errs, errs[:2])
    br.close()
print(('PASS' if all(results) else 'FAIL') + f' {sum(results)}/{len(results)}')
