#!/usr/bin/env python3
"""HRA cohort data builder.

    python3 framework/build.py <input dir> [--cohort N] [--out app/data/<N>.json]

<input dir> holds whatever the cohort has: the guidebook PDF, the submission-guide PDF,
a schedule text (lines like `경영서 [9/5] 퍼스널 MBA — 1조/2조/3조` under `■ 2026.8/31(월)`).
Files are recognised by content, not by name or page number. Vocabulary is in
framework/defaults.json; per-cohort fixes in framework/cohorts/<N>/override.yml.
Prints a report: parsed / overridden / missing / conflicts.
No names, e-mails or phone numbers are written to the JSON.
"""
import argparse, datetime as dt, json, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "defaults.json").read_text(encoding="utf-8"))


def read_texts(src: Path):
    out = {}
    for p in sorted(src.iterdir()):
        if p.suffix.lower() == ".pdf":
            r = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True)
            out[p.name] = r.stdout
        elif p.suffix.lower() in (".txt", ".md"):
            out[p.name] = p.read_text(encoding="utf-8", errors="replace")
    return out


# ---------- small helpers ----------
def kinds_in(line):
    return [k for k, v in D["kinds"].items() if any(w in line for w in v["words"])]


def strip_people(s):  # "광장(홍길동·김철수 발표/이영희 에세이)" -> "광장"
    return re.sub(r"\([^()]*(발표|에세이|담당)[^()]*\)", "", s).strip()


def guess_year(month, day, start):
    """Cohort runs ~Sep..Jun: months >= start month belong to the start year."""
    y = start.year if month >= start.month - 1 else start.year + 1
    return dt.date(y, month, day)


# ---------- parsers ----------
def p_cohort(texts):
    c = Counter()
    for t in texts.values():
        c.update(re.findall(r"(?i)\bhra\s?(\d{1,2})\s?[_기]", t))
        c.update(re.findall(r"(\d{1,2})기", t))
    return int(c.most_common(1)[0][0]) if c else None


def p_period(texts):
    pat = r"(20\d\d)\s*[년.]\s*(\d{1,2})\s*[월.]\s*(\d{1,2})\s*일?\s*~\s*(20\d\d)\s*[년.]\s*(\d{1,2})\s*[월.]\s*(\d{1,2})"
    for name, t in texts.items():
        m = re.search(pat, t)
        if m:
            a = [int(x) for x in m.groups()]
            return dt.date(*a[:3]), dt.date(*a[3:]), name
    return None


def p_deadlines(texts):
    """phrase occurrences -> candidate rules per kind (nearest kind words above the line)."""
    cand = defaultdict(list)
    back = D["context_lines_back"]
    for name, t in texts.items():
        lines = t.splitlines()
        for i, line in enumerate(lines):
            for ph in D["deadline_phrases"]:
                if not re.search(ph["re"], line):
                    continue
                ks = kinds_in(line)
                j = i
                while not ks and j > max(0, i - back):
                    j -= 1
                    ks = kinds_in(lines[j]) or (["고전1차", "고전2차"] if "고전" in lines[j] and "1차" not in lines[j] else [])
                    if ks == ["고전1차", "고전2차"]:
                        ks = []  # plain "고전" without round is not enough
                for k in ks:
                    cand[k].append({"week": ph["week"], "weekday": ph["weekday"],
                                    "text": re.sub(r"\s+", " ", line.strip())[:60], "source": name})
                break
    return cand


def p_filenames(texts):
    cand = defaultdict(list)
    fk = "|".join(D["file_kinds"])
    for name, t in texts.items():
        for m in re.finditer(r"(?i)\b(hra)\s?(\d{1,2})_(\S+?)-(" + fk + r")\(([^)]*)\)", t):
            who = m.group(3)
            for a, b in D["placeholders"].items():
                who = who.replace(a, b)
            if "{name}" not in who and "{team}" not in who:
                continue
            tmpl = "HRA{cohort}_" + who + "-" + m.group(4) + "({title})"
            cand[m.group(4)].append({"template": tmpl, "raw": m.group(0), "source": name})
    return cand


def p_mail(texts):
    to, subject = {}, None
    for name, t in texts.items():
        lines = t.splitlines()
        for i, l in enumerate(lines):
            if re.search(D["mail_heading_re"], l):
                for x in lines[i + 1:i + 6]:
                    m = re.match(r"\s*([^:]{1,15}):\s*(.+)", x)
                    if not m:
                        continue
                    label, val = m.group(1), m.group(2).strip()
                    for fam in ("고전", "경영서", "기업실무"):
                        if fam in label:
                            to[fam] = {"to": val, "source": name}
                    if "모두" in label:
                        to["모두"] = {"to": re.sub(r"\d+기", "{cohort}기", val), "source": name}
            if re.search(D["mail_subject_re"], l) and ("파일명" in l or "같은 제목" in l):
                subject = {"rule": "파일명과 같게", "text": l.strip()[:40], "source": name}
    return to, subject


