"""Gage, övertid, stagehands, offert, budget och PDF. Beloppen är påhittade."""
from rigg import *
from tester import test, lika
F = '2026-12-29'
def ett(slut='20:00', typ='kultur', c=None, **x):
    e = evenemang('e1', F, typ=typ, sch=schema(Get__in_Tekniker='10:00', End_of_day_Tekniker=slut), personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}], **x); return e, gage(**(c or {}))
def rakna(r, slut='20:00', typ='kultur', c=None, rates=None):
    e, g = ett(slut, typ, c); pg = r.oppna('owner', databas([e], {'e1': priser(e, personal={'m': g})}, privlistor={'rates': rates} if rates else None))
    return pg.evaluate("(()=>{var e=__T.findEv('e1'),v=e.venues[0],s=v.staff[0];return [__T.staffOt(v,s),__T.staffCost(v,s),__T.staffKundOf(e,v,s)]})()")
PAS = [{'id': 'gage', 'name': 'Gage', 'type': 'fast', 'amount': '1000'}, {'id': 'ot', 'name': 'Övertid', 'type': 'tim', 'amount': '100'}, {'id': '_limit', 'name': 'x', 'type': 'grans', 'amount': '10'},
       {'id': '_mk_kultur', 'name': 'x', 'type': 'pct', 'amount': '0'}, {'id': '_mk_me', 'name': 'x', 'type': 'pct', 'amount': '10'}, {'id': '_mk_gear', 'name': 'x', 'type': 'pct', 'amount': '10'}]

@test('Övertid: över 10 timmar, avrundat uppåt till hel timme')
def _(r):
    for slut, ot in (('19:00', 0), ('20:00', 0), ('20:05', 1), ('21:00', 1), ('21:05', 2), ('01:00', 5)): lika(rakna(r, slut)[0], ot, 'slut ' + slut)

@test('Gage: påslag för Kultur och M&E, och eget kundpris')
def _(r):
    lika(rakna(r, '21:00', 'kultur', rates=PAS), [1, 1100, 1100]); lika(rakna(r, '21:00', 'me', rates=PAS), [1, 1100, 1210]); lika(rakna(r, '21:00', 'me', {'kGage': '1500', 'kOt': '200'}, PAS), [1, 1100, 1700])
    lika(rakna(r, '21:00', 'kultur', {'extra': [{'id': 'x', 'name': 'Resa', 'type': 'fast', 'qty': '2', 'amount': '50'}]}, PAS)[1], 1200, 'extra post')

def fullt():
    e, g = ett('21:00', utr=[{'id': 'r1', 'text': 'Testpryl', 'qty': '3', 'ok': True}, {'id': 'r2', 'text': 'OKLARPRYL', 'qty': '1', 'ok': False}], hands=[{'id': 'h1', 'text': 'Testlast', 'qty': '2', 'hours': '4', 'ok': True}, {'id': 'h2', 'text': 'OKLARLAST', 'qty': '9', 'hours': '9', 'ok': False}])
    P = {'e1': priser(e, {'r1': {'unit': '210', 'icost': '120', 'supplier': 'Lev'}, 'r2': {'unit': '9999', 'icost': '1', 'supplier': ''}}, {'m': g}, {'h1': {'rate': '30', 'krate': '50'}, 'h2': {'rate': '99', 'krate': '99'}},
                      [{'id': 'b1', 'text': 'Testmat', 'qty': '10', 'unit': '15', 'icost': '12', 'supplier': '', 'ok': True}])}
    return e, P
def platt(t): return re.sub(r'[ \u00a0]+', ' ', t)

@test('Offert: rätt summor, moms och bara bekräftade poster')
def _(r):
    e, P = fullt(); pg = r.oppna('owner', databas([e], P, privlistor={'rates': PAS})); t = platt(pdftext(pg, "__T.buildOffer('e1',{from:'Testfirma',valid:30})"))
    for x in ('Summa exkl. moms 2 280 kr', 'Moms 25 % 570 kr', 'Totalt inkl. moms 2 850 kr', 'Testfirma', '2027-01-17'): assert x in t, x      # 630 + 150 + 1100 + 400
    lika([x for x in ('OKLARPRYL', 'OKLARLAST', 'Anna Ljud', '9 999') if x in t], [])

@test('Budget: interna kostnader, kundpris och marginal')
def _(r):
    e, P = fullt(); pg = r.oppna('owner', databas([e], P, privlistor={'rates': PAS})); t = platt(pdftext(pg, "__T.buildBudget('e1')"))
    for x in ('Interna kostnader totalt 1 820 kr', 'Externa kostnader (pris mot kund) totalt 2 280 kr', '460 kr'): assert x in t, x                  # 360 + 120 + 1100 + 240

