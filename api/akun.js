// /api/akun — Kelola Akun (khusus Tim Maintenance).
//   POST   {nama, username, kataSandi, peran} → tambah akun
//   DELETE ?id=<id>                          → hapus akun
// Keduanya mengembalikan {users} (tanpa kata sandi).
import { handler, sql, can, ROLE, hashPassword, publicUsers, fail } from './_lib.js';

export default handler({ POST: 'auth', DELETE: 'auth' }, async (req, res) => {
  if (!can(req.user, 'akun')) return fail(res, 403, 'Peran Anda tidak memiliki hak untuk melakukan aksi ini.', 'forbidden');
  if (req.method === 'POST') {
    const d = req.data, v = { nama: String(d.nama || '').trim(), username: String(d.username || '').trim().toLowerCase(), kataSandi: String(d.kataSandi || ''), peran: d.peran };
    if (!v.nama || v.nama.length > 40) return fail(res, 400, 'Nama wajib diisi.', 'nama');
    if (!/^[a-z0-9._]{3,30}$/.test(v.username)) return fail(res, 400, 'Gunakan 3–30 karakter: huruf kecil, angka, titik atau garis bawah.', 'username');
    if (v.kataSandi.length < 6) return fail(res, 400, 'Kata sandi minimal 6 karakter.', 'kataSandi');
    if (!Object.values(ROLE).includes(v.peran)) return fail(res, 400, 'Peran wajib dipilih.', 'peran');
    const [dup] = await sql`select id from "AkunPengguna" where username = ${v.username}`;
    if (dup) return fail(res, 409, 'Username sudah terdaftar.', 'username');
    const [{ id }] = await sql`select coalesce(max(id), 0) + 1 as id from "AkunPengguna"`;
    await sql`insert into "AkunPengguna" (id, username, "kataSandi", peran, nama) values (${id}, ${v.username}, ${hashPassword(v.kataSandi)}, ${v.peran}, ${v.nama})`;
    return res.status(200).json({ id, users: await publicUsers() });
  }
  const id = Number(req.query?.id ?? req.data.id);
  const [a] = await sql`select id, peran from "AkunPengguna" where id = ${id}`;
  if (!a) return fail(res, 404, 'Akun tidak ditemukan.', 'not_found');
  if (a.id === req.user.id) return fail(res, 400, 'Akun yang sedang dipakai tidak dapat dihapus.', 'self');
  if (a.peran === ROLE.TM) {
    const [{ n }] = await sql`select count(*)::int as n from "AkunPengguna" where peran = ${ROLE.TM}`;
    if (n <= 1) return fail(res, 400, 'Minimal satu akun Tim Maintenance harus tersisa.', 'last_tm');
  }
  await sql`delete from "AkunPengguna" where id = ${id}`;
  res.status(200).json({ users: await publicUsers() });
});
