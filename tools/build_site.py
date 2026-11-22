"""Собирает docs/index.html (сайт для GitHub Pages) из страницы-артефакта:
Firebase вместо базы claude.ai, вход по паролю, живой сканер камеры."""
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf8').read()
def r(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:120])
    s = s.replace(a, b)

# ---------- документ целиком ----------
r("""<title>База гидрокостюмов</title>
<meta name="claude:viewport-fit-sides" content="cover">""", """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#e8590c">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<title>База гидрокостюмов</title>""")
r("""<style>
""", """<style>
html { -webkit-text-size-adjust: 100%; }
:root { padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }
body { margin: 0; font-size: 14px; }
img { max-width: 100%; }
""")
r("""</style>

<header class="topbar">""", """</style>
</head>
<body>
<header class="topbar">""")
r("""  <span class="brand"><span class="ring" aria-hidden="true"></span>База гидрокостюмов</span>""",
  """  <span class="brand"><span class="ring" aria-hidden="true"></span>База гидрокостюмов<button type="button" class="logout" id="logout" hidden title="Выйти">Выйти</button></span>""")

# ---------- окно входа ----------
r("""  <div class="scanmodal" id="scanModal" hidden>""", """  <div class="scanmodal login" id="login" hidden>
    <form class="scanbox loginbox" id="loginForm" novalidate>
      <div class="scanhead"><h2>Вход в базу</h2></div>
      <div id="loginBody">
        <div class="ff"><label for="lemail">Email</label><input id="lemail" type="email" autocomplete="username" required></div>
        <div class="ff"><label for="lpass">Пароль</label><input id="lpass" type="password" autocomplete="current-password" required></div>
        <p class="smsg err" id="lerr"></p>
        <button class="btn btn-primary" type="submit" id="lbtn">Войти</button>
      </div>
    </form>
  </div>
  <div class="scanmodal" id="scanModal" hidden>""")
r(""".smsg.err { color: var(--bad); }""", """.smsg.err { color: var(--bad); }
.smsg.err:empty { display: none; }
.loginbox #loginBody { padding: 6px 18px 18px; display: grid; gap: 12px; }
.loginbox input { height: 48px; font-size: 16px; }
.loginbox .btn { height: 50px; font-size: 16px; font-weight: 600; }
.logout { font: inherit; font-size: 12px; font-weight: 500; margin-left: 10px; padding: 3px 8px; border-radius: 6px; border: 1px solid var(--border); background: none; color: var(--muted); cursor: pointer; }
.logout:hover { color: var(--text); }
.live { position: relative; aspect-ratio: 4 / 3; border-radius: 10px; overflow: hidden; background: #000; max-width: 100%; }
.live video { width: 100%; height: 100%; object-fit: cover; display: block; }
.live .aim { position: absolute; left: 8%; right: 8%; top: 30%; bottom: 30%; border: 3px solid rgba(255, 255, 255, .85); border-radius: 10px; box-shadow: 0 0 0 999px rgba(0, 0, 0, .35); }
.live .laser { position: absolute; left: 10%; right: 10%; top: 50%; height: 2px; background: #ff3b30; box-shadow: 0 0 8px #ff3b30; animation: laser2 1.4s ease-in-out infinite alternate; }
@keyframes laser2 { from { top: 33%; } to { top: 67%; } }
@media (prefers-reduced-motion: reduce) { .live .laser { animation: none; } }
.live.hit .aim { border-color: #51cf66; box-shadow: 0 0 0 999px rgba(0, 0, 0, .35), inset 0 0 0 3px #51cf66; }
.live .torch { position: absolute; right: 10px; bottom: 10px; font: inherit; font-size: 13px; font-weight: 600; padding: 8px 12px; border-radius: 999px; border: 0; background: rgba(0, 0, 0, .55); color: #fff; cursor: pointer; }
.live .torch.on { background: #fcc419; color: #000; }
.scanlist { display: flex; flex-wrap: wrap; gap: 6px 12px; }""")

