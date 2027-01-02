"""Vad Admin, Projektledare och Tekniker ser och kan göra."""
from rigg import *
from tester import test, lika
F = '2026-12-29'
E1 = evenemang('e1', F, sch=schema(Get__in_Tekniker='10:00', Doors='19:00') + [{'id': 'u', 'time': '21:21', 'text': 'OKLARPUNKT', 'ok': False}], personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}],
               utr=[{'id': 'r1', 'text': 'Testpryl', 'qty': '2', 'ok': True}, {'id': 'r2', 'text': 'OKLARPRYL', 'qty': '1', 'ok': False}], hands=[{'id': 'h', 'text': 'Testlast', 'qty': '2', 'hours': '4', 'ok': True}])
P = {'e1': priser(E1, {'r1': {'unit': '77177', 'icost': '33133', 'supplier': 'TESTLEV'}}, {'m': gage(gage='54325', otRate='98789')}, {'h': {'rate': '65456', 'krate': '87678'}})}
BELOPP = ['77177', '77 177', '33133', '33 133', '54325', '54 325', '98789', '98 789', '65456', '65 456', '87678', '87 678', 'TESTLEV']
def visa(r, niva):
    pg = r.oppna(niva, databas([E1], P)); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); return pg
def knappar(pg): return set(pg.eval_on_selector_all('#app [data-act]', 'e=>e.map(x=>x.dataset.act)'))

@test('Utan rätt att ändra: kalendern visar och hämtar ingenting')
def _(r):
    pg = r.oppna('view', databas([E1], P)); t = pg.inner_text('#app'); assert 'inte öppen för dig' in t and 'Testkonsert' not in t
    lika(pg.evaluate('[Object.keys(__T.SRV.ev),Object.keys(__T.SRV.ls),Object.keys(__T.SRV.pr),Object.keys(__T.SRV.pl)]'), [[], [], [], []]); lika(knappar(pg), set()); lika(pg.fel, [])

@test('Projektledare: får inga länkkoder, och bara Admin läser synkens logg')
def _(r):
    pg = r.oppna('interact', databas([E1], P)); lika([x for x in (KOD_A, KOD_B) if x in pg.evaluate('JSON.stringify(__T.SRV)+JSON.stringify(__T.state.techs)')], []); assert pg.evaluate('__T.state.techs.sound.length') == 2
    r2 = {x[0]: x[1:] for x in RULES}; lika(r2['lists/crew'], ['admin', 'admin']); lika(r2['sync'], ['admin', 'admin']); lika([k for k, v in r2.items() if v[0] == 'view' or v[1] == 'view'], [])

@test('Admin: Visa som Tekniker visar inga priser')
def _(r):
    pg = visa(r, 'owner'); assert '77 177' in pg.inner_text('#app'); pg.click('[data-act=view-as]'); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); t = pg.inner_text('#app'); assert 'Testpryl' in t
    lika([b for b in BELOPP if b in t], []); assert 'Budget' not in t

@test('Tekniker: ser bekräftat men inte obekräftat på skärmen')
def _(r):
    pg = visa(r, 'owner'); pg.click('[data-act=view-as]'); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); t = pg.inner_text('#app'); assert 'Testpryl' in t and '10:00' in t
    lika([x for x in ('OKLARPUNKT', 'OKLARPRYL') if x in t], [])

@test('Tekniker: kan bara läsa och exportera daysheet')
def _(r):
    pg = visa(r, 'owner'); pg.click('[data-act=view-as]'); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); lika(knappar(pg) & {'edit', 'new', 'ask-del', 'mail-open', 'menu-open', 'sync-panel'}, set())
    pg.click('[data-act=xp-open]'); lika(pg.eval_on_selector_all('#modal [data-act=xp-kind]', 'e=>e.map(x=>x.dataset.k)'), ['day'])

@test('Projektledare: ser priser och kan redigera, men har inga Admin-knappar')
def _(r):
    pg = visa(r, 'interact'); lika(pg.evaluate('__T.state.role'), 'pl'); t = pg.inner_text('#app'); assert '77 177' in t and '54 325' in t
    k = knappar(pg); assert 'edit' in k; lika(k & {'ask-del', 'menu-open', 'sync-panel', 'view-as'}, set())
    for h in ('lista-techs', 'lista-rates', 'lista-gear', 'statistik'):
        pg.evaluate("location.hash='%s'" % h); pg.wait_for_timeout(80); assert pg.evaluate('__T.state.view') not in ('roster', 'stats'), h

@test('Projektledare: daysheet, offert och budget')
def _(r):
    pg = visa(r, 'interact'); pg.click('[data-act=xp-open]'); lika(pg.eval_on_selector_all('#modal [data-act=xp-kind]', 'e=>e.map(x=>x.dataset.k)'), ['day', 'offer', 'budget'])

@test('Projektledare: skapar och ändrar evenemang med priser')
def _(r):
    pg = r.oppna('interact', databas([E1], P)); pg.click('[data-act=new]'); pg.fill('#f-date', '2026-12-30'); pg.fill('#f-name', 'Nytt test'); pg.click('[data-act=vtoggle][data-k=kagel]'); pg.click('[data-act=pick][data-cat=me]'); pg.click('[data-act=create]'); vila(pg)
    ny = [k for k, v in pg.evaluate('__store').items() if k.startswith('events/') and v['name'] == 'Nytt test']; lika(len(ny), 1); assert dok(pg, ny[0].replace('events/', 'priv/data/prices/'))
    redigera(pg, "d.name='Ändrat';v.rentals[0].unit='123'"); lika(dok(pg, 'events/e1')['name'], 'Ändrat'); lika(dok(pg, 'priv/data/prices/e1')['venues']['e1v']['r']['r1']['unit'], '123')

@test('Priser sparas aldrig i den del av databasen som alla kan läsa')
def _(r):
    pg = visa(r, 'owner'); redigera(pg, "d.name='Sparat'"); s = json.dumps(dok(pg, 'events/e1'), ensure_ascii=False)
    lika([b for b in BELOPP if b in s], []); lika([f for f in ('"unit"', '"icost"', '"supplier"', '"rate"', '"krate"', '"c"') if f in s], [])
    p = dok(pg, 'priv/data/prices/e1')['venues']['e1v']; lika(p['st']['m']['gage'], '54325'); lika(p['h']['h']['krate'], '87678')

@test('Admin: alla sidor öppnas utan fel')
def _(r):
    pg = visa(r, 'owner'); assert {'edit', 'ask-del', 'menu-open', 'sync-panel'} <= knappar(pg)
    for h in ('lista-techs', 'lista-rates', 'lista-org', 'lista-house', 'lista-gear', 'lista-hosp', 'statistik', 'venue', 'dag-' + F, 'kalender'):
        pg.evaluate("location.hash='%s'" % h); pg.wait_for_timeout(80); assert len(pg.inner_text('#app')) > 60, h
    for a in ('sync-panel', 'trash-open', 'xp-open'): pg.evaluate("__T.A['%s']()" % a); assert pg.inner_text('#modal'), a
    lika(pg.fel, [])
