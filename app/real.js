// 실제 일정 데이터(app/data/<기수>.json, framework/build.py가 만듦)로 「내 일정」「제출 관리」「경영서·고전」을 그림.
// 이름·연락처는 데이터에 없음. 냈음 표시는 이 기기(localStorage)에만 남음.
(function () {
  const $ = (id) => document.getElementById(id);
  const P = new URLSearchParams(location.search);
  const today = P.get('today') ? new Date(P.get('today') + 'T09:00:00') : new Date();
  const DAY = 86400000;
  const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  const addDays = (s, n) => iso(new Date(new Date(s + 'T09:00:00').getTime() + n * DAY));
  const left = (s) => Math.round((new Date(s + 'T00:00:00') - new Date(iso(today) + 'T00:00:00')) / DAY);
  const md = (s) => s.slice(5).replace('-', '/').replace(/^0/, '').replace('/0', '/');
  const dday = (n) => (n > 0 ? `D-${n}` : n === 0 ? 'D-day' : `${-n}일 지남`);
  const DONE = 'hra-done-v1';
  let done = {};
  try { done = JSON.parse(localStorage.getItem(DONE)) || {}; } catch (e) {}
  const KINDS = [['고전1차', 'classics', '고전', '고전 1차'], ['고전2차', 'classics', '고전', '고전 2차'],
                 ['경영서', 'book', '경영서', '경영서'], ['기업실무', 'biz', '기업실무', '기업실무']];
  let J = null;

  const team = () => $('my-team').value;
  const name = () => ($('my-name').value.trim() || '이름');
  const bizTitle = (t) => t.replace(/^[^)]*과제\)\s*/, '');

  function fileName(kind, title) {
    const f = J.filenames[kind];
    if (!f) return '';
    return f.template.replace('{cohort}', J.cohort).replace('{team}', team()).replace('{name}', name()).replace('{title}', title);
  }
  function mailTo(kind) {
    const m = J.mail && J.mail.to || {};
    const a = m[kind] ? m[kind].to : '';
    const all = m['모두'] ? m['모두'].to.replace('{cohort}', J.cohort) : '';
    return [a, all].filter(Boolean).join(', ');
  }

  // 수업 하나 → 내가 낼 것들
  function items() {
    const out = [];
    J.classes.forEach((c) => {
      KINDS.forEach(([k, field, fk, label]) => {
        if (!(field in c) || !J.deadline_rules[k]) return;
        if (field === 'biz' && c.teams && !c.teams.includes(team())) return;
        const titles = field === 'classics' ? c.classics : [field === 'biz' ? bizTitle(c.biz) : c.book];
        out.push({ id: `${c.date}-${k}`, kind: k, label, fk, cls: c.date, due: addDays(c.date, J.deadline_rules[k].offset),
                   rule: J.deadline_rules[k].rule, titles, names: titles.map((t) => fileName(fk, t)), to: mailTo(fk) });
      });
    });
    return out.sort((a, b) => a.due.localeCompare(b.due) || a.kind.localeCompare(b.kind));
  }

  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  function renderSchedule() {
    const box = $('sched-list'); box.innerHTML = '';
    const t0 = iso(today), t1 = addDays(t0, 14);
    const cls = J.classes.filter((c) => c.date >= t0 && c.date < t1);
    const due = items().filter((i) => i.due >= t0 && i.due < t1);
    box.appendChild(el('h3', null, '수업'));
    if (!cls.length) box.appendChild(el('p', 'muted', '2주 안에 수업이 없어요'));
    cls.forEach((c) => {
      const li = el('div', 'line');
      li.appendChild(el('b', null, `${md(c.date)} (${dday(left(c.date))})`));
      const parts = [];
      if (c.classics) parts.push('고전 ' + c.classics.join(' · '));
      if (c.book) parts.push('경영서 ' + c.book);
      if (c.biz && (!c.teams || c.teams.includes(team()))) parts.push('기업실무 ' + bizTitle(c.biz));
      li.appendChild(el('span', null, ' ' + parts.join(' / ')));
      box.appendChild(li);
    });
    box.appendChild(el('h3', null, '마감'));
    if (!due.length) box.appendChild(el('p', 'muted', '2주 안에 마감이 없어요'));
    due.forEach((i) => {
      const li = el('div', 'line' + (done[i.id] ? ' done' : ''));
      li.appendChild(el('b', null, `${md(i.due)} ${dday(left(i.due))}`));
      li.appendChild(el('span', null, ` ${i.label} · ${i.titles.join(' · ')}` + (done[i.id] ? ' (냈음)' : '')));
      box.appendChild(li);
    });
  }

  function renderSubmit() {
    const box = $('sub-list'); box.innerHTML = '';
    const all = items();
    const showPast = $('sub-past').checked;
    const t0 = iso(today);
    const shown = all.filter((i) => showPast || i.due >= t0);
    $('sub-count').textContent = `${all.filter((i) => done[i.id]).length}/${all.length} 냈음`;
    shown.forEach((i) => {
      const d = el('div', 'sub' + (done[i.id] ? ' done' : '') + (left(i.due) < 0 && !done[i.id] ? ' late' : ''));
      d.dataset.id = i.id;
      const top = el('label', 'subtop');
      const cb = el('input'); cb.type = 'checkbox'; cb.checked = !!done[i.id];
      cb.onchange = () => { if (cb.checked) done[i.id] = 1; else delete done[i.id];
        try { localStorage.setItem(DONE, JSON.stringify(done)); } catch (e) {} renderSubmit(); renderSchedule(); };
      top.append(cb, el('b', null, ` ${md(i.due)} ${dday(left(i.due))}`), el('span', null, ` ${i.label} · ${md(i.cls)} 수업`));
      d.appendChild(top);
      i.names.forEach((n) => d.appendChild(el('p', 'fname', n)));
      if (i.to) d.appendChild(el('p', 'muted', `받는 곳 ${i.to} · 메일 제목은 파일명과 같게`));
      box.appendChild(d);
    });
    if (!shown.length) box.appendChild(el('p', 'muted', '낼 것이 없어요'));
  }

  function renderBooks() {
    const tb = $('books-body'); tb.innerHTML = '';
    J.classes.forEach((c) => {
      const tr = el('tr', c.date < iso(today) ? 'past' : '');
      tr.append(el('td', null, md(c.date)), el('td', null, (c.classics || []).join(' · ')), el('td', null, c.book || ''));
      tb.appendChild(tr);
    });
  }

  function ics() {
    const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//HRA//schedule//KO'];
    const stamp = iso(today).replace(/-/g, '') + 'T000000Z';
    items().forEach((i) => {
      const d = i.due.replace(/-/g, ''), e = addDays(i.due, 1).replace(/-/g, '');
      L.push('BEGIN:VEVENT', `UID:${i.id}-${team()}@hra`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${d}`, `DTEND;VALUE=DATE:${e}`,
             `SUMMARY:HRA ${i.label} 마감 · ${i.titles.join(' · ')}`, `DESCRIPTION:파일명 ${i.names.join(' / ')}`, 'END:VEVENT');
    });
    J.classes.forEach((c) => {
      const d = c.date.replace(/-/g, ''), e = addDays(c.date, 1).replace(/-/g, '');
      L.push('BEGIN:VEVENT', `UID:class-${c.date}@hra`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${d}`, `DTEND;VALUE=DATE:${e}`, 'SUMMARY:HRA 수업', 'END:VEVENT');
    });
    L.push('END:VCALENDAR');
    return L.join('\r\n');
  }

  function renderAll() { renderSchedule(); renderSubmit(); renderBooks(); }

  function start(j) {
    J = j;
    window.HRAReal = { data: J, items, iso, md };
    $('cohort').textContent = `${J.cohort}기` + (J.period && J.period.start ? ` · ${J.period.start.slice(0, 4)}.${md(J.period.start)}~${md(J.period.end)}` : '');
    $('my-team').innerHTML = '';
    J.teams.forEach((t) => { const o = el('option', null, t); o.value = t; $('my-team').appendChild(o); });
    try { const s = localStorage.getItem('hra-team'); if (s && J.teams.includes(s)) $('my-team').value = s; } catch (e) {}
    $('my-team').onchange = () => { try { localStorage.setItem('hra-team', team()); } catch (e) {} renderAll(); };
    $('my-name').oninput = renderSubmit;
    $('sub-past').onchange = renderSubmit;
    $('ics').onclick = () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([ics()], { type: 'text/calendar' }));
      a.download = `HRA${J.cohort}_${team()}_일정.ics`; a.click();
    };
    renderAll();
    document.dispatchEvent(new Event('hra-data'));
  }

  const src = P.get('data') || `data/${P.get('cohort') || '20'}.json`;
  fetch(src).then((r) => r.json()).then(start).catch(() => { $('cohort').textContent = '일정 데이터를 못 불러왔어요'; });
})();
