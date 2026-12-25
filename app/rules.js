// HRA 과제 파일명 규칙 (가이드북 기준). 화면 코드와 분리해 이 파일만 옮겨 쓸 수 있게 한다.
(function (root) {
  // 파일명 틀은 기수 데이터(app/data/<기수>.json의 filenames)에서 받는다. 없으면 20기 가이드북 틀.
  let COHORT = '20';
  let T = {
    고전: 'HRA{cohort}_{name}-고전({title})',
    에세이: 'HRA{cohort}_{name}-에세이({title})',
    경영서: 'HRA{cohort}_{team}_{name}-경영서({title})',
    기업실무: 'HRA{cohort}_{team}-기업실무({title})',
  };
  function setData(filenames, cohort) {
    if (cohort != null) COHORT = String(cohort);
    if (filenames) Object.keys(filenames).forEach((k) => { if (filenames[k].template) T[k] = filenames[k].template; });
  }
  const EXT = {
    text: ['hwp', 'hwpx'],
    slides: ['ppt', 'pptx', 'pdf'],
  };
  const KIND_LABEL = { text: '텍스트', slides: '발표자료' };
  const SEP_LABEL = { _: '구분 기호', '-': '구분 기호', '(': '여는 괄호', ')': '닫는 괄호' };

  // 틀 글자를 조각 목록으로: 'HRA{cohort}' → 기수, {team} → 조, {name} → 이름, {title} → 과제명/책제목
  function segments(a) {
    const tpl = (T[a.activity] || T['기업실무']).replace(/[A-Za-z]*\{cohort\}/, (m) => '\u0000' + m.replace('{cohort}', COHORT) + '\u0000');
    const s = [];
    tpl.split(/(\u0000[^\u0000]*\u0000|\{\w+\}|[_\-()])/).filter(Boolean).forEach((p) => {
      if (p[0] === '\u0000') s.push({ label: '기수', text: p.slice(1, -1) });
      else if (SEP_LABEL[p]) s.push({ label: SEP_LABEL[p], text: p });
      else if (p === '{team}') s.push({ label: '조', text: a.team });
      else if (p === '{name}') s.push({ label: '이름', text: a.name || '이름' });
      else if (p === '{title}') s.push({ label: a.activity === '기업실무' ? '과제명' : '책제목', text: a.title });
      else s.push({ label: '활동명', text: p });
    });
    return s;
  }

  function buildName(a) {
    return segments(a).map((x) => x.text).join('');
  }

  function splitExt(file) {
    const i = file.lastIndexOf('.');
    if (i <= 0) return { base: file, ext: '' };
    return { base: file.slice(0, i), ext: file.slice(i + 1).toLowerCase() };
  }

  const SEP = /[_\-\s.]/;

  // 파일 이름을 규칙과 비교해 틀린 곳 목록을 돌려준다.
  function check(file, a, kind) {
    const issues = [];
    // 탐색기에서 경로째 붙여 넣어도 파일 이름만 본다.
    const { base, ext } = splitExt(file.trim().replace(/^.*[\\/]/, ''));
    const segs = segments(a);
    let pos = 0;
    let prev = null;
    for (const seg of segs) {
      const want = seg.text;
      const got = base.slice(pos, pos + want.length);
      const where = prev ? `'${prev}' 뒤` : '맨 앞';
      if (got === want) {
        pos += want.length;
      } else if (seg.label === '기수' && got.toLowerCase() === want.toLowerCase()) {
        issues.push({ part: seg.label, msg: `맨 앞은 대문자로 '${want}'예요 (지금: '${got}')` });
        pos += want.length;
      } else if (seg.label === '구분 기호') {
        const c = base[pos];
        if (c !== undefined && SEP.test(c)) {
          issues.push({ part: seg.label, msg: `${where}에는 '${want}'가 와야 해요 (지금: '${c === ' ' ? '띄어쓰기' : c}')` });
          pos += 1;
        } else {
          issues.push({ part: seg.label, msg: `${where}에 '${want}'가 빠졌어요` });
        }
      } else {
        const at = base.indexOf(want, pos);
        if (at >= 0 && seg.label !== '닫는 괄호') {
          issues.push({ part: seg.label, msg: `${where}에 필요 없는 글자 '${base.slice(pos, at)}'가 있어요` });
          pos = at + want.length;
        } else {
          // 다음 구분 지점까지를 지금 값으로 본다
          const next = segs[segs.indexOf(seg) + 1];
          let end = next ? base.indexOf(next.text, pos) : base.length;
          if (end < 0) end = base.length;
          const now = base.slice(pos, end);
          issues.push({ part: seg.label, msg: now ? `${seg.label}: '${want}'여야 해요 (지금: '${now}')` : `${seg.label}: '${want}'가 빠졌어요` });
          pos = end;
        }
      }
      prev = want;
    }
    if (pos < base.length) {
      issues.push({ part: '뒷부분', msg: `')' 뒤에 붙은 '${base.slice(pos)}'는 지워야 해요` });
    }
    const allowed = EXT[kind] || EXT.text;
    if (!ext) {
      issues.push({ part: '확장자', msg: `확장자가 없어요. ${KIND_LABEL[kind]}는 ${allowed.map((e) => '.' + e).join(' ')} 중 하나예요` });
    } else if (!allowed.includes(ext)) {
      issues.push({ part: '확장자', msg: `.${ext} 파일은 받지 않아요. ${KIND_LABEL[kind]}는 ${allowed.map((e) => '.' + e).join(' ')} 중 하나예요` });
    }
    return { ok: issues.length === 0, issues, expected: buildName(a), ext };
  }

  function mail(a) {
    const n = buildName(a);
    return { subject: n, body: `${n} 제출합니다.` };
  }

  function daysLeft(deadline, today) {
    const d = new Date(deadline + 'T23:59:59');
    const t = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    return Math.floor((d - t) / 86400000);
  }

  // 질문 비슷함: 글자 두 개씩 묶은 조각(바이그램)이 얼마나 겹치는지
  const STOP = /(나요|인가요|있나요|하나요|되나요|해요|어요|아요|까요|은|는|이|가|을|를|도|에|요|\?|!|\.|,)/g;
  function grams(s) {
    const t = s.replace(STOP, ' ').replace(/\s+/g, '');
    const g = new Set();
    for (let i = 0; i < t.length - 1; i++) g.add(t.slice(i, i + 2));
    return g;
  }
  function similarity(a, b) {
    const A = grams(a), B = grams(b);
    if (!A.size || !B.size) return 0;
    let n = 0;
    A.forEach((x) => { if (B.has(x)) n++; });
    return n / Math.min(A.size, B.size);
  }
  function similar(text, questions, max = 3, min = 0.2) {
    if (text.trim().length < 4) return [];
    return questions
      .map((q) => ({ q, s: similarity(text, q.text) }))
      .filter((x) => x.s >= min)
      .sort((x, y) => y.s - x.s)
      .slice(0, max)
      .map((x) => x.q);
  }

  const api = { setData, get COHORT() { return COHORT; }, EXT, segments, buildName, check, mail, daysLeft, similarity, similar };
  if (typeof module !== 'undefined') module.exports = api;
  root.HRARules = api;
})(typeof window !== 'undefined' ? window : globalThis);
