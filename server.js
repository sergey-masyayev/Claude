const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');

const PORT = process.env.PORT || 3000;
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, 'data');
const PUBLIC_DIR = path.join(__dirname, 'public');

fs.mkdirSync(DATA_DIR, { recursive: true });
const db = new DatabaseSync(path.join(DATA_DIR, 'suits.db'));

db.exec(`
  CREATE TABLE IF NOT EXISTS suits (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    serial_number    TEXT NOT NULL UNIQUE,
    manufacturer     TEXT NOT NULL,
    model            TEXT NOT NULL,
    size             TEXT,
    suit_type        TEXT,
    certificate      TEXT,
    manufacture_date TEXT,
    last_inspection  TEXT,
    next_inspection  TEXT,
    location         TEXT,
    status           TEXT NOT NULL DEFAULT 'В эксплуатации',
    notes            TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
  )
`);

const FIELDS = [
  'serial_number', 'manufacturer', 'model', 'size', 'suit_type', 'certificate',
  'manufacture_date', 'last_inspection', 'next_inspection', 'location', 'status', 'notes',
];
const REQUIRED = ['serial_number', 'manufacturer', 'model'];
const DATE_FIELDS = ['manufacture_date', 'last_inspection', 'next_inspection'];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
};

function sendJson(res, status, body) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(body));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > 1e6) { reject(new Error('too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function validate(input) {
  const errors = {};
  const suit = {};
  for (const f of FIELDS) {
    const v = input[f];
    suit[f] = typeof v === 'string' ? v.trim() : '';
  }
  for (const f of REQUIRED) if (!suit[f]) errors[f] = 'Обязательное поле';
  for (const f of DATE_FIELDS) {
    if (suit[f] && !/^\d{4}-\d{2}-\d{2}$/.test(suit[f])) errors[f] = 'Дата в формате ГГГГ-ММ-ДД';
  }
  if (!suit.status) suit.status = 'В эксплуатации';
  return { suit, errors };
}

function listSuits(url) {
  const q = (url.searchParams.get('q') || '').trim();
  const status = (url.searchParams.get('status') || '').trim();
  const where = [];
  const params = [];
  if (q) {
    where.push(`(serial_number LIKE ? OR manufacturer LIKE ? OR model LIKE ? OR location LIKE ? OR certificate LIKE ?)`);
    const like = `%${q}%`;
    params.push(like, like, like, like, like);
  }
  if (status) { where.push('status = ?'); params.push(status); }
  const sql = `SELECT * FROM suits ${where.length ? 'WHERE ' + where.join(' AND ') : ''} ORDER BY id DESC`;
  return db.prepare(sql).all(...params);
}

async function handleApi(req, res, url) {
  if (url.pathname === '/api/suits' && req.method === 'GET') {
    return sendJson(res, 200, listSuits(url));
  }
  if (url.pathname === '/api/suits' && req.method === 'POST') {
    let input;
    try { input = JSON.parse(await readBody(req)); } catch { return sendJson(res, 400, { error: 'Некорректный JSON' }); }
    const { suit, errors } = validate(input || {});
    if (Object.keys(errors).length) return sendJson(res, 422, { errors });
    try {
      const cols = FIELDS.join(', ');
      const marks = FIELDS.map(() => '?').join(', ');
      const r = db.prepare(`INSERT INTO suits (${cols}) VALUES (${marks})`).run(...FIELDS.map((f) => suit[f] || null));
      const created = db.prepare('SELECT * FROM suits WHERE id = ?').get(r.lastInsertRowid);
      return sendJson(res, 201, created);
    } catch (e) {
      if (String(e.message).includes('UNIQUE')) {
        return sendJson(res, 409, { errors: { serial_number: 'Костюм с таким серийным номером уже есть' } });
      }
      throw e;
    }
  }
  const m = url.pathname.match(/^\/api\/suits\/(\d+)$/);
  if (m && req.method === 'GET') {
    const suit = db.prepare('SELECT * FROM suits WHERE id = ?').get(Number(m[1]));
    return suit ? sendJson(res, 200, suit) : sendJson(res, 404, { error: 'Не найдено' });
  }
  sendJson(res, 404, { error: 'Не найдено' });
}

function serveStatic(req, res, url) {
  let p = url.pathname === '/' ? '/index.html' : url.pathname;
  const file = path.normalize(path.join(PUBLIC_DIR, p));
  if (!file.startsWith(PUBLIC_DIR)) { res.writeHead(403); return res.end(); }
  fs.readFile(file, (err, data) => {
    if (err) {
      // SPA-фолбэк: любые неизвестные пути отдаём index.html
      return fs.readFile(path.join(PUBLIC_DIR, 'index.html'), (e2, html) => {
        if (e2) { res.writeHead(404); return res.end('Not found'); }
        res.writeHead(200, { 'Content-Type': MIME['.html'] });
        res.end(html);
      });
    }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' });
    res.end(data);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  try {
    if (url.pathname.startsWith('/api/')) return await handleApi(req, res, url);
    serveStatic(req, res, url);
  } catch (e) {
    console.error(e);
    sendJson(res, 500, { error: 'Внутренняя ошибка сервера' });
  }
});

server.listen(PORT, () => console.log(`Survival Suits DB: http://localhost:${PORT}`));
