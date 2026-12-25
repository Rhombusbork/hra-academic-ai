"""공개 저장소 개인정보 검사 (13단계).
git에 올라간 파일에서 찾는 것:
  1) .pdf/.hwp/.hwpx/.xlsx 파일
  2) 전화번호·이메일 꼴
  3) 실제 학생 이름 (~/hra/text_calendar/data.js 배정표에서 읽음 — 이름은 이 스크립트에 적지 않음)
  4) 가이드북·제출안내 PDF 글을 길게(공백 빼고 80자 이상) 그대로 옮긴 곳
  5) 쉼표로 이은 한글 세 글자 낱말 4개 이상(이름 목록 꼴)
쓰기: python3 app/test/check_privacy.py  → PASS / FAIL 목록
"""
import pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parents[2]
CAL = pathlib.Path.home() / 'hra/text_calendar'
SKIP_SUFFIX = {'.png', '.jpg', '.jpeg', '.ico', '.webp'}
ALLOW_EMAIL = re.compile(r'(noreply@anthropic\.com|@example\.(com|org)|@users\.noreply\.github\.com)')

files = [HERE / f for f in subprocess.run(['git', 'ls-files'], cwd=HERE, capture_output=True, text=True).stdout.split('\n') if f]
fails = []

def bad(f, why):
    fails.append(f'{f.relative_to(HERE)}: {why}')

# 3) 이름
names = set()
dj = CAL / 'data.js'
if dj.exists():
    src = dj.read_text(encoding='utf-8')
    for m in re.finditer(r'C\(\s*"[^"]*"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"', src):
        names.update(x for x in m.groups() if re.fullmatch(r'[가-힣]{2,4}', x))
else:
    print('경고: data.js 없음 — 이름 검사 건너뜀')

# 4) PDF 원문 조각
def norm(s):
    return re.sub(r'\s+', '', s)
N = 80
shingles = set()
for pdf in CAL.glob('*.pdf'):
    t = subprocess.run(['pdftotext', '-layout', str(pdf), '-'], capture_output=True, text=True).stdout
    for line in t.split('\n\n'):
        s = norm(line)
        for i in range(0, max(0, len(s) - N + 1), 20):
            shingles.add(s[i:i + N])

phone = re.compile(r'(?<!\d)01[016789][-. ]?\d{3,4}[-. ]?\d{4}(?!\d)')
email = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
namelist = re.compile(r'(?:[가-힣]{3}\s*[,·/]\s*){3,}[가-힣]{3}')

for f in files:
    if not f.exists():
        continue
    if f.suffix.lower() in {'.pdf', '.hwp', '.hwpx', '.xlsx', '.docx'}:
        bad(f, f'{f.suffix} 파일')
        continue
    if f.suffix.lower() in SKIP_SUFFIX or f.name == 'check_privacy.py':
        continue
    try:
        t = f.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        continue
    for m in phone.finditer(t):
        bad(f, f'전화번호 꼴 {m.group()[:4]}…')
    for m in email.finditer(t):
        if not ALLOW_EMAIL.search(m.group()):
            bad(f, f'이메일 꼴 …@{m.group().split("@")[1]}')
    hit = sorted(n for n in names if n in t)
    if hit:
        bad(f, f'학생 이름 {len(hit)}개 (첫 글자: {", ".join(h[0] + "○" * (len(h) - 1) for h in hit[:5])})')
    for m in namelist.finditer(t):
        bad(f, f'이름 목록 꼴 「{m.group()[:12]}…」')
    s = norm(t)
    for i in range(0, max(0, len(s) - N + 1)):
        if s[i:i + N] in shingles:
            bad(f, f'PDF 글 {N}자 이상 그대로 「{s[i:i + 20]}…」')
            break

print(f'검사 파일 {len(files)}개 · 이름 {len(names)}개 · PDF 조각 {len(shingles)}개')
if fails:
    print('\n'.join('FAIL ' + x for x in fails))
    print(f'FAIL {len(fails)}')
    sys.exit(1)
print('PASS')
