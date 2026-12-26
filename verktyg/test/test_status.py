"""Status på evenemang: Ohanterat, Påbörjat och Färdigt. Bara för Admin och Projektledare, från 2027-01-01."""
from rigg import *
from tester import *

def ev(id='e1', datum='2027-01-15', status=None, namn='Testkonsert', **x):
    e = synkevenemang(id, datum, namn); e.update(x)
    if status: e['status'] = status
    return e
def bokat(status=None, **x): e = ev(status=status, **x); e['venues'][0]['staff'][0]['name'] = 'Anna Ljud'; return e
def ark(**x): return kalkylark(Januari=[arkrad('e1', '2027-01-15', **x)])
def red(pg, id='e1'): pg.evaluate("i=>{__T.nav('event',{id:i,sel:__T.findEv(i).date});__T.A.edit();}", id); vila(pg, 80)
def kryss(pg, k): pg.evaluate("k=>document.querySelector('[data-f=status][data-k=\"'+k+'\"]').click()", k)
def valda(pg): return pg.eval_on_selector_all('[data-f=status]', 'e=>e.filter(x=>x.checked).map(x=>x.dataset.k)')
def spara(pg): pg.click('[data-act=save-edit]'); vila(pg, 500)
def synlig(pg): return pg.is_visible('#f-status')
def st(pg, id='e1'): return dok(pg, 'events/' + id).get('status')
def hem(pg, dag='2027-01-15'): pg.evaluate("d=>__T.nav('month',{sel:d})", dag); vila(pg, 80)
def kant(pg): return pg.eval_on_selector_all('.chip.stk', 'e=>e.map(x=>x.className.match(/st-\\w+/)[0].slice(3))'), pg.eval_on_selector_all('.evc.stk', 'e=>e.map(x=>x.className.match(/st-\\w+/)[0].slice(3))')

@test('Status: välja, byta och ta bort, spara och ladda om')
def _(r):
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, databas([ev()])); red(pg); lika(valda(pg), []); assert synlig(pg)
        kryss(pg, 'ohanterat'); lika(valda(pg), ['ohanterat']); kryss(pg, 'paborjat'); lika(valda(pg), ['paborjat']); spara(pg); lika(st(pg), 'paborjat'); hem(pg); lika(kant(pg), (['paborjat'], ['paborjat']))
        pg = r.oppna(niva, pg.evaluate('__store')); hem(pg); lika(kant(pg), (['paborjat'], ['paborjat'])); red(pg); lika(valda(pg), ['paborjat']); kryss(pg, 'fardigt'); spara(pg); lika(st(pg), 'fardigt')
        red(pg); kryss(pg, 'fardigt'); lika(valda(pg), []); spara(pg); lika(st(pg), None); hem(pg); lika(kant(pg), ([], [])); lika(pg.fel, [])

@test('Status: 2026-12-31 har varken kryssrutor eller kant, 2027-01-01 har båda')
def _(r):
    pg = r.oppna('owner', databas([ev('e1', '2026-12-31', 'ohanterat', 'Före'), ev('e2', '2027-01-01', 'ohanterat', 'Efter')]))
    red(pg, 'e1'); assert not synlig(pg); red(pg, 'e2'); assert synlig(pg); hem(pg, '2026-12-31'); lika(kant(pg), (['ohanterat'], [])); assert 'status' not in pg.get_attribute('[data-date="2026-12-31"]', 'aria-label')
    hem(pg, '2027-01-01'); lika(kant(pg), (['ohanterat'], ['ohanterat'])); pg.evaluate("__T.nav('day',{sel:'2026-12-31'})"); lika(kant(pg)[1], []); pg.evaluate("__T.nav('day',{sel:'2027-01-01'})"); lika(kant(pg)[1], ['ohanterat'])

