"""Uppdatering av teknikervyn, kön från Projektledaren och personliga länkar."""
from rigg import *
from tester import test, lika
F = '2026-12-29'
def E(namn='Anna Ljud', id='e1', **x): return evenemang(id, F, sch=schema(Get__in_Tekniker='10:00'), personal=[{'id': 'm', 'cat': 'sound', 'name': namn}], **x)
def starter(pg): return pg.evaluate('__fired.length')
def spola(pg, s): pg.clock.run_for(s * 1000); pg.wait_for_timeout(100)
def lager(pg): return pg.evaluate('__store')
def lankar(pg): pg.evaluate("__T.A['roster-open']({getAttribute:()=>'techs'})"); pg.wait_for_timeout(100)
def koder(pg): return {c['name']: c['tok'] for c in dok(pg, 'lists/crew')['items']}
def vantar(pg): s = lager(pg); return s.get('ko/andrad', {}).get('id') != s.get('ko/startad', {}).get('id')
def ta_bort(pg, i=0): pg.click('[data-act=r-del][data-l=sound][data-i="%d"]' % i); pg.click('[data-act=r-save]'); vila(pg)

@test('Länkar: en ny länk startar uppdateringen direkt')
def _(r):
    pg = r.oppna('owner', databas([E()], listor={'crew': []})); lankar(pg); pg.click('[data-act=crew-make][data-n="Anna Ljud"]'); vila(pg)
    lika(starter(pg), 1); assert koder(pg)['Anna Ljud']; lika(vantar(pg), False)

@test('Länkar: flera länkar i rad samlas i en andra uppdatering')
def _(r):
    pg = r.oppna('owner', databas([E()], listor={'crew': []})); lankar(pg)
    for n in ('Anna Ljud', 'Bo Ljud', 'Cia Ljus'): pg.click('[data-act=crew-make][data-n="%s"]' % n); vila(pg)
    lika(starter(pg), 1); assert vantar(pg); spola(pg, 61); lika(starter(pg), 2); lika(vantar(pg), False)

@test('Länkar: stängs fliken före andra uppdateringen startar den när kalendern öppnas igen')
def _(r):
    pg = r.oppna('owner', databas([E()], listor={'crew': []})); lankar(pg)
    for n in ('Anna Ljud', 'Bo Ljud'): pg.click('[data-act=crew-make][data-n="%s"]' % n); vila(pg)
    s = lager(pg); pg = r.oppna('owner', s); spola(pg, 62); lika(starter(pg), 1); lika(vantar(pg), False)

@test('Uppdatering: en sparad ändring glöms inte när fliken stängs')
def _(r):
    pg = r.oppna('owner', databas([E()])); redigera(pg, "d.name='Nytt'"); lika(starter(pg), 0); assert vantar(pg)
    s = lager(pg); pg = r.oppna('owner', s); lika(starter(pg), 0); spola(pg, 40); lika(starter(pg), 1); lika(vantar(pg), False)
    pg = r.oppna('owner', lager(pg)); spola(pg, 1200); lika(starter(pg), 0)

@test('Uppdatering: flera sparningar ger en uppdatering, och nästa tidigast efter en kvart')
def _(r):
    pg = r.oppna('owner', databas([E()])); redigera(pg, "d.name='A'"); redigera(pg, "d.name='B'"); spola(pg, 125); lika(starter(pg), 1)
    redigera(pg, "d.name='C'"); spola(pg, 300); lika(starter(pg), 1); spola(pg, 700); lika(starter(pg), 2); spola(pg, 2000); lika(starter(pg), 2)

@test('Uppdatering: två öppna flikar startar bara en')
def _(r):
    pg = r.oppna('owner', databas([E()])); redigera(pg, "d.name='A'")
    pg.evaluate("(()=>{__store['ko/startad']={id:__store['ko/andrad'].id,t:Date.now()};__emit('ko');})()"); spola(pg, 1200); lika(starter(pg), 0)

@test('Uppdatering: ett misslyckat försök upprepas inte i en slinga men görs om nästa gång')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("()=>{window.__fireFail=1}"); redigera(pg, "d.name='A'"); spola(pg, 125); n = pg.evaluate("__call.filter(x=>x.includes('fire_trigger')).length"); lika(n, 1)
    spola(pg, 2000); lika(pg.evaluate("__call.filter(x=>x.includes('fire_trigger')).length"), 1); assert vantar(pg)
    pg = r.oppna('owner', lager(pg)); spola(pg, 1000); lika(starter(pg), 1)

