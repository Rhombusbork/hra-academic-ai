# HRA 과제 도우미

HRA 20기 겨울캠프 기업실무 「우리가 만드는 HRA: AI 기반 학사관리시스템」 과제로 만든 정적 웹앱이에요.
일정·제출물·파일명 규칙 같은 공개 일정 정보만 담았어요. 학생 이름·연락처·배정표·가이드북 PDF는 없어요. Q&A 글은 가상 예시예요.

- 사이트: https://rhombusbork.github.io/hra-academic-ai/ (→ `app/`)
- 내 일정: 조를 고르면 이번 주·다음 주 할 일, D-day, 달력(.ics) 내보내기
- 제출 관리: 제출물마다 마감, 맞는 파일명, 메일 제목·받는 곳, 「냈음」 표시(이 기기에만 저장)
- 읽을 책: 경영서·고전 일정
- 제출 전 검사: 파일명·확장자 검사, 과제별 Q&A
- 새 기수 데이터 만들기(운영진): 브라우저에서 PDF를 읽어 JSON을 만들어요. 파일은 어디에도 올라가지 않아요.

내년 기수: `framework/README.md` — `python3 framework/build.py <새 기수 폴더>` → `app/data/<기수>.json`. 코드는 고치지 않아요.

테스트: `python3 app/test/test_app.py`, `python3 app/test/check_privacy.py` (Playwright Chromium)
