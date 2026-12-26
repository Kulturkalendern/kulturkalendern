"""Spara, konflikter, papperskorg, listor och mappar i Drive."""
from rigg import *
from tester import test, lika
F = '2026-12-29'
def E(): return evenemang('e1', F, sch=schema(Get__in_Tekniker='10:00'), personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}])
def till(pg, id='e1'): pg.evaluate("i=>__T.nav('event',{id:i,sel:__T.findEv(i).date})", id)

@test('En ändring skriver inte över en nyare version från en annan flik')
def _(r):
    pg = r.oppna('owner', databas([E()])); till(pg); pg.click('[data-act=edit]'); pg.fill('#f-ename', 'Mitt namn')
    pg.evaluate("(()=>{var d=JSON.parse(JSON.stringify(__store['events/e1']));d._v=2;d.name='Annans namn';__store['events/e1']=d;__emit('events');})()"); pg.wait_for_timeout(80)
    pg.click('[data-act=save-edit]'); vila(pg); lika(dok(pg, 'events/e1')['name'], 'Annans namn'); assert pg.inner_text('#modal')

@test('En ändring stoppas även när fliken inte har hunnit få den nyare versionen')
def _(r):
    pg = r.oppna('owner', databas([E()])); till(pg); pg.click('[data-act=edit]'); pg.fill('#f-ename', 'Mitt namn')
    pg.evaluate("(()=>{var d=JSON.parse(JSON.stringify(__store['events/e1']));d._v=2;d.name='Annans namn';__store['events/e1']=d;})()")
    pg.click('[data-act=save-edit]'); vila(pg); lika(dok(pg, 'events/e1')['name'], 'Annans namn'); assert pg.evaluate('__T.state.editing')

@test('Ett evenemang som inte kunde sparas ligger kvar i redigeringsläget')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("()=>{window.__fail=p=>p.indexOf('events/')===0}"); till(pg); pg.click('[data-act=edit]'); pg.fill('#f-ename', 'Nytt'); pg.click('[data-act=save-edit]'); vila(pg)
    assert pg.evaluate('__T.state.editing'); lika(pg.input_value('#f-ename'), 'Nytt'); lika(dok(pg, 'events/e1')['name'], 'Testkonsert')

@test('Borttaget evenemang hamnar i papperskorgen och kan återställas, och Drive rörs inte')
def _(r):
    pg = r.oppna('owner', databas([E()]), kalkylark()); pg.evaluate('__drive.log.length=0'); till(pg); pg.click('[data-act=ask-del]'); pg.click('#modal [data-act=del]'); vila(pg)
    assert dok(pg, 'events/e1')['del']; lika([x[0] for x in pg.evaluate('__drive.log') if x[0] != 'get_file_metadata'], [])
    pg.evaluate("__T.A['trash-open']()"); pg.click('[data-act=trash-restore]'); vila(pg); assert 'del' not in dok(pg, 'events/e1'); assert dok(pg, 'priv/data/prices/e1')

@test('Genomförda evenemang kan inte tas bort')
def _(r):
    pg = r.oppna('owner', databas([evenemang('e1', '2026-12-01')])); till(pg); lika(pg.locator('#app [data-act=ask-del]').count(), 0)

@test('Nytt evenemang får en mapp i rätt månad i Drive')
def _(r):
    pg = r.oppna('owner', databas([]), kalkylark()); pg.click('[data-act=new]'); pg.fill('#f-date', '2027-03-05'); pg.fill('#f-name', 'Mapptest'); pg.click('[data-act=vtoggle][data-k=stora]'); pg.click('[data-act=pick][data-cat=kultur]'); pg.click('[data-act=create]'); vila(pg, 650)
    f = pg.evaluate('Object.values(__drive.files)'); m = {x['id']: x for x in f}; ny = [x for x in f if 'Mapptest' in x['title']]; lika(len(ny), 1)
    lika(m[ny[0]['parentId']]['title'], 'Mars'); lika(m[m[ny[0]['parentId']]['parentId']]['title'], 'Södra Teatern 2027')

