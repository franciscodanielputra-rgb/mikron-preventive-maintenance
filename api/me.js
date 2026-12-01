// GET /api/me — memeriksa token sesi; mengembalikan akun aktif + daftar akun (tanpa kata sandi).
import { handler, publicUsers } from './_lib.js';

export default handler({ GET: 'auth' }, async (req, res) => {
  const u = req.user;
  res.status(200).json({ user: { id: u.id, username: u.username, peran: u.peran, nama: u.nama }, users: await publicUsers() });
});