def p_schedule(texts, start):
    """`■ 2026.8/31(월)` headers + `<kind> [M/D( 수업)?] title` lines."""
    kinds = D["schedule_kinds"]
    kre = "|".join(r"\s*".join(map(re.escape, k.split())) for k in kinds)
    classes, posted, src = defaultdict(dict), [], None
    for name, t in texts.items():
        head = None
        for l in t.splitlines():
            h = re.match(r"\s*■\s*(20\d\d)[.\-/ ]\s*(\d{1,2})/(\d{1,2})", l)
            if h:
                head = dt.date(*map(int, h.groups()))
                continue
            m = re.match(r"\s*(" + kre + r")\s*\[(\d{1,2})/(\d{1,2})(?:\s*수업)?\]\s*(.+?)\s*$", l)
            if not (m and head):
                continue
            src = name
            k = {re.sub(r"\s", "", a): v for a, v in kinds.items()}[re.sub(r"\s", "", m.group(1))]
            mo, d = int(m.group(2)), int(m.group(3))
            day = dt.date(head.year, mo, d)
            if day < head:
                day = dt.date(head.year + 1, mo, d)
            body = m.group(4)
            teams = []
            tm = re.search(r"\s+[—-]\s+((?:\d+조/?)+)$", body)
            if tm:
                teams = re.findall(r"\d+조", tm.group(1))
                body = body[:tm.start()]
            c = classes[day.isoformat()]
            if k.startswith("고전"):
                c["classics"] = [strip_people(x) for x in body.split(" · ")]
            elif k == "경영서":
                c["book"] = body.strip()
            else:
                c["biz"] = body.strip()
            if teams:
                c["teams"] = teams
            posted.append((head.isoformat(), k, day.isoformat()))
    return classes, posted, src


def p_guidebook_classics(texts, start):
    """Classics timetable: rows `<week> <M/D> ...`, book lines `Title(Author)` around them."""
    best = {}
    for name, t in texts.items():
        lines = t.splitlines()
        rows = []
        for i, l in enumerate(lines):
            m = re.match(r"\s*(\d{1,2})\s+(\d{1,2})/(\d{1,2})\b", l)
            if m and 1 <= int(m.group(1)) <= 60:
                rows.append((i, guess_year(int(m.group(2)), int(m.group(3)), start)))
        if len(rows) < 5:
            continue
        res = defaultdict(list)
        for i, l in enumerate(lines):
            s = l.strip()
            # a book line: mostly a title, ends with (author) or is short, deep-indented
            if not s or re.match(r"\d", s) or len(l) - len(l.lstrip()) < 25 or len(s) > 40:
                continue
            near = min(rows, key=lambda r: abs(r[0] - i))
            if abs(near[0] - i) <= 2:
                res[near[1].isoformat()].append(re.sub(r"\(.*\)$", "", s).strip())
        if len(res) > len(best):
            best = dict(res)
    return best


# ---------- main ----------
def offset(rule, weekday):
    return rule["week"] * 7 + rule["weekday"] - weekday