@test('Dubbelbokad lokal ger en varning innan evenemanget skapas')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.click('[data-act=new]'); pg.fill('#f-date', F); pg.fill('#f-name', 'Krock'); pg.click('[data-act=vtoggle][data-k=stora]'); pg.click('[data-act=pick][data-cat=kultur]'); pg.click('[data-act=create]'); vila(pg)
    assert 'redan bokad' in pg.inner_text('#modal'); lika(sum(k.startswith('events/') for k in pg.evaluate('Object.keys(__store)')), 1)

@test('Listor sparas från menyn')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("location.hash='lista-org'"); pg.wait_for_timeout(100); pg.click('[data-act=r-add][data-l=org]'); pg.fill('[data-rf][data-l=org][data-i="1"][data-k=company]', 'Nytt bolag'); pg.click('[data-act=r-save]'); vila(pg)
    lika(sorted(x['company'] for x in dok(pg, 'lists/org')['items']), ['Nytt bolag', 'Testbolaget'])

# ---------- etapp 3 ----------
def lista(pg, l): pg.evaluate("location.hash='lista-%s'" % l); pg.wait_for_timeout(120)
def annan(pg, sokvag, js):
    """En annan flik sparar: js ändrar dokumentet d, och den här fliken får veta det om emit är kvar."""
    pg.evaluate("([p,js])=>{var d=JSON.parse(JSON.stringify(__store[p]));(new Function('d',js))(d);if(d.items){d.v=(d.v||0)+1;}__store[p]=d;}", [sokvag, js])
def emit(pg, c): pg.evaluate("c=>__emit(c)", c); pg.wait_for_timeout(80)
def rad(pg, l, i, k, v): pg.fill('[data-rf][data-l=%s][data-i="%d"][data-k=%s]' % (l, i, k), v)
def oppna_red(pg): till(pg); pg.click('[data-act=edit]')

@test('Kontakt: arrangör och husansvarig som läggs till vid redigering sparas i listorna')
def _(r):
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, databas([E()])); oppna_red(pg); pg.click('[data-act=row-add][data-l=k]'); pg.fill('[data-f=kc]', 'Nya Bolaget'); pg.fill('[data-f=kn]', 'Nils Ny'); pg.click('[data-act=org-save]'); pg.fill('[data-f=kp]', '000-999')
        pg.fill('[data-f=hn]', 'Harry Hus'); pg.click('[data-act=house-save]'); assert 'Läggs i listan när du sparar' in pg.inner_text('#app'); lika(len(dok(pg, 'lists/org')['items']), 1)
        pg.click('[data-act=save-edit]'); vila(pg, 500); lika([(x['company'], x['name'], x['phone']) for x in dok(pg, 'lists/org')['items']], [('Nya Bolaget', 'Nils Ny', '000-999'), ('Testbolaget', 'Olle Org', '000-444')], niva)
        lika([x['name'] for x in dok(pg, 'lists/house')['items']], ['Hanna Hus', 'Harry Hus'], niva); assert 'Nya Bolaget' in json.dumps(dok(pg, 'events/e1')); lika(pg.fel, [])

@test('Kontakt: avbryts redigeringen hamnar inget i listan')
def _(r):
    pg = r.oppna('owner', databas([E()])); oppna_red(pg); pg.fill('[data-f=hn]', 'Harry Hus'); pg.click('[data-act=house-save]'); pg.click('[data-act=cancel-edit]'); pg.click('[data-act=discard]'); redigera(pg, "d.name='X'"); lika(len(dok(pg, 'lists/house')['items']), 1)

@test('Kontakt: Projektledaren kan inte ändra en post som redan finns')
def _(r):
    pg = r.oppna('interact', databas([E()])); oppna_red(pg); pg.fill('[data-f=hn]', 'Hanna Hus'); pg.fill('[data-f=hp]', '000-000'); pg.click('[data-act=house-save]'); pg.click('[data-act=save-edit]'); vila(pg, 500); lika(dok(pg, 'lists/house')['items'][0]['phone'], '000-555')

@test('Lista: kan den inte sparas ligger ändringarna kvar som osparade')
def _(r):
    pg = r.oppna('owner', databas([E()])); lista(pg, 'org'); rad(pg, 'org', 0, 'phone', '123'); pg.evaluate("()=>{window.__fail=p=>p.indexOf('lists/')===0}"); pg.click('[data-act=r-save]'); vila(pg)
    assert pg.is_enabled('[data-act=r-save]'); lika(pg.input_value('[data-rf][data-l=org][data-k=phone]'), '123'); pg.evaluate("()=>{window.__fail=null}"); pg.click('[data-act=r-save]'); vila(pg); lika(dok(pg, 'lists/org')['items'][0]['phone'], '123'); assert pg.is_disabled('[data-act=r-save]')

