# CLAUDE.md — Website Preventive Maintenance CNC PT Mikron Presisi Indonesia

File ini adalah spesifikasi lengkap proyek. Claude Code: baca seluruh file ini sebelum mengubah kode.

## Aturan kerja untuk Claude Code

- Kode antarmuka ada di **satu file `index.html`** (HTML + CSS + JS). Jangan memecahnya menjadi beberapa file atau menambah build step kecuali diminta. Backend (versi 4) ada di folder `api/` (fungsi Vercel + Neon), tanpa build step.
- Semua teks antarmuka **Bahasa Indonesia**.
- Nama tabel dan atribut ERD (bagian *Model data*) **tidak boleh diganti namanya**.
- Hak akses per peran (bagian *Peran, akun, dan hak akses*) wajib dijaga di menu **dan** di logika (`can()` / `guard()`).
- Setelah setiap perubahan, jalankan uji otomatis: `python tests/acceptance.py` dan `python tests/server_test.py` (lihat README.md). Semua harus `PASS`. Jika mengubah validasi atau pesan, tambahkan uji untuk skenario black box yang terkait.
- Nama perusahaan selalu ditulis lengkap: **PT Mikron Presisi Indonesia** (jangan disingkat "MPI" di tampilan).

## Ringkasan

Website digitalisasi preventive maintenance mesin CNC, dibangun dari laporan capstone "Perancangan Sistem Digitalisasi Preventive Maintenance Mesin CNC Berbasis Website di PT Mikron Presisi Indonesia" (74 halaman).

- Versi saat ini: **versi 4** (01/12/2026) — hosting GitHub + Vercel + Neon Postgres, login di server (kata sandi di-hash). Mode artifact Claude dan mode file lokal tetap berjalan.
- Website live (Vercel, region sin1, Neon Singapura): https://mikron-preventive-maintenance.vercel.app — repo: https://github.com/franciscodanielputra-rgb/mikron-preventive-maintenance (push ke `main` = deploy otomatis).
- Versi 3 yang dipublikasikan di Claude: https://claude.ai/artifact/G4wu2YjrZyCpjakUu5jUbC
- Pengguna: 3 aktor — Tim Maintenance, Operator Mesin, Manager Produksi.
- Semua skenario black box di laporan (TM-1..29, OP-1..10, MP-1..12) lulus uji otomatis penuh di versi 2. Versi 3 diuji ulang dengan `tests/acceptance.py` (alur utama tiap peran, data kosong, sinkron, HP 360 px) dan lulus.

## Konteks proyek

Masalah: pencatatan dan monitoring preventive maintenance mesin CNC masih manual (papan tulis "Instruction Preventive", papan "Data Laporan Mesin Kerusakan", dan WhatsApp). Sepertiga sampai dua pertiga hari kerja per bulan tidak punya catatan lengkap.

**Urutan sumber kebenaran:** laporan capstone > instruksi pengguna > keputusan wajar yang dicatat. Bab V (biaya & kelayakan) diabaikan.

| Bagian laporan | Dipakai untuk |
| --- | --- |
| Bab I — latar belakang, fishbone, alternatif solusi | Konteks; setiap penyebab fishbone harus terjawab fitur |
| Bab III — Tabel 3.1, batasan/asumsi | Daftar fitur dan batasan sistem |
| Bab IV 4.1.2–4.1.4 — stakeholder, As-Is, analisis kebutuhan | Peran pengguna dan alur kerja |
| Bab IV 4.1.5 — ERD | Nama tabel, atribut, relasi (nama field di kode) |
| Bab IV — Use Case Diagram (3 aktor) | Hak akses per peran |
| Bab IV — Activity Diagram | Urutan langkah dan percabangan tiap fitur |
| Bab IV 4.1.6 — Interface lo-fi & hi-fi | Tata letak, warna, tipografi, teks label |
| Bab IV 4.3 — Black box TM-1..29, OP-1..10, MP-1..12 | Kriteria penerimaan |

**Jawaban atas fishbone:**

- **Method** (pencatatan manual): semua pencatatan pindah ke website.
- **Measurement** (oli/coolant tidak sistematis): rekap per bulan dan estimasi kebutuhan bulan depan.
- **Man** (waktu teknisi terbatas, belum terbiasa aplikasi): formulir sederhana, akun demo bisa diklik, panduan "Langkah awal".
- **Machine** (alarm tidak terintegrasi, tanpa riwayat): status kondisi + riwayat per mesin. Sistem **tidak** terhubung ke sensor/kontrol mesin (batasan laporan).
- **Environment** (mesin tersebar, jauh dari ruang maintenance): operator lapor kerusakan langsung dari HP; dashboard terpusat.