def load_override(cohort, path=None):
    p = Path(path) if path else HERE / "cohorts" / str(cohort) / "override.yml"
    if not p.exists():
        return {}
    import yaml
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def build(texts, cohort=None, ov=None, override_path=None, today=None):
    """texts: {file name: text}. Returns the cohort dict (report inside). Used by main() and the browser page."""
    rep = {"parsed": [], "overridden": [], "missing": [], "conflicts": []}
    cohort = cohort or p_cohort(texts)
    rep["parsed" if cohort else "missing"].append(f"cohort={cohort}")
    if ov is None:
        ov = load_override(cohort, override_path)
    per = p_period(texts)
    if per:
        start, end, s = per
        rep["parsed"].append(f"period {start}~{end} ({s})")
    else:
        start = end = None
        rep["missing"].append("period (기수 기간 `YYYY년 M월 D일 ~ …`)")

    classes, posted, ssrc = p_schedule(texts, start or dt.date.today())
    if classes:
        rep["parsed"].append(f"schedule {len(classes)} classes ({ssrc})")
    else:
        rep["missing"].append("schedule lines (`종류 [M/D] 제목` under `■ YYYY.M/D`)")
    gb = p_guidebook_classics(texts, start) if start else {}
    if gb:
        rep["parsed"].append(f"guidebook classics table {len(gb)} weeks")
        if not classes:
            classes = {d: {"classics": b} for d, b in gb.items()}
        else:
            diff = [d for d, b in gb.items() if d in classes and classes[d].get("classics")
                    and sorted(b) != sorted(classes[d]["classics"])]
            if diff:
                rep["conflicts"].append(f"classics: guidebook table vs schedule differ on {len(diff)} weeks "
                                        f"(schedule wins; first {diff[0]})")
    for d, patch in (ov.get("classes") or {}).items():
        classes.setdefault(str(d), {}).update(patch)
        rep["overridden"].append(f"classes[{d}]")

    dates = sorted(classes)
    weekday = Counter(dt.date.fromisoformat(d).weekday() for d in dates).most_common(1)[0][0] if dates else 5

    # deadline rules
    rules = {}
    cand = p_deadlines(texts)
    for k in D["kinds"]:
        cs = cand.get(k, [])
        offs = Counter(offset(c, weekday) for c in cs)
        if k in (ov.get("deadlines") or {}):
            o = ov["deadlines"][k]
            rules[k] = {"rule": f"수업일{o:+d}", "offset": o, "source": "override"}
            rep["overridden"].append(f"deadline {k} = 수업일{o:+d}")
            if len(offs) > 1:
                rep["conflicts"].append(f"deadline {k}: sources say {dict(offs)} → override {o}")
            continue
        if not cs:
            rep["missing"].append(f"deadline {k}")
            continue
        o = offs.most_common(1)[0][0]
        if len(offs) > 1:
            rep["conflicts"].append(f"deadline {k}: sources say {dict(offs)} → took {o} (⚠️ 확인 필요)")
        c = next(c for c in cs if offset(c, weekday) == o)
        rules[k] = {"rule": f"수업일{o:+d}", "offset": o, "text": c["text"], "source": c["source"]}
        rep["parsed"].append(f"deadline {k} = 수업일{o:+d} «{c['text']}»")

    # filename patterns: prefer the source that also states the deadline table (most rule hits)
    hits = Counter(c["source"] for cs in cand.values() for c in cs)
    names = {}
    for k, cs in p_filenames(texts).items():
        tm = Counter(c["template"].lower() for c in cs)
        if k in (ov.get("filenames") or {}):
            names[k] = {"template": ov["filenames"][k], "source": "override"}
            rep["overridden"].append(f"filename {k}")
            continue
        c = max(cs, key=lambda c: hits[c["source"]])
        names[k] = {"template": c["template"], "source": c["source"]}
        rep["parsed"].append(f"filename {k} = {c['template']}")
        if len(tm) > 1:
            rep["conflicts"].append(f"filename {k}: {sorted(set(x['template'] for x in cs))} → took {c['template']}")
    for k in D["file_kinds"]:
        if k not in names:
            rep["missing"].append(f"filename {k}")

    to, subject = p_mail(texts)
    for k in ("고전", "경영서", "기업실무"):
        rep["parsed" if k in to else "missing"].append(f"mail to {k}")
    rep["parsed" if subject else "missing"].append("mail subject rule")
    for k in ("roles", "professor_emails", "moved_deadlines"):
        if k in ov:
            rep["overridden"].append(k)
        else:
            rep["missing"].append(f"{k} (운영진 입력)")

    teams = sorted({t for c in classes.values() for t in c.get("teams", [])}, key=lambda x: int(x[:-1]))
    out = {
        "schema": 1, "cohort": cohort,
        "period": {"start": str(start) if start else None, "end": str(end) if end else None},
        "class_weekday": weekday, "teams": ov.get("teams", teams),
        "deadline_rules": rules, "filenames": names,
        "mail": {"to": to, "subject": subject, "professor_emails": ov.get("professor_emails", "가이드북 표를 보세요")},
        "roles": ov.get("roles", []),
        "classes": [dict(date=d, **classes[d]) for d in dates],
        "report": rep,
        "generated": (today or dt.date.today()).isoformat(),
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--cohort", type=int)
    ap.add_argument("--out")
    ap.add_argument("--override")
    a = ap.parse_args()
    out = build(read_texts(Path(a.src)), a.cohort, override_path=a.override)
    cohort, rep = out["cohort"], out["report"]
    dest = Path(a.out) if a.out else HERE.parent / "app" / "data" / f"{cohort}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for sec in ("parsed", "overridden", "missing", "conflicts"):
        print(f"[{sec}] {len(rep[sec])}")
        for x in rep[sec]:
            print("   ", x)
    print("→", dest)


if __name__ == "__main__":
    main()