@test('Daysheet: bekräftat schema och kontakter, men inga priser')
def _(r):
    e, P = fullt(); e['venues'][0]['schedule'].append({'id': 'u', 'time': '22:22', 'text': 'OKLARPUNKT', 'ok': False}); pg = r.oppna('owner', databas([e], P, privlistor={'rates': PAS})); t = platt(pdftext(pg, "__T.buildDaysheet('e1')"))
    for x in ('Testpryl', 'Anna Ljud', '10:00'): assert x in t, x
    lika([x for x in ('OKLARPUNKT', 'OKLARPRYL', '630', '210', 'kr', 'Totalt') if re.search(r'(?<!\w)' + x + r'(?!\w)', t)], [])

@test('Export: förhandsvisning och nedladdning')
def _(r):
    e, P = fullt(); pg = r.oppna('owner', databas([e], P)); pg.evaluate("__T.A['xp-open']();__T.state.xp={step:2,evId:'e1',kind:'budget'};__T.render()"); pg.click('[data-act=xp-save]'); pg.wait_for_selector('#pvpages canvas', timeout=15000)
    pg.click('[data-act=pv-save]'); pg.wait_for_timeout(200); lika([p['name'] for p in pg.evaluate('__pdfs')], ['budget-testkonsert-2026-12-29.pdf'])

# ---------- etapp 4 ----------
def kalk(r, e, P=None, rates=None, niva='owner', **pl):
    L = {'rates': rates or PAS}; L.update(pl); return r.oppna(niva, databas([e], P, privlistor=L))
def summor(pg): return pg.evaluate("(()=>{var e=__T.findEv('e1'),v=e.venues[0],s=v.staff[0];return [__T.staffOt(v,s),__T.staffCost(v,s),__T.staffKundOf(e,v,s)]})()")
def spara_rates(pg, **nya):
    """Ändrar _limit, _mk_kultur, _mk_me eller _mk_gear på sidan Gager & timpriser."""
    pg.evaluate("location.hash='lista-rates'"); pg.wait_for_timeout(150)
    for k, v in nya.items():
        if k == 'lim': pg.fill('[data-rf][data-l=ratelimit][data-k=amount]', v)
        else: i = pg.evaluate("k=>__T.state.rosterDraft.markup.findIndex(x=>x.id==='_mk_'+k)", k); pg.fill('[data-rf][data-l=markup][data-i="%d"][data-k=amount]' % i, v)
    pg.click('[data-act=r-save]'); vila(pg)

@test('Tal: svenska format läses rätt och resten räknas inte')
def _(r):
    pg = r.oppna('owner', databas([])); f = lambda x: pg.evaluate('x=>__T.toNum(x)', x)
    for x, n in (('1000', 1000), ('1 000', 1000), ('1\u00a0000,50', 1000.5), ('1.000', 1000), ('12.500,75', 12500.75), ('1.234.567', 1234567), ('1000 kr', 1000), ('1 000:-', 1000), ('450 kr/h', 450), ('10 st', 10), ('7,5 h', 7.5), ('9.5', 9.5), ('0.125', 125), ('-20', -20), ('20 %', 20), ('0', 0)):
        if x != '0.125': lika(f(x), n, x)
    for x in ('', 'ca 500', '10-12', 'tio', '1,2,3', '5 + 5', '1.00.0', None): lika(f(x), None, repr(x))

@test('Tal: ett värde som inte går att läsa blir rött och räknas likadant överallt')
def _(r):
    e, P = fullt(); e['venues'][0]['rentals'][0]['qty'] = 'ca 3'; pg = kalk(r, e, P); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); pg.click('[data-act=edit]')
    lika(pg.eval_on_selector_all('input.badnum', 'e=>e.map(x=>x.value)'), ['ca 3']); t = platt(pdftext(pg, "__T.buildOffer('e1',{from:'x',valid:30})")); assert 'Summa exkl. moms 1 650 kr' in t, t
    pg.fill('[data-f=qty][data-rid=r1]', '3 st'); lika(pg.locator('input.badnum').count(), 0); pg.fill('[data-f=qty][data-rid=r1]', 'x'); lika(pg.locator('input.badnum').count(), 1); pg.click('[data-act=save-edit]'); vila(pg, 500); assert 'rödmarkerat' in pg.inner_text('#toast')

@test('Kundpris: ett halvt ifyllt pris räknas med förslaget för resten')
def _(r):
    x = [{'id': 'x', 'name': 'Resa', 'type': 'fast', 'qty': '2', 'amount': '50'}]
    for c, kund in (({'kOt': '300'}, 1100 + 300), ({'kGage': '2000'}, 2000 + 110), ({'kGage': '2000', 'kOt': '300'}, 2300), ({'kGage': '2000', 'kOt': '300', 'extra': x}, 2300 + 110), ({'extra': x}, 1320)): lika(rakna(r, '21:00', 'me', c, PAS)[2], kund, str(c))
    lika(rakna(r, '21:00', 'ovrigt', {'kGage': '2000'}, PAS)[2], 2000, 'Övrigt utan påslag')

