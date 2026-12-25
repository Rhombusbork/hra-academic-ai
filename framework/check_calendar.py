#!/usr/bin/env python3
"""Diff built JSON against a text_calendar 제출일정.txt: every (deadline, kind, class date, title) row.
    python3 framework/check_calendar.py app/data/20.json <제출일정.txt>   → exit 0 when diff = 0"""
import datetime as dt, json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from build import D, strip_people

j = json.load(open(sys.argv[1], encoding="utf-8"))
mine = set()
for c in j["classes"]:
    day = dt.date.fromisoformat(c["date"])
    for k, field in (("고전1차", "classics"), ("고전2차", "classics"), ("경영서", "book"), ("기업실무", "biz")):
        if field in c:
            due = day + dt.timedelta(days=j["deadline_rules"][k]["offset"])
            t = " · ".join(c[field]) if field == "classics" else c[field]
            mine.add((due.isoformat(), k, c["date"], t))
theirs, head = set(), None
kinds = D["schedule_kinds"]; kre = "|".join(map(re.escape, kinds))
for l in open(sys.argv[2], encoding="utf-8"):
    h = re.match(r"\s*■\s*(20\d\d)\.(\d+)/(\d+)", l)
    if h: head = dt.date(*map(int, h.groups())); continue
    m = re.match(r"\s*(" + kre + r")\s*\[(\d+)/(\d+)(?: 수업)?\]\s*(.+?)(?:\s+—\s+[\d조/]+)?\s*$", l)
    if m:
        d = dt.date(head.year, int(m[2]), int(m[3]))
        if d < head: d = d.replace(year=d.year + 1)
        theirs.add((head.isoformat(), kinds[m[1]], d.isoformat(), " · ".join(strip_people(x) for x in m[4].split(" · "))))
only_j, only_t = sorted(mine - theirs), sorted(theirs - mine)
for x in only_j: print("JSON only:", x)
for x in only_t: print("calendar only:", x)
print(f"rows: json {len(mine)}, calendar {len(theirs)}, diff {len(only_j) + len(only_t)}")
sys.exit(1 if only_j or only_t else 0)
