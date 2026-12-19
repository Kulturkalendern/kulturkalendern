"""PDF-filerna: tecken, sidbrytning och färger."""
from rigg import *
from tester import test, lika
from test_pengar import fullt, PAS
F = '2026-12-29'
ZW = '\u202a\u200b'
def sidor(pg, uttryck): return pdftext(pg, uttryck).rstrip('\f').split('\f')
def dag(r, **v):
    e, P = fullt(); e['venues'][0].update(v); return r.oppna('owner', databas([e], P, privlistor={'rates': PAS}))

@test('PDF: namn med ovanliga bokstäver skrivs rätt i alla tre filerna')
def _(r):
    e, P = fullt(); e['name'] = 'Łódź Őrült Žižek → Жук Ωmega “Ĳ” 5 €'; e['venues'][0]['kont']['arr'] = [{'id': 'a', 'company': 'Ştefan İş', 'name': 'Đorđe', 'phone': '1', 'email': ''}]; pg = r.oppna('owner', databas([e], P, privlistor={'rates': PAS}))
    for b in ("__T.buildDaysheet('e1')", "__T.buildOffer('e1',{from:'Ålandsöäå Łuk',valid:30,msg:'Þór'})", "__T.buildBudget('e1')"): t = pdftext(pg, b); assert e['name'] in t, (b, t[:400])
    assert 'Ştefan İş, Đorđe' in pdftext(pg, "__T.buildDaysheet('e1')"); lika(pg.fel, [])

@test('PDF: osynliga tecken och emoji försvinner, och inget blir skräptecken')
def _(r):
    pg = dag(r, guests='Ring ' + ZW + '070-000' + ZW + ' \U0001F3B8 nu', desc='a\u2011b \u5b57 e\u0301 \U0001F468\u200D\U0001F3A4 slut\u00ad'); t = pdftext(pg, "__T.buildDaysheet('e1')"); assert 'Ring 070-000 nu' in t, t; assert 'a-b ? é slut' in t or 'a\u2010b ? é slut' in t, t
    f = lambda x: pg.evaluate('x=>__T.pdfRen(x)', x); lika([f('A\tB'), f('rad1\r\nrad2'), f(None), f('\U0001F3B8 Gig'), f('½ × ≥ 5 %'), f(['a' + ZW, 'b'])], ['A    B', 'rad1\nrad2', '', 'Gig', '½ × ≥ 5 %', ['a', 'b']])

@test('PDF: långa texter fortsätter på nästa sida utan att något försvinner')
def _(r):
    rad = lambda p: '\n'.join('%s%03d' % (p, i) for i in range(150)); pg = dag(r, guests=rad('GÄST'), handsInfo=rad('HAND'), desc=rad('BESK'), techinfo=rad('TEKN'), middag=rad('MIDD')); S = sidor(pg, "__T.buildDaysheet('e1')"); t = '\n'.join(S)
    for p in ('GÄST', 'HAND', 'BESK', 'TEKN', 'MIDD'): lika([i for i in range(150) if '%s%03d' % (p, i) not in t], [], p)
    for i, s in enumerate(S): assert 'Sida %d av %d' % (i + 1, len(S)) in s and len(s.strip().split('\n')) > 3, i
    S = sidor(pg, "__T.buildOffer('e1',{from:'x',valid:30,msg:'%s'})" % '\\n'.join('MSG%03d' % i for i in range(100))); lika([i for i in range(100) if 'MSG%03d' % i not in '\n'.join(S)], [])

@test('PDF: ingen text hamnar utanför sidan')
def _(r):
    pg = dag(r, guests='\n'.join('G%d' % i for i in range(120)))
    d = bytes(pg.evaluate("Array.from(new Uint8Array(__T.buildDaysheet('e1').output('arraybuffer')))"))
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f: f.write(d); f.flush(); b = subprocess.run(['pdftotext', '-bbox', f.name, '-'], capture_output=True, text=True, check=True).stdout
    y = [float(x) for x in re.findall(r'yMax="([\d.]+)"', b)]; x = [float(x) for x in re.findall(r'xMax="([\d.]+)"', b)]; assert max(y) < 842 and max(x) < 596, (max(y), max(x)); assert len(d) < 400000, len(d)

@test('PDF: Övrigt har sin egen färg')
def _(r):
    P = {}
    for k in ('kultur', 'me', 'ovrigt'):
        e, p = fullt(); e['cat'] = k; pg = r.oppna('owner', databas([e], p)); P[k] = pg.evaluate("__T.buildDaysheet('e1').internal.pages[1].filter(x=>/ rg$/.test(x)).join('|')")
    lika(len(set(P.values())), 3, str(P))

@test('Osynliga tecken rensas när de klistras in och när en lista sparas')
def _(r):
    e, P = fullt(); d = databas([e], P); d['lists/org']['items'][0]['phone'] = ZW + '000-444' + ZW; pg = r.oppna('owner', d); pg.evaluate("__T.nav('event',{id:'e1',sel:'%s'})" % F); pg.click('[data-act=edit]'); pg.fill('#f-ename', 'Nytt' + ZW + ' namn'); lika(pg.input_value('#f-ename'), 'Nytt namn'); pg.click('[data-act=save-edit]'); vila(pg, 500); lika(dok(pg, 'events/e1')['name'], 'Nytt namn')
    pg.evaluate("location.hash='lista-org'"); pg.wait_for_timeout(120); pg.fill('[data-rf][data-l=org][data-k=email]', 'ny@example.com'); pg.click('[data-act=r-save]'); vila(pg); lika(dok(pg, 'lists/org')['items'][0]['phone'], '000-444')