@test('Venue-fliken: kan den inte sparas ligger texten kvar')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("location.hash='venue'"); pg.wait_for_timeout(100); pg.click('[data-act=v-edit][data-k=house]'); pg.fill('#vf-codes', 'NYTT'); pg.evaluate("()=>{window.__fail=p=>p.indexOf('lists/')===0}"); pg.click('[data-act=v-save]'); vila(pg); lika(pg.input_value('#vf-codes'), 'NYTT')
    pg.evaluate("()=>{window.__fail=null}"); pg.click('[data-act=v-save]'); vila(pg); lika(dok(pg, 'lists/venueinfo')['items'][0]['codes'], 'NYTT')

@test('Venue-fliken: skriver inte över någon annans text utan att fråga')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("location.hash='venue'"); pg.wait_for_timeout(100); pg.click('[data-act=v-edit][data-k=house]'); pg.fill('#vf-codes', 'MIN'); annan(pg, 'lists/venueinfo', "d.items[0].codes='DERAS'"); emit(pg, 'lists'); pg.click('[data-act=v-save]'); vila(pg)
    lika(dok(pg, 'lists/venueinfo')['items'][0]['codes'], 'DERAS'); assert 'Någon annan' in pg.inner_text('#app'); pg.click('[data-act=v-save]'); vila(pg); lika(dok(pg, 'lists/venueinfo')['items'][0]['codes'], 'MIN')

@test('Lista: två som ändrar olika rader samtidigt får med bådas ändringar')
def _(r):
    pg = r.oppna('owner', databas([E()])); lista(pg, 'techs'); rad(pg, 'sound', 1, 'phone', '777'); annan(pg, 'lists/sound', "d.items.push({name:'Dan Ny',phone:'1',email:''});d.items[0].phone='888'"); emit(pg, 'lists'); pg.click('[data-act=r-save]'); vila(pg)
    lika({x['name']: x['phone'] for x in dok(pg, 'lists/sound')['items']}, {'Anna Ljud': '888', 'Bo Ljud': '777', 'Dan Ny': '1'}); assert 'Dan Ny' in pg.eval_on_selector_all('[data-rf][data-k=name]', 'e=>e.map(x=>x.value)')

@test('Lista: har den andra flikens ändring inte kommit fram stoppas sparningen')
def _(r):
    pg = r.oppna('owner', databas([E()])); lista(pg, 'techs'); rad(pg, 'sound', 1, 'phone', '777'); annan(pg, 'lists/sound', "d.items.push({name:'Dan Ny',phone:'1',email:''})"); pg.click('[data-act=r-save]'); vila(pg); lika(len(dok(pg, 'lists/sound')['items']), 3); assert pg.is_enabled('[data-act=r-save]')
    emit(pg, 'lists'); pg.click('[data-act=r-save]'); vila(pg); lika({x['name']: x['phone'] for x in dok(pg, 'lists/sound')['items']}, {'Anna Ljud': '000-111', 'Bo Ljud': '777', 'Dan Ny': '1'})

@test('Lista: har samma rad ändrats på båda håll får man välja')
def _(r):
    for val, ska in (('r-tvinga', '777'), ('r-cancel', '888')):
        pg = r.oppna('owner', databas([E()])); lista(pg, 'techs'); rad(pg, 'sound', 1, 'phone', '777'); annan(pg, 'lists/sound', "d.items[1].phone='888'"); emit(pg, 'lists'); pg.click('[data-act=r-save]'); vila(pg); lika(dok(pg, 'lists/sound')['items'][1]['phone'], '888'); assert 'Någon annan' in pg.inner_text('#app')
        pg.click('[data-act=%s]' % val); vila(pg); lika(dok(pg, 'lists/sound')['items'][1]['phone'], ska); lika(pg.input_value('[data-rf][data-l=sound][data-i="1"][data-k=phone]'), ska)