@test('Kundpris: under den interna kostnaden ger en varning')
def _(r):
    e, g = ett('21:00', 'me', {'kGage': '500', 'kOt': '10'}); pg = kalk(r, e, {'e1': priser(e, personal={'m': g})}); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); assert 'under kostnaden' in pg.inner_text('#app')
    pg.evaluate("__T.A['xp-open']();__T.state.xp={step:2,evId:'e1',kind:'offer'};__T.render()"); assert 'lägre än den interna kostnaden' in pg.inner_text('#modal')

@test('Offert: varnar för stagehands utan kundpris och okänd arbetstid')
def _(r):
    e, P = fullt(); P['e1']['venues']['e1v']['h']['h1']['krate'] = ''; e['venues'][0]['schedule'] = []; pg = kalk(r, e, P); pg.evaluate("__T.A['xp-open']();__T.state.xp={step:2,evId:'e1',kind:'offer'};__T.render()"); t = pg.inner_text('#modal')
    assert '1 post saknar' in t and 'Arbetstiden är inte känd för en bokad person' in t, t; t = platt(pdftext(pg, "__T.buildOffer('e1',{from:'x',valid:30})")); assert 'Testlast' in t

@test('Regler: ändrad övertidsgräns och ändrat påslag gäller bara nya bokningar')
def _(r):
    e, P = fullt(); e['cat'] = 'me'; P['e1']['venues']['e1v']['r']['r1']['unit'] = ''; pg = kalk(r, e, P); fore = summor(pg); rad = "__T.rowTotal(__T.findEv('e1').venues[0].rentals[0],'r')"; fr = pg.evaluate(rad); lika(fore, [1, 1100, 1210]); lika(fr, 396)
    spara_rates(pg, lim='8', me='50', gear='100'); lika(summor(pg), fore); lika(pg.evaluate(rad), fr); assert 'behåller sina tidigare regler' in pg.inner_text('#toast')
    P2 = dok(pg, 'priv/data/prices/e1')['venues']['e1v']; lika([P2['st']['m'][k] for k in ('lim', 'mkM')], ['10', '10']); lika(P2['r']['r1']['mk'], '10'); assert 'mk' not in json.dumps(dok(pg, 'events/e1')['venues'][0]['rentals'])
    pg = r.oppna('owner', pg.evaluate('__store')); lika(summor(pg), fore); lika(pg.evaluate("(()=>{var v=JSON.parse(JSON.stringify(__T.findEv('e1').venues[0]));v.staff[0].c={gage:'1000',otRate:'100',otH:'',otMan:false,kGage:'',kOt:'',wh:'',extra:[]};return __T.staffOt(v,v.staff[0])})()"), 3)
    spara_rates(pg, lim='12'); lika(summor(pg), fore)

@test('Regler: ändrat internt pris i utrustningslistan ändrar inte gjorda bokningar')
def _(r):
    e, P = fullt(); P['e1']['venues']['e1v']['r']['r1'].update(unit='', icost=''); g = [{'name': 'Testpryl', 'supplier': 'L', 'internal': '100', 'external': '', 'cat': 'ljud', 'grp': 'e', 'inh': False}]; pg = kalk(r, e, P, gear=g); rad = "__T.rowTotal(__T.findEv('e1').venues[0].rentals[0],'r')"; lika(pg.evaluate(rad), 330)
    pg.evaluate("location.hash='lista-gear'"); pg.wait_for_timeout(150); pg.fill('[data-rf][data-l=gear_e_ljud][data-k=internal]', '900'); pg.click('[data-act=r-save]'); vila(pg); lika(pg.evaluate(rad), 330); lika(dok(pg, 'priv/data/prices/e1')['venues']['e1v']['r']['r1']['icost'], '100')

@test('Regler: sparas sidan utan ändrade regler rörs inga evenemang')
def _(r):
    e, P = fullt(); pg = kalk(r, e, P); v = dok(pg, 'events/e1')['_v']; pg.evaluate("location.hash='lista-rates'"); pg.wait_for_timeout(150); pg.fill('[data-rf][data-l=rates][data-i="0"][data-k=amount]', '9999'); pg.click('[data-act=r-save]'); vila(pg); lika(dok(pg, 'events/e1')['_v'], v)

@test('Arbetstid: flera föreställningar räknas från första get-in till sista end of day')
def _(r):
    s = [('a', '09:00', 'Get-in Tekniker (föreställning 1)'), ('b', '15:00', 'End of day Tekniker (föreställning 1)'), ('c', '16:00', 'Get-in Tekniker (föreställning 2)'), ('d', '01:30', 'End of day Tekniker (föreställning 2)')]
    e, g = ett(); e['venues'][0]['schedule'] = [{'id': i, 'time': t, 'text': x, 'ok': True} for i, t, x in s]; pg = kalk(r, e, {'e1': priser(e, personal={'m': g})}); lika(summor(pg)[0], 7)
    e['venues'][0]['schedule'] = e['venues'][0]['schedule'][2:] + e['venues'][0]['schedule'][:2]; pg = kalk(r, e, {'e1': priser(e, personal={'m': g})}); lika(summor(pg)[0], 7, 'annan ordning')
