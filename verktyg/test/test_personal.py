"""Personal: bokning och budget på samma rad, pris till kund och urkryssning åt båda håll."""
from rigg import *
from tester import test, lika
PRIS = [{'id': 'gage', 'name': 'Teknikergage', 'type': 'fast', 'amount': '5000'}, {'id': 'ot', 'name': 'Övertidstimmar', 'type': 'tim', 'amount': '600'}, {'id': '_limit', 'name': 'Övertid efter', 'type': 'grans', 'amount': '10'}, {'id': 'x1', 'name': 'Testtillägg', 'type': 'fast', 'amount': '300'}]
def T(pg, v): return re.sub(r'\s', ' ', pg.text_content(v))
def tid(slut='22:00'): return schema(Get__in_Tekniker='12:00', End_of_day_Tekniker=slut)
def red(r, personal=None, st=None, sch=None, niva='owner', datum='2026-12-29', **k):
    e = evenemang('e1', datum, personal=personal, sch=tid() if sch is None else sch); pg = r.oppna(niva, databas([e], {'e1': priser(e, personal=st)}, privlistor={'rates': PRIS}), **k)
    pg.evaluate("__T.nav('event',{id:'e1',sel:__T.findEv('e1').date});__T.A.edit()"); pg.wait_for_timeout(80); return pg
def kryssa(pg, k): pg.evaluate("k=>document.querySelector('[data-f=stneed][data-k='+k+']').click()", k); pg.wait_for_timeout(60)
def spara(pg): pg.evaluate("__T.A['save-edit']()"); vila(pg, 500)
def pl(pg): return list(dok(pg, 'priv/data/prices/e1')['venues']['e1v']['st'].values())
A = {'id': 'a', 'cat': 'sound', 'name': 'Anna Ljud'}

@test('Personal: en ikryssad kategori får rad med förifyllt gage och räknas utan person')
def _(r):
    pg = red(r); kryssa(pg, 'sound'); lika(pg.locator('.pr').count(), 1); assert 'Ej bokad' in T(pg, '.pr-cat'); lika([pg.input_value('[data-f=stgage]'), pg.input_value('[data-f=storate]'), pg.get_attribute('[data-f=stot]', 'placeholder')], ['5000', '600', '0'])
    lika(T(pg, '[data-stsum]'), '5 000 kr'); assert '5 000 kr' in T(pg, '[data-bsum]'); spara(pg); v = dok(pg, 'events/e1')['venues'][0]; lika([(s['cat'], s['name'], 'c' in s) for s in v['staff']], [('sound', '', False)]); lika([c['gage'] for c in pl(pg)], ['5000'])
    t = re.sub(r'[ \u00a0]+', ' ', pdftext(pg, "__T.buildBudget('e1')")); assert 'Ljudtekniker: (ej bokad)' in t and '5 000 kr' in t; assert '5 000 kr' in re.sub(r'[ \u00a0]+', ' ', pdftext(pg, "__T.buildOffer('e1',{from:'x',valid:30,msg:''})")); lika(pg.fel, [])

@test('Personal: övertiden avrundas alltid uppåt, och okänd arbetstid syns')
def _(r):
    for h, ot in (('10', 0), ('10,1', 1), ('10,5', 1), ('11', 1), ('11,1', 2), ('12', 2), ('9', 0)):
        pg = red(r, [A], {'a': gage(gage='5000', otRate='600')}); pg.evaluate("h=>{__T.state.draftEv.venues[0].wh=h;__T.render()}", h); lika(pg.get_attribute('[data-f=stot]', 'placeholder'), str(ot), h); lika(T(pg, '[data-stsum]'), ('%s kr' % format(5000 + ot * 600, ',')).replace(',', ' '), h); pg.context.close()
    pg = red(r, [A], {'a': gage()}, sch=[]); assert 'inte känd' in T(pg, '.pr-info.varn'); lika(pg.get_attribute('[data-f=stot]', 'placeholder'), '?')

@test('Personal: summorna följer med medan man skriver, och ett tömt fält räknas automatiskt igen')
def _(r):
    pg = red(r, [A], {'a': gage(gage='5000', otRate='600')}, sch=tid('23:06')); lika(T(pg, '[data-stsum]'), '6 200 kr')
    pg.fill('[data-f=stgage]', '5500'); pg.wait_for_timeout(30); lika([T(pg, '[data-stsum]'), T(pg, '[data-stvt]'), T(pg, '[data-kint]')], ['6 700 kr'] * 3); assert '6 700 kr' in T(pg, '[data-bsum]')
    pg.fill('[data-f=stot]', '3'); pg.wait_for_timeout(30); lika(T(pg, '[data-stsum]'), '7 300 kr'); assert 'manuellt' in T(pg, '.pr-info'); pg.fill('[data-f=stot]', ''); pg.wait_for_timeout(30); lika(T(pg, '[data-stsum]'), '6 700 kr'); assert 'varav 2 h' in T(pg, '.pr-info')
    pg.fill('[data-f=stkg]', '100'); pg.wait_for_timeout(30); assert pg.is_visible('.kp-u'); pg.fill('[data-f=stkg]', '9000'); pg.fill('[data-f=stko]', '1000'); pg.wait_for_timeout(30); lika(T(pg, '[data-stk]'), '11 000 kr'); assert not pg.is_visible('.kp-u') and '11 000 kr' in T(pg, '[data-bsum]')
    pg.click('[data-act=st-open]'); pg.fill('[data-f=stwh]', '14'); pg.wait_for_timeout(30); lika(pg.get_attribute('[data-f=stot]', 'placeholder'), '4'); pg.select_option('[data-f=stpost]', 'x1'); pg.wait_for_timeout(30); lika(T(pg, '[data-stsum]'), '8 200 kr'); spara(pg); c = pl(pg)[0]; lika([c['gage'], c['wh'], c['kGage'], c['kOt'], c['otMan'], len(c['extra'])], ['5500', '14', '9000', '1000', False, 1]); lika(pg.fel, [])