@test('Lista: en borttagen rad kommer inte tillbaka när någon annan sparar')
def _(r):
    pg = r.oppna('owner', databas([E()])); lista(pg, 'techs'); rad(pg, 'sound', 0, 'phone', '777'); annan(pg, 'lists/sound', "d.items.splice(1,1)"); emit(pg, 'lists'); pg.click('[data-act=r-save]'); vila(pg); lika([x['name'] for x in dok(pg, 'lists/sound')['items']], ['Anna Ljud'])

@test('Alla listor kan sparas utan att något annat ändras')
def _(r):
    pl = {'gear': [{'name': 'Pryl', 'supplier': 'Lev', 'internal': '10', 'external': '20', 'cat': 'ljud', 'grp': 'e'}], 'hosp': [{'name': 'Frukt', 'supplier': '', 'internal': '1', 'external': '2', 'cat': 'mat'}], 'rates': [{'id': 'gage', 'name': 'Gage', 'type': 'fast', 'amount': '5000'}]}
    for l, f, k in (('rates', 'rates', 'amount'), ('gear', 'gear_e_ljud', 'external'), ('hosp', 'hosp_mat', 'external'), ('house', 'house', 'phone')):
        pg = r.oppna('owner', databas([E()], privlistor=pl)); fore = pg.evaluate('__store'); lista(pg, l); rad(pg, f, 0, k, '4711'); pg.click('[data-act=r-save]'); vila(pg); efter = pg.evaluate('__store')
        lika([x for x in efter if not x.startswith('ko/') and efter[x] != fore.get(x)], [('lists/' if l == 'house' else 'priv/data/lists/') + l]); assert '4711' in json.dumps(efter); lika(pg.fel, [])

@test('Inget redigeras eller sparas innan priserna är bekräftade')
def _(r):
    pg = r.oppna('owner', databas([E()], {'e1': priser(E(), personal={'m': gage(gage='4321')})})); pg.evaluate('()=>{__T.LOAD.prOk=false}'); till(pg); pg.click('[data-act=edit]'); lika(pg.evaluate('__T.state.editing'), False)
    pg.evaluate("__T.commit(()=>{__T.state.events[0].name='X'},'')"); vila(pg); lika(dok(pg, 'events/e1')['name'], 'Testkonsert'); pg.evaluate('()=>{__T.LOAD.prOk=true}'); redigera(pg, "d.name='Y'"); lika(dok(pg, 'events/e1')['name'], 'Y'); lika(dok(pg, 'priv/data/prices/e1')['venues']['e1v']['st']['m']['gage'], '4321')

@test('Spara ändå räcker en gång')
def _(r):
    pg = r.oppna('owner', databas([E()])); oppna_red(pg); pg.fill('#f-ename', 'Mitt namn'); annan(pg, 'events/e1', "d._v=2;d.name='Annans namn'"); emit(pg, 'events'); pg.click('[data-act=save-edit]'); pg.click('[data-act=v-go]'); vila(pg, 500)
    lika(dok(pg, 'events/e1')['name'], 'Mitt namn'); lika(dok(pg, 'events/e1')['_v'], 3); lika(pg.evaluate('__T.state.editing'), False)

@test('Webbläsaren frågar bara när något är osparat')
def _(r):
    q = "(()=>{var e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented})()"
    pg = r.oppna('owner', databas([E()])); lika(pg.evaluate(q), False); oppna_red(pg); lika(pg.evaluate(q), False); pg.fill('#f-ename', 'X'); lika(pg.evaluate(q), True); pg.click('[data-act=save-edit]'); vila(pg, 500); lika(pg.evaluate(q), False)
    lista(pg, 'org'); lika(pg.evaluate(q), False); rad(pg, 'org', 0, 'phone', '1'); lika(pg.evaluate(q), True); pg.click('[data-act=r-cancel]'); lika(pg.evaluate(q), False)

