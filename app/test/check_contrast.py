# 색 대비 검사 (WCAG 2.1 1.4.3 글자 4.5:1, 1.4.11 테두리·UI 3:1): python3 app/test/check_contrast.py
import re, pathlib, sys
css = (pathlib.Path(__file__).resolve().parent.parent / 'style.css').read_text()
blocks = re.findall(r':root\s*\{([^}]*)\}', css)
def full(h): return '#' + ''.join(c * 2 for c in h[1:]) if len(h) == 4 else h
def vars_of(b): return {k: full(v) for k, v in re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\b', b)}
light = vars_of(blocks[0]); dark = {**light, **vars_of(blocks[1])}
def lum(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)
# (설명, 앞색, 뒷색, 기준)
PAIRS = [('본문 글자', 'ink', 'card', 4.5), ('본문 글자(바탕)', 'ink', 'bg', 4.5), ('라벨·흐린 글자', 'muted', 'card', 4.5),
         ('맞음 표시', 'ok', 'card', 4.5), ('틀림·마감 지남', 'bad', 'card', 4.5), ('코드 칸 글자', 'ink', 'bg', 4.5),
         ('입력 칸·버튼 테두리', 'field', 'card', 3.0), ('눌린 탭 글자', 'card', 'main', 4.5), ('머리말 글자', 'head', 'main', 4.5),
         ('학생/운영진 테두리', 'head', 'main', 3.0)]
fails = 0
for name, th in (('밝은 화면', light), ('어두운 화면', dark)):
    for d, f, b, need in PAIRS:
        r = ratio(th[f], th[b]); bad = r < need; fails += bad
        print(f"{'FAIL' if bad else 'ok  '} {name} {d}: {th[f]} / {th[b]} = {r:.2f} (기준 {need})")
print('PASS' if not fails else f'FAIL {fails}'); sys.exit(1 if fails else 0)
