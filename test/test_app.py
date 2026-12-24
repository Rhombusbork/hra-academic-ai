# 핵심 흐름 헤드리스 테스트: python3 app/test/test_app.py  (통과하면 "PASS n/n")
import http.server, threading, functools, pathlib, sys
from playwright.sync_api import sync_playwright

app = pathlib.Path(__file__).resolve().parent.parent
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(app))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/index.html?today=2027-01-20'
results = []

def ok(name, cond):
    results.append((name, bool(cond)))
    print(('ok   ' if cond else 'FAIL ') + name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 740})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL)
    # R1·R2·R7
    ok('R2 올바른 파일명', 'hra20_1조-기업실무(우리가 만드는 HRA)' in pg.text_content('#expected'))
    ok('R7 D-day', pg.text_content('#dday') == 'D-5')
    # R3·R4 틀린 이름
    pg.fill('#filename', 'hra20_1조_기업실무(우리가 만드는 HRA).hwp')
    ok('R4 구분 기호 지적', "'1조' 뒤에는 '-'" in pg.text_content('#result'))
    ok('R6 틀리면 메일 숨김', pg.is_hidden('#mail'))
    # R5 확장자
    pg.fill('#filename', 'hra20_1조-기업실무(우리가 만드는 HRA).docx')
    ok('R5 .docx 거절', '.docx 파일은 받지 않아요' in pg.text_content('#result'))
    # 맞는 이름 → 메일
    pg.fill('#filename', 'hra20_1조-기업실무(우리가 만드는 HRA).hwpx')
    ok('R3 맞음', '규칙에 맞아요' in pg.text_content('#result'))
    ok('R6 메일 본문', pg.text_content('#mail-body') == 'hra20_1조-기업실무(우리가 만드는 HRA) 제출합니다.')
    pg.fill('#filename', r'C:\Users\me\Desktop\hra20_1조-기업실무(우리가 만드는 HRA).hwpx')
    ok('경로째 붙여 넣어도 맞음', '규칙에 맞아요' in pg.text_content('#result'))
    # 파일 고르기(내용은 안 읽고 이름만)
    pg.set_input_files('#file', files=[{'name': 'hra20_1조-기업실무(우리가 만드는 HRA).pptx', 'mimeType': 'application/octet-stream', 'buffer': b'x'}])
    ok('R3 파일 고르기 → 발표자료 확장자는 텍스트에서 틀림', '.pptx 파일은 받지 않아요' in pg.text_content('#result'))
    pg.select_option('#kind', 'slides')
    ok('R5 발표자료로 바꾸면 맞음', '규칙에 맞아요' in pg.text_content('#result'))
    # 경영서 규칙(이름 칸)
    pg.select_option('#assignment', 'book-0116')
    ok('R1 경영서 파일명', 'hra20_1조_학생A-경영서(린 스타트업)' in pg.text_content('#expected'))
    ok('R7 마감 지남 빨간색', 'late' in pg.get_attribute('#dday', 'class'))
    pg.select_option('#assignment', 'biz-0130')
    # Q&A
    pg.click('#tab-qa')
    ok('Q1 질문 목록 5개 이상', pg.locator('#list li').count() >= 5)
    pg.fill('#question', '발표자료도 내나요')
    ok('Q2 비슷한 질문 표시', '발표자료도 텍스트랑' in pg.text_content('#similar'))
    pg.fill('#question', '최종 발표 순서는 어떻게 정하나요?')
    pg.click('#add')
    ok('Q3 새 질문 등록', '최종 발표 순서는' in pg.text_content('#list'))
    pg.reload()
    pg.click('#tab-qa')
    ok('Q3 새로고침 후에도 남음', '최종 발표 순서는' in pg.text_content('#list'))
    # Q4 운영진 답변
    pg.click('#role-staff')
    li = pg.locator('#list li', has_text='최종 발표 순서는')
    li.locator('input').fill('추첨으로 정해요.')
    li.locator('button').click()
    li = pg.locator('#list li', has_text='최종 발표 순서는')
    ok('Q4 답변 완료로 바뀜', '답변 완료' in li.text_content())
    # Q5 검색
    pg.click('#role-student')
    pg.fill('#search', '분량')
    t = pg.text_content('#list')
    ok('Q5 전체 검색(다른 과제 질문도)', '텍스트 분량은' in t and '고전 텍스트 분량' in t)
    # 폭 360px 가로 스크롤 없음
    ok('휴대폰 폭 가로 스크롤 없음', pg.evaluate('document.documentElement.scrollWidth <= 360'))
    ok('PWA manifest 연결', pg.evaluate("!!document.querySelector('link[rel=manifest]')"))
    ok('자바스크립트 오류 없음', not errors)
    b.close()
srv.shutdown()
n = sum(r for _, r in results)
print(f'{"PASS" if n == len(results) else "FAIL"} {n}/{len(results)}')
sys.exit(0 if n == len(results) else 1)