**Tidak dibuat:** fitur spare part (ada di Bab III, tetapi tidak ada di ERD, use case, maupun interface Bab IV).

## Aturan teknis

Satu file `index.html` self-contained, tanpa backend dan tanpa build step.

| Aspek | Ketentuan |
| --- | --- |
| Library Excel | SheetJS `https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js` |
| Library PDF | jsPDF `https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js` + jspdf-autotable `https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js` |
| Grafik | Digambar sendiri dengan HTML/CSS/SVG (tanpa library grafik) |
| Font | Google Fonts: Oswald 500/600/700 (judul), Inter 400–700 (isi), JetBrains Mono 400–600 (label) |
| Gambar | Tanpa gambar eksternal; ikon dan logo SVG inline |
| Penyimpanan | Pembungkus: `window.storage` → `localStorage` (try/catch) → memori. Kunci: `mpi_pm_db_v3`, `mpi_pm_session_v1`, `mpi_pm_theme_v1` |
| Penyimpanan bersama | Capability `db` artifact Claude (lihat *Sinkronisasi*) |
| Login | Disimulasikan di klien, role-based |
| Routing | Hash nama polos (`#dashboard`, `#mesin-detail`), tanpa `#/path` atau query string; ID terpilih disimpan di state memori (`ui.sel`) |
| Tema | Terang/gelap lewat variabel CSS; tombol ganti tema; default ikut sistem |
| Responsif | Nyaman di HP; diuji 360 px dan 390 px tanpa scroll horizontal; input 16 px (cegah zoom iOS) |
| Unduhan | Capability `downloads` (`claude.use('downloads').save`), cadangan `<a download>` di luar Claude |
| Cetak | Tombol "Cetak / Simpan sebagai PDF" (`window.print` + stylesheet cetak) dengan pesan jika diblokir |

**Tiga mode berjalan (dipilih otomatis saat boot):**

| Mode | Kapan | Login | Data bersama |
| --- | --- | --- | --- |
| Server (versi 4) | Dibuka lewat http(s) dan `/api/config` menjawab `{server:true}` (Vercel) | `POST /api/login` → token HMAC; kata sandi di-hash scrypt di Neon, tidak pernah dikirim ke browser | `/api/db` (modul `Api` + `HttpRemote`, bagian 1c), polling 8 detik + saat tab aktif lagi |
| Artifact Claude | `window.claude` ada | Di klien | Capability `db` |
| Lokal | File dibuka langsung / server statis | Di klien | Tidak ada (localStorage) |

**Backend `api/` (mode server):** `_lib.js` (koneksi Neon, hash, token, `CAPS` server), `config.js`, `login.js`, `me.js`, `lupa.js`, `akun.js` (khusus TM), `sandi.js` (ganti kata sandi sendiri; TM atur ulang kata sandi akun lain), `db.js`.

**Mode produksi (bawaan server, `DEMO_MODE` tidak diisi):** tanpa kotak akun demo; halaman Lupa Password berisi arahan menghubungi Tim Maintenance (TM mengatur ulang lewat Kelola Akun → "Atur ulang sandi"); akun yang masih memakai kata sandi awal (`maint123` dst.) wajib ganti kata sandi di layar `#ganti-sandi` sebelum bisa membuka menu apa pun (token bertanda `mc`, semua API data menolak `must_change`); kata sandi awal tidak boleh dipakai lagi; tautan "Ganti kata sandi" di footer untuk semua peran. Tabel Postgres: `"AkunPengguna"` (atribut ERD; `kataSandi` berisi hash) dan `pm_docs(col, doc, body jsonb, updated_at)` dengan struktur koleksi/dokumen yang sama seperti `db` artifact. Hak tulis per tabel dicek di server: Mesin=TM (Operator hanya boleh mengubah `conditionStatus` saat lapor kerusakan), PengecekanHarian/Oli/Preventive=TM, CatatKerusakanMesin=TM+OP, LihatLaporan=TM+MP. Variabel lingkungan: `DATABASE_URL` (dari integrasi Neon), `AUTH_SECRET` (≥16 karakter), `DEMO_MODE` (bawaan kosong = produksi; `1` = tampilkan akun demo dan Lupa Password mandiri seperti di laporan). Saat logout, cache data di browser dihapus. Uji lokal: `tests/dev-server.mjs` (PGlite menggantikan Neon) + `tests/server_test.py`.

**Batasan lingkungan artifact Claude:** `window.print`, `alert/confirm`, dan `<a download>` diblokir di frame artifact. Karena itu dialog konfirmasi dibuat sendiri (modal), dan unduhan memakai capability `downloads`.

