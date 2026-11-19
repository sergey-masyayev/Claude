const app = document.getElementById('app');

const STATUSES = ['В эксплуатации', 'На проверке', 'В ремонте', 'Списан'];
const TYPES = ['Утеплённый (insulated)', 'Неутеплённый (uninsulated)'];
const SIZES = ['Child', 'Universal', 'S', 'M', 'L', 'XL', 'XXL', 'Oversize'];

const FIELDS = [
  { name: 'serial_number', label: 'Серийный номер', required: true },
  { name: 'manufacturer', label: 'Производитель', required: true, list: 'manufacturers' },
  { name: 'model', label: 'Модель', required: true },
  { name: 'size', label: 'Размер', options: SIZES },
  { name: 'suit_type', label: 'Тип', options: TYPES },
  { name: 'certificate', label: 'Сертификат / одобрение (SOLAS, MED)' },
  { name: 'manufacture_date', label: 'Дата изготовления', type: 'date' },
  { name: 'last_inspection', label: 'Последняя проверка', type: 'date' },
  { name: 'next_inspection', label: 'Следующая проверка', type: 'date' },
  { name: 'location', label: 'Местонахождение (судно / каюта)' },
  { name: 'status', label: 'Статус', options: STATUSES, noEmpty: true },
  { name: 'notes', label: 'Примечания', type: 'textarea', full: true },
];

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtDate = (d) => (d ? new Date(d + 'T00:00:00').toLocaleDateString('ru-RU') : '—');

function statusBadge(s) {
  const cls = { 'В эксплуатации': 's-ok', 'На проверке': 's-warn', 'В ремонте': 's-warn', 'Списан': 's-muted' }[s] || 's-muted';
  return `<span class="badge ${cls}">${esc(s)}</span>`;
}

function inspectionCell(d) {
  if (!d) return '—';
  const days = Math.round((new Date(d + 'T00:00:00') - new Date(new Date().toDateString())) / 864e5);
  const cls = days < 0 ? 's-bad' : days <= 30 ? 's-warn' : '';
  const hint = days < 0 ? ' (просрочена)' : days <= 30 ? ` (через ${days} дн.)` : '';
  return `<span class="${cls}">${fmtDate(d)}${hint}</span>`;
}

async function api(path, opts) {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...opts });
  const body = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, body };
}

// ---------- Список ----------
async function renderList() {
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const q = params.get('q') || '';
  const status = params.get('status') || '';
  app.innerHTML = `
    <h1>Гидрокостюмы</h1>
    <div class="toolbar">
      <input id="q" type="search" placeholder="Поиск: серийный №, производитель, модель, место, сертификат…" value="${esc(q)}">
      <select id="status">
        <option value="">Все статусы</option>
        ${STATUSES.map((s) => `<option ${s === status ? 'selected' : ''}>${esc(s)}</option>`).join('')}
      </select>
    </div>
    <p class="count" id="count"></p>
    <div class="card table-wrap" id="table"><div class="empty">Загрузка…</div></div>`;

  const qEl = document.getElementById('q');
  const sEl = document.getElementById('status');
  let t;
  const update = () => {
    const p = new URLSearchParams();
    if (qEl.value.trim()) p.set('q', qEl.value.trim());
    if (sEl.value) p.set('status', sEl.value);
    history.replaceState(null, '', '#/' + (p.toString() ? '?' + p : ''));
    load(p);
  };
  qEl.addEventListener('input', () => { clearTimeout(t); t = setTimeout(update, 250); });
  sEl.addEventListener('change', update);
  load(params);
}

async function load(params) {
  const { ok, body } = await api('/api/suits?' + params.toString());
  const table = document.getElementById('table');
  const count = document.getElementById('count');
  if (!table) return;
  if (!ok) { table.innerHTML = `<div class="empty">Ошибка загрузки</div>`; return; }
  count.textContent = `Найдено: ${body.length}`;
  if (!body.length) {
    table.innerHTML = `<div class="empty">Костюмов пока нет. <a href="#/add">Добавить первый</a></div>`;
    return;
  }
  table.innerHTML = `
    <table>
      <thead><tr>
        <th>Серийный №</th><th>Производитель</th><th>Модель</th><th>Размер</th>
        <th>Место</th><th>След. проверка</th><th>Статус</th>
      </tr></thead>
      <tbody>
        ${body.map((s) => `
          <tr data-id="${s.id}">
            <td><strong>${esc(s.serial_number)}</strong></td>
            <td>${esc(s.manufacturer)}</td>
            <td>${esc(s.model)}</td>
            <td>${esc(s.size || '—')}</td>
            <td>${esc(s.location || '—')}</td>
            <td>${inspectionCell(s.next_inspection)}</td>
            <td>${statusBadge(s.status)}</td>
          </tr>`).join('')}
      </tbody>
    </table>`;
  table.querySelectorAll('tbody tr').forEach((tr) =>
    tr.addEventListener('click', () => { location.hash = '#/suit/' + tr.dataset.id; }));
}

