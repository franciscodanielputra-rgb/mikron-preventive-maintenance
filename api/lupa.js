// POST /api/lupa — Lupa Password (use case extend Login).
//   {username}             → langkah 1, verifikasi username
//   {username, kataSandi}  → langkah 2, simpan kata sandi baru
// Bila DEMO_MODE=0 fitur ini dimatikan (kata sandi hanya bisa diatur Tim Maintenance).
import { handler, sql, hashPassword, DEMO, fail } from './_lib.js';

export default handler({ POST: 'public' }, async (req, res) => {
  if (!DEMO) return fail(res, 403, 'Pemulihan kata sandi mandiri dinonaktifkan. Hubungi Tim Maintenance.', 'disabled');
  const u = String(req.data.username || '').trim(), p = req.data.kataSandi;
  if (!u) return fail(res, 400, 'Username wajib diisi.', 'empty');
  const [acc] = await sql`select id, username from "AkunPengguna" where lower(username) = lower(${u})`;
  if (!acc) return fail(res, 404, 'Username tidak terdaftar.', 'not_found');
  if (p === undefined) return res.status(200).json({ username: acc.username });
  if (typeof p !== 'string' || p.length < 6) return fail(res, 400, 'Kata sandi minimal 6 karakter.', 'weak');
  await sql`update "AkunPengguna" set "kataSandi" = ${hashPassword(p)} where id = ${acc.id}`;
  res.status(200).json({ username: acc.username });
});