@test('Personal: ändrad tid i schemat räknar om övertiden direkt')
def _(r):
    pg = red(r, [A], {'a': gage(gage='5000', otRate='600')}); lika(T(pg, '[data-stsum]'), '5 000 kr'); pg.evaluate("(()=>{var s=[...document.querySelectorAll('[data-f=h]')].pop();s.value='23';s.dispatchEvent(new Event('change',{bubbles:true}))})()"); pg.wait_for_timeout(60); lika(T(pg, '[data-stsum]'), '5 600 kr')

@test('Personal: byte och borttagning av namn rör inte beloppen')
def _(r):
    pg = red(r, [A], {'a': gage(gage='7777', kGage='8888')}); pg.select_option('[data-f=stname]', 'Bo Ljud'); lika(pg.input_value('[data-f=stgage]'), '7777'); pg.select_option('[data-f=stname]', ''); lika(pg.input_value('[data-f=stgage]'), '7777'); spara(pg); lika([(c['gage'], c['kGage']) for c in pl(pg)], [('7777', '8888')]); lika(dok(pg, 'events/e1')['venues'][0]['staff'][0]['name'], '')

@test('Personal: urkryssning frågar om det finns person eller ändrade belopp')
def _(r):
    n = lambda pg: pg.evaluate("__T.state.draftEv.venues[0].staff.length")
    pg = red(r, [A], {'a': gage()}); kryssa(pg, 'sound'); lika(n(pg), 1); assert 'Anna Ljud' in T(pg, '.note[role=alert]'); assert pg.is_checked('[data-f=stneed][data-k=sound]'); pg.click('[data-act=pr-behall]'); lika([n(pg), pg.locator('.note[role=alert]').count()], [1, 0])
    kryssa(pg, 'sound'); pg.click('[data-act=pr-bort]'); lika(n(pg), 0); spara(pg); lika(dok(pg, 'events/e1')['venues'][0]['staff'], [])
    pg = red(r); kryssa(pg, 'light'); kryssa(pg, 'light'); lika(n(pg), 0); kryssa(pg, 'light'); pg.fill('[data-f=stgage]', '1'); kryssa(pg, 'light'); lika(n(pg), 1)

@test('Personal: äldre bokning utan gage lämnas orörd tills man väljer Lägg till gage')
def _(r):
    pg = red(r, [A]); lika(pg.locator('[data-f=stgage]').count(), 0); assert 'räknas inte' in T(pg, '.pr-info'); spara(pg); lika(pl(pg), []); pg.evaluate("__T.A.edit()"); pg.click('[data-act=st-cost]'); lika(pg.input_value('[data-f=stgage]'), '5000')

@test('Personal: Projektledaren kan budgetera, och tekniker ser aldrig belopp')
def _(r):
    pg = red(r, [A], {'a': gage(gage='7777')}, niva='interact'); pg.fill('[data-f=stgage]', '6666'); spara(pg); lika(pl(pg)[0]['gage'], '6666')
    e = evenemang('e1', '2026-12-29', personal=[A], sch=tid()); pg = r.oppna('owner', databas([e], {'e1': priser(e, personal={'a': gage(gage='7777')})}), hash='#crew-' + KOD_A); t = pg.inner_html('#app'); assert 'Testkonsert' in t and '7777' not in t and '7 777' not in t.replace('\u00a0', ' ') and 'agsgage' not in t

