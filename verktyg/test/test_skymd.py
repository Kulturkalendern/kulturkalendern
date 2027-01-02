"""Chrome på iPhone lägger sina egna rader ovanpå kalendern när den visas inuti claude.ai."""
from rigg import *
from tester import *
from test_status import ev, red, bokat, spara, snabb
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) %s Mobile/15E148 Safari/604.1'
UPPE, NERE = 50, 795 - 69      # uppmätt på skärmbilder från en iPhone 12: det som syns av rutan
def inuti(r, hojd=795, app='CriOS/140.0.0.0', skarm=844):
    pg = r.oppna('owner', databas([bokat('ohanterat')]), bredd=390, hojd=hojd, mobil=True)
    pg.add_init_script("Object.defineProperty(navigator,'userAgent',{get:()=>%s});Object.defineProperty(screen,'height',{get:()=>%d});Object.defineProperty(screen,'width',{get:()=>390});" % (json.dumps(IPHONE % app), skarm))
    pg.filer['skal.html'] = '<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0}iframe{border:0;display:block;width:100vw;height:100vh}</style><iframe src="/"></iframe>'
    pg.goto('https://kk.test/skal.html'); f = pg.frames[1]; f.wait_for_function('window.__T&&__T.state.loaded&&__T.state.role'); return pg, f
def ruta(f, s): return f.eval_on_selector(s, 'x=>{var b=x.getBoundingClientRect();return [b.top,b.bottom]}')
def inom(f, *S):
    for s in S: a, b = ruta(f, s); assert a >= UPPE and b <= NERE, (s, a, b)

@test('Skymd: menyn och Avbryt/Spara syns mellan raderna i Chrome på iPhone, överst och längst ner')
def _(r):
    pg, f = inuti(r); red(f)
    for y in (0, 600, 99999):
        f.evaluate('y=>scrollTo(0,y)', y); f.wait_for_timeout(80); inom(f, '.topnav', '[data-act=cancel-edit]', '.ebar [data-act=save-edit]')
    assert f.evaluate("[...document.querySelectorAll('.venue')].pop().getBoundingClientRect().bottom") <= ruta(f, '.ebar')[0]
    f.evaluate('scrollTo(0,0)'); inom(f, '.spar-uppe'); f.fill('#f-ename', 'Nytt namn'); f.click('.spar-uppe'); vila(f, 500); lika(f.evaluate("__store['events/e1'].name"), 'Nytt namn')
    red(f); f.fill('#f-ename', 'Annat'); f.click('[data-act=cancel-edit]'); inom(f, '[data-act=keep-edit]', '[data-act=discard]')

@test('Skymd: plusknappen, menyn, listor och dialogrutor syns mellan raderna')
def _(r):
    pg, f = inuti(r); f.evaluate("__T.nav('month',{sel:'2027-01-15'})"); inom(f, '.fab'); f.click('[data-act=menu-open]'); inom(f, '.mdrop'); f.evaluate("__T.state.menuOpen=false;__T.render();__T.A.new({getAttribute:()=>'2027-01-15'})"); f.wait_for_timeout(100)
    assert ruta(f, '.sheet')[0] >= UPPE; f.evaluate("()=>{var s=document.querySelector('.sheet');s.scrollTop=99999}"); inom(f, '[data-act=create]'); f.evaluate('__T.A.close()')
    f.evaluate("location.hash='lista-techs'"); f.wait_for_timeout(150); inom(f, '.ebar .btn')

@test('Skymd: inget flyttas i Safari, i appen, när raderna redan får plats eller utanför claude.ai')
def _(r):
    D = 'getComputedStyle(document.documentElement).getPropertyValue("%s").trim()'
    for a in (dict(app='Version/18.5'), dict(app=''), dict(hojd=674)):
        pg, f = inuti(r, **a); lika((f.evaluate(D % '--dt'), f.evaluate(D % '--db')), ('0px', '0px'), a); red(f); lika(ruta(f, '.ebar')[1], a.get('hojd', 795))
    pg = r.oppna('owner', databas([bokat()]), bredd=390, hojd=795, mobil=True); lika(pg.evaluate(D % '--db'), '0px')
    pg = r.oppna('owner', databas([ev()]), bredd=1200); red(pg); lika(pg.locator('.spar-uppe').count(), 0)