@test('Status: kryssrutorna följer datumet direkt, och statusen finns kvar när evenemanget flyttas över gränsen')
def _(r):
    pg = r.oppna('owner', databas([ev(status='paborjat')])); red(pg); pg.fill('#f-edate', '2026-12-31'); assert not synlig(pg); pg.fill('#f-edate', '2027-01-01'); assert synlig(pg); lika(valda(pg), ['paborjat'])
    pg.fill('#f-edate', '0002-01-01'); pg.fill('#f-edate', '2026-12-31'); assert not synlig(pg); spara(pg); e = dok(pg, 'events/e1'); lika((e['date'], e['status']), ('2026-12-31', 'paborjat')); hem(pg, '2026-12-31'); lika(kant(pg), ([], []))
    red(pg); pg.fill('#f-edate', '2027-02-01'); assert synlig(pg); lika(valda(pg), ['paborjat']); spara(pg); e = dok(pg, 'events/e1'); lika((e['date'], e['status']), ('2027-02-01', 'paborjat')); hem(pg, '2027-02-01'); lika(kant(pg), (['paborjat'], ['paborjat']))

@test('Status: Admin och Projektledare ser kanten, Tekniker gör det inte')
def _(r):
    D = databas([bokat('ohanterat')]); ord_ = ('Ohanterat', 'Påbörjat', 'Färdigt', 'tatus:')
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, D); hem(pg); lika(kant(pg), (['ohanterat'], ['ohanterat'])); lika(pg.locator('.legend .stm').count(), 3)
        lika(pg.get_attribute('.chip.stk', 'title'), 'Testkonsert. Status: Ohanterat'); assert 'Testkonsert, status: ohanterat' in pg.get_attribute('[data-date="2027-01-15"]', 'aria-label'); lika(pg.get_attribute('.evc', 'title'), 'Status: Ohanterat'); assert 'Status: Ohanterat' in pg.text_content('.evc')
    pg = r.oppna('owner', D); pg.evaluate("__T.A['view-as']()"); vila(pg)
    for v in ("__T.nav('month',{sel:'2027-01-15'})", "__T.nav('day',{sel:'2027-01-15'})", "__T.nav('event',{id:'e1',sel:'2027-01-15'})"): pg.evaluate(v); h = pg.inner_html('#app'); lika([o for o in ord_ if o in h], []); lika(kant(pg), ([], []))
    pg = r.oppna('owner', D, hash='#crew-' + KOD_A); h = pg.inner_html('#app'); assert 'Testkonsert' in h; lika([o for o in ord_ if o in h], []); lika(kant(pg), ([], []))

@test('Status: finns inte i teknikervyns data')
def _(r):
    e = evenemang('e1', dagar(400), personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}]); e['status'] = 'paborjat'; L = {k[6:]: v['items'] for k, v in databas([e]).items() if k.startswith('lists/')}
    kod, ut, rot = bygg([e], L); lika(kod, 0, ut); p = las_upp(sida(rot), KOD_A); lika(list(p['ev']), ['e1']); assert 'status' not in p['ev']['e1'] and 'paborjat' not in json.dumps(p); lika(kor_skript(rot, 'kontroll.py')[0], 0)
    pg = r.oppna_publik(sida(rot), '#crew-' + KOD_A, bildfiler(rot)); h = pg.inner_html('#app'); assert 'Testkonsert' in h and ' stk' not in h and 'Påbörjat' not in h

@test('Status: finns inte i PDF, export eller mail')
def _(r):
    pg = r.oppna('owner', databas([bokat('paborjat')])); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A['mail-open']()"); assert 'Påbörjat' not in pg.input_value('#modal textarea')
    for u in ("__T.buildDaysheet('e1')", "__T.buildBudget('e1')", "__T.buildOffer('e1',{from:'x',valid:30,msg:''})"): t = pdftext(pg, u); assert 'Testkonsert' in t and 'Påbörjat' not in t and 'tatus' not in t

