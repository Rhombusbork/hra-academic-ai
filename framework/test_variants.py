#!/usr/bin/env python3
"""Generalization test: build held-out variants of the 20기 inputs and check build.py.

    python3 framework/test_variants.py [원본/20기]

No 21기 files exist, so each variant is made from the 20기 texts by a script
(dates +364 days, cohort 21, reordered pages/blocks, reworded headings, one section dropped).
For each variant the JSON must equal the base JSON after the same change (no field silently
wrong), and the report's `missing` must grow by exactly the dropped section.
Variant inputs go to 원본/변형/ (gitignored: they hold guidebook text).
"""
import datetime as dt, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "원본" / "20기"
WORK = ROOT / "원본" / "변형"
OV = HERE / "cohorts" / "20" / "override.yml"
SHIFT = dt.timedelta(days=364)  # 52 weeks: weekdays stay the same


def texts_of(src):
    out = {}
    for p in sorted(src.iterdir()):
        if p.suffix.lower() == ".pdf":
            out[p.stem + ".txt"] = subprocess.run(["pdftotext", "-layout", str(p), "-"],
                                                  capture_output=True, text=True).stdout
        elif p.suffix.lower() in (".txt", ".md"):
            out[p.name] = p.read_text(encoding="utf-8")
    return out


# ---------- variant makers: texts -> texts ----------
DATE = re.compile(r"(?P<y>20\d\d)(?P<s1>\s*[년.]\s*)(?P<m>\d{1,2})(?P<s2>\s*[월./]\s*)(?P<d>\d{1,2})(?!\d)"
                  r"|(?<![\d./])(?P<bm>\d{1,2})/(?P<bd>\d{1,2})(?![\d/])"
                  r"|(?<!\d)(?P<oy>20\d\d)(?!\d)")


def shift_text(t):
    def f(m):
        try:
            if m.group("y"):
                d = dt.date(int(m.group("y")), int(m.group("m")), int(m.group("d"))) + SHIFT
                return f"{d.year}{m.group('s1')}{d.month}{m.group('s2')}{d.day}"
            if m.group("bm"):
                mo, da = int(m.group("bm")), int(m.group("bd"))
                d = dt.date(2026 if mo >= 7 else 2027, mo, da) + SHIFT
                return f"{d.month}/{d.day}"
            return str(int(m.group("oy")) + 1)
        except ValueError:  # not a date (e.g. 2/30)
            return m.group(0)
    return DATE.sub(f, t)


def v_shift(T):
    return {k: shift_text(v) for k, v in T.items()}


def v_cohort(T):
    def f(t):
        t = re.sub(r"(?i)(hra\s?)20(?=\s?[_기])", r"\g<1>21", t)
        return re.sub(r"(?<!\d)20(?=\s?기)", "21", t)
    return {k: f(v) for k, v in T.items()}


def v_reorder(T):
    out = {}
    for i, (k, v) in enumerate(reversed(list(T.items()))):  # file order reversed too
        parts = v.split("\f") if "\f" in v else re.split(r"\n\s*\n", v)
        sep = "\f" if "\f" in v else "\n\n"
        out[f"{i}_{k}"] = sep.join(reversed(parts))
    return out


SYN = [("제출하는 곳", "제출처"), ("메일 제목", "메일의 제목"), ("수업 전 주 월요일", "수업 1주 전 월요일"),
       ("수업 주 월요일", "수업 당주 월요일"), ("고전 1차 [", "고전1차 ["), ("고전 2차 [", "고전2차 ["),
       ("제출 마감", "마감 기한")]


def v_synonyms(T):
    out = {}
    for k, v in T.items():
        for a, b in SYN:
            v = v.replace(a, b)
        out[k] = v
    return out


def v_drop_mail(T):  # drop the "제출하는 곳" block (heading .. blank line)
    return {k: re.sub(r"[^\n]*제출하는 곳[^\n]*\n(?:[^\n]*\S[^\n]*\n)*", "", v) for k, v in T.items()}


