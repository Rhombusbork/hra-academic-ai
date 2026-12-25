# 새 기수 데이터 만들기 (framework)

1. 새 기수 파일을 한 폴더에 넣어요: 가이드북 PDF, 텍스트 제출 안내 PDF, 제출일정 글(`■ 2027.8/30(월)` 밑에 `경영서 [9/4] 책 — 1조/2조` 꼴). 파일 이름은 아무거나 괜찮아요. 이 폴더는 git에 넣지 않아요(`원본/`).
2. `python3 framework/build.py 원본/21기` → `app/data/21.json`과 보고서(parsed / overridden / missing / conflicts)가 나와요.
3. 보고서의 conflicts·missing을 보고, 고칠 것만 `framework/cohorts/21/override.yml`에 적어요(예: `deadlines: {경영서: -5}`). 다시 2번.
4. 텍스트 캘린더 제출일정과 맞는지: `python3 framework/check_calendar.py app/data/21.json 원본/21기/제출일정.txt` → `diff 0`이면 끝.

낱말(과제 종류, 마감 문구, 파일명 자리)은 `framework/defaults.json`에 있어요. 문구가 바뀌면 코드 말고 여기를 고쳐요.

## 내년 파일로도 도는지 시험
`python3 framework/test_variants.py` → 20기 글을 바꿔 만든 변형 6개(날짜 +1년, 기수 21, 순서 뒤집기, 제목 바꿔 말하기, 제출하는 곳 빼기, 기수 기간 빼기)로 만들어 보고, 결과가 기대와 한 칸이라도 다르면 실패예요. 뺀 절은 보고서 missing에 그 절만 떠야 통과예요. 변형 글은 `원본/변형/`(git 밖)에 생겨요.