@test('Status: finns kvar efter synk med kalkylarket och skrivs inte dit')
def _(r):
    pg = r.oppna('owner', databas([ev(status='paborjat')]), ark()); vila(pg); synka(pg, 2); lika(st(pg), 'paborjat')
    satt_cell(pg, 'Doors', '18:30', stampel='2027-01-01 10:00'); synka(pg, 2); lika((punkt(pg, 'Doors'), st(pg)), ('18:30', 'paborjat'))
    fore = pg.evaluate('JSON.stringify(__sheet.tabs)'); red(pg); kryss(pg, 'fardigt'); spara(pg); synka(pg, 2); lika(st(pg), 'fardigt'); lika(pg.evaluate('JSON.stringify(__sheet.tabs)'), fore)
    satt_cell(pg, 'Typ', 'Borttaget'); synka(pg); e = dok(pg, 'events/e1'); assert e.get('del'); lika(e['status'], 'fardigt'); satt_cell(pg, 'Typ', 'Konsert'); synka(pg, 2); e = dok(pg, 'events/e1'); assert not e.get('del'); lika(e['status'], 'fardigt')

@test('Status: finns kvar när ett borttaget evenemang återställs i kalendern')
def _(r):
    pg = r.oppna('owner', databas([ev(status='paborjat')])); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A['ask-del']()"); pg.click('#modal [data-act=del]'); vila(pg, 500); assert dok(pg, 'events/e1').get('del')
    pg.evaluate("__T.A['trash-open']()"); pg.click('[data-act=trash-restore]'); vila(pg, 500); e = dok(pg, 'events/e1'); assert not e.get('del'); lika(e['status'], 'paborjat')

@test('Status: enbart ändrad status ger ingen ny ändringstid, ingen uppdatering av teknikervyn och inget jobb för Admin')
def _(r):
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, databas([bokat(_t='2026-12-01T10:00:00.000Z')])); fore = dok(pg, 'events/e1'); pris = dok(pg, 'priv/data/prices/e1'); red(pg); kryss(pg, 'fardigt'); spara(pg); e = dok(pg, 'events/e1')
        lika(e['status'], 'fardigt'); lika(e['_v'], fore['_v'] + 1); lika(e['_t'], fore['_t']); lika([k for k in pg.evaluate('Object.keys(__store)') if k.startswith('ko/')], [])
        assert '_t' not in json.dumps(e['venues']); pg.clock.run_for(1500000); lika(pg.evaluate('__fired.length'), 0); lika(dok(pg, 'priv/data/prices/e1')['_v'], pris['_v'] + 1)
        red(pg); kryss(pg, 'paborjat'); pg.fill('#f-ename', 'Nytt namn'); spara(pg); e = dok(pg, 'events/e1'); assert e['_t'] != fore['_t']; assert dok(pg, 'ko/andrad')     # ändras något mer gäller det vanliga

@test('Status: priser, personal och schema är oförändrade när bara statusen sparas')
def _(r):
    e = evenemang('e1', '2027-01-15', sch=schema(Doors='19:00'), personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}], utr=[{'id': 'r1', 'text': 'Testpryl', 'qty': '2', 'ok': True}]); P = {'e1': priser(e, {'r1': {'unit': '500', 'icost': '300', 'supplier': 'X'}}, {'m': gage()})}
    pg = r.oppna('owner', databas([e, ev('e2', '2027-02-02')], P)); a = pg.evaluate("JSON.stringify(__T.findEv('e1').venues)"); andra = dok(pg, 'events/e2'); red(pg); kryss(pg, 'ohanterat'); spara(pg)
    lika(pg.evaluate("JSON.stringify(__T.findEv('e1').venues)"), a); lika(dok(pg, 'events/e2'), andra); p = dok(pg, 'priv/data/prices/e1')['venues']['e1v']; lika((p['r']['r1']['unit'], p['st']['m']['gage']), ('500', '1000'))

