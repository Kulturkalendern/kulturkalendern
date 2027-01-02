"""Synk mellan kalendern och kalkylarket."""
from rigg import *
from tester import test, lika
def start(r, evs=None, jan=None, **k):
    pg = r.oppna('owner', databas(evs or [synkevenemang()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')] if jan is None else jan, **k)); synka(pg); return pg
def stampel(s): return (datetime.datetime.fromisoformat(DAG).astimezone(datetime.timezone.utc) + datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%S.000Z')

@test('Synk: oförändrad data ger inga ändringar')
def _(r):
    pg = start(r); fore = pg.evaluate("JSON.stringify(__store['events/e1'].venues[0].schedule)"); pg.evaluate('__sheet.reqs.length=0'); synka(pg, 2)
    lika(pg.evaluate("JSON.stringify(__store['events/e1'].venues[0].schedule)"), fore); lika([list(x)[0] for x in pg.evaluate('__sheet.reqs') if 'updateCells' in x], []); lika(pg.evaluate('__T.SYNC.status'), 'ok'); lika(pg.fel, [])

@test('Synk: tid åt båda håll, även tider utanför 5-minutersstegen')
def _(r):
    pg = start(r); redigera(pg, "p('Soundcheck').time='16:35'"); lika(cell(pg, 'Soundcheck'), '16:35')
    satt_cell(pg, 'Doors', '18:30'); synka(pg); lika(punkt(pg, 'Doors'), '18:30'); satt_cell(pg, 'Doors', '17:07'); synka(pg); lika(punkt(pg, 'Doors'), '17:07')

@test('Synk: tom cell betyder obekräftad, åt båda håll')
def _(r):
    pg = start(r); satt_cell(pg, 'Doors', None); synka(pg); lika(punkt(pg, 'Doors'), '19:00?'); redigera(pg, "p('Soundcheck').ok=false"); lika(cell(pg, 'Soundcheck'), None)
    satt_cell(pg, 'Doors', '20:00'); synka(pg); lika(punkt(pg, 'Doors'), '20:00')

@test('Synk: vid konflikt vinner den senaste ändringen när raden har tidsstämpel')
def _(r):
    pg = start(r); satt_cell(pg, 'Soundcheck', '17:00', stampel=stampel(-3600)); redigera(pg, "p('Soundcheck').time='15:00'"); lika((punkt(pg, 'Soundcheck'), cell(pg, 'Soundcheck')), ('15:00', '15:00'), 'kalendern nyast')
    pg = start(r); satt_cell(pg, 'Soundcheck', '17:00', stampel=stampel(3600)); redigera(pg, "p('Soundcheck').time='15:00'"); lika((punkt(pg, 'Soundcheck'), cell(pg, 'Soundcheck')), ('17:00', '17:00'), 'arket nyast')

@test('Synk: konflikt utan tidsstämpel skriver inte över någon sida')
def _(r):
    pg = start(r); satt_cell(pg, 'Soundcheck', '17:00'); redigera(pg, "p('Soundcheck').time='15:00'"); lika((punkt(pg, 'Soundcheck'), cell(pg, 'Soundcheck')), ('15:00', '17:00')); lika(len(pg.evaluate('__T.SYNC.last.flags')), 1)

@test('Synk: namn och Paus')
def _(r):
    pg = start(r); redigera(pg, "d.name='Nytt namn'"); lika(cell(pg, 'Evenemang'), 'Nytt namn'); satt_cell(pg, 'Paus', 'Ja'); synka(pg); assert 'Föreställningen har paus.' in dok(pg, 'events/e1')['venues'][0]['desc']

@test('Synk: tekniker åt båda håll, och ny bokning får gage')
def _(r):
    pg = start(r); satt_cell(pg, 27, 'Anna Ljud'); synka(pg); lika(dok(pg, 'events/e1')['venues'][0]['staff'][0]['name'], 'Anna Ljud'); assert dok(pg, 'priv/data/prices/e1')['venues']['e1v']['st']['e1m']['gage']
    redigera(pg, "v.staff[1].name='Cia Ljus'"); lika(cell(pg, 28), 'Cia Ljus')

@test('Synk: arbetstiden kommer från arket')
def _(r): lika(dok(start(r), 'events/e1')['venues'][0]['wh'], '10')

@test('Synk: nytt evenemang i kalendern blir en ny rad på rätt plats')
def _(r):
    pg = start(r, [synkevenemang(), synkevenemang('e2', '2027-01-20', 'Andra')]); synka(pg); lika([cell(pg, 'Evenemang', i) for i in (1, 2, 3)], ['Testkonsert', 'Andra', None]); lika(cell(pg, 'Doors', 2), '19:00'); lika(cell(pg, 'KK-id', 2), 'kk:e2:e2v:1')

@test('Synk: nytt datum flyttar raden till rätt månadsflik')
def _(r):
    pg = start(r, [synkevenemang(), synkevenemang('e2', '2027-01-20', 'Andra')]); synka(pg); redigera(pg, "d.date='2027-02-03'", 'e2'); synka(pg, 2)
    lika((cell(pg, 'Evenemang', 1, 1), cell(pg, 'Datum', 1, 1), cell(pg, 'Doors', 1, 1)), ('Andra', '2027-02-03', '19:00')); lika(cell(pg, 'Evenemang', 2), None); assert 'Flyttad' in cell(pg, 'KK-id', 2)

@test('Synk: borttaget och återställt evenemang syns som Typ i arket')
def _(r):
    pg = start(r); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A['ask-del']()"); pg.click('#modal [data-act=del]'); vila(pg, 500); synka(pg); lika(cell(pg, 'Typ'), 'Borttaget')
    pg.evaluate("__T.A['trash-open']()"); pg.click('[data-act=trash-restore]'); vila(pg, 500); synka(pg); lika(cell(pg, 'Typ'), 'Konsert')

@test('Synk: borttagen rad i arket tar inte bort evenemanget')
def _(r):
    pg = start(r); pg.evaluate("__sheet.tabs[0].rows.splice(1,1);__sheet.calc();__sheet.mt='2030-01-01T00:00:00Z'"); synka(pg, 2); e = dok(pg, 'events/e1'); assert e and 'del' not in e; lika(len(pg.evaluate('__T.SYNC.last.missing')), 1)

@test('Synk: evenemang före 2027 rör inte arket')
def _(r):
    pg = start(r, [evenemang('g1', '2026-12-29', 'Gammalt')], jan=[]); synka(pg); lika(pg.evaluate("JSON.stringify(__sheet.tabs).includes('Gammalt')"), False)

# ---------- etapp 4 ----------
def oppna_red(pg): pg.evaluate("__T.nav('event',{id:'e1',sel:__T.findEv('e1').date})"); pg.click('[data-act=edit]')
def las(pg): return pg.eval_on_selector_all('.sr.las', 'e=>e.map(x=>x.innerText.replace(/\\s+/g," "))')

@test('Uträknade tider: låsta i kalendern från 2027 och följer grundtiden')
def _(r):
    for niva in ('owner', 'interact'):
        pg = r.oppna(niva, databas([synkevenemang()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')])); vila(pg); oppna_red(pg); L = las(pg); lika(len(L), 2); assert '13:00' in L[0] and 'En timme före Get-in Produktion' in L[0]; lika(pg.locator('.sr.las select, .sr.las input, .sr.las button').count(), 0)
        pg.select_option('[data-f=h][data-rid=s1]', '10'); assert '09:00' in las(pg)[0]; pg.select_option('[data-f=h][data-rid=s5]', '23'); pg.select_option('[data-f=m][data-rid=s5]', '30'); assert '00:30' in las(pg)[1]
        pg.evaluate("document.querySelector('[data-f=ok][data-rid=s1]').click()"); assert 'TBC' in las(pg)[0]; lika(pg.fel, [])

@test('Uträknade tider: evenemang före 2027 ändras som vanligt')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang(datum='2026-12-30')])); oppna_red(pg); lika(las(pg), []); pg.select_option('[data-f=h][data-rid=s0]', '11'); pg.click('[data-act=save-edit]'); vila(pg, 500); lika(punkt(pg, 'Get-in Tekniker'), '11:00')
    oppna_red(pg); pg.fill('#f-edate', '2027-01-15'); lika(len(las(pg)), 2)

@test('Uträknade tider: är formeln borttagen ur fliken går tiden att ändra')
def _(r):
    a = kalkylark(Januari=[arkrad('e1', '2027-01-15', **{'Get__in_Tekniker': '13:00', 'End_of_day_Tekniker': '23:00'})]); a['formulas'] = False; pg = r.oppna('owner', databas([synkevenemang()]), a); synka(pg); oppna_red(pg); lika(las(pg), [])

@test('Synk: ändrad grundtid ger rätt uträknad tid på båda sidor, utan konflikt i loggen')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2); n = len((dok(pg, 'sync/log') or {'items': []})['items']); oppna_red(pg); pg.select_option('[data-f=h][data-rid=s1]', '10'); pg.select_option('[data-f=h][data-rid=s5]', '23'); pg.click('[data-act=save-edit]'); vila(pg, 900); vila(pg, 600)
    lika([cell(pg, 'Get-in Produktion'), cell(pg, 'Get-in Tekniker'), cell(pg, 'Event Curfew'), cell(pg, 'End of day Tekniker')], ['10:00', '09:00', '23:00', '00:00']); lika([punkt(pg, x) for x in ('Get-in Produktion', 'Get-in Tekniker', 'End of day Tekniker')], ['10:00', '09:00', '00:00'])
    nya = (dok(pg, 'sync/log') or {'items': []})['items'][n:]; lika([x for x in nya if 'Tekniker' in x['pt']], []); lika(dok(pg, 'events/e1')['venues'][0]['wh'], '15')

@test('Synk: arkets uträknade tid gäller om kalendern har en annan')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2); redigera(pg, "p('Get-in Tekniker').time='11:00'"); synka(pg); lika(punkt(pg, 'Get-in Tekniker'), '13:00'); satt_cell(pg, 'Get-in Produktion', '12:00', stampel='2099-01-01T00:00:00.000Z'); synka(pg, 2); lika(punkt(pg, 'Get-in Tekniker'), '11:00')

def tva_forestallningar():
    s = []
    for n, (a, b) in ((1, ('10:00', '15:00')), (2, ('17:00', '00:30'))):
        for k, t in (('Get-in Tekniker', '%02d:00' % (int(a[:2]) - 1)), ('Get-in Produktion', a), ('Event Curfew', b), ('End of day Tekniker', '%02d%s' % ((int(b[:2]) + 1) % 24, b[2:]))): s.append({'id': 's%d%s' % (n, k[:3] + k[-3:]), 'time': t, 'text': '%s (föreställning %d)' % (k, n), 'ok': True})
    return evenemang('e1', '2027-01-21', sch=s, personal=[{'id': 'm', 'cat': 'sound', 'name': ''}])
@test('Synk: övertiden räknas på hela dagen när evenemanget har flera rader')
def _(r):
    R = [arkrad('e1', '2027-01-21', **{'Get__in_Produktion': a, 'Event_Curfew': b, 'Soundcheck': '', 'Doors': '', 'Start': '', 'KK__id': 'kk:e1:e1v:%d' % n, 'Ljus': False}) for n, a, b in ((1, '10:00', '15:00'), (2, '17:00', '00:30'))]
    for x in R:
        for k in ('Soundcheck', 'Doors', 'Start'): x.pop(k)
    d = databas([tva_forestallningar()]); pg = r.oppna('owner', d, kalkylark(Januari=R)); synka(pg, 2); lika(dok(pg, 'events/e1')['venues'][0]['wh'], '16.5')

@test('Synk: arbetstider som räknades på det gamla sättet rättas vid nästa synk, en gång')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2)
    def gammal(wv): pg.evaluate("wv=>{var d=JSON.parse(JSON.stringify(__store['events/e1']));d.venues[0].wh='3';__store['events/e1']=d;var q=JSON.parse(JSON.stringify(__store['sync/state']));q.mt=__sheet.mt;if(wv){q.wv=wv;}else{delete q.wv;}__store['sync/state']=q;__emit('events');}", wv); pg.wait_for_timeout(80); pg.evaluate("__T.runSync('open')"); vila(pg, 500)
    gammal(None); lika(dok(pg, 'events/e1')['venues'][0]['wh'], '10'); lika(dok(pg, 'sync/state')['wv'], 3); gammal(3); lika(dok(pg, 'events/e1')['venues'][0]['wh'], '3')

# ---------- etapp 6 ----------
def marke(pg): return pg.inner_text('[data-act=sync-panel]')
def panel(pg): pg.click('[data-act=sync-panel]'); pg.wait_for_timeout(80); t = pg.inner_text('#modal'); pg.evaluate("__T.A.close()"); return t
def igang(r, e=None, rader=None): pg = r.oppna('owner', databas([e or synkevenemang()]), kalkylark(Januari=rader or [arkrad('e1', '2027-01-15')])); synka(pg, 2); return pg

@test('Märket: visar olösta punkter, och de försvinner när de är lösta')
def _(r):
    pg = igang(r); assert 'olöst' not in marke(pg), marke(pg); redigera(pg, "p('Soundcheck').time='15:00'"); pg = igang(r)
    pg.evaluate("()=>{window.__sheetFail=1}"); redigera(pg, "p('Soundcheck').time='15:00'"); pg.evaluate("()=>{window.__sheetFail=0}"); satt_cell(pg, 'Soundcheck', '17:00'); synka(pg); assert '1 olöst' in marke(pg), marke(pg); assert 'Ändrat på båda sidor (1)' in panel(pg)
    satt_cell(pg, 'Soundcheck', '15:00'); synka(pg, 2); assert 'olöst' not in marke(pg), marke(pg); lika(pg.fel, [])

@test('Märket: olösta punkter finns kvar när kalendern öppnas igen och när en annan flik synkas')
def _(r):
    e2 = synkevenemang('e2', '2027-02-10', 'Andra'); pg = r.oppna('owner', databas([synkevenemang(), e2]), kalkylark(Januari=[arkrad('e1', '2027-01-15')], Februari=[arkrad('e2', '2027-02-10', 'Andra')])); synka(pg, 2); satt_cell(pg, 'Ljud', None); satt_cell(pg, 27, 'Okänd Person'); satt_cell(pg, 4, True); synka(pg); assert '1 olöst' in marke(pg), marke(pg)
    pg.evaluate("__store['sync/state'].mt=__sheet.mt"); redigera(pg, "p('Soundcheck').time='15:00'", 'e2'); vila(pg, 900); lika(pg.evaluate('__T.SYNC.last.lasta'), ['Februari 2027']); assert '1 olöst' in marke(pg), marke(pg); assert 'Okänd Person' in panel(pg)
    s = pg.evaluate('__store'); a = pg.evaluate('__sheet'); s['sync/state']['mt'] = a['mt']; pg = r.oppna('owner', s, a); vila(pg, 900); assert '1 olöst' in marke(pg), marke(pg); t = panel(pg); assert 'Okänd Person' in t, t

@test('Synk: finns punkten två gånger gäller den bekräftade')
def _(r):
    e = synkevenemang(); e['venues'][0]['schedule'].insert(0, {'id': 'x', 'time': '18:00', 'text': 'Start', 'ok': False}); pg = igang(r, e); lika(cell(pg, 'Start'), '19:30'); assert 'olöst' not in marke(pg)
    redigera(pg, "v.schedule.filter(x=>x.id==='x')[0].ok=true"); synka(pg); assert 'Samma schemapunkt två gånger (1)' in panel(pg)

@test('Synk: en omdöpt punkt tömmer inte cellen utan ger en varning')
def _(r):
    for js in ("p('Soundcheck').text='Sound-check'", "p('Soundcheck').text='Ljudprov'"):
        pg = igang(r); redigera(pg, js); synka(pg); lika(cell(pg, 'Soundcheck'), '16:00', js); assert 'kan ha döpts om (1)' in panel(pg); assert '1 olöst' in marke(pg)
        synka(pg, 2); lika(cell(pg, 'Soundcheck'), '16:00'); redigera(pg, js.split('.text=')[0].replace('Soundcheck', js.split("'")[-2]) + ".text='Soundcheck'"); synka(pg); assert 'olöst' not in marke(pg), marke(pg)

@test('Synk: en borttagen punkt, eller en ny punkt vid en annan tid, tömmer cellen som förut')
def _(r):
    pg = igang(r); redigera(pg, "v.schedule=v.schedule.filter(x=>x.text!=='Soundcheck')"); synka(pg); lika(cell(pg, 'Soundcheck'), None); assert 'olöst' not in marke(pg)
    pg = igang(r); redigera(pg, "v.schedule=v.schedule.filter(x=>x.text!=='Soundcheck');v.schedule.push({id:'n',time:'12:00',text:'Lunch',ok:true})"); synka(pg); lika(cell(pg, 'Soundcheck'), None)

@test('Synk: okänt teknikernamn i arket ger en varning, men inte för passerade evenemang')
def _(r):
    pg = igang(r); satt_cell(pg, 27, 'Anna Ljudd'); synka(pg); lika(dok(pg, 'events/e1')['venues'][0]['staff'][0]['name'], 'Anna Ljudd'); assert 'Anna Ljudd i Ljud' in panel(pg); satt_cell(pg, 27, 'Anna Ljud, Bo Ljud'); synka(pg, 2); assert 'olöst' not in marke(pg), marke(pg)

@test('Synk: tidsstämpeln avgör även i en flik där kolumnen har lagts till efteråt')
def _(r):
    a = kalkylark(Januari=[arkrad('e1', '2027-01-15')]); i = RUBRIKER.index('Senast ändrad')
    for t in a['tabs']: t['rows'] = [x[:i] for x in t['rows']]; t['colCount'] = i
    pg = r.oppna('owner', databas([synkevenemang()]), a); synka(pg, 2); fore = pg.evaluate('__store')['events/e1']
    pg.evaluate("i=>{__sheet.tabs.forEach(t=>{t.rows[0][i]={s:'Senast ändrad'};t.colCount=i+1;});__sheet.mt=new Date(Date.parse(__sheet.mt)+1000).toISOString();}", i); n = len(pg.evaluate('__store')['sync/log']['items']) if dok(pg, 'sync/log') else 0; synka(pg)
    lika(dok(pg, 'events/e1'), fore); lika(len((dok(pg, 'sync/log') or {'items': []})['items']), n); assert 'olöst' not in marke(pg)
    pg.evaluate("()=>{window.__sheetFail=1}"); redigera(pg, "p('Soundcheck').time='15:00'"); pg.evaluate("()=>{window.__sheetFail=0}"); satt_cell(pg, 'Soundcheck', '17:00', stampel='2099-01-01T00:00:00.000Z'); synka(pg, 2); lika(punkt(pg, 'Soundcheck'), '17:00')