@test('Uppdatering: evenemang utan någon med länk startar ingen uppdatering')
def _(r):
    pg = r.oppna('owner', databas([E('Cia Ljus')])); redigera(pg, "d.name='A'"); spola(pg, 1200); lika(starter(pg), 0); assert 'ko/andrad' not in lager(pg)

@test('Uppdatering: går det inte att skriva i kön sparas ändringen ändå')
def _(r):
    pg = r.oppna('owner', databas([E()])); pg.evaluate("()=>{window.__fail=p=>p.indexOf('ko/')===0}"); redigera(pg, "d.name='A'"); lika(dok(pg, 'events/e1')['name'], 'A'); spola(pg, 125); lika(starter(pg), 1)

@test('Projektledare: ser vad som väntar och startar inget själv')
def _(r):
    pg = r.oppna('interact', databas([E()])); assert 'väntar på Admin' not in pg.inner_text('#app'); redigera(pg, "p('Get-in Tekniker').time='11:00'"); t = pg.inner_text('#app'); assert 'väntar på Admin' in t, t
    spola(pg, 1200); lika(starter(pg), 0); lika(pg.evaluate('__call.length'), 0); assert vantar(pg) and 'ko/pl-e1' in lager(pg); lika(pg.fel, [])

@test('Projektledarens ändring: Admin för över den till mapp, kalkylark och teknikervy')
def _(r):
    e = synkevenemang(); e['venues'][0]['staff'][0]['name'] = 'Anna Ljud'; ark = kalkylark(Januari=[arkrad('e1', '2027-01-15', **{'Ljud': True})]); ark['tabs'][0]['rows'][1][27] = {'s': 'Anna Ljud'}
    adm = r.oppna('owner', databas([e]), ark); synka(adm, 2); s = lager(adm); a2 = adm.evaluate('__sheet')
    pl = r.oppna('interact', s); redigera(pl, "d.name='Nytt namn';p('Soundcheck').time='15:30'"); s = lager(pl); assert 'ko/pl-e1' in s; lika(s['ko/pl-e1']['old']['name'], 'Testkonsert')
    adm = r.oppna('owner', s, a2); spola(adm, 8); vila(adm, 600); spola(adm, 5); vila(adm)
    lika(cell(adm, 'Soundcheck'), '15:30'); lika(cell(adm, 'Evenemang'), 'Nytt namn'); assert 'ko/pl-e1' not in lager(adm); spola(adm, 1000); lika(starter(adm), 1)

@test('Projektledarens nya evenemang: Admins kalender skapar mappen')
def _(r):
    pl = r.oppna('interact', databas([E()])); pl.click('[data-act=new]'); pl.fill('#f-date', '2026-12-30'); pl.fill('#f-name', 'PL-test'); pl.click('[data-act=vtoggle][data-k=kagel]'); pl.click('[data-act=pick][data-cat=me]'); pl.click('[data-act=create]'); vila(pl)
    s = lager(pl); ko = [k for k in s if k.startswith('ko/pl-')]; lika(len(ko), 1); lika(s[ko[0]]['old'], None); eid = ko[0][6:]
    adm = r.oppna('owner', s); spola(adm, 8); vila(adm, 600); spola(adm, 5); vila(adm); assert dok(adm, 'events/' + eid)['venues'][0]['folder']; assert ko[0] not in lager(adm)
    n = adm.evaluate("__drive.log.filter(x=>x[0]==='create_file').length"); assert n >= 1; spola(adm, 600); lika(adm.evaluate("__drive.log.filter(x=>x[0]==='create_file').length"), n)

@test('Projektledaren sparar två gånger: det ursprungliga namnet finns kvar så att mappen hittas')
def _(r):
    pl = r.oppna('interact', databas([E()])); redigera(pl, "d.name='Ett'"); redigera(pl, "d.name='Två'"); k = dok(pl, 'ko/pl-e1'); lika(k['old']['name'], 'Testkonsert'); lika(k['v'], 3)

@test('En avbruten sparning hos Projektledaren lämnar inget kvar i kön')
def _(r):
    s = databas([E()]); s['ko/pl-e1'] = {'id': 'x', 't': 0, 'v': 99, 'old': None}; pg = r.oppna('owner', s); spola(pg, 20); assert 'ko/pl-e1' in lager(pg); spola(pg, 130); assert 'ko/pl-e1' not in lager(pg)

@test('Länkar: Stäng av länk tar bort den och startar uppdateringen')
def _(r):
    pg = r.oppna('owner', databas([E()])); lankar(pg); pg.click('[data-act=crew-offask][data-n="bo ljud"]'); assert 'Bo Ljud' in koder(pg); pg.click('[data-act=crew-off]'); vila(pg); lika(set(koder(pg)), {'Anna Ljud'}); lika(starter(pg), 1); lika(pg.fel, [])