@test('Status: nya evenemang får Ohanterat, men inte före gränsen')
def _(r):
    for datum, ska in (('2026-12-31', None), ('2027-01-01', 'ohanterat')):
        pg = r.oppna('owner', databas([])); pg.evaluate("d=>{__T.A.new({getAttribute:()=>d});}", datum); pg.fill('#f-name', 'Nytt'); pg.click('.vp[data-k=stora]'); pg.click('.cat.k'); pg.click('[data-act=create]'); vila(pg, 600)
        E = [v for k, v in pg.evaluate('__store').items() if k.startswith('events/')]; lika([(e['date'], e.get('status')) for e in E], [(datum, ska)])

@test('Status: evenemang som skapas från kalkylarket får Ohanterat, och befintliga utan status får ingen')
def _(r):
    rad = arkrad('x', '2027-01-20', 'Från arket'); rad['KK-id'] = ''; pg = r.oppna('owner', databas([ev()]), kalkylark(Januari=[arkrad('e1', '2027-01-15'), rad])); vila(pg); synka(pg)
    pg.evaluate("__T.A['sync-panel']()"); vila(pg, 100); pg.click('#modal [data-act=sy-create]'); vila(pg, 900); E = {v['name']: v.get('status') for k, v in pg.evaluate('__store').items() if k.startswith('events/')}; lika(E, {'Testkonsert': None, 'Från arket': 'ohanterat'})

@test('Status: följer med i ett osparat utkast')
def _(r):
    pg = r.oppna('owner', databas([ev(status='ohanterat')])); red(pg); kryss(pg, 'fardigt'); pg.wait_for_timeout(1800); pg.reload(); pg.wait_for_function('window.__T&&__T.state.loaded&&__T.state.role'); vila(pg); lika(st(pg), 'ohanterat')
    pg.click('[data-act=utk-fort]'); vila(pg, 80); lika(valda(pg), ['fardigt']); spara(pg); lika(st(pg), 'fardigt')

@test('Status: skriver inte över någon annans nyare sparning')
def _(r):
    pg = r.oppna('owner', databas([ev()])); red(pg); kryss(pg, 'fardigt'); pg.evaluate("()=>{var e=__store['events/e1'];e._v=9;e.name='Ändrat av annan';}"); spara(pg); e = dok(pg, 'events/e1'); lika((e['name'], e.get('status')), ('Ändrat av annan', None)); assert pg.evaluate('__T.state.editing&&__T.state.dirty')

@test('Status: kanten ändrar inte rutornas höjd, klipps inte och rör inte grannen')
def _(r):
    M = "()=>({h:[...document.querySelectorAll('.cell')].map(x=>x.offsetHeight),c:[...document.querySelectorAll('.chip')].filter(x=>x.offsetParent).map(x=>{var a=x.getBoundingClientRect(),b=x.parentNode.getBoundingClientRect();return [Math.round(a.width),a.height,a.left-b.left,b.right-a.right,a.top]}),k:document.querySelector('.evc').offsetHeight})"
    for b in (320, 390, 1200):
        ut = []
        for s in (None, 'ohanterat'):
            E = [ev('e%d' % i, '2027-01-24', s, 'Åäö gjp %d' % i) for i in range(4)]; pg = r.oppna('owner', databas(E), bredd=b, mobil=b < 600); hem(pg, '2027-01-24'); ut.append(pg.evaluate(M))
        lika(ut[1], ut[0]); c = ut[1]['c']; assert all(x[2] >= 2 and x[3] >= 2 for x in c), c; assert all(q[4] - p[4] - p[1] >= 3 for p, q in zip(c, c[1:])), c     # kanten sticker ut 1 px

# ---------- snabbval på evenemangets sida ----------
def sida_(pg, id='e1'): pg.evaluate("i=>__T.nav('event',{id:i,sel:__T.findEv(i).date})", id); vila(pg, 80)
def snabb(pg, k): pg.click('[data-act=st-snabb][data-k=%s]' % k); vila(pg, 400)
def intryckt(pg): return pg.eval_on_selector_all('[data-act=st-snabb]', 'e=>e.filter(x=>x.getAttribute("aria-pressed")==="true").map(x=>x.dataset.k)')

