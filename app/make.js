// 새 기수 데이터 만들기: pdf.js로 글을 뽑고, Pyodide로 framework/build.py(같은 코드, app/py/)를 돌림
(function () {
  const $ = (id) => document.getElementById(id);
  pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
  let files = [], ovFile = null, out = null, py = null;
  const NAMES = { parsed: '찾음', overridden: '고친 것으로 채움', missing: '빠짐', conflicts: '원천끼리 어긋남' };

  // pdftotext -layout 비슷하게: 같은 높이 글 조각을 한 줄로, x 위치만큼 칸을 띄움
  async function pdfText(buf) {
    const doc = await pdfjsLib.getDocument({ data: buf }).promise;
    const pages = [];
    for (let n = 1; n <= doc.numPages; n++) {
      const items = (await (await doc.getPage(n)).getTextContent()).items.filter((it) => it.str);
      const rows = new Map();
      items.forEach((it) => {
        const y = Math.round(it.transform[5] / 3);
        if (!rows.has(y)) rows.set(y, []);
        rows.get(y).push(it);
      });
      const lines = [...rows.keys()].sort((a, b) => b - a).map((y) => {
        let s = '', end = null;
        rows.get(y).sort((a, b) => a.transform[4] - b.transform[4]).forEach((it) => {
          const x = it.transform[4], fs = Math.abs(it.transform[0]) || 10;
          const gap = end === null ? x : x - end;
          if (end === null || gap > fs * 2) {
            const col = Math.round(x / 4.5);
            s += (s.length < col ? ' '.repeat(col - s.length) : s ? '  ' : '') + it.str;
          } else s += (gap > fs * 0.2 && !s.endsWith(' ') && !it.str.startsWith(' ') ? ' ' : '') + it.str;
          end = x + it.width;
        });
        return s;
      });
      pages.push(lines.join('\n'));
    }
    return pages.join('\n\f');
  }

  async function readAll() {
    const texts = {};
    for (const f of files) {
      $('state').textContent = f.name + ' 읽는 중…';
      texts[f.name] = /\.pdf$/i.test(f.name) ? await pdfText(await f.arrayBuffer()) : await f.text();
    }
    return texts;
  }

  async function loadPy() {
    if (py) return py;
    $('state').textContent = '계산기 불러오는 중(처음 한 번, 10초쯤)…';
    py = await loadPyodide();
    for (const f of ['build.py', 'defaults.json']) py.FS.writeFile('/home/pyodide/' + f, await (await fetch('py/' + f)).text());
    py.runPython(`
import sys, re, json; sys.path.insert(0, '/home/pyodide')
import build
def tiny_yaml(s):
    """override.yml 꼴(두 단계 이름: 값)만 읽음. JSON도 받음."""
    s = s.strip()
    if s.startswith('{'): return json.loads(s)
    out, cur = {}, None
    for l in s.splitlines():
        l = l.split('#')[0].rstrip()
        if not l.strip(): continue
        m = re.match(r'(\\s*)([^:]+):\\s*(.*)$', l)
        if not m: continue
        ind, k, v = m.groups(); k = k.strip().strip('"\\'')
        v = v.strip().strip('"\\'')
        val = int(v) if re.fullmatch(r'[+-]?\\d+', v) else v
        if not ind:
            if v: out[k] = val
            else: out[k] = cur = {}
        elif cur is not None: cur[k] = val
    return out
`);
    return py;
  }

  async function run() {
    $('go').disabled = true;
    try {
      const texts = await readAll();
      const p = await loadPy();
      $('state').textContent = '만드는 중…';
      p.globals.set('TEXTS', JSON.stringify(texts));
      p.globals.set('OV', ovFile ? await ovFile.text() : '');
      out = JSON.parse(p.runPython(`json.dumps(build.build(json.loads(TEXTS), ov=tiny_yaml(OV) if OV else {}), ensure_ascii=False, indent=1)`));
      show();
      $('state').textContent = '';
    } catch (e) {
      $('state').textContent = '만들지 못했어요: ' + e.message.split('\n').slice(-2).join(' ');
    }
    $('go').disabled = false;
  }

  function show() {
    const r = out.report;
    $('summary').textContent = `${out.cohort ?? '?'}기 · 수업 ${out.classes.length}번 · 마감 규칙 ${Object.keys(out.deadline_rules).length}개 · 파일명 틀 ${Object.keys(out.filenames).length}개`;
    $('report').innerHTML = '';
    for (const k of ['missing', 'conflicts', 'overridden', 'parsed']) {
      const d = document.createElement('details');
      d.open = k === 'missing' || k === 'conflicts';
      d.id = 'rep-' + k;
      const s = document.createElement('summary');
      s.textContent = `${NAMES[k]} ${r[k].length}`;
      const ul = document.createElement('ul');
      r[k].forEach((x) => { const li = document.createElement('li'); li.textContent = x; ul.append(li); });
      d.append(s, ul);
      $('report').append(d);
    }
    $('out').hidden = false;
  }

  $('src').onchange = (e) => {
    files = [...e.target.files];
    $('picked').textContent = files.map((f) => f.name).join(', ') + (ovFile ? ' + ' + ovFile.name : '');
    $('go').disabled = !files.length;
  };
  $('ov').onchange = (e) => { ovFile = e.target.files[0] || null; $('src').onchange({ target: { files } }); };
  $('go').onclick = run;
  $('save').onclick = () => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], { type: 'application/json' }));
    a.download = (out.cohort || 'new') + '.json';
    a.click();
  };
})();
