// GET /api/config — penanda bahwa website berjalan dengan server (dipakai index.html untuk memilih mode).
import { handler, DEMO } from './_lib.js';

export default handler({ GET: 'public' }, async (req, res) => {
  res.status(200).json({ server: true, demo: DEMO });
});