@test('Snabbval: status väljs, byts och tas bort utan redigeringsläge och sparas direkt')
def _(r):
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, databas([bokat(_t='2026-12-01T10:00:00.000Z')])); a = dok(pg, 'events/e1'); sida_(pg); lika(pg.locator('.evrad [data-act=st-snabb]').count(), 3); lika(intryckt(pg), [])
        snabb(pg, 'ohanterat'); lika((st(pg), intryckt(pg)), ('ohanterat', ['ohanterat'])); lika(pg.evaluate('document.activeElement.dataset.k'), 'ohanterat'); snabb(pg, 'fardigt'); lika((st(pg), intryckt(pg)), ('fardigt', ['fardigt'])); assert not pg.evaluate('__T.state.editing')
        e = dok(pg, 'events/e1'); lika(e['_t'], a['_t']); lika({k: v for k, v in e.items() if k not in ('status', '_v')}, {k: v for k, v in pg.evaluate("__T.SRV.ev.e1").items() if k not in ('status', '_v')}); lika([k for k in pg.evaluate('Object.keys(__store)') if k.startswith('ko/')], []); pg.clock.run_for(1500000); lika(pg.evaluate('__fired.length'), 0)
        hem(pg); lika(kant(pg), (['fardigt'], ['fardigt'])); sida_(pg); snabb(pg, 'fardigt'); lika((st(pg), intryckt(pg)), (None, [])); lika(pg.fel, [])

@test('Snabbval: visas inte före gränsen, för Tekniker, i personliga länkar eller i redigeringsläget')
def _(r):
    D = databas([bokat('ohanterat'), ev('e2', '2026-12-31', 'ohanterat', 'Före')]); n = lambda pg: pg.locator('[data-act=st-snabb]').count()
    pg = r.oppna('owner', D); sida_(pg, 'e2'); lika(n(pg), 0); sida_(pg); lika(n(pg), 3); red(pg); lika(n(pg), 0); pg.evaluate("__T.A['cancel-edit']();__T.A['view-as']()"); vila(pg); sida_(pg); lika(n(pg), 0)
    pg.evaluate("__T.A['st-snabb']({getAttribute:()=>'fardigt'})"); vila(pg); lika(st(pg), 'ohanterat'); pg = r.oppna('owner', D, hash='#crew-' + KOD_A); sida_(pg); assert 'Testkonsert' in pg.inner_text('#app'); lika(n(pg), 0)

@test('Snabbval: skriver inte över någon annans nyare sparning')
def _(r):
    pg = r.oppna('owner', databas([ev()])); sida_(pg); pg.evaluate("()=>{var e=__store['events/e1'];e._v=9;e.name='Ändrat av annan';}"); snabb(pg, 'fardigt'); e = dok(pg, 'events/e1'); lika((e['name'], e.get('status')), ('Ändrat av annan', None)); lika(intryckt(pg), [])

@test('Snabbval: ett osparat utkast får med statusen och går att spara utan varning')
def _(r):
    pg = r.oppna('owner', databas([ev()])); red(pg); pg.fill('#f-ename', 'Utkastnamn'); pg.wait_for_timeout(1800); pg.reload(); pg.wait_for_function('window.__T&&__T.state.loaded&&__T.state.role'); vila(pg); sida_(pg); snabb(pg, 'paborjat')
    pg.click('[data-act=utk-fort]'); vila(pg, 80); lika(valda(pg), ['paborjat']); spara(pg); e = dok(pg, 'events/e1'); lika((e['name'], e['status']), ('Utkastnamn', 'paborjat'))

@test('Snabbval: ryms på 320 px')
def _(r):
    pg = r.oppna('owner', databas([ev()]), bredd=320, mobil=True); sida_(pg); assert pg.evaluate('document.documentElement.scrollWidth') <= 320