# ---------- живой сканер вместо фото ----------
a = s.index("// ---- Окно сканера: подсказка → камера телефона → фото → результат")
b = s.index("// ---------- Вкладка выбранного полёта (после «Полёты») ----------")
s = s[:a] + r'''// ---- Живой сканер: видео с камеры, код читается сразу, как только попал в кадр
let cam = null, camTrack = null, scanLoop = null, scanPaused = false, lastHit = { t: '', at: 0 }, scanned = [], detector = null, zreader = null;
const scanCanvas = document.createElement('canvas');
function openScanner(target) {
  scanTarget = target; scanned = [];
  $('scanModal').hidden = false;
  scanView('live');
  startCamera();
}
function closeScanner() {
  stopCamera();
  $('scanModal').hidden = true;
  const el = scanTarget && $(scanTarget); el && el.focus();
}
function stopCamera() {
  clearTimeout(scanLoop); scanLoop = null;
  if (cam) cam.getTracks().forEach((t) => t.stop());
  cam = null; camTrack = null;
}
async function startCamera() {
  stopCamera();
  const say = (html, err) => { const m = $('scanMsg'); if (m) { m.innerHTML = html; m.className = 'smsg' + (err ? ' err' : ''); } };
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return say('Этот браузер не даёт доступ к камере. Откройте сайт в Chrome.', true);
  try {
    cam = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1080 } } });
  } catch (e) {
    const n = e && e.name;
    return say(n === 'NotAllowedError' ? 'Доступ к камере запрещён. Разрешите камеру для этого сайта: значок замка слева от адреса → «Разрешения» → «Камера».'
      : n === 'NotFoundError' ? 'Камера не найдена.' : 'Не удалось включить камеру: ' + esc(n || 'ошибка') + '.', true);
  }
  if ($('scanModal').hidden) return stopCamera();
  const v = $('scanVideo');
  v.srcObject = cam;
  try { await v.play(); } catch {}
  camTrack = cam.getVideoTracks()[0];
  try { // непрерывная фокусировка и фонарик, если камера умеет
    const caps = camTrack.getCapabilities ? camTrack.getCapabilities() : {};
    if (caps.focusMode && caps.focusMode.includes('continuous')) camTrack.applyConstraints({ advanced: [{ focusMode: 'continuous' }] }).catch(() => {});
    if (caps.torch) $('torch').hidden = false;
  } catch {}
  say(scanTarget === 'rq' ? 'Наводите на штрихкоды по очереди: каждый считанный костюм добавится в список.' : 'Наведите камеру на штрихкод: он считается сам.');
  if ('BarcodeDetector' in window) {
    try {
      const fm = await window.BarcodeDetector.getSupportedFormats();
      detector = fm.length ? new window.BarcodeDetector({ formats: fm }) : null;
    } catch { detector = null; }
  }
  if (!detector) { try { await loadZXing(); } catch { return say('Не удалось загрузить распознавание. Проверьте интернет.', true); } }
  tick();
}
async function readFrame(v) {
  if (!v.videoWidth) return null;
  if (detector) {
    try { const f = await detector.detect(v); if (f.length) return f[0].rawValue; } catch {}
    return null;
  }
  // ZXing: центральная часть кадра (там рамка прицела)
  const Z = window.ZXing;
  if (!zreader) { zreader = new Z.MultiFormatReader(); const h = new Map(); h.set(Z.DecodeHintType.TRY_HARDER, true); zreader.setHints(h); }
  const vw = v.videoWidth, vh = v.videoHeight, cw = Math.round(vw * 0.9), ch = Math.round(vh * 0.5);
  const k = Math.min(1, 1280 / cw);
  scanCanvas.width = Math.round(cw * k); scanCanvas.height = Math.round(ch * k);
  scanCanvas.getContext('2d', { willReadFrequently: true }).drawImage(v, (vw - cw) / 2, (vh - ch) / 2, cw, ch, 0, 0, scanCanvas.width, scanCanvas.height);
  for (const c of [scanCanvas, ...labelCrops(scanCanvas)]) {
    try { return zreader.decode(new Z.BinaryBitmap(new Z.HybridBinarizer(new Z.HTMLCanvasElementLuminanceSource(c)))).getText(); } catch {}
  }
  return null;
}
async function tick() {
  if (!cam) return;
  const v = $('scanVideo');
  if (v && !scanPaused) {
    const text = await readFrame(v);
    if (text && cam && !(text === lastHit.t && Date.now() - lastHit.at < 2500)) { lastHit = { t: text, at: Date.now() }; onLiveCode(text); }
  }
  scanLoop = setTimeout(tick, detector ? 120 : 200);
}
function beep() {
  try { navigator.vibrate && navigator.vibrate(60); } catch {}
  try {
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
    const ac = beep.ac || (beep.ac = new A()); const o = ac.createOscillator(), g = ac.createGain();
    o.frequency.value = 1800; g.gain.value = 0.08; o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + 0.08);
  } catch {}
}
function flash() { const l = document.querySelector('.live'); if (l) { l.classList.add('hit'); setTimeout(() => l.classList.remove('hit'), 400); } }
function onLiveCode(text) {
  const res = scanToSuit(text);
  const p = parseOne(res.value || '');
  beep(); flash();
  if (!res.value) { $('scanMsg').innerHTML = `Код «${esc(text)}» прочитан, но в нём нет номера костюма.`; return; }
  if (res.choices || !p.size) { // нужен выбор размера: останавливаем распознавание до выбора
    scanPaused = true;
    const sizes = res.choices || SIZE_ORDER;
    $('scanPick').innerHTML = `<p class="smsg">${res.choices ? `Номер <strong>${esc(p.digits)}</strong> есть в нескольких размерах. Выберите:` : `Номер <strong>${esc(p.digits)}</strong>${scanTarget === 'q' ? ' новый. Выберите размер, чтобы подставить:' : ' не найден в базе. Выберите размер:'}`}</p>
      <div class="spick">${sizes.map((z) => `<button type="button" data-spick="${esc(z)} ${esc(p.digits)}" aria-label="Размер ${esc(z)}">${sizeTag(z)}</button>`).join('')}</div>
      <div class="sbtns"><button type="button" class="btn" id="scanSkip">Пропустить</button></div>`;
    $('scanPick').querySelectorAll('[data-spick]').forEach((b) => b.addEventListener('click', () => { $('scanPick').innerHTML = ''; scanPaused = false; takeCode(b.dataset.spick); }));
    $('scanSkip').addEventListener('click', () => { $('scanPick').innerHTML = ''; scanPaused = false; });
    return;
  }
  takeCode(res.value);
}
function takeCode(value) {
  if (scanTarget === 'rq') { // возврат: сканируем подряд, окно не закрываем
    if (!scanned.includes(value)) scanned.push(value);
    putScan('rq', value);
    $('scanMsg').innerHTML = `Считано: <strong>${esc(value)}</strong>. Наводите на следующий.`;
    $('scanList').innerHTML = scanned.map((x) => { const q = parseOne(x); return `<span class="suitcell">${sizeTag(q.size, true)}<span class="sn">${esc(q.digits)}</span></span>`; }).join('');
    $('scanDone').hidden = false;
    $('scanDone').textContent = `Готово (${scanned.length})`;
    return;
  }
  applyScan(value);
}
function scanView() {
  $('scanBody').innerHTML = `<div class="live"><video id="scanVideo" playsinline muted autoplay></video><div class="aim"></div><div class="laser"></div>
      <button type="button" class="torch" id="torch" hidden>Фонарик</button></div>
    <p class="smsg" id="scanMsg">Включаю камеру…</p>
    <div id="scanPick"></div>
    <div class="scanlist" id="scanList"></div>
    <div class="sbtns"><button type="button" class="btn btn-primary" id="scanDone" hidden>Готово</button></div>`;
  $('scanDone').addEventListener('click', () => { closeScanner(); scanNote('rq', `Считано костюмов: ${scanned.length}. Проверьте список и нажмите «Вернуть».`); });
  $('torch').addEventListener('click', async () => {
    const on = !$('torch').classList.contains('on');
    try { await camTrack.applyConstraints({ advanced: [{ torch: on }] }); $('torch').classList.toggle('on', on); } catch {}
  });
}
function applyScan(value) {
  const target = scanTarget;
  putScan(target, value);
  scanNote(target, `Считан костюм <strong>${esc(value)}</strong>${target === 'q' && !suits.some((z) => `${z.size} ${z.serial_number}` === value) ? '. Его нет в базе: нажмите +, чтобы добавить.' : target === 'xsuit' ? '. Нажмите +, чтобы добавить пассажира.' : '.'}`);
  if (target === 'xsuit') { sugOpen = false; renderSug(); }
  closeScanner();
}
document.addEventListener('visibilitychange', () => { if (document.hidden && cam) stopCamera(); else if (!document.hidden && !$('scanModal').hidden && !cam) startCamera(); });
$('scanX').addEventListener('click', closeScanner);
$('scanModal').addEventListener('click', (e) => { if (e.target === $('scanModal')) closeScanner(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('scanModal').hidden) closeScanner(); });
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-scan]');
  if (b) openScanner(b.dataset.scan);
});

''' + s[b:]
r("""  <input type="file" id="scanFile" accept="image/*" capture="environment" hidden>
  <input type="file" id="scanGallery" accept="image/*" hidden>
""", "")