**Susunan kode di `index.html` (bagian bernomor di komentar):** 0 Utilitas · 1 Penyimpanan (`Store`) · 1b Sinkronisasi (`Sync`) · 2 Model data · 3 Hak akses (`CAPS`, `NAV`) · 4 State UI (`ui`) · 5 Komponen kecil · 6 Perhitungan · 7 Layout & router (`VIEWS`, `ROUTE_CAP`, `render`) · 8 Autentikasi · 9 Dashboard/Riwayat · 10 Admin Mesin · 11 Pencatatan Harian · 12 Status & Solusi · 13 Instruksi Preventive · 14 Oli/Coolant · 15 Laporan · 16 Kelola Akun · 17 Boot.

## Peran, akun, dan hak akses

Hak akses mengikuti Use Case Diagram. Menu yang tidak dimiliki suatu peran disembunyikan, dan aksinya diblokir di logika (`can()` / `guard()`); membuka rute terlarang menampilkan halaman "Akses ditolak".

| Peran | Username / password | Halaman awal | Menu yang tampil |
| --- | --- | --- | --- |
| Tim Maintenance | `maintenance` / `maint123` | Dashboard | Dashboard, Pencatatan Harian, Status & Solusi, Laporan Mingguan, Instruksi Preventive, Admin Mesin, Kelola Akun |
| Operator Mesin | `operator` / `oper123` | Status & Solusi | Status & Solusi |
| Manager Produksi | `manager` / `mgr123` | Dashboard | Dashboard, Laporan Mingguan |

Kapabilitas di kode (`CAPS`): Tim Maintenance = `monitor, mesin, checking, kerusakan, pm, oli, laporan, akun`; Operator Mesin = `kerusakan`; Manager Produksi = `monitor, laporan`.

Akun demo tampil di halaman login sebagai kotak yang bisa diklik untuk mengisi otomatis. Nama tampilan akun awal: "Tim Maintenance", "Operator Mesin", "Manager Produksi".

**Pemetaan use case → menu:**

- Login (include Verifikasi Akun, extend Lupa Password) → halaman login + `#lupa-password` (semua peran).
- Kelola Data Mesin (tambah, ubah, lihat detail) → **Admin Mesin** (TM).
- Input Hasil Checking Harian (input, edit) → **Pencatatan Harian** (TM).
- Catat Kerusakan Mesin (input data kerusakan, input solusi) → **Status & Solusi** (TM, OP).
- Kelola Preventive Maintenance (lihat jadwal, update status) → **Instruksi Preventive** tab Jadwal & pelaksanaan (TM).
- Kelola Data Oli/Coolant (input, lihat rekap) → **Instruksi Preventive** tab Penggunaan oli / coolant (TM).
- Lihat Laporan (rekap, Excel, PDF) → **Laporan Mingguan** (TM, MP).
- Monitoring Kondisi Mesin (dashboard, riwayat) → **Dashboard** dengan tab Dashboard kondisi mesin & Riwayat maintenance (TM, MP).
- Kelola Akun (tambah, hapus) → **Kelola Akun** (TM).
- Logout → tombol Keluar → layar "Anda berhasil keluar" (semua peran).

Manager Produksi hanya melihat (read-only): kartu mesin di dashboard membuka riwayat, bukan detail/edit. Tombol "Kosongkan Semua Data" hanya muncul untuk Tim Maintenance.

## Model data

Tujuh tabel dan semua nama atribut ERD dipakai persis sebagai nama field di kode. Atribut "Perluasan" ditambahkan atas permintaan pengguna agar sesuai mockup hi-fi; atribut ERD tidak ada yang diubah atau dihapus. Semua relasi 1:N dengan sisi "satu" di AkunPengguna atau Mesin; LihatLaporan tidak terhubung ke Mesin.

| Tabel (ERD) | Atribut ERD | Perluasan (dari hi-fi) |
| --- | --- | --- |
| `AkunPengguna` | `id`, `username`, `kataSandi`, `peran` | `nama` |
| `Mesin` | `id`, `machineName` (= Nomor mesin), `conditionStatus`, `created_by_user_id`, `updated_by_user_id` | `machineModel` (= Nama mesin), `serialNumber` |
| `PengecekanHarian` | `id`, `machine_id`, `checkDate`, `slidewayOilLevel`, `coolantLevel`, `recorded_by_user_id` | `note`, `photoName`, `photoSize` |
| `KelolaDataOliCoolant` | `id`, `machine_id`, `usageDate`, `fluidType`, `amount`, `recorded_by_user_id` | `note` |
| `CatatKerusakanMesin` | `id`, `machine_id`, `reportDate`, `damageInfo`, `solution`, `recorded_by_user_id` | `status`, `photoName`, `photoSize` |
| `KelolaPreventiveMaintenance` | `id`, `machine_id`, `scheduledDate`, `instruction`, `executionStatus`, `updated_by_user_id` | `frequency`, `assignee`, `executionDate`, `executionNote`, `checklist` |
| `LihatLaporan` | `id`, `format`, `generatedAt`, `generated_by_user_id` | — |

