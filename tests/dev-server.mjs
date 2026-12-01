// Server uji lokal: menyajikan index.html dan menjalankan fungsi api/*.js seperti Vercel,
// dengan Postgres di memori (PGlite) sebagai pengganti Neon. Jalankan: node tests/dev-server.mjs [port]
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import { PGlite } from '@electric-sql/pglite';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PORT = Number(process.argv[2] || process.env.PORT || 3999);
process.env.AUTH_SECRET ||= 'rahasia-uji-lokal-0123456789';
const pg = new PGlite();
globalThis.__PM_SQL__ = (strings, ...vals) => pg.sql(strings, ...vals).then(r => r.rows);

const handlers = {};
async function api(name) {
  if (!/^[a-z]+$/.test(name)) return null;
  if (!(name in handlers)) {
    try { handlers[name] = (await import(pathToFileURL(path.join(ROOT, 'api', name + '.js')).href)).default; }
    catch (e) { handlers[name] = null; }
  }
  return handlers[name];
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  if (url.pathname.startsWith('/api/')) {
    const fn = await api(url.pathname.slice(5));
    if (!fn) { res.writeHead(404); return res.end('not found'); }
    let raw = ''; for await (const c of req) raw += c;
    req.query = Object.fromEntries(url.searchParams);
    try { req.body = raw ? JSON.parse(raw) : undefined; } catch (e) { req.body = raw; }
    res.status = c => { res.statusCode = c; return res; };
    res.json = o => { res.setHeader('content-type', 'application/json'); res.end(JSON.stringify(o)); return res; };
    return fn(req, res);
  }
  if (url.pathname === '/' || url.pathname === '/index.html') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return res.end(await readFile(path.join(ROOT, 'index.html')));
  }
  res.writeHead(404); res.end('not found');
}).listen(PORT, () => console.log('dev server http://localhost:' + PORT));
