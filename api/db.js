// /api/db — penyimpanan bersama (pengganti capability db artifact Claude).
// Struktur sama dengan versi artifact: koleksi pm_<Tabel>, dokumen "all" atau "YYYY-MM", isi {rows, updatedAt}.
//   GET    ?v=<versi>           → {v, same:true} bila tidak berubah, atau {v, docs:[{col, doc, body}], users}
//   PUT    {col, doc, body}     → simpan satu dokumen (hak tulis dicek per tabel & peran)
//   DELETE {col, doc}           → hapus satu dokumen
import { handler, sql, can, WRITE_CAP, publicUsers, fail } from './_lib.js';

const KONDISI = ['Aktif', 'Bermasalah', 'Dalam Perbaikan', 'Tidak Aktif'];
const MAX_BYTES = 900 * 1024;

async function version() {
  const [r] = await sql`select
    (select md5(coalesce(string_agg(col || '/' || doc || '@' || extract(epoch from updated_at)::text, ',' order by col, doc), '')) from pm_docs) as d,
    (select md5(coalesce(string_agg(id || '|' || username || '|' || peran || '|' || coalesce(nama, ''), ',' order by id), '')) from "AkunPengguna") as a`;
  return r.d.slice(0, 16) + r.a.slice(0, 16);
}

// Operator Mesin boleh mengubah status kondisi mesin saat mencatat kerusakan, tetapi tidak boleh
// menambah, menghapus, atau mengubah kolom lain di tabel Mesin.
async function onlyStatusChanged(doc, rows, uid) {
  const [cur] = await sql`select body from pm_docs where col = 'pm_Mesin' and doc = ${doc}`;
  const old = cur?.body?.rows || [];
  if (old.length !== rows.length) return false;
  const byId = new Map(old.map(r => [r.id, r]));
  return rows.every(r => {
    const o = byId.get(r?.id); if (!o) return false;
    if (!KONDISI.includes(r.conditionStatus)) return false;
    const keys = new Set([...Object.keys(o), ...Object.keys(r)]);
    for (const k of keys) {
      if (k === 'conditionStatus') continue;
      if (k === 'updated_by_user_id' && (r[k] === o[k] || r[k] === uid)) continue;
      if (JSON.stringify(o[k]) !== JSON.stringify(r[k])) return false;
    }
    return true;
  });
}

export default handler({ GET: 'auth', PUT: 'auth', DELETE: 'auth' }, async (req, res) => {
  if (req.method === 'GET') {
    const v = await version();
    if (req.query?.v && req.query.v === v) return res.status(200).json({ v, same: true });
    const docs = await sql`select col, doc, body from pm_docs order by col, doc`;
    return res.status(200).json({ v, docs, users: await publicUsers() });
  }
  const { col, doc } = req.data;
  const table = typeof col === 'string' && col.startsWith('pm_') ? col.slice(3) : '';
  if (!WRITE_CAP[table]) return fail(res, 400, 'Koleksi tidak dikenal.', 'bad_col');
  if (typeof doc !== 'string' || !/^(all|\d{4}-\d{2})$/.test(doc)) return fail(res, 400, 'Dokumen tidak dikenal.', 'bad_doc');
  const u = req.user, allowed = can(u, WRITE_CAP[table]);

  if (req.method === 'DELETE') {
    if (!allowed) return fail(res, 403, 'Peran Anda tidak memiliki hak untuk menghapus data ini.', 'forbidden');
    await sql`delete from pm_docs where col = ${col} and doc = ${doc}`;
    return res.status(200).json({ ok: true });
  }
  const body = req.data.body;
  if (!body || !Array.isArray(body.rows) || !body.rows.every(r => r && typeof r === 'object' && Number.isInteger(r.id))) return fail(res, 400, 'Isi dokumen tidak valid.', 'bad_body');
  const json = JSON.stringify({ rows: body.rows, updatedAt: new Date().toISOString() });
  if (Buffer.byteLength(json) > MAX_BYTES) return fail(res, 413, 'Dokumen terlalu besar.', 'too_large');
  if (!allowed && !(table === 'Mesin' && can(u, 'kerusakan') && await onlyStatusChanged(doc, body.rows, u.id)))
    return fail(res, 403, 'Peran Anda tidak memiliki hak untuk mengubah data ini.', 'forbidden');
  await sql`insert into pm_docs (col, doc, body, updated_at) values (${col}, ${doc}, ${json}::jsonb, clock_timestamp())
            on conflict (col, doc) do update set body = excluded.body, updated_at = excluded.updated_at`;
  res.status(200).json({ ok: true });
});