**Nilai tetap (enum):**

- `peran`: Tim Maintenance, Operator Mesin, Manager Produksi.
- `conditionStatus`: Aktif, Bermasalah, Dalam Perbaikan, Tidak Aktif.
- `CatatKerusakanMesin.status`: Bermasalah, Dalam Perbaikan, Selesai diperbaiki. Saat log disimpan, status mesin ikut berubah (Selesai diperbaiki → Aktif).
- `executionStatus`: Terjadwal, Belum dilaksanakan, Selesai.
- `frequency`: Harian, Mingguan, Bulanan.
- `fluidType`: Oli slideway, Coolant.
- `LihatLaporan.format`: PDF, Excel.

**Aturan format dan turunan:**

- Tanggal disimpan `YYYY-MM-DD`; `generatedAt` disimpan sebagai waktu ISO; tampilan `dd/mm/yyyy`.
- `slidewayOilLevel` dan `coolantLevel` = volume top up dalam liter (bilangan bulat ≥ 0), mengikuti label hi-fi "(L)".
- `instruction` = `"Judul: tugas 1; tugas 2; ..."`; checklist diturunkan dari bagian setelah titik dua, `checklist` menyimpan status centang per tugas (array boolean).
- Foto bukti: hanya nama dan ukuran file yang disimpan, bukan isi gambarnya.
- Kode jadwal: `PM-<ddmmyy jadwal>-<angka di nomor mesin>`, contoh `PM-131026-18`.
- "Terlambat" (turunan, tidak disimpan) = `scheduledDate` < hari ini dan status bukan Selesai.
- Rekap oli/coolant = input penggunaan + top up saat checking ("Data bersama · Checking harian"), tidak dihitung ganda.
- Estimasi bulan depan = rata-rata pemakaian maksimal 3 bulan penuh terakhir yang ada datanya, dibulatkan ke atas.
- Kepatuhan checking 30 hari = (pasangan mesin–hari yang dicek) ÷ (mesin aktif × 30); mesin Tidak Aktif tidak dihitung.
- ID record baru = `max(id) + 1` per tabel.

**Data awal (versi 3):** semua tabel kosong kecuali 3 akun di atas (fungsi `emptyData()`).

## Spesifikasi halaman

Setiap halaman punya breadcrumb monospace, judul besar huruf kapital, lalu kartu. Pesan sukses = alert hijau bergaris kiri; pesan gagal = alert merah, kolom bermasalah diberi garis merah, isian lain tetap dipertahankan, dan tombol berubah menjadi "Simpan kembali".

