# Simulasi penyimpanan bersama (db) dipasang lewat FAKE agar sinkronisasi bisa diuji di luar Claude.
import asyncio
from playwright.async_api import async_playwright
import os, pathlib
# Uji penerimaan otomatis — jalankan: python tests/acceptance.py
# Opsional: CHROME_PATH=/path/chrome, LOCAL_LIBS=folder berisi xlsx.full.min.js, jspdf.umd.min.js, jspdf.plugin.autotable.min.js (jika tanpa internet)
ROOT=pathlib.Path(__file__).resolve().parent.parent
U=(ROOT/'index.html').as_uri()
SHOTS=ROOT/'tests'/'screenshots'; SHOTS.mkdir(exist_ok=True)
LL=os.environ.get('LOCAL_LIBS')
LIB={k:os.path.join(LL,k) for k in ['xlsx.full.min.js','jspdf.umd.min.js','jspdf.plugin.autotable.min.js']} if LL else {}
errs=[];fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
async def route(r):
    u=r.request.url
    for k,p in LIB.items():
        if u.endswith(k): return await r.fulfill(path=p,content_type='application/javascript')
    await r.continue_()
# fake shared db persisted in window.name-independent store: localStorage key __fakedb
FAKE='''
(()=>{const K='__fakedb';const load=()=>JSON.parse(localStorage.getItem(K)||'{}');const saveF=o=>localStorage.setItem(K,JSON.stringify(o));
const subs={};const snap=(col)=>{const all=load();const docs=Object.keys(all).filter(p=>p.startsWith(col+'/')).map(p=>({id:p.split('/')[1],exists:true,data:()=>all[p],metadata:{fromCache:false,hasPendingWrites:false}}));return {docs,size:docs.length,empty:!docs.length,metadata:{fromCache:false,hasPendingWrites:false},docChanges:()=>[]}};
const notify=col=>(subs[col]||[]).forEach(f=>f(snap(col)));
window.__fakeWrites=0;
const db={collection:col=>({get:async()=>snap(col),onSnapshot:(n)=>{(subs[col]=subs[col]||[]).push(n);setTimeout(()=>n(snap(col)),0);return()=>{}},doc:id=>({set:async d=>{const a=load();a[col+'/'+id]=d;saveF(a);window.__fakeWrites++;},delete:async()=>{const a=load();delete a[col+'/'+id];saveF(a);window.__fakeWrites++;}})})};
window.__fakeExternal=(col,id,body)=>{const a=load();a[col+'/'+id]=body;saveF(a);notify(col)};
window.claude={use:async n=>n==='db'?db:null};})();
'''
async def txt(pg): return (await pg.inner_text('body')).lower()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({'executable_path':os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}))
        ctx=await b.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
        await ctx.route('**/*',route); await ctx.add_init_script(FAKE)
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
        await pg.goto(U); await pg.wait_for_selector('#loginForm'); await pg.wait_for_timeout(300)
        t=await txt(pg); ok('pt mikron presisi indonesia' in t and 'mpi' not in t.replace('mpi_',''),'nama lengkap di login')
        await pg.screenshot(path=str(SHOTS)+'/v3_login.png')
        # every role, every route, empty data no errors
        routes=['dashboard','riwayat','mesin','mesin-tambah','checking','kerusakan','preventive','preventive-tambah','instruksi','oli','oli-input','laporan','akun']
        for u,pw in [('maintenance','maint123'),('operator','oper123'),('manager','mgr123')]:
            await pg.goto(U+'#login'); await pg.wait_for_selector('#lu'); await pg.fill('#lu',u); await pg.fill('#lp',pw); await pg.click('#loginForm button[type=submit]'); await pg.wait_for_timeout(200)
            for r in routes:
                await pg.goto(U+'#'+r); await pg.wait_for_timeout(80)
            ok(not errs,f'{u}: semua halaman kosong tanpa error {errs[:2]}')
            await pg.click('#logoutBtn'); await pg.wait_for_timeout(100)
        await pg.goto(U+'#login'); await pg.wait_for_selector('#lu'); await pg.fill('#lu','maintenance'); await pg.fill('#lp','maint123'); await pg.click('#loginForm button[type=submit]'); await pg.wait_for_timeout(300)
        t=await txt(pg); ok('belum ada data mesin' in t and 'langkah awal' in t,'dashboard kosong + langkah awal')
        ok('tersinkron di semua perangkat' in t,'status sinkron tampil')
        await pg.screenshot(path=str(SHOTS)+'/v3_dash_empty.png',full_page=True)
        # add machine
        await pg.goto(U+'#mesin-tambah'); await pg.wait_for_timeout(100)
        await pg.fill('[name=machineName]','MC 14'); await pg.fill('[name=machineModel]','HAAS EC400'); await pg.fill('[name=serialNumber]','2053487'); await pg.click('#mForm button[type=submit]'); await pg.wait_for_timeout(300)
        ok('berhasil disimpan' in await txt(pg),'tambah mesin')
        fake=await pg.evaluate("JSON.parse(localStorage.getItem('__fakedb'))")
        ok('pm_Mesin/all' in fake and fake['pm_Mesin/all']['rows'][0]['machineName']=='MC 14','mesin tersimpan di db bersama')
        # schedule
        await pg.goto(U+'#preventive'); await pg.wait_for_timeout(100); await pg.click('#pmAdd'); await pg.wait_for_timeout(100)
        await pg.click('#paForm button[type=submit]'); await pg.wait_for_timeout(100)
        ok('data belum lengkap' in await txt(pg),'tambah jadwal kosong -> error')
        await pg.select_option('[name=machine_id]','1'); await pg.fill('[name=title]','Cek kompresor dan buang air sisa'); await pg.fill('[name=tasks]','Cek tekanan kompresor\nBuang air sisa'); await pg.click('#paForm button[type=submit]'); await pg.wait_for_timeout(200)
        t=await txt(pg); ok('4 jadwal mingguan' in t,'tambah 4 jadwal mingguan')
        await pg.click('[data-pmd] >> nth=0'); await pg.wait_for_timeout(150); await pg.click('#pmEd'); await pg.wait_for_timeout(150)
        for c in await pg.query_selector_all('#pmForm input[type=checkbox]'): await c.check()
        await pg.select_option('[name=executionStatus]','Selesai'); await pg.click('#pmForm button[type=submit]'); await pg.wait_for_timeout(150)
        ok('status berhasil diperbarui' in await txt(pg),'update pelaksanaan')
        # checking
        await pg.goto(U+'#checking'); await pg.wait_for_timeout(100); await pg.fill('[name=slidewayOilLevel]','1'); await pg.fill('[name=coolantLevel]','3'); await pg.click('#cForm button[type=submit]'); await pg.wait_for_timeout(150)
        ok('checking berhasil disimpan' in await txt(pg),'checking')
        # kerusakan
        await pg.goto(U+'#kerusakan'); await pg.wait_for_timeout(100); await pg.fill('[name=damageInfo]','Spindle bunyi'); await pg.fill('[name=solution]','Cek bearing'); await pg.click('#kForm button[type=submit]'); await pg.wait_for_timeout(150)
        ok('log kerusakan berhasil disimpan' in await txt(pg),'kerusakan')
        # oli
        await pg.goto(U+'#oli-input'); await pg.wait_for_timeout(100); await pg.select_option('[name=machine_id]','1'); await pg.select_option('[name=fluidType]','Coolant'); await pg.fill('[name=amount]','4'); await pg.click('#oForm button[type=submit]'); await pg.wait_for_timeout(150)
        ok('penggunaan berhasil disimpan' in await txt(pg),'oli')
        # laporan
        await pg.goto(U+'#laporan'); await pg.wait_for_timeout(100); await pg.click('#gP'); await pg.wait_for_timeout(500)
        async with pg.expect_download() as d: await pg.click('[data-dl=PDF]')
        dl=await d.value; ok('Mikron_Presisi_Indonesia' in dl.suggested_filename, 'nama file pdf '+dl.suggested_filename); await dl.save_as(str(SHOTS/'laporan.pdf'))
        # remote change from "other device" appears
        await pg.goto(U+'#mesin'); await pg.wait_for_timeout(200)
        await pg.evaluate("""()=>{const a=JSON.parse(localStorage.getItem('__fakedb'));const rows=a['pm_Mesin/all'].rows.concat([{id:2,machineName:'MC 15',machineModel:'HAAS EC400',serialNumber:'2053033',conditionStatus:'Aktif',created_by_user_id:1,updated_by_user_id:1}]);window.__fakeExternal('pm_Mesin','all',{rows})}""")
        await pg.wait_for_timeout(200)
        ok('mc 15' in await txt(pg),'perubahan dari perangkat lain muncul otomatis')
        # reload with cleared local cache -> loads from shared db
        await pg.evaluate("localStorage.removeItem('mpi_pm_db_v3')"); await pg.reload(); await pg.wait_for_timeout(600)
        await pg.goto(U+'#mesin'); await pg.wait_for_timeout(200)
        ok('mc 15' in await txt(pg) and 'mc 14' in await txt(pg),'data dimuat dari penyimpanan bersama')
        # kosongkan
        await pg.click('#resetBtn'); await pg.click('#mdl-ok'); await pg.wait_for_timeout(300)
        fake=await pg.evaluate("JSON.parse(localStorage.getItem('__fakedb'))")
        ok(fake.get('pm_Mesin/all') is None and 'pm_AkunPengguna/all' in fake,'kosongkan data (akun tetap)')
        # operator cannot see reset
        await pg.click('#logoutBtn'); await pg.goto(U+'#login'); await pg.fill('#lu','operator'); await pg.fill('#lp','oper123'); await pg.click('#loginForm button[type=submit]'); await pg.wait_for_timeout(200)
        ok(await pg.query_selector('#resetBtn') is None,'operator tidak bisa kosongkan data')
        # mobile
        await pg.set_viewport_size({'width':360,'height':780})
        for u,pw,rr in [('maintenance','maint123',['dashboard','mesin-tambah','checking','preventive-tambah','laporan','akun'])]:
            await pg.click('#logoutBtn'); await pg.goto(U+'#login'); await pg.fill('#lu',u); await pg.fill('#lp',pw); await pg.click('#loginForm button[type=submit]'); await pg.wait_for_timeout(200)
            for r in rr:
                await pg.goto(U+'#'+r); await pg.wait_for_timeout(120)
                sw=await pg.evaluate('document.documentElement.scrollWidth'); ok(sw<=361,f'mobile 360px {r} lebar {sw}')
        await pg.goto(U+'#dashboard'); await pg.wait_for_timeout(100); await pg.screenshot(path=str(SHOTS)+'/v3_mobile_dash.png')
        await pg.click('#menuBtn'); await pg.wait_for_timeout(100); await pg.screenshot(path=str(SHOTS)+'/v3_mobile_menu.png')
        await pg.click('#logoutBtn'); await pg.goto(U+'#login'); await pg.wait_for_timeout(100); await pg.screenshot(path=str(SHOTS)+'/v3_mobile_login.png')
        await b.close()
    print('ERRORS',errs); print('FAILS',fails)
    print('HASIL:', 'SEMUA LULUS' if not fails and not errs else 'ADA YANG GAGAL')
    raise SystemExit(1 if fails or errs else 0)
asyncio.run(main())
