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

  // 과제 목록
  D.assignments.forEach((a) => {
    const o = document.createElement('option');
    o.value = a.id;
    o.textContent = `${a.activity} · ${a.title} (마감 ${a.deadline.slice(5).replace('-', '/')})`;
    $('assignment').appendChild(o);
  });
  for (let i = 1; i <= 6; i++) {
    const o = document.createElement('option');
    o.value = i; o.textContent = `${i}조`;
    $('team').appendChild(o);
  }

  const cur = () => D.assignments.find((a) => a.id === $('assignment').value);
  const info = () => {
    const a = cur();
    return { activity: a.activity, title: a.title, team: $('team').value, name: $('name').value.trim() || '이름' };
  };

  function renderDday() {
    const n = R.daysLeft(cur().deadline, today);
    const el = $('dday');
    el.textContent = n > 0 ? `D-${n}` : n === 0 ? 'D-day' : `마감 ${-n}일 지남`;
    el.classList.toggle('late', n < 0);
  }

  function renderCheck() {
    const a = info();
    const kind = $('kind').value;
    $('name-wrap').hidden = a.activity === '기업실무';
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

  function renderQA() {
    const s = $('search').value.trim();
    const list = $('list');
    list.innerHTML = '';
    const shown = s ? questions.filter((q) => (q.text + ' ' + (q.answer || '')).includes(s))
                    : questions.filter((q) => q.aid === cur().id);
    shown.forEach((q) => list.appendChild(item(q)));
    if (!shown.length) list.innerHTML = '<li>질문이 없어요</li>';
    $('ask').hidden = role === 'staff';
    renderSimilar();
  }

  function renderSimilar() {
    const box = $('similar');
    box.innerHTML = '';
    const sims = R.similar($('question').value, questions.filter((q) => q.aid === cur().id));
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
    renderQA();
  }

  $('assignment').onchange = () => { renderDday(); renderCheck(); renderQA(); };
  ['team', 'kind'].forEach((id) => ($(id).onchange = renderCheck));
  ['name', 'filename'].forEach((id) => ($(id).oninput = renderCheck));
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

  renderDday(); renderCheck(); renderQA();
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
})();