| Rute | Judul halaman | Isi dan alur | Validasi dan pesan |
| --- | --- | --- | --- |
| `#login` | — | Kartu login (logo, Username, Password, tombol Login, link Lupa Password?), kotak akun demo, tombol mode gelap | Kosong: "Username dan password wajib diisi." Salah/tidak terdaftar: "Login gagal. Username atau password salah. Coba lagi.", tombol jadi "Login kembali", fokus kembali ke kolom input |
| `#lupa-password` | Lupa Password | Langkah 1 verifikasi username; langkah 2 kata sandi baru + ulangi | "Username tidak terdaftar.", minimal 6 karakter, konfirmasi harus sama; sukses: "Kata sandi berhasil diperbarui" |
| `#keluar` | — | "Anda berhasil keluar" + tombol Kembali ke Login | — |
| `#dashboard` | Dashboard kondisi mesin | KPI (total mesin, mesin bermasalah, kepatuhan checking 30 hari, PM terlambat); Pengingat hari ini (mesin belum dicek, PM terlambat/jatuh tempo ≤ 3 hari); Oli & coolant + estimasi; heatmap kepatuhan 30 hari; kartu kondisi seluruh mesin | Data kosong: kartu "Belum ada data mesin" + "Langkah awal" 5 langkah |
| `#riwayat` | Riwayat maintenance mesin | Filter mesin, jenis catatan, periode; tabel gabungan checking, kerusakan, preventive, oli/coolant | — |
| `#mesin` | Kelola daftar mesin | Tabel Nomor mesin, Nama mesin, Nomor seri, Status, Aksi (Detail · Edit); tombol + Tambah mesin | Sukses: "Data mesin berhasil disimpan", baris disorot, tombol "Lihat detail MC …" |
| `#mesin-tambah`, `#mesin-edit` | Tambah mesin / Edit mesin / Validasi data mesin | Nomor mesin*, Nama mesin (opsional), Nomor seri (opsional), Status*; tabel Referensi mesin terpilih | "Data mesin belum valid"; "Nomor mesin wajib diisi."; "Nomor mesin sudah digunakan mesin lain."; edit gagal → data lama tidak berubah |
| `#mesin-detail` | Detail mesin | "MC 14 — HAAS EC400", nomor seri, badge status, field read-only, Edit mesin / Kembali ke daftar / Lihat riwayat | — |
| `#checking` | Pencatatan harian | Daftar "Pilih mesin" (hijau = sudah dicek hari ini, merah = belum); form Mesin*, Tanggal*, Oli slideway (L)*, Coolant (L)*, Foto bukti, Catatan; tabel Semua pencatatan + Edit | "Checking belum tersimpan"; wajib diisi; "tidak boleh negatif. Masukkan angka 0 atau lebih."; tanggal tidak boleh di masa depan; duplikat mesin+tanggal ditolak. Sukses: "Checking berhasil disimpan" / "Checking berhasil diperbarui" + Ringkasan checking |
| `#kerusakan` | Status & solusi mesin | Daftar Pilih mesin (titik warna status, nama mesin di bawahnya); form Status, Tanggal pelaporan*, Deskripsi masalah*, Solusi penanganan*, Foto bukti (opsional); tabel riwayat | "Data belum lengkap" bila deskripsi, solusi, atau tanggal kosong. Sukses: "Log kerusakan berhasil disimpan", tombol Tambah log baru / Kembali ke daftar mesin |
| `#preventive` | Jadwal preventive maintenance | Tab Jadwal & pelaksanaan / Instruksi preventive / Penggunaan oli / coolant; filter Periode, Mesin, Status; tabel Tanggal, Mesin, Frekuensi, Petugas, Status, Aksi; terlambat di atas; tombol + Tambah jadwal | — |
| `#preventive-tambah` | Tambah jadwal preventive | Mesin*, Tanggal jadwal pertama*, Frekuensi*, Jumlah jadwal (1–12)*, Judul instruksi*, Petugas, Checklist tugas* (satu per baris) | "Data belum lengkap". Sukses: "Jadwal preventive berhasil disimpan" |
| `#preventive-detail` | Detail jadwal preventive / Status pelaksanaan diperbarui | Kartu mesin (kode PM, nomor seri, jadwal, frekuensi, penanggung jawab), instruksi + checklist; setelah update: Ringkasan pelaksanaan | Sukses: "Status berhasil diperbarui" |
| `#preventive-edit` | Edit pelaksanaan preventive | Tanggal pelaksanaan*, Petugas, Status pelaksanaan*, Checklist tugas*, Catatan pelaksanaan; tombol Update status pelaksanaan | "Data pelaksanaan belum lengkap" (pesan diawali "Data belum lengkap —"); status wajib; tanggal wajib bila Selesai; "Selesaikan semua tugas sebelum memilih status Selesai." |
| `#instruksi` | Instruksi preventive | Instruksi aktif per mesin (pengganti papan tulis) | — |
| `#oli` | Data penggunaan oli dan coolant | Filter Periode, Mesin, Jenis + Input penggunaan / Terapkan filter; Riwayat penggunaan (Sumber / catatan); kartu Rekap & estimasi + grafik 6 bulan | Sukses: "Penggunaan berhasil disimpan" |
| `#oli-input` | Data penggunaan oli dan coolant | Mesin*, Tanggal penggunaan*, Jenis oli / coolant*, Volume (L)*, Catatan | Kosong atau bukan angka (mis. "dua") → "Data belum lengkap"; ≤ 0 → "Data penggunaan belum valid", "Volume harus lebih dari 0 liter." |
| `#laporan` | Laporan mingguan / Laporan 30 hari / Laporan bulanan | Periode (7 hari, 30 hari, bulan berjalan, bulan lalu); rekap tampil otomatis tanpa file; Generate file Excel / Generate file PDF / Cetak; kartu file + Unduh file → Unduh ulang; Kembali ke laporan / Generate ulang; riwayat pembuatan laporan | "File laporan siap diunduh", "Laporan berhasil diunduh", "Unduhan diblokir" + saran cetak |
| `#akun` | Kelola akun | Form Nama*, Username*, Kata sandi*, Peran*; daftar akun + Hapus (dengan dialog konfirmasi) | Username 3–30 karakter huruf kecil/angka/titik/garis bawah, unik; sandi ≥ 6; tidak bisa hapus akun sendiri atau akun Tim Maintenance terakhir |

