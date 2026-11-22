"""Собирает страницу для Android-приложения (assets/index.html) из сайта docs/index.html:
база хранится в телефоне (localStorage), без входа; ZXing лежит в приложении; копия базы — сохранить/загрузить файл."""
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf8').read()
def r(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:140])
    s = s.replace(a, b)

# без внешних файлов: шрифты системные, библиотека из приложения
r("""<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&display=swap">\n""", "")
r("""<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon.svg" type="image/svg+xml">
""", "")
r("""<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-firestore-compat.js"></script>
<script src="config.js"></script>
""", "")
r("""sc.src = 'https://cdn.jsdelivr.net/npm/@zxing/library@0.21.3/umd/index.min.js';""", """sc.src = 'zxing.min.js';""")

# вместо «Выйти» — меню копии базы
r("""<button type="button" class="logout" id="logout" hidden title="Выйти">Выйти</button>""",
  """<button type="button" class="logout" id="backupBtn" title="Копия базы">Копия</button>""")
r("""  <div class="scanmodal" id="scanModal" hidden>""", """  <div class="scanmodal" id="backup" hidden>
    <div class="scanbox" role="dialog" aria-modal="true" aria-labelledby="backupTitle">
      <div class="scanhead"><h2 id="backupTitle">Копия базы</h2><button type="button" class="del" id="backupX" aria-label="Закрыть" title="Закрыть">×</button></div>
      <div id="backupBody" class="bkbody">
        <p class="smsg">База хранится в этом телефоне. Сохраняйте копию в файл, чтобы не потерять данные и переносить их на другой телефон.</p>
        <p class="smsg" id="bkStat"></p>
        <div class="sbtns">
          <button type="button" class="btn btn-primary" id="bkSave">Сохранить копию в файл</button>
          <button type="button" class="btn" id="bkLoad">Загрузить копию из файла</button>
        </div>
        <input type="file" id="bkFile" accept="application/json,.json,text/plain" hidden>
        <p class="smsg" id="bkMsg"></p>
      </div>
    </div>
  </div>
  <div class="scanmodal" id="scanModal" hidden>""")
r(""".smsg.err:empty { display: none; }""", """.smsg.err:empty { display: none; }
.bkbody { padding: 6px 18px 18px; display: grid; gap: 12px; }
.bkbody .btn { height: 50px; font-size: 16px; font-weight: 600; }
#bkMsg:empty { display: none; }""")