@test('Länkar: tas en tekniker bort ur listan stängs länken av')
def _(r):
    pg = r.oppna('owner', databas([E()])); lankar(pg); ta_bort(pg, 1); lika(set(koder(pg)), {'Anna Ljud'}); lika(starter(pg), 1); lika(len(dok(pg, 'lists/sound')['items']), 1)

@test('Länkar: den som finns kvar i en annan kategori behåller länken')
def _(r):
    b = {'name': 'Bo Ljud', 'phone': '', 'email': ''}; pg = r.oppna('owner', databas([E()], listor={'video': [b]})); lankar(pg); ta_bort(pg, 1); lika(set(koder(pg)), {'Anna Ljud', 'Bo Ljud'}); lika(starter(pg), 0)

def byt_namn(pg, svar):
    lankar(pg); pg.fill('[data-rf][data-l=sound][data-i="0"][data-k=name]', 'Anna Nyttnamn'); pg.click('[data-act=r-save]'); pg.wait_for_timeout(100); t = pg.inner_text('#modal'); assert 'Anna Ljud' in t and 'Anna Nyttnamn' in t, t
    pg.click('[data-act=r-byt][data-s=%s]' % svar); vila(pg)

@test('Länkar: en länk utan person visas och kan stängas av')
def _(r):
    d = databas([E()]); d['lists/crew']['items'].append({'name': 'Borta Person', 'tok': 'TESTLANKEXEMPELCCC'}); pg = r.oppna('owner', d); lankar(pg); assert 'Finns inte i Teknikerlistan' in pg.inner_text('#app')
    pg.click('[data-act=crew-offask][data-n="borta person"]'); pg.click('[data-act=crew-off]'); vila(pg); lika(set(koder(pg)), {'Anna Ljud', 'Bo Ljud'})

@test('Namnbyte: samma person byter namn i alla evenemang och behåller sin länk')
def _(r):
    g = E(id='e2'); g['date'] = '2026-11-01'; pg = r.oppna('owner', databas([E(), g, E('Bo Ljud', 'e3')])); byt_namn(pg, 'ja')
    lika([dok(pg, 'events/' + i)['venues'][0]['staff'][0]['name'] for i in ('e1', 'e2', 'e3')], ['Anna Nyttnamn', 'Anna Nyttnamn', 'Bo Ljud']); lika(koder(pg), {'Anna Nyttnamn': KOD_A, 'Bo Ljud': KOD_B}); lika(starter(pg), 1)
    lika([x['name'] for x in dok(pg, 'lists/sound')['items']], ['Anna Nyttnamn', 'Bo Ljud']); assert '_o' not in json.dumps(dok(pg, 'lists/sound')); lika(pg.fel, [])

@test('Namnbyte: en annan person får varken bokningar eller länk')
def _(r):
    pg = r.oppna('owner', databas([E()])); byt_namn(pg, 'nej'); lika(dok(pg, 'events/e1')['venues'][0]['staff'][0]['name'], 'Anna Ljud'); lika(koder(pg), {'Bo Ljud': KOD_B})

@test('Namnbyte: gagen följer med, och kalkylarket får det nya namnet')
def _(r):
    e = synkevenemang(); e['venues'][0]['staff'][0]['name'] = 'Anna Ljud'; ark = kalkylark(Januari=[arkrad('e1', '2027-01-15')]); ark['tabs'][0]['rows'][1][27] = {'s': 'Anna Ljud'}
    pg = r.oppna('owner', databas([e], {'e1': priser(e, personal={'e1m': gage(gage='4321')})}), ark); synka(pg, 2); byt_namn(pg, 'ja'); synka(pg, 2); lika(cell(pg, 27), 'Anna Nyttnamn')
    lika(dok(pg, 'priv/data/prices/e1')['venues']['e1v']['st']['e1m']['gage'], '4321'); lika(dok(pg, 'events/e1')['venues'][0]['staff'][0]['name'], 'Anna Nyttnamn')

@test('Namnbyte: den som varken är bokad eller har länk byter namn utan fråga')
def _(r):
    pg = r.oppna('owner', databas([E()])); lankar(pg); pg.fill('[data-rf][data-l=light][data-i="0"][data-k=name]', 'Cia Nytt'); pg.click('[data-act=r-save]'); vila(pg); lika(dok(pg, 'lists/light')['items'][0]['name'], 'Cia Nytt')