Semua halaman bermesin menampilkan kartu "Belum ada data mesin" bila tabel Mesin kosong. Footer: keterangan bahwa sistem tidak terhubung ke sensor/kontrol mesin CNC, status penyimpanan, dan tombol "Kosongkan Semua Data" (khusus TM, dengan konfirmasi; akun tetap disimpan).

## Tampilan dan logo

Tampilan mengikuti hi-fi laporan: pita hazard hitam-kuning di atas, header putih dengan logo + "PT Mikron Presisi Indonesia / Preventive Maintenance", menu dua baris dengan menu aktif berlatar merah, dan tombol Keluar di kanan.

| Token | Terang | Gelap |
| --- | --- | --- |
| Merah utama `--red` | `#c91828` | `#e8414f` |
| Latar `--bg` | `#f5f5f4` | `#121110` |
| Kartu `--surface` | `#ffffff` | `#1c1a19` |
| Isian `--surface-2` | `#f4f4f3` | `#262321` |
| Garis `--line` | `#e7e5e4` | `#34302d` |
| Teks `--ink` | `#1c1917` | `#f5f5f4` |
| Teks redup `--muted` | `#78716c` | `#a8a29e` |
| Hijau (sukses/aktif) `--green` | `#2f7d4f` | `#5cc08a` |
| Kuning (perbaikan/peringatan) `--amber` | `#a86a12` | `#e3a64a` |
| Pita hazard `--stripe-a` / `--stripe-b` | `#1c1917` / `#f2b230` | `#0d0c0b` / `#d99a1e` |
| Latar login `--login-bg` | `#e7e5e4` | `#0d0c0b` |
| Bagian hitam logo `--logo-ink` | `#231F20` | `#f5f5f4` |

**Tipografi:** judul halaman dan kartu Oswald 700 huruf kapital; isi Inter 15 px; label kolom, breadcrumb, dan kepala tabel JetBrains Mono kecil huruf kapital.

**Komponen:** kartu putih radius 4 px; tombol utama merah huruf kapital; tombol sekunder putih bergaris; badge status dengan titik warna; alert bergaris kiri 3 px; daftar "Pilih mesin" di kiri (menjadi geser horizontal di HP); tab merah; kartu file PDF/XLSX; login berupa kartu putih dengan titik di 4 sudut dan tombol merah penuh. Di HP: header satu baris, menu lewat tombol ☰, tabel berubah jadi daftar bertumpuk.

**Logo:** SVG vektor yang digambar ulang dari foto logo perusahaan (huruf MP; merah `#C8102E`, kaki M hitam `#231F20`). Di website, warna hitam memakai `var(--logo-ink)` agar putih di mode gelap.

```svg
<svg viewBox="12 26 426 248" xmlns="http://www.w3.org/2000/svg">
  <g fill="#C8102E">
    <path d="M249 31 L339 31 L307 61 L245 61 Q236 61 238 52 L241 40 Q243 31 249 31 Z"/>
    <path d="M101 93 L147 85 C141 122 140 162 159 203 L205 143 L214 89 Q216 79 226 79 L291 77 L272 170 L204 199 L206 167 L167 215 Q160 223 153 214 L99 143 Z"/>
    <path fill-rule="evenodd" d="M303 78 L407 77 Q431 77 432 100 Q433 124 418 148 Q411 160 398 160 L280 162 Z M321 109 L392 109 Q400 109 399 118 Q398 137 384 137 L312 137 Z"/>
  </g>
  <g fill="#231F20">
    <path d="M89 141 L98 151 L56 255 Q53 261 46 259 L19 249 Q15 247 18 243 Z"/>
    <path d="M103 178 L156 229 Q141 249 125 260 Q117 264 115 255 Z"/>
    <path d="M201 216 L262 191 L271 222 L211 265 Q205 269 204 262 Z"/>
  </g>
</svg>
```

## Sinkronisasi dan laporan

Data tersinkron antar perangkat lewat penyimpanan bersama artifact Claude (capability `db`); di luar Claude, website otomatis memakai penyimpanan lokal browser.

**Sinkronisasi (`db`, modul `Sync`):**