# ---------- локальная база вместо Firebase ----------
a = s.index("function connectDb() {")
b = s.index("(async () => {\n  db = await connectDb();")
s = s[:a] + r'''// База в телефоне: все коллекции в одном JSON в localStorage, подписки получают изменения сразу
const DB_KEY = 'suits-db-v1';
const LocalStore = (() => {
  let data = {};
  try { data = JSON.parse(localStorage.getItem(DB_KEY) || '{}') || {}; } catch { data = {}; }
  const subs = [];
  const save = () => { try { localStorage.setItem(DB_KEY, JSON.stringify(data)); } catch (e) { const x = new Error('storage'); x.code = 'resource_exhausted'; throw x; } };
  const col = (c) => (data[c] = data[c] || {});
  const snap = (c, order) => {
    let docs = Object.entries(col(c));
    if (order) docs = docs.filter(([, d]) => d[order[0]] !== undefined).sort((x, y) => String(x[1][order[0]]).localeCompare(String(y[1][order[0]])) * (order[1] === 'desc' ? -1 : 1));
    return { size: docs.length, empty: !docs.length, docs: docs.map(([id, d]) => ({ id, exists: true, data: () => JSON.parse(JSON.stringify(d)) })) };
  };
  const fire = (c) => subs.filter((x) => x.c === c || x.c === '*').forEach((x) => setTimeout(() => x.fn(snap(x.c === '*' ? c : x.c, x.order)), 0));
  const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  const coll = (c, order) => ({
    onSnapshot: (fn) => { const sub = { c, fn, order }; subs.push(sub); setTimeout(() => fn(snap(c, order)), 0); return () => subs.splice(subs.indexOf(sub), 1); },
    orderBy: (f, d) => coll(c, [f, d || 'asc']),
    add: async (d) => { const id = newId(); col(c)[id] = JSON.parse(JSON.stringify(d)); save(); fire(c); return { id }; },
    doc: (id) => ({
      get: async () => ({ exists: id in col(c), data: () => col(c)[id] }),
      set: async (d) => { col(c)[id] = JSON.parse(JSON.stringify(d)); save(); fire(c); },
      update: async (d) => { col(c)[id] = { ...(col(c)[id] || {}), ...JSON.parse(JSON.stringify(d)) }; save(); fire(c); },
      delete: async () => { delete col(c)[id]; save(); fire(c); },
    }),
  });
  return {
    db: { collection: (c) => coll(c) },
    dump: () => JSON.stringify({ app: 'suits-db', version: 1, saved_at: new Date().toISOString(), data }, null, 1),
    counts: () => Object.fromEntries(['suits', 'platforms', 'flights', 'passengers', 'returns'].map((c) => [c, Object.keys(col(c)).length])),
    load: (json) => {
      const o = JSON.parse(json);
      const d = o && (o.data || o);
      const known = ['suits', 'platforms', 'flights', 'passengers', 'returns'];
      if (!d || typeof d !== 'object' || !known.some((k) => d[k] && typeof d[k] === 'object')) throw new Error('format');
      data = {};
      for (const k of known) data[k] = d[k] && typeof d[k] === 'object' && !Array.isArray(d[k]) ? d[k] : {};
      save();
      known.forEach(fire);
    },
  };
})();
function connectDb() { return Promise.resolve(LocalStore.db); }

// ---- Копия базы: сохранить в файл (через приложение Android) и загрузить из файла
function bkStat() {
  const n = LocalStore.counts();
  $('bkStat').innerHTML = `Сейчас в базе: костюмов <b>${n.suits}</b>, платформ <b>${n.platforms}</b>, полётов <b>${n.flights}</b>, пассажиров <b>${n.passengers}</b>, возвратов <b>${n.returns}</b>.`;
}
let bkArmed = false;
$('backupBtn').addEventListener('click', () => { $('backup').hidden = false; $('bkMsg').textContent = ''; bkArmed = false; $('bkLoad').textContent = 'Загрузить копию из файла'; bkStat(); });
$('backupX').addEventListener('click', () => { $('backup').hidden = true; });
$('backup').addEventListener('click', (e) => { if (e.target === $('backup')) $('backup').hidden = true; });
$('bkSave').addEventListener('click', () => {
  const name = 'kostyumy-' + nowStamp().replace('T', '_').replace(':', '-') + '.json';
  const text = LocalStore.dump();
  try {
    if (window.AndroidApp && window.AndroidApp.saveFile) { const res = window.AndroidApp.saveFile(name, text); $('bkMsg').innerHTML = res ? `Сохранено в «Загрузки»: <b>${esc(name)}</b>` : 'Не удалось сохранить файл.'; return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' })); a.download = name; a.click();
    $('bkMsg').textContent = 'Файл сохранён: ' + name;
  } catch { $('bkMsg').textContent = 'Не удалось сохранить файл.'; }
});
$('bkLoad').addEventListener('click', () => {
  if (!bkArmed) { bkArmed = true; $('bkLoad').textContent = 'Выбрать файл (текущая база будет заменена)'; $('bkMsg').textContent = 'Загрузка копии заменит всё, что сейчас в базе на этом телефоне. Нажмите ещё раз, чтобы выбрать файл.'; return; }
  $('bkFile').value = ''; $('bkFile').click();
});
$('bkFile').addEventListener('change', async () => {
  const f = $('bkFile').files[0];
  if (!f) return;
  try { LocalStore.load(await f.text()); bkStat(); $('bkMsg').textContent = 'Копия загружена.'; }
  catch { $('bkMsg').textContent = 'Это не файл копии базы костюмов. Выберите файл .json, сохранённый кнопкой «Сохранить копию».'; }
  bkArmed = false; $('bkLoad').textContent = 'Загрузить копию из файла';
});
// Кнопка «Назад» в Android: закрыть окно, иначе — вернуться по истории
window.androidBack = () => {
  if (!$('scanModal').hidden) { closeScanner(); return true; }
  if (!$('backup').hidden) { $('backup').hidden = true; return true; }
  if (location.hash && location.hash !== '#') { history.back(); return true; }
  return false;
};
''' + s[b:]
open(out, 'w', encoding='utf8').write(s)
print('ok', len(s))
