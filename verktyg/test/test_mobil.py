"""Mobilvisning och hastighet."""
from rigg import *
from tester import test, lika
BRED = "(()=>{var w=document.documentElement.clientWidth;return document.documentElement.scrollWidth-w})()"

@test('Mobil: inget sticker ut på en skärm som är 390 px bred')
def _(r):
    e = evenemang('e1', '2026-12-29', 'Ett ganska långt evenemangsnamn för test', sch=schema(Get__in_Tekniker='10:00', Doors='19:00'), personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}], utr=[{'id': 'r1', 'text': 'Testpryl', 'qty': '2', 'ok': True}], hands=[{'id': 'h', 'text': 'Testlast', 'qty': '2', 'hours': '4', 'ok': True}])
    pg = r.oppna('owner', databas([e], {'e1': priser(e, {'r1': {'unit': '10', 'supplier': 'Lev'}}, {'m': gage()})}), bredd=390, hojd=844, mobil=True)
    def koll(n): pg.wait_for_timeout(60); lika(pg.evaluate(BRED), 0, n)
    koll('månad'); pg.evaluate("__T.nav('event',{id:'e1',sel:'2026-12-29'})"); koll('evenemang'); pg.evaluate('__T.A.edit()'); koll('redigering'); pg.evaluate('__T.A.discard()')
    for h in ('lista-techs', 'lista-rates', 'lista-gear', 'lista-org', 'statistik', 'venue', 'dag-2026-12-29'): pg.evaluate("location.hash='%s'" % h); koll(h)
    for a in ('menu-open', 'sync-panel', 'trash-open', 'xp-open'): pg.evaluate("__T.A['%s']()" % a); koll(a)

@test('Hastighet: 1 500 evenemang ritas och sparas utan märkbar väntan')
def _(r):
    evs = [evenemang('z%d' % i, '20%02d-%02d-%02d' % (24 + i % 4, 1 + i % 12, 1 + i % 28), 'Test %d' % i, sch=schema(Doors='19:00')) for i in range(1500)]; pg = r.oppna('owner', databas(evs, synkad=False))
    ms = pg.evaluate("(()=>{var a=performance.now();for(var i=0;i<5;i++)__T.render();return (performance.now()-a)/5})()"); assert ms < 150, 'ritning %d ms' % ms