- Deklarasi capability artifact: `{"downloads": {}, "db": {"rules": [{"path": "", "read": "interact", "write": "interact"}]}}` — hanya Contributor ke atas yang bisa membaca/menulis data.
- Satu koleksi per tabel: `pm_<NamaTabel>`. Baris dikelompokkan per bulan menurut tanggal utama (`checkDate`, `usageDate`, `reportDate`, `scheduledDate`, `generatedAt`) ke dokumen `YYYY-MM`; tabel tanpa tanggal ke dokumen `all`. Isi dokumen: `{ rows: [...], updatedAt }` (batas 256 KB per dokumen).
- Saat dibuka: tampil dulu dari cache lokal, lalu memuat data bersama; jika data bersama kosong, data lokal diunggah.
- Perubahan dari perangkat lain masuk lewat `onSnapshot` dan tampil otomatis, ditunda selama pengguna sedang mengetik (`softRender`).
- Hanya dokumen yang berubah yang ditulis, satu tulisan per dokumen pada satu waktu.
- Status di footer: "Tersinkron di semua perangkat" / "Hanya baca" / "Data tersimpan di perangkat ini".
- Sesi login dan pilihan tema tetap per perangkat.

**Laporan dan ekspor:**

- Isi rekap: KPI periode, Ringkasan per mesin (Mesin, Coolant, Slideway, Tanggal top up, Sumber data, Status, Hari dicek, Kepatuhan, Kerusakan, PM selesai/total), Mesin bermasalah, Preventive maintenance pada periode, Log kerusakan pada periode.
- Excel (`.xlsx`, 6 sheet): Ringkasan, Mesin Bermasalah, Kerusakan, Checking Harian, Oli-Coolant, Preventive.
- PDF (A4 landscape, jsPDF + autotable): judul "PT MIKRON PRESISI INDONESIA — LAPORAN …", periode, total, lalu tabel per bagian, nomor halaman di kaki.
- Nama file: `Laporan_Mikron_Presisi_Indonesia_<dd-Bln>_<dd-Bln>_<yyyy>.xlsx/.pdf`.
- Setiap generate dicatat ke tabel `LihatLaporan`.
- Unduh lewat capability `downloads`; jika ditolak/diblokir, muncul pesan dan saran "Cetak / Simpan sebagai PDF".

## Keputusan, penyimpangan, dan riwayat versi

Semua penyimpangan dari laporan di bawah ini diputuskan bersama pengguna.

**Ketidakkonsistenan di laporan dan yang diikuti:**

- Label menu: hi-fi ("Pencatatan Harian", "Status & Solusi", "Admin Mesin", "Laporan Mingguan", "Instruksi Preventive") berbeda dari nama menu di skenario black box ("Kelola Data Mesin", "Checking Harian", "Data Kerusakan Mesin"). Versi akhir memakai label hi-fi; fungsinya sama.
- Menu "Top Issue" dan "Spare Part" di hi-fi tidak dibuat karena tidak ada di use case dan ERD.
- Mockup Operator dan Manager menampilkan menu lengkap; versi akhir mengikuti use case (menu dibatasi per peran).
- Field mockup yang tidak ada di ERD ditambahkan sebagai perluasan (lihat *Model data*).
- Judul hi-fi "Laporan Mingguan" vs Bab III "penggunaan 1 bulan": disediakan pilihan periode mingguan, 30 hari, bulan berjalan, bulan lalu.
- Skenario TM-23 dan TM-27 meminta pesan "data belum lengkap", sedangkan hi-fi memakai "Data pelaksanaan belum lengkap" / "Data penggunaan belum valid". Keduanya dipenuhi.

**Tambahan di luar laporan:**

- Tombol "Tambah jadwal" preventive (jadwal berulang 1–12 kali). Dibutuhkan karena data dikosongkan; use case hanya punya "lihat jadwal" dan "update status".
- Layar tanpa mockup: Dashboard, Riwayat Maintenance, Kelola Akun, Lupa Password 2 langkah, Instruksi preventive, Akses ditolak, dialog konfirmasi.
- Pengingat PM dan mesin belum dicek, estimasi oli/coolant bulan depan, heatmap kepatuhan 30 hari.

**Riwayat versi:**

