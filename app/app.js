(function () {
  const R = window.HRARules;
  const D = window.HRAData;
  const $ = (id) => document.getElementById(id);
  const KEY = 'hra-qa-v1';
  const params = new URLSearchParams(location.search);
  const today = params.get('today') ? new Date(params.get('today') + 'T09:00:00') : new Date();
  let role = 'student';

  function load() {
    try { const s = JSON.parse(localStorage.getItem(KEY)); if (Array.isArray(s)) return s; } catch (e) {}
    return D.questions.slice();
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(questions)); } catch (e) {} }
  let questions = load();

  // 과제 목록: 기수 데이터(real.js)의 낼 것들에서. 같은 수업·같은 책은 가장 가까운 마감 하나만.
  let list = [];
  function fill() {
    const X = window.HRAReal;
    R.setData(X.data.filenames, X.data.cohort);
    const t0 = X.iso(today);
    const seen = new Set();
    const all = [];
    X.items().forEach((i) => i.titles.forEach((t, n) => {
      const key = `${i.cls}|${i.fk}|${t}`;
      if (i.due < t0 || seen.has(key)) return;
      seen.add(key);
      all.push({ id: `${i.cls}-${i.fk}-${n}`, activity: i.fk, label: i.label, title: t, deadline: i.due, to: i.to });
    }));
    list = all.length ? all : [];
    const keep = $('assignment').value;
    $('assignment').innerHTML = '';
    list.forEach((a) => {
      const o = document.createElement('option');
      o.value = a.id;
      o.textContent = `${a.label} · ${a.title} (마감 ${X.md(a.deadline)})`;
      $('assignment').appendChild(o);
    });
    if (list.some((a) => a.id === keep)) $('assignment').value = keep;
  }

  const cur = () => list.find((a) => a.id === $('assignment').value) || list[0] || { id: '', activity: '기업실무', title: '과제명', deadline: '', to: '' };
  const info = () => {
    const a = cur();
    return { activity: a.activity, title: a.title, team: $('my-team').value || '1조', name: $('my-name').value.trim() || '이름' };
  };

  function renderDday() {
    const el = $('dday');
    if (!cur().deadline) { el.textContent = '남은 과제가 없어요'; return; }
    const n = R.daysLeft(cur().deadline, today);
    el.textContent = n > 0 ? `D-${n}` : n === 0 ? 'D-day' : `마감 ${-n}일 지남`;
    el.classList.toggle('late', n < 0);
  }

  function renderCheck() {
    const a = info();
    const kind = $('kind').value;
    const exts = R.EXT[kind].map((e) => '.' + e).join(' · ');
    $('expected').textContent = `${R.buildName(a)}  (${exts})`;
    const f = $('filename').value.trim();
    const out = $('result');
    out.innerHTML = '';
    $('mail').hidden = true;
    if (!f) return;
    const r = R.check(f, a, kind);
    if (r.ok) {
      out.innerHTML = '<p class="ok">✓ 규칙에 맞아요</p>';
      const m = R.mail(a);
      $('mail-subject').textContent = m.subject;
      $('mail-body').textContent = m.body;
      $('mail-to').textContent = cur().to || '가이드북 제출 안내를 보세요';
      $('mail').hidden = false;
    } else {
      const p = document.createElement('p');
      p.className = 'bad';
      p.textContent = `✗ ${r.issues.length}곳이 달라요`;
      const ul = document.createElement('ul');
      r.issues.forEach((i) => { const li = document.createElement('li'); li.textContent = i.msg; ul.appendChild(li); });
      const fix = document.createElement('p');
      fix.innerHTML = '고친 이름 <code></code>';
      fix.querySelector('code').textContent = r.expected + '.' + (R.EXT[kind].includes(r.ext) ? r.ext : R.EXT[kind][R.EXT[kind].length - 1]);
      out.append(p, ul, fix);
    }
  }

  function item(q) {
    const li = document.createElement('li');
    const st = document.createElement('span');
    st.className = 'st ' + (q.answer ? 'done' : 'wait');
    st.textContent = q.answer ? '● 답변 완료' : '○ 답변 전';
    const t = document.createElement('span');
    t.className = 'qt';
    t.textContent = q.text;
    li.append(st, t);
    if (q.answer) {
      const a = document.createElement('p');
      a.className = 'ans'; a.textContent = '↳ ' + q.answer;
      li.appendChild(a);
    }
    if (role === 'staff') {
      const box = document.createElement('div');
      box.className = 'reply';
      box.innerHTML = '<input placeholder="답변 쓰기" aria-label="답변 쓰기"><button type="button">답변 올리기</button>';
      box.querySelector('input').value = q.answer || '';
      box.querySelector('button').onclick = () => {
        q.answer = box.querySelector('input').value.trim();
        save(); renderQA();
      };
      li.appendChild(box);
    }
    return li;
  }

  const mine = (q) => q.aid === cur().id || q.aid === 'kind:' + cur().activity;
  function renderQA() {
    const s = $('search').value.trim();
    const list = $('list');
    list.innerHTML = '';
    const shown = s ? questions.filter((q) => (q.text + ' ' + (q.answer || '')).includes(s))
                    : questions.filter(mine);
    shown.forEach((q) => list.appendChild(item(q)));
    if (!shown.length) list.innerHTML = '<li>질문이 없어요</li>';
    $('ask').hidden = role === 'staff';
    renderSimilar();
  }

  function renderSimilar() {
    const box = $('similar');
    box.innerHTML = '';
    const sims = R.similar($('question').value, questions.filter(mine));
    if (!sims.length) return;
    const p = document.createElement('p');
    p.textContent = '비슷한 질문이 이미 있어요';
    box.appendChild(p);
    const ul = document.createElement('ul');
    ul.id = 'similar-list';
    sims.forEach((q) => ul.appendChild(item(q)));
    box.appendChild(ul);
  }

  function addQuestion() {
    const t = $('question').value.trim();
    if (!t) return;
    questions.push({ id: 'u' + Date.now(), aid: cur().id, text: t, answer: '', by: '나' });
    save();
    $('question').value = '';
    renderQA();
  }

  function tab(which) {
    $('tab-check').classList.toggle('on', which === 'check');
    $('tab-qa').classList.toggle('on', which === 'qa');
    $('panel-check').hidden = which !== 'check';
    $('panel-qa').hidden = which !== 'qa';
  }
  function setRole(r) {
    role = r;
    $('role-student').classList.toggle('on', r === 'student');
    $('role-staff').classList.toggle('on', r === 'staff');
    $('make-link').hidden = r !== 'staff';
    renderQA();
  }

  $('assignment').onchange = () => { renderDday(); renderCheck(); renderQA(); };
  $('kind').onchange = renderCheck;
  $('filename').oninput = renderCheck;
  $('my-name').addEventListener('input', renderCheck);
  $('my-team').addEventListener('change', () => { fill(); renderDday(); renderCheck(); renderQA(); });
  $('file').onchange = (e) => { const f = e.target.files[0]; if (f) { $('filename').value = f.name; renderCheck(); } };
  $('tab-check').onclick = () => tab('check');
  $('tab-qa').onclick = () => tab('qa');
  $('role-student').onclick = () => setRole('student');
  $('role-staff').onclick = () => setRole('staff');
  $('search').oninput = renderQA;
  $('question').oninput = renderSimilar;
  $('add').onclick = addQuestion;
  $('question').onkeydown = (e) => { if (e.key === 'Enter') addQuestion(); };
  document.querySelectorAll('[data-copy]').forEach((b) => {
    b.onclick = () => {
      const t = $(b.dataset.copy).textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(
        () => { b.textContent = '복사됨'; setTimeout(() => (b.textContent = '복사'), 1200); },
        () => { b.textContent = '길게 눌러 복사'; });
    };
  });

  document.addEventListener('hra-data', () => { fill(); renderDday(); renderCheck(); renderQA(); });
  if (window.HRAReal) { fill(); renderDday(); renderCheck(); renderQA(); }
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
})();
