# Uji mode server (Vercel + Neon) secara lokal — jalankan: python tests/server_test.py
# Memerlukan Node.js + `npm install` (server uji memakai PGlite sebagai pengganti Neon).
import os, pathlib, subprocess, sys, time, json, urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(os.environ.get('TEST_PORT', '3999'))
U = f'http://localhost:{PORT}/'
fails, errs = [], []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

def http(method, path, body=None, token=None, base=None):
    req = urllib.request.Request((base or U) + 'api/' + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', **({'authorization': 'Bearer ' + token} if token else {})})
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')

# Server 1: DEMO_MODE=1 (akun demo + Lupa Password mandiri). Server 2: mode produksi (bawaan, tanpa demo).
U2 = f'http://localhost:{PORT + 1}/'
srv = subprocess.Popen(['node', str(ROOT / 'tests' / 'dev-server.mjs'), str(PORT)], cwd=ROOT, env={**os.environ, 'DEMO_MODE': '1'}, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
srv2 = subprocess.Popen(['node', str(ROOT / 'tests' / 'dev-server.mjs'), str(PORT + 1)], cwd=ROOT, env={k: v for k, v in os.environ.items() if k != 'DEMO_MODE'}, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
    for base in (U, U2):
        for _ in range(100):
            try: urllib.request.urlopen(base + 'api/config'); break
            except Exception: time.sleep(0.2)

    # ---------- API langsung ----------
    s, j = http('GET', 'config'); ok(s == 200 and j.get('server') is True, 'api/config menandai mode server')
    s, j = http('GET', 'db'); ok(s == 401, 'api/db tanpa login ditolak (401)')
    s, j = http('POST', 'login', {'username': 'maintenance', 'password': 'salah'}); ok(s == 401, 'login password salah ditolak')
    s, j = http('POST', 'login', {'username': 'maintenance', 'password': 'maint123'}); tm = j.get('token')
    ok(s == 200 and tm and 'kataSandi' not in json.dumps(j), 'login benar dapat token, tanpa kata sandi di respons')
    s, j = http('GET', 'db', token=tm + 'x'); ok(s == 401, 'token palsu ditolak')
    s, j = http('POST', 'login', {'username': 'operator', 'password': 'oper123'}); op = j['token']
    s, j = http('POST', 'login', {'username': 'manager', 'password': 'mgr123'}); mp = j['token']
    mesin = {'col': 'pm_Mesin', 'doc': 'all', 'body': {'rows': [{'id': 1, 'machineName': 'MC 90', 'machineModel': 'X', 'serialNumber': '1', 'conditionStatus': 'Aktif', 'created_by_user_id': 1, 'updated_by_user_id': 1}]}}
    s, _ = http('PUT', 'db', mesin, op); ok(s == 403, 'operator tidak boleh menambah mesin (403)')
    s, _ = http('PUT', 'db', mesin, mp); ok(s == 403, 'manager tidak boleh menulis data (403)')
    s, _ = http('PUT', 'db', mesin, tm); ok(s == 200, 'tim maintenance boleh menambah mesin')
    st = json.loads(json.dumps(mesin)); st['body']['rows'][0]['conditionStatus'] = 'Bermasalah'; st['body']['rows'][0]['updated_by_user_id'] = 2
    s, _ = http('PUT', 'db', st, op); ok(s == 200, 'operator boleh mengubah status mesin saat lapor kerusakan')
    st['body']['rows'][0]['machineName'] = 'MC 99'; s, _ = http('PUT', 'db', st, op); ok(s == 403, 'operator tidak boleh mengubah nomor mesin')
    s, _ = http('PUT', 'db', {'col': 'pm_PengecekanHarian', 'doc': '2026-12', 'body': {'rows': [{'id': 1}]}}, op); ok(s == 403, 'operator tidak boleh menulis checking harian')
    s, _ = http('PUT', 'db', {'col': 'pm_AkunPengguna', 'doc': 'all', 'body': {'rows': [{'id': 9}]}}, tm); ok(s == 400, 'tabel akun tidak bisa ditulis lewat api/db')
    s, _ = http('POST', 'akun', {'nama': 'X', 'username': 'xx1', 'kataSandi': '123456', 'peran': 'Tim Maintenance'}, op); ok(s == 403, 'operator tidak boleh menambah akun')
    s, _ = http('DELETE', 'db', {'col': 'pm_Mesin', 'doc': 'all'}, tm); ok(s == 200, 'hapus dokumen (persiapan uji UI)')

    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}))
        lap = b.new_context(viewport={'width': 1280, 'height': 900})
        hp = b.new_context(viewport={'width': 390, 'height': 800})
        A, H = lap.new_page(), hp.new_page()
        for pg in (A, H):
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: m.type == 'error' and 'Failed to load resource' not in m.text and errs.append(m.text))
        txt = lambda pg: pg.inner_text('body').lower()
        def login(pg, u, pw):
            pg.goto(U + '#login'); pg.wait_for_selector('#lu'); pg.fill('#lu', u); pg.fill('#lp', pw); pg.click('#loginForm button[type=submit]'); pg.wait_for_timeout(600)

        A.goto(U); A.wait_for_selector('#loginForm'); t = txt(A)
        ok('server terhubung' in t and 'akun demo' in t, 'halaman login mode server + akun demo')
        login(A, 'maintenance', 'salah'); ok('login gagal' in txt(A), 'TM-2 password salah → pesan error')
        login(A, 'tidakada', 'apaaja'); ok('login gagal' in txt(A), 'TM-3 username tidak terdaftar → pesan error')
        A.goto(U + '#login'); A.click('#loginForm button[type=submit]'); A.wait_for_timeout(200); ok('wajib diisi' in txt(A), 'TM-4 kolom kosong → pesan error')
        login(A, 'maintenance', 'maint123'); A.wait_for_timeout(500); t = txt(A)
        ok('belum ada data mesin' in t and 'tersinkron di semua perangkat' in t, 'TM-1 login → dashboard, status tersinkron')
        cache = A.evaluate("localStorage.getItem('mpi_pm_db_v3')") or ''
        ok('kataSandi' not in cache and 'maint123' not in cache, 'tidak ada kata sandi tersimpan di browser')
        A.goto(U + '#mesin-tambah'); A.wait_for_timeout(150)
        A.fill('[name=machineName]', 'MC 14'); A.fill('[name=machineModel]', 'HAAS EC400'); A.fill('[name=serialNumber]', '2053487'); A.click('#mForm button[type=submit]'); A.wait_for_timeout(800)
        ok('berhasil disimpan' in txt(A), 'tambah mesin lewat UI')
        s, j = http('GET', 'db', token=tm); ok(any(d['col'] == 'pm_Mesin' and d['body']['rows'][0]['machineName'] == 'MC 14' for d in j.get('docs', [])), 'mesin tersimpan di database server')

        # HP: operator lapor kerusakan
        login(H, 'operator', 'oper123'); H.wait_for_timeout(800)
        ok('mc 14' in txt(H), 'OP-1 operator di HP melihat mesin dari laptop')
        H.select_option('[name=status]', 'Bermasalah'); H.fill('[name=damageInfo]', 'Spindle bunyi'); H.fill('[name=solution]', 'Cek bearing'); H.click('#kForm button[type=submit]'); H.wait_for_timeout(800)
        ok('log kerusakan berhasil disimpan' in txt(H), 'OP-6 operator simpan log kerusakan')
        A.goto(U + '#mesin'); A.wait_for_timeout(200)
        A.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); A.wait_for_timeout(1200)
        ok('bermasalah' in txt(A), 'status Bermasalah dari HP muncul di laptop')
        H.goto(U + '#akun'); H.wait_for_timeout(200); ok('akses ditolak' in txt(H), 'operator membuka Kelola Akun → akses ditolak')

        # Kelola akun
        A.goto(U + '#akun'); A.wait_for_timeout(200)
        A.fill('[name=nama]', 'Rama'); A.fill('[name=username]', 'rama'); A.fill('[name=kataSandi]', 'rahasia1'); A.select_option('[name=peran]', 'Manager Produksi'); A.click('#aForm button[type=submit]'); A.wait_for_timeout(700)
        ok('akun berhasil ditambahkan' in txt(A), 'tambah akun lewat server')
        A.fill('[name=nama]', 'Rama 2'); A.fill('[name=username]', 'rama'); A.fill('[name=kataSandi]', 'rahasia1'); A.select_option('[name=peran]', 'Manager Produksi'); A.click('#aForm button[type=submit]'); A.wait_for_timeout(700)
        ok('username sudah terdaftar' in txt(A), 'username ganda ditolak')
        H.click('#logoutBtn'); H.wait_for_timeout(300)
        ok(H.evaluate("localStorage.getItem('mpi_pm_db_v3')") is None, 'logout menghapus data di perangkat')
        login(H, 'rama', 'rahasia1'); ok(H.url.endswith('#dashboard') and 'login gagal' not in txt(H) and H.query_selector('a[href="#akun"]') is None, 'login akun baru (manager)')
        A.goto(U + '#akun'); A.wait_for_timeout(300)
        rid = A.evaluate("[...document.querySelectorAll('[data-del]')].find(b=>b.closest('tr').innerText.includes('rama')).dataset.del")
        A.click(f'[data-del="{rid}"]'); A.click('#mdl-ok'); A.wait_for_timeout(700)
        ok('akun berhasil dihapus' in txt(A), 'hapus akun lewat server')
        H.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); H.wait_for_timeout(1200)
        ok(H.url.endswith('#login') and 'login' in txt(H), 'akun dihapus → sesi di HP berakhir')

        # Lupa password
        H.goto(U + '#lupa-password'); H.wait_for_selector('#fu'); H.fill('#fu', 'tidakada'); H.click('#lupaForm button[type=submit]'); H.wait_for_timeout(500)
        ok('username tidak terdaftar' in txt(H), 'lupa password: username tidak terdaftar')
        H.fill('#fu', 'operator'); H.click('#lupaForm button[type=submit]'); H.wait_for_timeout(500)
        H.fill('#fp1', 'baru123'); H.fill('#fp2', 'baru123'); H.click('#lupaForm button[type=submit]'); H.wait_for_timeout(500)
        ok('kata sandi berhasil diperbarui' in txt(H), 'TM-5/OP-5 lupa password berhasil')
        s, _ = http('GET', 'db', token=op); ok(s == 401, 'token lama tidak berlaku setelah kata sandi diganti')
        s, _ = http('POST', 'login', {'username': 'operator', 'password': 'oper123'}); ok(s == 401, 'kata sandi lama tidak bisa dipakai')
        login(H, 'operator', 'baru123'); ok('status' in txt(H) and 'mc 14' in txt(H), 'login dengan kata sandi baru')

        # Muat ulang tetap login; kosongkan data
        A.reload(); A.wait_for_timeout(1200); ok('keluar' in txt(A) and 'tersinkron' in txt(A), 'muat ulang → tetap login (token)')
        A.click('#resetBtn'); A.click('#mdl-ok'); A.wait_for_timeout(1000)
        s, j = http('GET', 'db', token=tm); ok(s == 200 and not j['docs'] and len(j['users']) == 3, 'kosongkan semua data di server (akun tetap)')
        A.set_viewport_size({'width': 360, 'height': 780})
        for r in ['dashboard', 'mesin-tambah', 'akun']:
            A.goto(U + '#' + r); A.wait_for_timeout(150); ok(A.evaluate('document.documentElement.scrollWidth') <= 361, f'mobile 360px {r}')

        # ================= Mode produksi (tanpa DEMO_MODE) =================
        print('--- mode produksi ---')
        s, j = http('GET', 'config', base=U2); ok(s == 200 and j.get('demo') is False, 'produksi: demo nonaktif secara bawaan')
        s, j = http('POST', 'lupa', {'username': 'operator'}, base=U2); ok(s == 403, 'produksi: lupa password mandiri dimatikan di server')
        s, j = http('POST', 'login', {'username': 'maintenance', 'password': 'maint123'}, base=U2); t0 = j.get('token')
        ok(s == 200 and j['user']['mustChange'] is True and len(j['users']) == 1, 'produksi: kata sandi awal → wajib ganti, daftar akun tidak dibuka')
        s, j = http('GET', 'db', token=t0, base=U2); ok(s == 403 and j.get('code') == 'must_change', 'produksi: data terkunci sebelum kata sandi diganti')
        s, j = http('POST', 'akun', {'nama': 'X', 'username': 'xx1', 'kataSandi': '123456', 'peran': 'Tim Maintenance'}, t0, base=U2); ok(s == 403, 'produksi: kelola akun terkunci sebelum ganti sandi')
        P = b.new_context(viewport={'width': 1280, 'height': 900}).new_page(); Q = b.new_context(viewport={'width': 390, 'height': 800}).new_page()
        for pg in (P, Q):
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: m.type == 'error' and 'Failed to load resource' not in m.text and errs.append(m.text))
        def login2(pg, u, pw):
            pg.goto(U2 + '#login'); pg.wait_for_selector('#lu'); pg.fill('#lu', u); pg.fill('#lp', pw); pg.click('#loginForm button[type=submit]'); pg.wait_for_timeout(700)
        def gs(pg, a, b_, c):
            pg.fill('#gs0', a); pg.fill('#gs1', b_); pg.fill('#gs2', c); pg.click('#sandiForm button[type=submit]'); pg.wait_for_timeout(700)
        P.goto(U2); P.wait_for_selector('#loginForm'); t = txt(P)
        ok('akun demo' not in t and 'maint123' not in t, 'produksi: halaman login tanpa akun demo')
        P.goto(U2 + '#lupa-password'); P.wait_for_timeout(200); ok('hubungi tim maintenance' in txt(P) and P.query_selector('#lupaForm') is None, 'produksi: Lupa Password mengarahkan ke Tim Maintenance')
        login2(P, 'maintenance', 'maint123'); ok(P.url.endswith('#ganti-sandi') and 'ganti kata sandi awal' in txt(P), 'produksi: login kata sandi awal → layar ganti kata sandi')
        P.goto(U2 + '#dashboard'); P.wait_for_timeout(200); ok(P.url.endswith('#ganti-sandi'), 'produksi: menu lain tidak bisa dibuka sebelum ganti sandi')
        gs(P, '', '', ''); ok('wajib diisi' in txt(P), 'ganti sandi kosong → error')
        gs(P, 'maint123', 'abc123', 'abc124'); ok('konfirmasi kata sandi tidak sama' in txt(P), 'ganti sandi konfirmasi beda → error')
        gs(P, 'salah99', 'RahasiaTM1', 'RahasiaTM1'); ok('kata sandi lama salah' in txt(P), 'ganti sandi lama salah → error')
        gs(P, 'maint123', 'maint123', 'maint123'); ok('jangan memakai kata sandi awal' in txt(P), 'ganti sandi ke kata sandi awal ditolak')
        gs(P, 'maint123', 'RahasiaTM1', 'RahasiaTM1'); t = txt(P)
        ok(P.url.endswith('#dashboard') and 'kata sandi berhasil diganti' in t, 'ganti kata sandi awal → masuk dashboard')
        P.wait_for_timeout(800); ok('tersinkron di semua perangkat' in txt(P), 'produksi: data tersinkron setelah ganti sandi')
        s, _ = http('GET', 'db', token=t0, base=U2); ok(s == 401, 'token lama tidak berlaku setelah ganti sandi')
        s, _ = http('POST', 'login', {'username': 'maintenance', 'password': 'maint123'}, base=U2); ok(s == 401, 'kata sandi awal tidak bisa dipakai lagi')
        P.goto(U2 + '#akun'); P.wait_for_timeout(300)
        rid = P.evaluate("[...document.querySelectorAll('[data-rs]')].find(b=>b.closest('tr').innerText.includes('operator')).dataset.rs")
        P.click(f'[data-rs="{rid}"]'); P.fill('#rsForm [name=baru]', '123'); P.click('#rsForm button[type=submit]'); P.wait_for_timeout(300)
        ok('minimal 6 karakter' in txt(P), 'atur ulang sandi terlalu pendek → error')
        P.fill('#rsForm [name=baru]', 'OpBaru99'); P.click('#rsForm button[type=submit]'); P.wait_for_timeout(700)
        ok('kata sandi berhasil diatur ulang' in txt(P), 'Tim Maintenance atur ulang kata sandi operator')
        login2(Q, 'operator', 'OpBaru99'); ok(Q.url.endswith('#kerusakan'), 'operator login dengan sandi dari Tim Maintenance')
        Q.goto(U2 + '#ganti-sandi'); Q.wait_for_timeout(200); gs(Q, 'OpBaru99', 'OpSendiri7', 'OpSendiri7')
        ok('kata sandi berhasil diganti' in txt(Q), 'operator ganti kata sandi sendiri')
        s, _ = http('POST', 'login', {'username': 'operator', 'password': 'OpSendiri7'}, base=U2); ok(s == 200, 'login dengan sandi baru operator')
        P.reload(); P.wait_for_timeout(1200); ok(P.url.endswith('#akun') and 'kelola akun' in txt(P), 'produksi: muat ulang tetap login')
        b.close()
finally:
    srv.terminate(); srv2.terminate()
print('ERRORS', errs); print('FAILS', fails)
print('HASIL:', 'SEMUA LULUS' if not fails and not errs else 'ADA YANG GAGAL')
sys.exit(1 if fails or errs else 0)