def v_drop_period(T):  # drop the cohort period line
    pat = r"[^\n]*20\d\d\s*[년.]\s*\d{1,2}\s*[월.]\s*\d{1,2}\s*일?\s*~\s*20\d\d[^\n]*\n"
    return {k: re.sub(pat, "", v) for k, v in T.items()}


# ---------- expected JSON: base JSON -> JSON ----------
ISO = re.compile(r"^\d{4}-\d\d-\d\d$")


def norm(o):
    """Drop fields that legitimately differ (sources, quoted text, report, date generated)."""
    if isinstance(o, dict):
        return {k: norm(v) for k, v in o.items() if k not in ("source", "text", "report", "generated")}
    if isinstance(o, list):
        return [norm(x) for x in o]
    return o


def shift_json(o):
    if isinstance(o, dict):
        return {k: shift_json(v) for k, v in o.items()}
    if isinstance(o, list):
        return [shift_json(x) for x in o]
    if isinstance(o, str) and ISO.match(o):
        return (dt.date.fromisoformat(o) + SHIFT).isoformat()
    return o


def e_same(b): return b
def e_cohort(b): return {**b, "cohort": 21}
def e_drop_mail(b): return {**b, "mail": {**b["mail"], "to": {}}}
def e_drop_period(b): return {**b, "period": {"start": None, "end": None}}


VARIANTS = [  # name, maker, expected JSON, missing lines that must appear (prefixes)
    ("날짜 +1년", v_shift, shift_json, []),
    ("기수 21", v_cohort, e_cohort, []),
    ("순서 뒤집기", v_reorder, e_same, []),
    ("제목 바꿔 말하기", v_synonyms, e_same, []),
    ("절 빼기: 제출하는 곳", v_drop_mail, e_drop_mail, ["mail to 고전", "mail to 경영서", "mail to 기업실무"]),
    ("절 빼기: 기수 기간", v_drop_period, e_drop_period, ["period"]),
]


def build(d, out):
    r = subprocess.run([sys.executable, str(HERE / "build.py"), str(d), "--out", str(out), "--override", str(OV)],
                       capture_output=True, text=True)
    if r.returncode:
        return None, r.stderr.strip().splitlines()[-1:]
    j = json.loads(out.read_text(encoding="utf-8"))
    return j, None


def diff(a, b, path=""):
    if type(a) != type(b):
        return [f"{path}: {str(a)[:50]} ≠ {str(b)[:50]}"]
    if isinstance(a, dict):
        return [x for k in sorted(set(a) | set(b)) for x in diff(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)}개 ≠ {len(b)}개"]
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in diff(p, q, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {str(a)[:50]} ≠ {str(b)[:50]}"]


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    T = texts_of(SRC)
    jobs = [("기준(20기 글)", lambda t: t, None, [])] + VARIANTS
    base, fails = None, 0
    for i, (name, mk, exp, must_miss) in enumerate(jobs):
        d = WORK / f"v{i}"
        d.mkdir(parents=True)
        for k, v in mk(T).items():
            (d / k).write_text(v, encoding="utf-8")
        j, err = build(d, d / "out.json")
        if err:
            print(f"✗ {name}: build 실패 {err}"); fails += 1; continue
        if base is None:
            base = j
            print(f"· {name}: 수업 {len(j['classes'])}개, 빠짐 {len(j['report']['missing'])}")
            continue
        probs = diff(norm(exp(base)), norm(j))
        bm, vm = set(base["report"]["missing"]), set(j["report"]["missing"])
        new = sorted(vm - bm)
        want_ok = all(any(x.startswith(w) for x in new) for w in must_miss) and \
            all(any(x.startswith(w) for w in must_miss) for x in new)
        if not want_ok:
            probs.append(f"report missing 새로 생김 {new}, 기대 {must_miss}")
        if probs:
            fails += 1
            print(f"✗ {name}: {len(probs)}곳 다름")
            for p in probs[:6]:
                print("    ", p)
        else:
            print(f"✓ {name}" + (f" (보고서가 짚음: {', '.join(new)})" if new else ""))
    print(f"결과: {len(VARIANTS) - fails}/{len(VARIANTS)} 통과")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
