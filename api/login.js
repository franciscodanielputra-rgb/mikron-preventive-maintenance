// POST /api/login {username, password} → {token, user, users}
import { handler, sql, checkPassword, makeToken, publicUsers, mustChange, userView, fail } from './_lib.js';

export default handler({ POST: 'public' }, async (req, res) => {
  const u = String(req.data.username || '').trim(), p = String(req.data.password || '');
  if (!u || !p) return fail(res, 400, 'Username dan password wajib diisi.', 'empty');
  const [acc] = await sql`select * from "AkunPengguna" where lower(username) = lower(${u})`;
  if (!acc || !checkPassword(p, acc.kataSandi)) return fail(res, 401, 'Login gagal. Username atau password salah. Coba lagi.', 'bad_login');
  const mc = mustChange(acc);
  res.status(200).json({ token: makeToken(acc, mc), user: userView(acc, mc), users: mc ? [userView(acc)] : await publicUsers() });
});