// ---------- Добавление ----------
function fieldHtml(f) {
  const id = 'f_' + f.name;
  let input;
  if (f.options) {
    input = `<select id="${id}" name="${f.name}" style="width:100%">
      ${f.noEmpty ? '' : '<option value="">—</option>'}
      ${f.options.map((o) => `<option>${esc(o)}</option>`).join('')}
    </select>`;
  } else if (f.type === 'textarea') {
    input = `<textarea id="${id}" name="${f.name}"></textarea>`;
  } else {
    input = `<input id="${id}" name="${f.name}" type="${f.type || 'text'}" ${f.required ? 'required' : ''} ${f.list ? `list="${f.list}"` : ''}>`;
  }
  return `<div class="field ${f.full ? 'full' : ''}" data-field="${f.name}">
    <label for="${id}" class="${f.required ? 'req' : ''}">${esc(f.label)}</label>
    ${input}
    <div class="err"></div>
  </div>`;
}

function renderAdd() {
  app.innerHTML = `
    <a href="#/" class="back">← К списку</a>
    <h1>Новый гидрокостюм</h1>
    <form class="card" id="form" novalidate>
      <div id="formAlert"></div>
      <div class="grid">${FIELDS.map(fieldHtml).join('')}</div>
      <datalist id="manufacturers">
        <option>Viking</option><option>Survitec</option><option>Hansen Protection</option>
        <option>Ursuit</option><option>Datrex</option><option>Imperial</option><option>Stearns</option>
      </datalist>
      <div class="actions">
        <button class="btn btn-primary" type="submit">Сохранить</button>
        <a class="btn" href="#/">Отмена</a>
      </div>
    </form>`;

  const form = document.getElementById('form');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    form.querySelectorAll('.field').forEach((el) => { el.classList.remove('invalid'); el.querySelector('.err').textContent = ''; });
    document.getElementById('formAlert').innerHTML = '';
    const data = Object.fromEntries(new FormData(form).entries());

    const clientErrors = {};
    FIELDS.filter((f) => f.required && !String(data[f.name] || '').trim()).forEach((f) => { clientErrors[f.name] = 'Обязательное поле'; });
    if (Object.keys(clientErrors).length) return showErrors(clientErrors);

    const btn = form.querySelector('button[type=submit]');
    btn.disabled = true;
    const { ok, body } = await api('/api/suits', { method: 'POST', body: JSON.stringify(data) });
    btn.disabled = false;
    if (ok) { location.hash = '#/suit/' + body.id; return; }
    if (body.errors) showErrors(body.errors);
    else document.getElementById('formAlert').innerHTML = `<div class="alert">${esc(body.error || 'Не удалось сохранить')}</div>`;
  });

  function showErrors(errors) {
    let first;
    for (const [name, msg] of Object.entries(errors)) {
      const el = form.querySelector(`[data-field="${name}"]`);
      if (!el) continue;
      el.classList.add('invalid');
      el.querySelector('.err').textContent = msg;
      first = first || el.querySelector('input,select,textarea');
    }
    first && first.focus();
  }
}

// ---------- Карточка ----------
async function renderDetail(id) {
  app.innerHTML = `<div class="empty">Загрузка…</div>`;
  const { ok, body: s } = await api('/api/suits/' + encodeURIComponent(id));
  if (!ok) { app.innerHTML = `<a href="#/" class="back">← К списку</a><div class="empty">Костюм не найден</div>`; return; }
  const val = (f) => {
    const v = s[f.name];
    if (f.name === 'status') return statusBadge(v);
    if (f.name === 'next_inspection') return inspectionCell(v);
    if (f.type === 'date') return fmtDate(v);
    return v ? esc(v) : '—';
  };
  app.innerHTML = `
    <a href="#/" class="back">← К списку</a>
    <h1>${esc(s.manufacturer)} ${esc(s.model)} · №${esc(s.serial_number)}</h1>
    <div class="card detail">
      <dl>
        ${FIELDS.map((f) => `<dt>${esc(f.label)}</dt><dd>${val(f)}</dd>`).join('')}
        <dt>Добавлен</dt><dd>${esc(new Date(s.created_at.replace(' ', 'T') + 'Z').toLocaleString('ru-RU'))}</dd>
      </dl>
    </div>`;
}

// ---------- Роутер ----------
function route() {
  const hash = location.hash.replace(/^#/, '') || '/';
  const path = hash.split('?')[0];
  document.querySelectorAll('[data-nav]').forEach((a) => a.classList.toggle('active',
    (a.dataset.nav === 'add' && path === '/add') || (a.dataset.nav === 'list' && path === '/')));
  const m = path.match(/^\/suit\/(\d+)$/);
  if (path === '/add') renderAdd();
  else if (m) renderDetail(m[1]);
  else renderList();
  window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);
route();
