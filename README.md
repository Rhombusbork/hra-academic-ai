# HRA 과제 도우미 (가상 데이터)

HRA 20기 겨울캠프 기업실무 「우리가 만드는 HRA: AI 기반 학사관리시스템」 과제로 만든 정적 웹앱이에요.
실제 학생 이름·연락처는 없고, 모두 가상 데이터예요.

- 사이트: https://rhombusbork.github.io/hra-academic-ai/
- 기능 1: 내기 전에 파일명·확장자 검사, 맞으면 메일 제목·본문 만들기
- 기능 2: 과제별 Q&A, 비슷한 질문 먼저 찾아 보여 주기
- 유료 API 키 없이 규칙으로 돌아가요. 휴대폰에서 홈 화면에 추가(PWA)할 수 있어요.

테스트: `python3 test/test_app.py` (Playwright Chromium, 통과하면 `PASS n/n`)
