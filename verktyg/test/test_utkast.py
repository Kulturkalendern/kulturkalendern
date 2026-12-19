"""Sparat utkast: en påbörjad redigering finns kvar när fliken stängs (B15)."""
from rigg import *
from tester import *

def oppen(pg): pg.wait_for_function('window.__T&&__T.state.loaded&&__T.state.role', timeout=15000); vila(pg)
def ladda_om(pg): pg.reload(); oppen(pg)
def borja(pg, id='e1'): pg.evaluate("i=>{__T.nav('event',{id:i,sel:__T.findEv(i).date});__T.A.edit();}", id); pg.fill('#f-ename', 'Utkastnamn'); pg.wait_for_timeout(1800)
def antal(pg): return len(pg.query_selector_all('.utk'))
def lager(pg): return pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('kk-utk')).length")
def tryck(pg, act, n=0): pg.evaluate("([a,n])=>document.querySelectorAll('[data-act=\"'+a+'\"]')[n].click()", [act, n]); vila(pg, 120)
def start(r, niva='owner', **x): return r.oppna(niva, databas([synkevenemang(), synkevenemang('e2', '2027-02-10', 'Andra')]), **x)

@test('Utkast: en stängd flik tappar inget, och det går att fortsätta och spara')
def _(r):
    pg = start(r); borja(pg); pg.fill('[data-f=guests]', 'Sista raden'); ladda_om(pg)     # sista ändringen hinner bara sparas när sidan stängs
    lika(antal(pg), 1); assert 'Utkastnamn' in pg.inner_text('.utk'); lika(dok(pg, 'events/e1')['name'], 'Testkonsert')
    tryck(pg, 'utk-fort'); lika(pg.input_value('#f-ename'), 'Utkastnamn'); lika(pg.input_value('[data-f=guests]'), 'Sista raden'); lika(antal(pg), 0)
    tryck(pg, 'save-edit'); vila(pg, 500); e = dok(pg, 'events/e1'); lika([e['name'], e['venues'][0]['guests']], ['Utkastnamn', 'Sista raden']); lika(lager(pg), 0); lika(antal(pg), 0); lika(pg.fel, [])

@test('Utkast: försvinner när man sparar, slänger eller avbryter')
def _(r):
    pg = start(r); borja(pg); assert lager(pg) == 2; tryck(pg, 'save-edit'); vila(pg, 500); lika(lager(pg), 0)
    borja(pg, 'e2'); tryck(pg, 'cancel-edit'); tryck(pg, 'discard'); lika(lager(pg), 0); pg.wait_for_timeout(1800); lika([lager(pg), antal(pg)], [0, 0])
    borja(pg); ladda_om(pg); tryck(pg, 'utk-slang'); assert lager(pg) == 2; tryck(pg, 'utk-bort'); lika([lager(pg), antal(pg)], [0, 0]); lika(dok(pg, 'events/e1')['name'], 'Testkonsert')

@test('Utkast: finns kvar om sparningen misslyckas')
def _(r):
    pg = start(r); borja(pg); pg.evaluate("()=>{__T.state.loaded=true;window.__gm=__store['events/e1']._v;__store['events/e1']._v=99;}"); tryck(pg, 'save-edit'); vila(pg, 500)
    lika(lager(pg), 2); assert pg.evaluate('__T.state.editing&&__T.state.dirty')

@test('Utkast: Redigera frågar om man vill fortsätta eller börja om')
def _(r):
    pg = start(r); borja(pg); ladda_om(pg); pg.evaluate("__T.nav('event',{id:'e1',sel:'2027-01-15'});__T.A.edit()"); assert 'osparad redigering' in pg.inner_text('#modal'); assert not pg.evaluate('__T.state.editing')
    pg.evaluate("document.querySelector('#modal [data-act=utk-bort]').click()"); vila(pg, 100); lika(pg.input_value('#f-ename'), 'Testkonsert'); lika(lager(pg), 0)

