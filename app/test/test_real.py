# 실제 일정 데이터 탭(내 일정·제출 관리·경영서·고전) 헤드리스 테스트: python3 app/test/test_real.py  → "PASS n/n"
# 20기 JSON과 framework/test_variants.py가 만든 변형(원본/변형/v1 날짜+1년, v5 메일 절 없음, v6 기간 없음)으로 돌림.
import datetime as dt, functools, http.server, json, pathlib, shutil, sys, threading
from playwright.sync_api import sync_playwright

app = pathlib.Path(__file__).resolve().parent.parent
root = app.parent
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(app))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/index.html'
results = []

def ok(name, cond):
    results.append((name, bool(cond)))
    print(('ok   ' if cond else 'FAIL ') + name)

def expect(j, team):
    """Python으로 따로 셈: 낼 것 목록 (마감, 종류, 제목들)."""
    out = []
    for c in j['classes']:
        day = dt.date.fromisoformat(c['date'])
        for k, f in (('고전1차', 'classics'), ('고전2차', 'classics'), ('경영서', 'book'), ('기업실무', 'biz')):
            if f not in c or k not in j['deadline_rules']: continue
            if f == 'biz' and c.get('teams') and team not in c['teams']: continue
            out.append(((day + dt.timedelta(days=j['deadline_rules'][k]['offset'])).isoformat(), k, c[f]))
    return out

def run(pg, label, jpath, today, data_q=''):
    j = json.loads(jpath.read_text(encoding='utf-8'))
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(f'{BASE}?today={today}{data_q}')
    pg.evaluate('localStorage.clear()'); pg.reload()
    pg.wait_for_function("document.querySelectorAll('#books-body tr').length > 0")
    ok(f'{label} 기수 표시', f"{j['cohort']}기" in pg.text_content('#cohort'))
    # 내 일정
    t0 = dt.date.fromisoformat(today); t1 = t0 + dt.timedelta(days=14)
    want_cls = [c['date'] for c in j['classes'] if t0.isoformat() <= c['date'] < t1.isoformat()]
    want_due = [e for e in expect(j, '1조') if t0.isoformat() <= e[0] < t1.isoformat()]
    n_lines = pg.locator('#sched-list .line').count()
    ok(f'{label} 내 일정: 2주 안 수업 {len(want_cls)} + 마감 {len(want_due)}', n_lines == len(want_cls) + len(want_due) and n_lines > 0)
    # 제출 관리
    pg.click('#tab-sub')
    allx = expect(j, '1조')
    ok(f'{label} 제출 관리 개수 {len(allx)}', pg.text_content('#sub-count') == f'0/{len(allx)} 냈음')
    biz = next(e for e in allx if e[1] == '기업실무' and e[0] >= today)
    t = biz[2].split(') ', 1)[-1]
    fname = f"HRA{j['cohort']}_1조-기업실무({t})"
    ok(f'{label} 기업실무 파일명 {fname}', fname in pg.text_content('#sub-list'))
    has_mail = bool(j['mail']['to'])
    ok(f'{label} 받는 곳 {"보임" if has_mail else "없으면 안 보임"}', ('받는 곳' in pg.text_content('#sub-list')) == has_mail)
    first = pg.locator('#sub-list .sub').first
    fid = first.get_attribute('data-id')
    first.locator('input').click()
    pg.reload(); pg.wait_for_function("document.querySelectorAll('#books-body tr').length > 0")
    ok(f'{label} 냈음 표시가 새로고침 뒤에도 남음', pg.evaluate("JSON.parse(localStorage.getItem('hra-done-v1'))")
       .get(fid) == 1)
    pg.click('#tab-sub')
    ok(f'{label} 냈음 개수 1', pg.text_content('#sub-count').startswith('1/'))
    ok(f'{label} 기본은 오늘 뒤 마감만', pg.locator('#sub-list .sub').count() == len([e for e in allx if e[0] >= today]))
    pg.check('#sub-past')
    ok(f'{label} 지난 마감도 보기', pg.locator('#sub-list .sub').count() == len(allx))
    pg.uncheck('#sub-past')
    # 조 바꾸기: 기업실무가 조마다 있으면 개수 같음, 조 저장
    pg.select_option('#my-team', j['teams'][-1])
    ok(f'{label} 조 바꾸면 파일명도 바뀜', f"{j['teams'][-1]}-기업실무" in pg.text_content('#sub-list'))
    pg.reload(); pg.wait_for_function("document.querySelectorAll('#books-body tr').length > 0")
    ok(f'{label} 조 기억', pg.input_value('#my-team') == j['teams'][-1])
    pg.select_option('#my-team', '1조')
    # 경영서·고전
    pg.click('#tab-books')
    ok(f'{label} 읽을 책 표 {len(j["classes"])}줄', pg.locator('#books-body tr').count() == len(j['classes']))
    # .ics
    pg.click('#tab-sched')
    with pg.expect_download() as d:
        pg.click('#ics')
    txt = pathlib.Path(d.value.path()).read_text(encoding='utf-8')
    ok(f'{label} .ics 일정 {len(allx) + len(j["classes"])}개', txt.count('BEGIN:VEVENT') == len(allx) + len(j['classes'])
       and txt.startswith('BEGIN:VCALENDAR'))
    ok(f'{label} 360px 가로 스크롤 없음', pg.evaluate('document.documentElement.scrollWidth <= 360'))
    ok(f'{label} 자바스크립트 오류 없음', not errors)

tmp = app / 'data' / '_test'
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 740}, accept_downloads=True)
    run(pg, '20기', app / 'data' / '20.json', '2027-03-03')
    tmp.mkdir(exist_ok=True)
    for v, today in (('v1', '2028-03-01'), ('v5', '2027-03-03'), ('v6', '2027-03-03')):
        src = root / '원본' / '변형' / v / 'out.json'
        if not src.exists():
            ok(f'변형 {v} 있음 (먼저 framework/test_variants.py)', False); continue
        shutil.copy(src, tmp / f'{v}.json')
        run(pg, f'변형 {v}', src, today, f'&data=data/_test/{v}.json')
    b.close()
shutil.rmtree(tmp, ignore_errors=True)
srv.shutdown()
n = sum(r for _, r in results)
print(f'{"PASS" if n == len(results) else "FAIL"} {n}/{len(results)}')
sys.exit(0 if n == len(results) else 1)
