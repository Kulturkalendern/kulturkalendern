"""Formlerna för Get-in Tekniker, End of day Tekniker och Arbetstid ligger i rubrikraden, så att en rad kan läggas överst."""
from rigg import *
from tester import test, lika
RAKNADE = [RUBRIKER.index(x) for x in ('Get-in Tekniker', 'End of day Tekniker', 'Arbetstid (h)')]
def ark(**m): a = kalkylark(**m); a['formulas'] = 'rubrik'; return a
def orord(pg):
    """Synken får aldrig skriva i de uträknade kolumnerna."""
    lika([x['updateCells']['start'] for x in pg.evaluate('__sheet.reqs') if 'updateCells' in x and x['updateCells']['start']['columnIndex'] in RAKNADE], [])
    lika(pg.evaluate('__T.SYNC.status'), 'ok'); lika(pg.fel, [])

@test('Rubrikformler: oförändrad data ger inga ändringar')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang()]), ark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 3); orord(pg); lika([punkt(pg, x) for x in ('Get-in Tekniker', 'End of day Tekniker')], ['13:00', '23:00']); lika(dok(pg, 'events/e1')['venues'][0]['wh'], '10')

@test('Rubrikformler: nytt evenemang överst i fliken får uträknade tider')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang(), synkevenemang('e2', '2027-01-01', 'Först')]), ark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2); orord(pg)
    lika([cell(pg, 'Evenemang', i) for i in (1, 2, 3)], ['Först', 'Testkonsert', None]); lika([cell(pg, x, 1) for x in ('Get-in Tekniker', 'End of day Tekniker', 'Arbetstid (h)')], ['13:00', '23:00', 10])
    lika([x['insertDimension']['inheritFromBefore'] for x in pg.evaluate('__sheet.reqs') if 'insertDimension' in x], [False], 'raden ska inte få rubrikradens format')

@test('Rubrikformler: synken skriver inte över formeln i en flik utan tider')
def _(r):
    rad = {k: v for k, v in arkrad('e1', '2027-01-15').items() if k not in ('Get-in Produktion', 'Event Curfew')}
    pg = r.oppna('owner', databas([synkevenemang(), synkevenemang('e2', '2027-01-20', 'Andra')]), ark(Januari=[rad])); synka(pg, 2); orord(pg)

@test('Rubrikformler: nytt evenemang i en helt tom flik')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang('e2', '2027-07-04', 'Sommar')]), ark()); synka(pg, 2); orord(pg); lika((cell(pg, 'Evenemang', 1, 6), cell(pg, 'Get-in Tekniker', 1, 6)), ('Sommar', '13:00'))

@test('Rubrikformler: ändrad grundtid i arket och i kalendern')
def _(r):
    pg = r.oppna('owner', databas([synkevenemang()]), ark(Januari=[arkrad('e1', '2027-01-15')])); synka(pg, 2); satt_cell(pg, 'Get-in Produktion', '12:00'); synka(pg, 2); lika(punkt(pg, 'Get-in Tekniker'), '11:00')
    redigera(pg, "p('Event Curfew').time='23:30'"); synka(pg, 2); lika(cell(pg, 'End of day Tekniker'), '00:30'); lika(punkt(pg, 'End of day Tekniker'), '00:30'); orord(pg)
