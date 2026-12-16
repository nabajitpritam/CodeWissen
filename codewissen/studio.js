const $ = id => document.getElementById(id),
  r = JSON.parse($('data').textContent),
  m = r.modules;
const names = Object.keys(m).sort(),
  out = new Map(),
  back = new Map(),
  issues = new Map();
for (const n of names) {
  out.set(n, new Set());
  back.set(n, new Set());
  issues.set(n, []);
}
for (const e of r.imports) {
  out.get(e.source).add(e.target);
  back.get(e.target).add(e.source);
}
for (const f of r.findings) issues.get(f.module).push(f);
let current = names.slice().sort((a, b) => degree(b) - degree(a))[0],
  tab = 'Map';
function degree(n) {
  return m[n].incoming + m[n].outgoing;
}
function el(parent, tag, text = '', cls = '') {
  const x = document.createElement(tag);
  x.className = cls;
  x.textContent = text;
  parent.append(x);
  return x;
}
function button(parent, text, action, cls = '') {
  const b = el(parent, 'button', text, cls);
  b.onclick = action;
  return b;
}
function jump(n) {
  current = n;
  tab = 'Map';
  render();
  $('view').parentNode.scrollTop = 0;
}
function link(p, n, title, sub) {
  const b = button(p, title, () => jump(n), 'entry');
  if (sub) el(b, 'small', sub);
  return b;
}
function files() {
  const q = $('search').value.toLowerCase(),
    p = $('files');
  p.replaceChildren();
  const found = names.filter(n => [n, ...m[n].symbols.map(s => s.name)].some(s => s.toLowerCase().includes(q)));
  $('count').textContent = 'Modules / ' + found.length;
  for (const n of found) {
    const b = button(p, n, () => jump(n), 'list' + (n === current ? ' active' : ''));
    if (issues.get(n).length) el(b, 'span', issues.get(n).length, 'gold push');
  }
  if (!found.length) el(p, 'small', 'No matching modules');
}
function paths() {
  const prev = new Map([[current, null]]),
    queue = [current];
  for (const n of queue) for (const a of [...back.get(n)].sort()) if (!prev.has(a)) {
    prev.set(a, n);
    queue.push(a);
  }
  prev.delete(current);
  return prev;
}
function map(p) {
  const l = [...back.get(current)].sort(),
    d = [...out.get(current)].sort();
  const header = el(p, 'div', '', 'row');
  el(header, 'span', 'Imported by · ' + l.length, 'label');
  el(header, 'span', 'Imports · ' + d.length, 'label push');
  const box = el(p, 'div', '', 'map'),
    h = Math.max(350, 94 * Math.min(7, Math.max(l.length, d.length)));
  box.style.height = h + 'px';
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 1000 ' + h);
  svg.setAttribute('preserveAspectRatio', 'none');
  box.append(svg);
  svg.innerHTML = '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6" fill="#72caba"/></marker></defs>';
  function node(n, x, y) {
    const b = button(box, n, () => jump(n), 'node' + (x === 50 ? ' active' : ''));
    b.style.left = x + '%';
    b.style.top = y + 'px';
    b.title = m[n].path;
    el(b, 'small', m[n].lines + ' lines · ' + m[n].symbols.length + ' sym');
  }
  node(current, 50, h / 2);
  for (const [side, set] of [[0, l], [1, d]]) {
    set.slice(0, 7).forEach((n, i) => {
      const y = h / 2 + (i - (Math.min(set.length, 7) - 1) / 2) * 92;
      node(n, side ? 85 : 15, y);
      const [a, b, x, z] = side ? [h / 2, y, 640, 710] : [y, h / 2, 290, 360];
      const line = document.createElementNS(svg.namespaceURI, 'path');
      line.setAttribute('d', 'M' + x + ' ' + a + ' C' + (x + 42) + ' ' + a + ' ' + (z - 42) + ' ' + b + ' ' + z + ' ' + b);
      line.setAttribute('stroke', '#72caba');
      line.setAttribute('stroke-width', '2');
      line.setAttribute('fill', 'none');
      line.setAttribute('marker-end', 'url(#arrow)');
      svg.append(line);
    });
  }
  if (!l.length && !d.length) el(p, 'small', 'No internal imports in either direction.');
  if (Math.max(l.length, d.length) > 7) el(p, 'small', 'First seven per side shown. All references below.');
  el(p, 'h3', 'Import evidence');
  for (const e of r.imports) if ([e.source, e.target].includes(current)) link(p, e.source === current ? e.target : e.source, e.source + ' → ' + e.target, m[e.source].path + ':' + e.line);
}
function render() {
  files();
  const p = $('view'),
    t = $('tabs'),
    a = $('detail');
  for (const x of [p, t, a]) x.replaceChildren();
  for (const n of ['Map', 'Impact', 'Calls', 'Findings', 'Coupling', 'Snapshot']) {
    button(t, n + (n === 'Findings' ? '  ' + r.findings.length : ''), () => {
      tab = n;
      render();
    }, tab === n ? 'active' : '');
  }
  if (tab === 'Snapshot') {
    el(p, 'h2', 'Snapshot details');
    el(p, 'p', r.outside_imports + ' external or unresolved import items · ' + r.unresolved_calls + ' unmatched calls');
    el(p, 'p', 'Complexity limit ' + r.limit + ' · ' + r.forbidden.length + ' boundary rules');
    for (const rule of r.forbidden) el(p, 'div', rule.join(' → '));
    el(p, 'h3', 'Skipped / ' + r.skipped.length);
    for (const msg of r.skipped) el(p, 'div', msg, 'entry');
    if (!r.delta) el(p, 'p', 'Run with --baseline report.json to compare snapshots.', 'muted');
    for (const [key, items] of Object.entries(r.delta || {})) {
      el(p, 'h3', key + ' / ' + items.length);
      for (const item of items) el(p, 'div', Array.isArray(item) ? item.join(' → ') : item);
    }
  }
  if (!current) {
    el(p, 'p', 'No readable Python modules. Check the source root and Snapshot.');
    return;
  }
  const data = m[current],
    prev = paths();
  el(a, 'small', 'MODULE INSPECTOR', 'mint');
  el(a, 'h2', data.path);
  const stats = el(a, 'div', '', 'stats');
  for (const [label, value] of [['Lines', data.lines], ['Fan-in', data.incoming], ['Fan-out', data.outgoing], ['Impact', prev.size]]) {
    const x = el(stats, 'small', label);
    el(x, 'b', value);
  }
  const group = r.cycles.find(g => g.includes(current));
  if (group) {
    el(a, 'h3', 'Cycle review');
    el(a, 'small', 'Check whether a shared definition can move into an independent module. Re-scan after changing these edges.');
    for (const e of r.imports) if (e.source === current && group.includes(e.target)) link(a, e.target, e.target, 'L' + e.line + ' · within group');
  }
  el(a, 'h3', 'Definitions / ' + data.symbols.length);
  for (const s of data.symbols) {
    const x = el(a, 'div', s.name, 'entry');
    el(x, 'small', s.kind + ' · L' + s.line + '–' + s.end + (s.complexity ? ' · CC ' + s.complexity : ''));
  }
  el(a, 'h3', 'Local findings / ' + issues.get(current).length);
  for (const f of issues.get(current)) {
    const x = el(a, 'div', f.code + ' · L' + f.line, 'gold entry');
    el(x, 'small', f.message);
  }
  if (['Map', 'Impact', 'Calls'].includes(tab)) {
    el(p, 'h2', current);
    el(p, 'small', {
      Map: 'Direct module dependencies',
      Impact: 'Potential dependents · shortest import paths',
      Calls: 'Outgoing candidates · heuristic name matching'
    }[tab]);
  }
  if (tab === 'Map') map(p);
  if (tab === 'Impact') {
    if (!prev.size) el(p, 'p', 'No internal dependents.');
    for (const n of prev.keys()) {
      let chain = [n];
      while (chain[chain.length - 1] !== current) chain.push(prev.get(chain[chain.length - 1]));
      link(p, n, chain.join(' → '), chain.length - 1 + ' hops');
    }
  }
  if (tab === 'Calls') {
    const calls = r.calls.filter(c => c.source === current);
    if (!calls.length) el(p, 'p', 'No matching internal definitions.');
    for (const c of calls) {
      let target = c.target;
      while (target && !Object.prototype.hasOwnProperty.call(m, target)) target = target.split('.').slice(0, -1).join('.');
      link(p, target || current, (c.caller || 'module') + ' → ' + c.target, 'L' + c.line + ' · heuristic');
    }
  }
  if (tab === 'Findings') {
    el(p, 'h2', 'Repository findings');
    if (!r.findings.length) el(p, 'p', 'No rule findings. Cyclic groups appear in the sidebar.');
    for (const f of r.findings) link(p, f.module, f.code + '   ' + f.message, m[f.module].path + ':' + f.line);
  }
  if (tab === 'Coupling') {
    el(p, 'h2', 'Coupling by module');
    el(p, 'small', 'Ranked by total incoming and outgoing neighbors');
    for (const n of names.slice().sort((a, b) => degree(b) - degree(a))) {
      const b = link(p, n, n, m[n].incoming + ' in · ' + m[n].outgoing + ' out');
      b.style.background = 'linear-gradient(to right,#16312f ' + degree(n) * 48 / names.length + '%,transparent 0)';
    }
  }
}
el($('groups'), 'h3', 'Cyclic groups / ' + r.cycles.length);
for (const group of r.cycles) {
  el($('groups'), 'small', 'Review internal imports', 'gold');
  for (const n of group) button($('groups'), n, () => jump(n), 'list');
}
$('search').oninput = files;
document.addEventListener('keydown', e => {
  if (e.key === '/' && e.target !== $('search')) {
    e.preventDefault();
    $('search').focus();
  }
  if (e.key === 'Escape') {
    $('search').value = '';
    $('search').blur();
    files();
  }
});
$('status').textContent = names.length + ' modules   ·   ' + r.imports.length + ' import references   ·   ' + r.skipped.length + ' skipped';
el($('status'), 'small', '/  Search     Esc  Reset', 'push');
render();
