# Website Preventive Maintenance CNC — PT Mikron Presisi Indonesia

Website pencatatan dan monitoring preventive maintenance mesin CNC (proyek capstone). Antarmuka satu file `index.html`; backend fungsi Vercel di `api/` dengan database Neon Postgres. Tanpa build step.

Spesifikasi lengkap ada di **`CLAUDE.md`**.

## Isi folder

| File | Fungsi |
| --- | --- |
| `index.html` | Website lengkap (versi 4) |
| `api/` | Backend Vercel: login, akun, lupa password, data bersama (Neon) |
| `CLAUDE.md` | Spesifikasi, keputusan desain, kriteria penerimaan |
| `tests/acceptance.py` | Uji otomatis mode lokal/artifact (Playwright) |
| `tests/server_test.py` | Uji otomatis mode server (API + 2 perangkat), memakai `tests/dev-server.mjs` |

## Akun awal

| Peran | Username | Password |
| --- | --- | --- |
| Tim Maintenance | maintenance | maint123 |
| Operator Mesin | operator | oper123 |
| Manager Produksi | manager | mgr123 |

Di mode server, akun awal dibuat otomatis di database saat pertama kali dipakai (password di-hash). Karena kata sandi awal tertulis di sini, **setiap akun awal wajib mengganti kata sandinya saat login pertama**, dan kata sandi awal tidak bisa dipakai lagi. Lakukan segera setelah deploy.

Lupa kata sandi: hubungi Tim Maintenance, yang dapat mengatur ulang kata sandi lewat **Kelola Akun → Atur ulang sandi**. Setiap pengguna dapat mengganti kata sandinya lewat tautan **Ganti kata sandi** di bagian bawah halaman.

## Deploy (GitHub + Vercel + Neon)

1. Import repo ini di Vercel (Framework preset: **Other**, tanpa build command).
2. Di proyek Vercel → **Storage** → tambahkan database **Neon** (mengisi `DATABASE_URL` otomatis).
3. Tambahkan environment variable `AUTH_SECRET` (string acak minimal 32 karakter).
4. Opsional: `DEMO_MODE=1` untuk mode demo (akun demo di halaman login dan Lupa Password mandiri seperti di laporan). Tanpa variabel ini, website berjalan dalam mode produksi.
5. Deploy ulang. Tabel database dibuat otomatis pada permintaan pertama.

Setiap push ke branch `main` akan di-deploy ulang otomatis oleh Vercel.

## Menjalankan lokal

Tanpa server (data hanya di browser): buka `index.html` langsung, atau `python -m http.server 8000`.

Dengan server tiruan (Postgres di memori, tanpa Neon):

```bash
npm install
node tests/dev-server.mjs 3999   # buka http://localhost:3999
```

## Menjalankan uji otomatis

```bash
pip install playwright
python -m playwright install chromium
npm install
python tests/acceptance.py
python tests/server_test.py
```

Hasil akhir keduanya harus `HASIL: SEMUA LULUS`.

## Penting

- Bila `DEMO_MODE=1`, akun demo tampil di halaman login dan Lupa Password cukup memakai username — cocok untuk demo/penilaian, bukan untuk data sungguhan.
- ID data baru masih `max(id)+1` di browser; bila dua perangkat menyimpan data di tabel yang sama pada detik yang sama, salah satunya bisa tertimpa.
- Foto bukti hanya disimpan nama dan ukurannya.