@test('Personal: ryms på 390 och 320 px')
def _(r):
    for b in (390, 320):
        pg = red(r, [A, {'id': 'b', 'cat': 'light', 'name': ''}], {'a': gage(gage='12500', otRate='1250'), 'b': gage()}, bredd=b, hojd=800, mobil=True); pg.evaluate("document.querySelectorAll('.vikb[aria-expanded=false]').forEach(x=>x.click())"); pg.wait_for_timeout(80); pg.evaluate("__T.state.stOpen={a:true};__T.render()"); pg.wait_for_timeout(60)
        lika(pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"), 0, b); lika(pg.evaluate("[...document.querySelectorAll('.pr,.kp')].filter(x=>x.scrollWidth>x.clientWidth+1).length"), 0, b)

# ---------- synk ----------
LJUD, NAMN = 4, 27
def synk(r, namn='Anna Ljud', st=None, **k):
    e = synkevenemang(); e['venues'][0]['staff'][0]['name'] = namn; rad = arkrad('e1', '2027-01-15'); rad[NAMN] = namn or 'Ej Bokad'
    pg = r.oppna('owner', databas([e], {'e1': priser(e, personal={'e1m': st or gage(gage='5000', otRate='600'), 'e1l': gage(gage='5000', otRate='600')})}, privlistor={'rates': PRIS}), kalkylark(Januari=[rad]), **k); synka(pg, 2); return pg
def ljud(pg): return [(s['name'], (dok(pg, 'priv/data/prices/e1')['venues']['e1v']['st'].get(s['id']) or {}).get('gage')) for s in dok(pg, 'events/e1')['venues'][0]['staff'] if s['cat'] == 'sound']
def svara(pg, s): pg.evaluate("__T.A['sync-panel']()"); vila(pg, 80); pg.click('#modal [data-act=sy-svar][data-svar=%s]' % s); vila(pg, 400)

@test('Personal och synk: urkryssad i arket med bokad person frågar först')
def _(r):
    pg = synk(r); satt_cell(pg, LJUD, False); synka(pg, 3); lika(ljud(pg), [('Anna Ljud', '5000')]); lika([cell(pg, LJUD) or False, cell(pg, NAMN)], [False, 'Anna Ljud']); lika(len(pg.evaluate('__T.SYNC.last.fraga')), 1); assert 'olöst' in pg.inner_text('.sst')
    svara(pg, 'bort'); synka(pg); lika(ljud(pg), []); assert cell(pg, NAMN) in (None, ''); lika(cell(pg, LJUD) or False, False); lika(pg.evaluate('__T.SYNC.last.fraga'), []); assert 'olöst' not in pg.inner_text('.sst')
    pg = synk(r); satt_cell(pg, LJUD, False); satt_cell(pg, NAMN, 'Ej Bokad'); synka(pg, 2); svara(pg, 'kvar'); synka(pg); lika(ljud(pg), [('Anna Ljud', '5000')]); lika([cell(pg, LJUD), cell(pg, NAMN)], [True, 'Anna Ljud']); lika(pg.evaluate('__T.SYNC.last.fraga'), []); lika(pg.fel, [])

@test('Personal och synk: frågan ligger kvar efter andra sparningar, och försvinner om rutan kryssas i igen')
def _(r):
    pg = synk(r); satt_cell(pg, LJUD, False); synka(pg); redigera(pg, "p('Soundcheck').time='15:00'"); synka(pg); lika(ljud(pg), [('Anna Ljud', '5000')]); lika([cell(pg, LJUD) or False, cell(pg, NAMN), cell(pg, 'Soundcheck')], [False, 'Anna Ljud', '15:00']); lika(len(pg.evaluate('__T.SYNC.last.fraga')), 1)
    satt_cell(pg, LJUD, True); synka(pg, 2); lika(pg.evaluate('__T.SYNC.last.fraga'), []); lika(ljud(pg), [('Anna Ljud', '5000')])

@test('Personal och synk: obokad rad utan ändringar tas bort direkt, ändrade belopp skyddas')
def _(r):
    pg = synk(r, ''); satt_cell(pg, LJUD, False); synka(pg, 2); lika(ljud(pg), []); lika(pg.evaluate('__T.SYNC.last.fraga'), []); satt_cell(pg, LJUD, True); synka(pg, 2); lika(ljud(pg), [('', '5000')])
    pg = synk(r, '', gage(gage='7777', otRate='600')); satt_cell(pg, LJUD, False); synka(pg, 2); lika(ljud(pg), [('', '7777')]); lika(len(pg.evaluate('__T.SYNC.last.fraga')), 1)

@test('Personal och synk: borttaget namn i arket behåller beloppen, och nytt namn fyller den tomma raden')
def _(r):
    pg = synk(r, st=gage(gage='7777')); satt_cell(pg, NAMN, 'Ej Bokad'); synka(pg, 2); lika(ljud(pg), [('', '7777')]); lika(cell(pg, LJUD), True); satt_cell(pg, NAMN, 'Bo Ljud'); synka(pg, 2); lika(ljud(pg), [('Bo Ljud', '7777')])
    satt_cell(pg, NAMN, 'Bo Ljud, Anna Ljud'); synka(pg, 2); lika(ljud(pg), [('Bo Ljud', '7777'), ('Anna Ljud', '5000')])

@test('Personal och synk: urkryssning i kalendern kryssar ur och tömmer namnet i arket')
def _(r):
    pg = synk(r); redigera(pg, "v.staff=v.staff.filter(x=>x.cat!=='sound')"); synka(pg); lika(cell(pg, LJUD) or False, False); assert cell(pg, NAMN) in (None, ''); lika(pg.evaluate('__T.SYNC.last.fraga'), [])
