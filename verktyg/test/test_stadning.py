"""Mobilvy, papperskorg, oanvända bilder, kontrollsummor och texter (etapp 7)."""
from rigg import *
from tester import *

def lista(pg, k): pg.evaluate("k=>{var e=document.createElement('i');e.setAttribute('data-k',k);__T.A['roster-open'](e);}", k); vila(pg, 80)
def tryck(pg, act, n=0): pg.evaluate("([a,n])=>document.querySelectorAll('[data-act=\"'+a+'\"]')[n].click()", [act, n]); vila(pg, 120)
MATT = """()=>({b:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,sma:[...document.querySelectorAll('#app input:not([type=checkbox]),#app select,#app textarea')].filter(x=>x.offsetParent&&parseFloat(getComputedStyle(x).fontSize)<16).length,ute:[...document.querySelectorAll('#app .wrap *')].filter(x=>x.offsetParent&&!x.closest('.vjump')&&x.getBoundingClientRect().right>innerWidth+1).length})"""
def ev2():
    e = synkevenemang(); e['venues'].append(json.loads(json.dumps(e['venues'][0]).replace('e1v', 'e1w').replace('stora', 'mosebacke'))); return e
def rigg_ev(r, bredd=390, **x): return r.oppna('owner', databas([ev2()]), kalkylark(Januari=[arkrad('e1', '2027-01-15')]), bredd=bredd, **x)
def borttaget(id, datum='2026-11-02', namn='Gammal'): e = evenemang(id, datum, namn, sch=schema(Start='19:00')); e['del'] = {'at': '2026-11-01T10:00:00Z', 'by': 'kalender'}; return e

@test('Mobil: inga sidor är bredare än skärmen på 320 och 390 px, och fälten har minst 16 px text')
def _(r):
    for b in (320, 390):
        pg = rigg_ev(r, b)
        for k in ('techs', 'rates', 'org', 'house', 'gear', 'hosp'):
            lista(pg, k)
            if pg.query_selector('.vikalla'): tryck(pg, 'vik-alla')
            for n in range(len(pg.query_selector_all('[data-act=r-add]'))): tryck(pg, 'r-add', n)
            m = pg.evaluate(MATT); assert m['b'] <= b and not m['ute'] and not m['sma'], (b, k, m)
        pg.evaluate("__T.state.rDirty=false;__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A.edit()"); vila(pg, 80); tryck(pg, 'vik-alla'); m = pg.evaluate(MATT); assert m['b'] <= b and not m['ute'] and not m['sma'], (b, 'redigera', m); pg.evaluate("__T.state.editing=false;__T.nav('venues',{})"); vila(pg, 80); m = pg.evaluate(MATT); assert m['b'] <= b and not m['ute'], (b, 'venue', m); lika(pg.fel, [])

@test('Mobil: avsnitten i redigeringsläget är hopfällda och minns vad som är öppet')
def _(r):
    pg = rigg_ev(r); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A.edit()"); vila(pg, 80); n = len(pg.query_selector_all('.vikb')); lika(n, len(pg.query_selector_all('.vikt'))); assert n > 10
    i = pg.evaluate("[...document.querySelectorAll('.vikb')].findIndex(x=>x.textContent.startsWith('Schema'))"); assert 'rader' in pg.evaluate("i=>document.querySelectorAll('.vikb')[i].textContent", i)
    tryck(pg, 'vik', i); lika(len(pg.query_selector_all('.vikt')), n - 1); fore = len(pg.query_selector_all('.sr.edit')); pg.evaluate("document.querySelectorAll('.vikb')[%d].closest('.blk').querySelector('[data-act=row-add]').click()" % i); vila(pg, 80)
    lika(len(pg.query_selector_all('.sr.edit')), fore + 1); lika(len(pg.query_selector_all('.vikt')), n - 1); lika(pg.evaluate("i=>document.querySelectorAll('.vikb')[i].getAttribute('aria-expanded')", i), 'true')
    tryck(pg, 'vik-alla'); lika(len(pg.query_selector_all('.vikt')), 0); lika(pg.inner_text('.vikalla'), 'Stäng alla avsnitt'); tryck(pg, 'vik-alla'); lika(len(pg.query_selector_all('.vikt')), n)

@test('Mobil: hopfällda avsnitt sparas precis som på datorn')
def _(r):
    ut = []
    for b in (390, 1200): pg = rigg_ev(r, b); redigera(pg, "d.name='Nytt namn'"); ut.append(dok(pg, 'events/e1'))
    lika(ut[0]['name'], 'Nytt namn'); lika(ut[0]['venues'], ut[1]['venues'])

@test('Dator: inget är hopfällt och listorna har en rad per person')
def _(r):
    pg = rigg_ev(r, 1200); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A.edit()"); vila(pg, 80); lika(len(pg.query_selector_all('.vikb')), 0); pg.evaluate("__T.state.editing=false"); lista(pg, 'techs'); lika(len(pg.query_selector_all('.vikb')), 0); assert pg.evaluate("document.querySelector('.rrow').getBoundingClientRect().height") < 70

@test('Papperskorg: ta bort för gott kräver bekräftelse och tar bort priserna också')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang(), borttaget('g1'), borttaget('g2', namn='Andra')])); pg.evaluate("__T.A['trash-open']()"); vila(pg, 80); tryck(pg, 'trash-ask', 0); assert dok(pg, 'events/g1') and dok(pg, 'events/g2'); assert 'går inte att ångra' in pg.inner_text('#modal'); tryck(pg, 'trash-back'); assert dok(pg, 'events/g1')
    forst = pg.get_attribute('[data-act=trash-ask][data-id]', 'data-id'); andra = {'g1': 'g2', 'g2': 'g1'}[forst]; tryck(pg, 'trash-ask', 0); tryck(pg, 'trash-bort'); lika(dok(pg, 'events/' + forst), None); lika(dok(pg, 'priv/data/prices/' + forst), None); assert dok(pg, 'events/' + andra) and dok(pg, 'events/e1')