def manga(n): return [evenemang('e%d' % i, '2027-03-%02d' % (i % 28 + 1), 'Nr %d' % i) for i in range(n)]
@test('Många ändringar sparas flera åt gången, med priserna före evenemanget')
def _(r):
    pg = r.oppna('owner', databas(manga(100)), lat=60); pg.evaluate("()=>{__writes.length=0;window.__t0=performance.now();__T.commit(()=>{__T.state.events.forEach(e=>{e.name+='!'})},'Klart',null,{noSync:true,onDone:()=>{window.__t1=performance.now()}})}")
    sag = False
    for _ in range(400):
        pg.clock.run_for(60); sag = sag or ' av 100' in pg.inner_text('#toast')
        if pg.evaluate('!!window.__t1'): break
    w = [x for x in pg.evaluate('__writes') if not x.startswith('ko/')]; lika(len(w), 200); assert sag
    for i in range(100): assert w.index('priv/data/prices/e%d' % i) < w.index('events/e%d' % i)
    ms = pg.evaluate('__t1-__t0'); assert ms < 5000, ms

@test('Bryts en stor sparning sägs hur mycket som hann sparas')
def _(r):
    pg = r.oppna('owner', databas(manga(40))); pg.evaluate("()=>{window.__fail=p=>p==='events/e20'}"); pg.evaluate("__T.commit(()=>{__T.state.events.forEach(e=>{e.name+='!'})},'Klart',null,{noSync:true})"); vila(pg); t = pg.inner_text('#toast'); assert 'av 40 ändringar sparades' in t, t
    n = sum(v['name'].endswith('!') for k, v in pg.evaluate('__store').items() if k.startswith('events/')); lika(int(re.search(r'(\d+) av 40', t).group(1)), n); lika(sum(e['name'].endswith('!') for e in pg.evaluate('__T.state.events')), n)

@test('Typen kan ändras, och påslaget på personal följer med')
def _(r):
    pg = r.oppna('interact', databas([E()])); oppna_red(pg); pg.select_option('#f-ecat', 'me'); assert 'M&E' in pg.inner_text('.evhead'); pg.click('[data-act=save-edit]'); vila(pg, 500); lika(dok(pg, 'events/e1')['cat'], 'me'); assert dok(pg, 'events/e1')['_ct']

@test('Synk: en ändrad typ skrivs i arket, men arkets egna typer lämnas i fred')
def _(r):
    e = synkevenemang(); pg = r.oppna('owner', databas([e]), kalkylark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2); satt_cell(pg, 'Typ', 'Egen typ'); redigera(pg, "d.name='Nytt'"); synka(pg); lika(cell(pg, 'Typ'), 'Egen typ')
    redigera(pg, "d.cat='me'"); synka(pg); lika(cell(pg, 'Typ'), 'Event'); satt_cell(pg, 'Typ', 'Egen typ'); synka(pg, 2); lika(cell(pg, 'Typ'), 'Egen typ'); lika(dok(pg, 'events/e1')['cat'], 'me')

@test('Sammanslagning av listor: rad för rad, och krock när samma rad berörs')
def _(r):
    pg = r.oppna('owner', databas([E()])); R = lambda n, t='1': {'name': n, 'phone': t}; A, B, C = R('A'), R('B'), R('C')
    def s(bas, min_, live): x = pg.evaluate('a=>__T.slaIhop(a[0],a[1],a[2])', [bas, min_, live]); return x if x is None else sorted(i['name'] + i['phone'] for i in x)
    bas = [A, B]
    lika(s(bas, [A, B, C], [A, B, R('D')]), ['A1', 'B1', 'C1', 'D1']); lika(s(bas, [A], [A, R('B')]), ['A1']); lika(s(bas, [R('A', '2'), B], [A, R('B', '3')]), ['A2', 'B3']); lika(s(bas, [A], [B]), [])
    lika(s(bas, [A], [A]), ['A1']); lika(s(bas, [A, B, C], [A, B, C, R('D')]), ['A1', 'B1', 'C1', 'D1'])
    lika(s(bas, [A, R('B', '2')], [A, R('B', '3')]), None, 'ändrad på båda håll'); lika(s(bas, [A, R('B', '2')], [A]), None, 'ändrad här, borttagen där'); lika(s(bas, [A], [A, R('B', '2')]), None, 'borttagen här, ändrad där')
    lika(s(bas, [A, R('X')], [A, R('Y')]), None, 'två olika nya namn'); lika(s(bas, [A, B, R('C', '2')], [A, B, R('C', '3')]), None, 'samma namn tillagt olika')
