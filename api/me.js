// GET /api/me — memeriksa token sesi; mengembalikan akun aktif + daftar akun (tanpa kata sandi).
import { handler, publicUsers, userView } from './_lib.js';

export default handler({ GET: 'auth-mc' }, async (req, res) => {
  const u = req.user;
  res.status(200).json({ user: userView(u, u.mc), users: u.mc ? [userView(u)] : await publicUsers() });
});