# ---------- Firebase вместо базы claude.ai ----------
r("""(async () => {
  const timer = setTimeout(() => { if (!loaded) { loadError = 'База не отвечает. Обновите страницу позже.'; render(); } }, 10000);
  db = window.claude ? await window.claude.use('db') : null;
  if (!db) { clearTimeout(timer); loadError = pError = 'База недоступна в этом просмотре. Войдите в claude.ai, чтобы видеть и добавлять записи.'; render(); renderPlatforms(); fError = pError; renderFlights(); return; }""",
r"""// ---------- База: Firebase (Firestore) с входом по email и паролю ----------
// Обёртка повторяет маленький интерфейс, которым пользуется страница: collection().onSnapshot/orderBy/add, doc().get/set/delete.
function firestoreAdapter(fs) {
  const errMap = (e) => { const x = new Error(e && e.message); x.code = String((e && e.code) || '').replace(/-/g, '_'); return x; };
  const wrap = (p) => p.catch((e) => { throw errMap(e); });
  const snapOf = (qs) => ({ docs: qs.docs.map((d) => ({ id: d.id, exists: true, data: () => d.data() })), size: qs.size, empty: qs.empty });
  const listen = (q, next, err) => q.onSnapshot((qs) => next(snapOf(qs)), (e) => err && err(errMap(e)));
  return {
    collection(name) {
      const c = fs.collection(name);
      return {
        onSnapshot: (next, err) => listen(c, next, err),
        orderBy: (f, d) => ({ onSnapshot: (next, err) => listen(c.orderBy(f, d || 'asc'), next, err) }),
        add: (data) => wrap(c.add(data)).then((ref) => ({ id: ref.id })),
        doc: (id) => {
          const ref = c.doc(id);
          return { get: () => wrap(ref.get()).then((d) => ({ exists: d.exists, data: () => d.data() })), set: (data) => wrap(ref.set(data)), update: (data) => wrap(ref.update(data)), delete: () => wrap(ref.delete()) };
        },
      };
    },
  };
}
function connectDb() {
  return new Promise((resolve) => {
    const box = $('login');
    if (!window.firebase || !window.FIREBASE_CONFIG) {
      box.hidden = false;
      $('loginBody').innerHTML = `<p class="smsg err">${!window.firebase ? 'Не загрузилась библиотека базы. Проверьте интернет и обновите страницу.' : 'Сайт ещё не подключён к базе: нет настроек Firebase в файле config.js.'}</p>`;
      return resolve(null);
    }
    const app = firebase.apps.length ? firebase.app() : firebase.initializeApp(window.FIREBASE_CONFIG);
    const fs = app.firestore();
    fs.enablePersistence({ synchronizeTabs: true }).catch(() => {}); // работает и при слабой связи
    const auth = app.auth();
    let resolved = false;
    auth.onAuthStateChanged((u) => {
      if (u) {
        box.hidden = true;
        $('logout').hidden = false; $('logout').title = 'Выйти (' + (u.email || '') + ')';
        if (!resolved) { resolved = true; resolve(firestoreAdapter(fs)); }
      } else if (resolved) location.reload();
      else { box.hidden = false; setTimeout(() => $('lemail').focus(), 50); }
    });
    $('loginForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = $('lemail').value.trim(), pass = $('lpass').value;
      $('lerr').textContent = '';
      if (!email || !pass) { $('lerr').textContent = 'Введите email и пароль.'; return; }
      $('lbtn').disabled = true; $('lbtn').textContent = 'Вхожу…';
      try { await auth.signInWithEmailAndPassword(email, pass); }
      catch (err) {
        const c = err && err.code;
        $('lerr').textContent = c === 'auth/invalid-credential' || c === 'auth/wrong-password' || c === 'auth/user-not-found' || c === 'auth/invalid-email' ? 'Неверный email или пароль.'
          : c === 'auth/too-many-requests' ? 'Слишком много попыток. Подождите немного и попробуйте снова.'
          : c === 'auth/network-request-failed' ? 'Нет связи с сервером. Проверьте интернет.' : 'Не удалось войти: ' + (c || 'ошибка') + '.';
      } finally { $('lbtn').disabled = false; $('lbtn').textContent = 'Войти'; }
    });
    $('logout').addEventListener('click', () => auth.signOut());
  });
}
(async () => {
  db = await connectDb();
  const timer = setTimeout(() => { if (!loaded) { loadError = 'База не отвечает. Обновите страницу позже.'; render(); } }, 15000);
  if (!db) { clearTimeout(timer); loadError = pError = 'Нет подключения к базе.'; render(); renderPlatforms(); fError = pError; renderFlights(); return; }""")

# у Firestore ошибки доступа называются permission-denied → после замены '-' на '_' совпадают со старой проверкой

# ---------- скрипты Firebase и настройки перед основным скриптом ----------
r("""<script>
const SIZE_RE""", """<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-firestore-compat.js"></script>
<script src="config.js"></script>
<script>
const SIZE_RE""")
s = s.rstrip() + "\n</body>\n</html>\n"
open(out, 'w', encoding='utf8').write(s)
print('ok', len(s))