@test('Papperskorg: töm tar bara de borttagna evenemangen')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang(), borttaget('g1'), borttaget('g2')])); pg.evaluate("__T.A['trash-open']()"); vila(pg, 80); pg.evaluate("[...document.querySelectorAll('#modal button')].find(x=>x.textContent==='Töm papperskorgen').click()"); tryck(pg, 'trash-bort'); lika([dok(pg, 'events/g1'), dok(pg, 'events/g2')], [None, None]); assert dok(pg, 'events/e1'); assert 'inga borttagna' in pg.inner_text('#modal')

@test('Papperskorg: ett evenemang som just återställts någon annanstans tas inte bort')
def _(r):
    pg = r.oppna('owner', databas([borttaget('g1')])); pg.evaluate("__T.A['trash-open']()"); vila(pg, 80); tryck(pg, 'trash-ask', 0); pg.evaluate("()=>{var x=__store['events/g1'];delete x.del;x._v=(x._v||0)+1;}"); tryck(pg, 'trash-bort'); assert dok(pg, 'events/g1')

@test('Papperskorg: raden i kalkylarket finns kvar som Borttaget när evenemanget tas bort för gott')
def _(r):
    e = synkevenemang('g1', '2027-01-15', 'Testkonsert'); pg = r.oppna('owner', databas([e, synkevenemang('e2', '2027-01-16', 'Andra')]), kalkylark(Januari=[arkrad('g1', '2027-01-15'), arkrad('e2', '2027-01-16', 'Andra')])); synka(pg, 2)
    pg.evaluate("()=>{var x=__store['events/g1'];x.del={at:'2026-12-01T10:00:00Z',by:'kalender'};x._v=(x._v||0)+1;__emit('events');}"); vila(pg); synka(pg, 2); lika(cell(pg, 'Typ'), 'Borttaget')
    pg.evaluate("__T.A['trash-open']()"); vila(pg, 80); tryck(pg, 'trash-ask', 0); tryck(pg, 'trash-bort'); synka(pg, 2); lika([cell(pg, 'Typ'), cell(pg, 'Evenemang'), cell(pg, 'Evenemang', 2)], ['Borttaget', 'Testkonsert', 'Andra']); lika(dok(pg, 'events/g1'), None); lika(pg.fel, [])

@test('Bilder: bara oanvända bilder går att ta bort')
def _(r):
    B = [{'id': 'bild-anvand', 'contentType': 'image/jpeg', 'createdAt': '2026-12-01T10:00:00Z'}, {'id': 'bild-gammal', 'contentType': 'image/jpeg', 'createdAt': '2026-12-01T10:00:00Z'}, {'id': 'bild-nyss', 'contentType': 'image/jpeg', 'createdAt': '2026-12-18T08:50:00Z'}, {'id': 'fil-annan', 'contentType': 'text/csv', 'createdAt': '2026-12-01T10:00:00Z'}]
    d = databas([synkevenemang()]); d['lists/venueinfo'] = {'items': [{'k': 'stora', 'codes': '', 'info': '', 'url': '', 'imgs': [{'id': 'bild-anvand', 'cap': ''}]}]}
    pg = r.oppna('owner', d, assets=B); pg.evaluate("__T.A['trash-open']()"); vila(pg, 80); lika([x.get_attribute('data-id') for x in pg.query_selector_all('[data-act=bild-ask]')], ['bild-gammal']); tryck(pg, 'bild-ask'); lika(pg.evaluate('window.__bildbort||[]'), []); tryck(pg, 'bild-bort'); lika(pg.evaluate('window.__bildbort'), ['bild-gammal']); assert 'inte används' not in pg.inner_text('#modal')

@test('Projektledaren når varken papperskorg eller bildstädning')
def _(r):
    pg = r.oppna('interact', databas([borttaget('g1')])); pg.evaluate("()=>{__T.A['trash-open']();__T.state.modal={type:'trash',ids:['g1'],bort:'g1'};__T.A['trash-bort']();}"); vila(pg); assert dok(pg, 'events/g1')

@test('Kategorinamn med HTML visas som text')
def _(r):
    d = databas([synkevenemang()]); pg = r.oppna('owner', d); lista(pg, 'techs'); pg.evaluate("()=>{__T.state.rosterDraft.staffcats[0].n='<img src=x onerror=window.__xss=1>';__T.render();}"); vila(pg); lika(pg.evaluate('window.__xss||0'), 0); assert '<img src=x' in pg.inner_text('#app')

@test('Externa skript har kontrollsummor som stämmer med de testade filerna')
def _(r):
    import base64, hashlib
    for f, k in r.lib.items(): s = 'sha512-' + base64.b64encode(hashlib.sha512(k.encode('utf8')).digest()).decode(); assert s in KOD, f
    pg = r.oppna('owner', databas([synkevenemang()])); assert pg.evaluate('!!window.jspdf')

@test('Texter: inga föråldrade kolumner eller avsnitt nämns')
def _(r):
    for t in ('kolumn H till R', 'kolumn X', 'kolumnen X ', 'Endast Admin', 'under Kontakter och', 'skrivs bara från kalendern'): assert t not in KOD, t
