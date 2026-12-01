// Pustaka bersama API (file berawalan "_" tidak dijadikan endpoint oleh Vercel).
// Database: Neon Postgres lewat DATABASE_URL. Login diperiksa di server, kata sandi di-hash (scrypt).
import { neon } from '@neondatabase/serverless';
import { scryptSync, randomBytes, timingSafeEqual, createHmac } from 'node:crypto';

export const ROLE = { TM: 'Tim Maintenance', OP: 'Operator Mesin', MP: 'Manager Produksi' };
// Sama dengan CAPS di index.html (Use Case Diagram).
export const CAPS = {
  [ROLE.TM]: ['monitor', 'mesin', 'checking', 'kerusakan', 'pm', 'oli', 'laporan', 'akun'],
  [ROLE.OP]: ['kerusakan'],
  [ROLE.MP]: ['monitor', 'laporan']
};
export const can = (u, cap) => !!u && (CAPS[u.peran] || []).includes(cap);
// Tabel data (selain AkunPengguna) → kapabilitas yang boleh menulis.
export const WRITE_CAP = {
  Mesin: 'mesin', PengecekanHarian: 'checking', KelolaDataOliCoolant: 'oli',
  CatatKerusakanMesin: 'kerusakan', KelolaPreventiveMaintenance: 'pm', LihatLaporan: 'laporan'
};
// Bawaan: mode produksi (tanpa akun demo). DEMO_MODE=1 menampilkan akun demo & Lupa Password mandiri.
export const DEMO = ['1', 'true', 'yes', 'on'].includes(String(process.env.DEMO_MODE ?? '0').toLowerCase());
const DEFAULT_PW = { maintenance: 'maint123', operator: 'oper123', manager: 'mgr123' };
// Di mode produksi, akun yang masih memakai kata sandi awal (tertulis di dokumentasi) wajib menggantinya dulu.
export const mustChange = u => !DEMO && !!DEFAULT_PW[u.username] && checkPassword(DEFAULT_PW[u.username], u.kataSandi);
export const isDefaultPassword = (username, p) => DEFAULT_PW[username] === p;

let _sql = null;
export function sql(strings, ...vals) {
  if (globalThis.__PM_SQL__) return globalThis.__PM_SQL__(strings, ...vals); // dipakai server uji lokal
  if (!_sql) {
    const url = process.env.DATABASE_URL || process.env.POSTGRES_URL;
    if (!url) throw Object.assign(new Error('DATABASE_URL belum diatur'), { status: 500 });
    _sql = neon(url);
  }
  return _sql(strings, ...vals);
}

// ---------- Kata sandi ----------
export function hashPassword(p) {
  const salt = randomBytes(16);
  return 'scrypt$' + salt.toString('hex') + '$' + scryptSync(String(p), salt, 32).toString('hex');
}
export function checkPassword(p, stored) {
  const [alg, salt, hash] = String(stored || '').split('$');
  if (alg !== 'scrypt' || !salt || !hash) return false;
  const a = scryptSync(String(p), Buffer.from(salt, 'hex'), 32), b = Buffer.from(hash, 'hex');
  return a.length === b.length && timingSafeEqual(a, b);
}

// ---------- Skema & data awal ----------
let ready = null;
export function ensureSchema() {
  if (!ready) ready = (async () => {
    await sql`create table if not exists "AkunPengguna" (id integer primary key, username text unique not null, "kataSandi" text not null, peran text not null, nama text)`;
    await sql`create table if not exists pm_docs (col text not null, doc text not null, body jsonb not null, updated_at timestamptz not null default now(), primary key (col, doc))`;
    const [{ n }] = await sql`select count(*)::int as n from "AkunPengguna"`;
    if (!n) {
      const seed = [[1, 'maintenance', 'maint123', ROLE.TM, 'Tim Maintenance'], [2, 'operator', 'oper123', ROLE.OP, 'Operator Mesin'], [3, 'manager', 'mgr123', ROLE.MP, 'Manager Produksi']];
      for (const [id, u, p, r, nm] of seed) await sql`insert into "AkunPengguna" (id, username, "kataSandi", peran, nama) values (${id}, ${u}, ${hashPassword(p)}, ${r}, ${nm}) on conflict do nothing`;
    }
  })().catch(e => { ready = null; throw e; });
  return ready;
}
export const publicUsers = async () => (await sql`select id, username, peran, nama from "AkunPengguna" order by id`);

// ---------- Token sesi (HMAC) ----------
function secret() {
  const s = process.env.AUTH_SECRET;
  if (!s || s.length < 16) throw Object.assign(new Error('AUTH_SECRET belum diatur (minimal 16 karakter)'), { status: 500 });
  return s;
}
const b64 = s => Buffer.from(s).toString('base64url');
const sign = data => createHmac('sha256', secret()).update(data).digest('base64url');
// "s" = potongan salt kata sandi: token otomatis tidak berlaku setelah kata sandi diganti.
// "mc" = wajib ganti kata sandi: token seperti ini hanya bisa dipakai untuk /api/me dan /api/sandi.
export function makeToken(user, mc = false) {
  const body = b64(JSON.stringify({ uid: user.id, s: String(user.kataSandi).split('$')[1]?.slice(0, 12), mc: mc || undefined, exp: Date.now() + 30 * 864e5 }));
  return body + '.' + sign(body);
}
export const userView = (u, mc) => ({ id: u.id, username: u.username, peran: u.peran, nama: u.nama, mustChange: !!mc });
export async function authUser(req) {
  const m = /^Bearer\s+(.+)$/i.exec(req.headers.authorization || '');
  if (!m) return null;
  const [body, sig] = m[1].split('.');
  if (!body || !sig) return null;
  const good = Buffer.from(sign(body)), got = Buffer.from(sig);
  if (good.length !== got.length || !timingSafeEqual(good, got)) return null;
  let p; try { p = JSON.parse(Buffer.from(body, 'base64url').toString()); } catch (e) { return null; }
  if (!p || p.exp < Date.now()) return null;
  const [u] = await sql`select * from "AkunPengguna" where id = ${p.uid}`;
  if (!u || String(u.kataSandi).split('$')[1]?.slice(0, 12) !== p.s) return null;
  u.mc = !!p.mc;
  return u;
}

// ---------- Pembungkus handler ----------
export function handler(methods, fn) {
  return async (req, res) => {
    res.setHeader('Cache-Control', 'no-store');
    try {
      if (!methods[req.method]) return res.status(405).json({ error: 'Metode tidak didukung.' });
      await ensureSchema();
      let body = req.body;
      if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = {}; } }
      req.data = body && typeof body === 'object' ? body : {};
      const mode = methods[req.method];
      if (mode === 'auth' || mode === 'auth-mc') {
        req.user = await authUser(req);
        if (!req.user) return res.status(401).json({ error: 'Sesi berakhir. Silakan login kembali.', code: 'unauthenticated' });
        if (req.user.mc && mode !== 'auth-mc') return res.status(403).json({ error: 'Ganti kata sandi awal terlebih dahulu.', code: 'must_change' });
      }
      await fn(req, res);
    } catch (e) {
      console.error(e);
      res.status(e.status || 500).json({ error: e.status ? e.message : 'Terjadi kesalahan di server.' });
    }
  };
}
export const fail = (res, status, error, code) => res.status(status).json({ error, code });