| Tanggal | Versi | Perubahan |
| --- | --- | --- |
| 01/12/2026 | 4.1 | Website live memakai mode produksi (atas permintaan pengguna: tanpa demo): akun demo disembunyikan, wajib ganti kata sandi awal, ganti kata sandi sendiri, TM atur ulang kata sandi, Lupa Password → hubungi TM |
| 01/12/2026 | 4 | Hosting GitHub + Vercel + Neon: backend `api/`, login & hak akses dicek di server, kata sandi di-hash, token sesi batal saat kata sandi diganti, `DEMO_MODE`, uji `tests/server_test.py` |
| 27/11/2026 | 3 | Nama "PT Mikron Presisi Indonesia" (tanpa singkatan MPI), semua data dikosongkan kecuali akun, logo vektor baru dari foto, akses HP (header ringkas, menu ☰), sinkron antar perangkat (`db`), tombol Tambah jadwal, tombol Kosongkan Semua Data (TM) |
| 26/11/2026 | 2 | Disesuaikan dengan hi-fi: label menu & judul, field mockup, nama mesin "MC 14 — HAAS EC400" (MC 14–MC 23), status mesin "Aktif", status PM "Belum dilaksanakan" |
| 26/11/2026 | 1 | Versi awal: semua fitur use case, data contoh CNC-01–10, label menu dari skenario black box, capability `downloads` |

**Catatan keamanan:** di mode artifact dan lokal, password akun disimpan tanpa enkripsi — cukup untuk demo. Di mode server password di-hash dan dicek di server. Kata sandi awal tertulis di repo publik, jadi siapa pun yang lebih dulu login dengan kata sandi awal bisa menggantinya — segera login dan ganti kata sandi ketiga akun awal setelah deploy. Belum ada pembatasan jumlah percobaan login. `DEMO_MODE=1` membuat siapa pun bisa masuk (akun demo + Lupa Password dengan username saja).

## Kriteria penerimaan

Semua 51 skenario black box dari Bab IV 4.3 adalah kriteria penerimaan. Semuanya lulus uji otomatis penuh di versi 2 (dengan data contoh). `tests/acceptance.py` menguji ulang alur utamanya di versi 3 (data kosong).

| Skenario | Yang harus terjadi |
| --- | --- |
| TM-1, OP-1, MP-1 | Login benar → masuk sesuai peran |
| TM-2/3/4, OP-2/3/4, MP-2/3/4 | Password salah, username tidak terdaftar, atau kolom kosong → notifikasi error, kembali ke kolom input |
| TM-5, OP-5, MP-5 | Lupa Password → proses pemulihan kata sandi |
| TM-6..11 | Daftar mesin; tambah lengkap → tersimpan; kolom wajib kosong → error; detail mesin; edit → diperbarui; edit kosong → error, data lama tetap |
| TM-12..15 | Daftar mesin di checking; input lengkap → tersimpan; kolom wajib kosong → error; edit → diperbarui |
| TM-16..19, OP-6..9 | Daftar mesin; kerusakan + solusi → tersimpan; tanpa solusi atau tanpa info kerusakan → "data belum lengkap" |
| TM-20..23 | Jadwal PM tampil; detail jadwal; update valid → berhasil; kolom wajib kosong → "data belum lengkap" |
| TM-24..27 | Data & rekap oli/coolant; form input; jumlah "2" → tersimpan; kosong atau "dua" → "data belum lengkap" |
| TM-28/29, MP-6..9 | Rekap laporan tampil; Generate Excel/PDF → Unduh File berhasil; tanpa generate → tidak ada file |
| MP-10/11 | Monitoring → dashboard kondisi mesin dan riwayat maintenance |
| OP-10, MP-12 | Logout → keluar dari sistem |

Tambahan yang juga diuji: menu dan rute terlarang diblokir per peran, semua halaman berjalan tanpa error saat data kosong, sinkron antar perangkat, dan tidak ada scroll horizontal di layar 360 px.

## Catatan jika dibangun ulang atau di-hosting di luar Claude

1. `index.html` di folder ini adalah versi 3; file ini adalah spesifikasinya.
2. Capability `db` dan `downloads` hanya ada di artifact Claude. Di hosting lain (GitHub Pages, Netlify), website otomatis memakai `localStorage`, jadi data **tidak** tersinkron antar perangkat.
3. Untuk sinkron di luar Claude, ganti modul `Sync` (bagian "1b" di kode) dengan backend seperti Firebase Firestore atau Supabase. Struktur koleksi `pm_<Tabel>` / dokumen `YYYY-MM` bisa dipakai apa adanya.
4. Untuk penggunaan nyata, tambahkan: hash password dan login di server, ID record dari server (saat ini `max(id)+1`, bisa bentrok bila dua perangkat menyimpan bersamaan), dan penyimpanan file foto bukti.
5. Di hosting biasa, unduhan memakai `<a download>` dan tombol Cetak memakai `window.print()`; keduanya sudah ada sebagai cadangan di kode.
6. Jalankan ulang `python tests/acceptance.py` setelah perubahan apa pun.