@test('Utkast: varnar om någon annan har ändrat evenemanget under tiden')
def _(r):
    pg = start(r); borja(pg); ladda_om(pg); pg.evaluate("()=>{var e=__store['events/e1'];e._v=(e._v||0)+1;e.name='Ändrat av annan';__store['priv/data/prices/e1']._v=e._v;__emit('events');}"); vila(pg)
    tryck(pg, 'utk-fort'); tryck(pg, 'save-edit'); assert 'Någon annan har ändrat' in pg.inner_text('#modal'); lika(dok(pg, 'events/e1')['name'], 'Ändrat av annan')

@test('Utkast: listor och Venue går också att fortsätta på')
def _(r):
    pg = start(r); pg.evaluate("()=>{var e=document.createElement('i');e.setAttribute('data-k','org');__T.A['roster-open'](e);}"); vila(pg, 80); pg.fill('.rrow input', 'Nytt bolag'); pg.wait_for_timeout(200); ladda_om(pg); lika(antal(pg), 1); tryck(pg, 'utk-fort'); lika(pg.input_value('.rrow input'), 'Nytt bolag'); tryck(pg, 'r-save'); vila(pg, 400); lika(dok(pg, 'lists/org')['items'][0]['company'], 'Nytt bolag'); lika(lager(pg), 0)
    pg = start(r); pg.evaluate("__T.A.venues()"); tryck(pg, 'v-edit'); pg.fill('#vf-codes', 'TESTKOD 2'); ladda_om(pg); lika(antal(pg), 1); tryck(pg, 'utk-fort'); lika(pg.input_value('#vf-codes'), 'TESTKOD 2'); tryck(pg, 'v-save'); vila(pg, 400); assert 'TESTKOD 2' in json.dumps(dok(pg, 'lists/venueinfo')); lika(lager(pg), 0); lika(pg.fel, [])

@test('Utkast: det som redigeras i en annan öppen flik visas inte förrän den stängs')
def _(r):
    pg = start(r); borja(pg); pg.evaluate("()=>{sessionStorage.setItem('kk-flik','annan')}"); m = pg.evaluate("localStorage.getItem('kk-utkm|ev|e1')"); pg.evaluate("__T.state.dirty=false;__T.nav('month',{})"); pg.reload(); oppen(pg); lika(antal(pg), 0)
    pg.evaluate("()=>{var k='kk-utkm|ev|e1',m=JSON.parse(localStorage.getItem(k));m.liv=0;localStorage.setItem(k,JSON.stringify(m));}"); pg.wait_for_timeout(2000); lika(antal(pg), 1)
    pg = start(r); borja(pg); pg.evaluate("window.dispatchEvent(new Event('pagehide'))"); lika(pg.evaluate("JSON.parse(localStorage.getItem('kk-utkm|ev|e1')).liv"), 0)

@test('Utkast: Projektledaren ser bara sina evenemang, och Tekniker ser inget')
def _(r):
    pg = start(r, 'interact'); borja(pg); pg.evaluate("()=>{localStorage.setItem('kk-utkm|li|rates',JSON.stringify({t:Date.now(),namn:'Gager',flik:'x',liv:0}));localStorage.setItem('kk-utkd|li|rates','{}');}"); ladda_om(pg); lika(antal(pg), 1); assert 'Gager' not in pg.inner_text('.utk')
    pg = start(r); borja(pg); ladda_om(pg); tryck(pg, 'view-as'); lika(antal(pg), 0)

@test('Utkast: gamla utkast rensas, och kalendern fungerar utan webbläsarens lagring')
def _(r):
    pg = start(r); borja(pg); pg.evaluate("()=>{__T.state.dirty=false;var k='kk-utkm|ev|e1',m=JSON.parse(localStorage.getItem(k));m.t-=15*864e5;localStorage.setItem(k,JSON.stringify(m));}"); ladda_om(pg); lika([antal(pg), lager(pg)], [0, 0])
    pg.evaluate("Object.defineProperty(window,'localStorage',{get:function(){throw new Error('nekad')}})"); redigera(pg, "d.name='Utan lagring'"); lika(dok(pg, 'events/e1')['name'], 'Utan lagring'); lika(pg.fel, [])
