// POST /api/sandi — ganti kata sandi.
//   {lama, baru}  → ganti kata sandi sendiri (semua peran; juga dipakai untuk ganti kata sandi awal yang wajib)
//                   → {token, user} (token lama otomatis tidak berlaku)
//   {id, baru}    → Tim Maintenance mengatur ulang kata sandi akun lain → {users}
import { handler, sql, can, checkPassword, hashPassword, isDefaultPassword, makeToken, publicUsers, userView, fail } from './_lib.js';

function weak(username, p) {
  if (typeof p !== 'string' || p.length < 6) return 'Kata sandi minimal 6 karakter.';
  if (isDefaultPassword(username, p)) return 'Jangan memakai kata sandi awal. Buat kata sandi baru.';
  return '';
}

export default handler({ POST: 'auth-mc' }, async (req, res) => {
  const me = req.user, { lama, baru, id } = req.data;
  if (id !== undefined && Number(id) !== me.id) {
    if (me.mc) return fail(res, 403, 'Ganti kata sandi awal terlebih dahulu.', 'must_change');
    if (!can(me, 'akun')) return fail(res, 403, 'Peran Anda tidak memiliki hak untuk melakukan aksi ini.', 'forbidden');
    const [t] = await sql`select id, username from "AkunPengguna" where id = ${Number(id)}`;
    if (!t) return fail(res, 404, 'Akun tidak ditemukan.', 'not_found');
    const w = weak(t.username, baru); if (w) return fail(res, 400, w, 'baru');
    await sql`update "AkunPengguna" set "kataSandi" = ${hashPassword(baru)} where id = ${t.id}`;
    return res.status(200).json({ users: await publicUsers() });
  }
  if (!lama || !checkPassword(String(lama), me.kataSandi)) return fail(res, 400, 'Kata sandi lama salah.', 'lama');
  const w = weak(me.username, baru); if (w) return fail(res, 400, w, 'baru');
  if (baru === lama) return fail(res, 400, 'Kata sandi baru harus berbeda dari kata sandi lama.', 'baru');
  const hash = hashPassword(baru);
  await sql`update "AkunPengguna" set "kataSandi" = ${hash} where id = ${me.id}`;
  const u = { ...me, kataSandi: hash };
  res.status(200).json({ token: makeToken(u), user: userView(u), users: await publicUsers() });
});
