"""Testrigg för Kulturkalendern. Kör kalenderns riktiga kod i Chrome mot en låtsad plattform (plattform.js)."""
import copy, datetime, json, os, re, shutil, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

HAR = os.path.dirname(os.path.abspath(__file__))
VERKTYG = os.path.dirname(HAR)
DATA = os.path.join(VERKTYG, 'data')                       # ignoreras av git
KALENDER = os.environ.get('KK_KALENDER', os.path.join(DATA, 'kalender.html'))
REGLER = os.environ.get('KK_REGLER', os.path.join(DATA, 'regler.json'))
LIB = os.environ.get('KK_LIB', os.path.join(tempfile.gettempdir(), 'kk-test-lib'))
DAG = '2026-12-18T10:00:00+01:00'                          # testernas låtsade "i dag"

for p in (KALENDER, REGLER):
    if not os.path.exists(p):
        sys.exit('Saknar %s. Se README.md i testmappen.' % p)

def las(p):
    with open(p, encoding='utf8') as f:
        return f.read()

KOD = las(KALENDER)
ARK_ID = re.search(r"SHEET_ID='([^']+)'", KOD).group(1)
RULES = [[r['path'], r['read'], r['write']] for r in json.loads(las(REGLER))]

def hamta_lib():
    """jsPDF och pdf.js i samma versioner som kalendern laddar. Hämtas en gång från npm, utanför repot."""
    v = {'jspdf': re.search(r'jspdf/([\d.]+)/', KOD).group(1), 'pdfjs-dist': re.search(r"PDFJS_V='([\d.]+)'", KOD).group(1)}
    os.makedirs(LIB, exist_ok=True)
    f = {'jspdf.umd.min.js': 'jspdf/dist/jspdf.umd.min.js', 'pdf.min.js': 'pdfjs-dist/build/pdf.min.js', 'pdf.worker.min.js': 'pdfjs-dist/build/pdf.worker.min.js'}
    if not all(os.path.exists(os.path.join(LIB, 'node_modules', x)) for x in f.values()):
        open(os.path.join(LIB, 'package.json'), 'w').write('{"private":true}')
        subprocess.run(['npm', 'i', '--silent', '--no-audit', '--no-fund'] + ['%s@%s' % x for x in v.items()], cwd=LIB, check=True)
    return {k: las(os.path.join(LIB, 'node_modules', x)) for k, x in f.items()}

# Testerna når kalenderns inre genom window.__T. Kroken läggs bara i testkopian, aldrig i den publicerade sidan.
INRE = ['state', 'SYNC', 'LOAD', 'SRV', 'A', 'runSync', 'commit', 'findEv', 'findDel', 'buildBudget', 'buildOffer', 'buildDaysheet', 'staffCost',
        'staffKundOf', 'staffOt', 'whInfo', 'offerData', 'render', 'applySrv', 'nav', 'toNum', 'slaIhop', 'rowTotal', 'oklaraTal', 'pdfRen']
START = '/* ---------- start ---------- */'

def med_krok(kod):
    assert kod.count(START) == 1, 'hittar inte startmarkeringen i kalendern'
    namn = [n for n in INRE if re.search(r'(?:function |var |,)' + n + r'\b', kod)]
    return kod.replace(START, 'window.__T={%s};\n%s' % (','.join('%s:%s' % (n, n) for n in namn), START))

class Rigg:
    def __init__(s):
        s.lib = hamta_lib(); s.pw = sync_playwright().start()
        chrome = next((c for c in (os.environ.get('KK_CHROME'), '/usr/bin/google-chrome', '/usr/bin/chromium') if c and os.path.exists(c)), None)
        s.b = s.pw.chromium.launch(executable_path=chrome, args=['--no-sandbox']); s.mock = las(os.path.join(HAR, 'plattform.js'))

    def _sida(s, html, bredd, hojd, mobil, init='', dag=DAG):
        c = s.b.new_context(viewport={'width': bredd, 'height': hojd}, locale='sv-SE', timezone_id='Europe/Stockholm', is_mobile=mobil, has_touch=mobil)
        pg = c.new_page(); pg.fel = []
        pg.on('pageerror', lambda e: pg.fel.append(str(e)))
        if dag: pg.clock.install(time=dag)
        def rutt(r):
            u = r.request.url
            for k, v in s.lib.items():
                if u.split('?')[0].endswith('/' + k): return r.fulfill(body=v, content_type='application/javascript', headers={'Access-Control-Allow-Origin': '*'})
            if u.startswith('https://kk.test/'):
                f = u[len('https://kk.test/'):].split('#')[0].split('?')[0]
                if f in pg.filer: return r.fulfill(body=pg.filer[f])
                if f: return r.fulfill(status=404, body='')
                return r.fulfill(body=html, content_type='text/html; charset=utf-8')
            return r.abort()
        pg.filer = {}; c.route('**/*', rutt)
        if init: pg.add_init_script(init)
        return pg

    def oppna(s, niva='owner', data=None, ark=None, bredd=1200, hojd=900, mobil=False, kod=None, hash='', rules=None, **cfg):
        """Öppnar kalendern som en viss delningsnivå: owner/admin = Admin, interact = Projektledare, view = Tekniker."""
        c = dict(level=niva, store=copy.deepcopy(data or {}), rules=rules or RULES, sheetId=ARK_ID, **cfg)
        if ark: c['sheet'] = copy.deepcopy(ark)
        pg = s._sida(med_krok(kod or KOD), bredd, hojd, mobil, 'window.__CFG=' + json.dumps(c) + ';\n' + s.mock)
        pg.goto('https://kk.test/' + hash); pg.wait_for_function('window.__T&&__T.state.loaded&&__T.state.role', timeout=15000); vila(pg)
        return pg

    def oppna_publik(s, html, hash='', filer=None):
        pg = s._sida(html, 390, 844, True, dag=None); pg.filer = filer or {}
        pg.goto('https://kk.test/' + hash); pg.wait_for_function("document.querySelector('#app').innerText.length>20", timeout=15000)
        pg.wait_for_timeout(300); return pg

    def stang(s): s.b.close(); s.pw.stop()

def vila(pg, ms=250):
    """Väntar tills sparning och synk är klara."""
    pg.wait_for_timeout(ms)
    for _ in range(2):
        pg.wait_for_function('!__T.state.saving&&!__T.SYNC.running&&!__T.state.mkFolders', timeout=20000); pg.wait_for_timeout(ms)

# ---------- påhittad data ----------
def schema(**tider):
    """schema(Doors='19:00', Soundcheck='16:00?')  ? = obekräftad. Understreck blir mellanslag, __ blir bindestreck."""
    return [{'id': 's%d' % i, 'time': t.rstrip('?'), 'text': k.replace('__', '-').replace('_', ' '), 'ok': not t.endswith('?')} for i, (k, t) in enumerate(tider.items())]

def evenemang(id, datum, namn='Testkonsert', lokal='stora', typ='kultur', sch=None, personal=None, utr=None, hands=None, **x):
    v = {'id': id + 'v', 'key': lokal, 'comment': '', 'desc': '', 'techinfo': '', 'folder': '', 'loger': [], 'middag': '', 'budget': [], 'staff': personal or [], 'hands': hands or [],
         'handsInfo': '', 'guests': '', 'wh': '', 'kont': {'arr': [], 'house': {'name': '', 'phone': '', 'email': ''}}, 'schedule': sch or [], 'rentals': utr or []}
    v.update(x); return {'id': id, 'name': namn, 'date': datum, 'cat': typ, 'venues': [v], '_v': 1}

def gage(**x):
    c = {'gage': '1000', 'otRate': '100', 'otH': '', 'otMan': False, 'kGage': '', 'kOt': '', 'wh': '', 'extra': []}; c.update(x); return c

def priser(ev, utr=None, personal=None, hands=None, budget=None):
    return {'_v': ev['_v'], 'venues': {ev['venues'][0]['id']: {'r': utr or {}, 'budget': budget or [], 'st': personal or {}, 'h': hands or {}}}}

KOD_A, KOD_B = 'TESTLANKEXEMPELAAA', 'TESTLANKEXEMPELBBB'
def databas(evs, pris=None, listor=None, privlistor=None, synkad=True):
    L = {'sound': [{'name': 'Anna Ljud', 'phone': '000-111', 'email': 'anna@example.com'}, {'name': 'Bo Ljud', 'phone': '000-222', 'email': 'bo@example.com'}],
         'light': [{'name': 'Cia Ljus', 'phone': '000-333', 'email': 'cia@example.com'}], 'video': [], 'org': [{'company': 'Testbolaget', 'name': 'Olle Org', 'phone': '000-444', 'email': 'olle@example.com'}],
         'house': [{'name': 'Hanna Hus', 'phone': '000-555', 'email': 'hanna@example.com'}], 'crew': [{'name': 'Anna Ljud', 'tok': KOD_A}, {'name': 'Bo Ljud', 'tok': KOD_B}],
         'venueinfo': [{'k': 'house', 'codes': 'Entre: TESTKOD', 'info': 'Testinfo', 'url': '', 'imgs': []}]}
    L.update(listor or {}); s = {}
    for e in evs:
        s['events/' + e['id']] = e; s['priv/data/prices/' + e['id']] = (pris or {}).get(e['id'], {'_v': e['_v'], 'venues': {}})
    s.update({'lists/' + k: {'items': v} for k, v in L.items()}); s.update({'priv/data/lists/' + k: {'items': v} for k, v in (privlistor or {}).items()})
    if synkad: s['sync/state'] = {'approved': True, 'heads': {}, 'mt': '', 'at': '2026-12-18T08:00:00.000Z', 'tabs': [], 'df': {}}
    return s

# ---------- låtsat kalkylark ----------
RUBRIKER = ['Datum', 'Typ', 'Evenemang', 'Lokal', 'Ljud', 'Ljus', 'Bild', 'Monitor', 'Mikman', 'Scenmästare', 'Get-in Tekniker', 'Get-in Produktion', 'Load in', 'Soundcheck', 'Middag', 'Lobby opens',
            'Doors', 'Start', 'Paus', 'Event Curfew', 'End of day Tekniker', 'Arbetstid (h)', 'Vem tar emot', 'PL', 'Ansvarig drift', 'Notering', 'KK-id', 'Ljud', 'Ljus', 'Bild', 'Monitor', 'Mikman',
            'Scenmästare', 'Senast ändrad']
MAN = ['Januari', 'Februari', 'Mars', 'April', 'Maj', 'Juni', 'Juli', 'Augusti', 'September', 'Oktober', 'November', 'December']
def _tid(s): return (int(s[:2]) * 60 + int(s[3:])) / 1440
def _cell(i, v):
    if i == 0: return {'n': (datetime.date.fromisoformat(v) - datetime.date(1899, 12, 30)).days}
    if isinstance(v, bool): return {'b': v}
    return {'n': _tid(v)} if re.fullmatch(r'\d\d:\d\d', v) else {'s': v}
def _flik(titel, sid, rader, antal=19):
    R = [[{'s': x} for x in RUBRIKER]]
    for r in rader:
        rad = [None] * len(RUBRIKER)
        for k, v in r.items(): i = k if isinstance(k, int) else RUBRIKER.index(k); rad[i] = _cell(i, v)
        R.append(rad)
    while len(R) < antal: R.append([])
    return {'title': titel, 'sheetId': sid, 'rows': R, 'rowCount': antal, 'colCount': len(RUBRIKER)}
def kalkylark(**manader):
    """Tolv flikar för 2027. Get-in Tekniker, End of day Tekniker och Arbetstid räknas ut med formel, som i det riktiga arket."""
    return {'formulas': True, 'tabs': [_flik(m + ' 2027', 100 + i, manader.get(m, ())) for i, m in enumerate(MAN)]}
def arkrad(id, datum, namn='Testkonsert', **x):
    r = {'Datum': datum, 'Typ': 'Konsert', 'Evenemang': namn, 'Lokal': 'Stora Scen', 'Get-in Produktion': '14:00', 'Soundcheck': '16:00', 'Doors': '19:00', 'Start': '19:30', 'Paus': 'Nej',
         'Event Curfew': '22:00', 'KK-id': 'kk:%s:%sv:1' % (id, id), 4: True, 5: True, 6: False, 7: False, 8: False, 9: False, 27: 'Ej Bokad', 28: 'Ej Bokad'}
    r.update({k.replace('__', '-').replace('_', ' '): v for k, v in x.items()}); return r
def synkevenemang(id='e1', datum='2027-01-15', namn='Testkonsert'):
    """Ett evenemang som stämmer exakt med arkrad()."""
    s = schema(Get__in_Tekniker='13:00', Get__in_Produktion='14:00', Soundcheck='16:00', Doors='19:00', Start='19:30', Event_Curfew='22:00', End_of_day_Tekniker='23:00', Paus='20:30?')
    return evenemang(id, datum, namn, sch=s, personal=[{'id': id + 'm', 'cat': 'sound', 'name': ''}, {'id': id + 'l', 'cat': 'light', 'name': ''}])

# ---------- hjälp i kalendern ----------
def dok(pg, sokvag): return pg.evaluate('p=>__store[p]===undefined?null:__store[p]', sokvag)
def synka(pg, n=1):
    for _ in range(n): pg.evaluate("__T.runSync('manual')"); vila(pg)
def punkt(pg, text, id='e1'):
    return ', '.join(r['time'] + ('' if r['ok'] else '?') for r in dok(pg, 'events/' + id)['venues'][0]['schedule'] if r['text'] == text)
def cell(pg, rubrik, rad=1, flik=0):
    x = pg.evaluate('([t,r,c])=>(__sheet.tabs[t].rows[r]||[])[c]||null', [flik, rad, rubrik if isinstance(rubrik, int) else RUBRIKER.index(rubrik)])
    if not x: return None
    if x.get('n') is not None:
        n = x['n']
        if rubrik == 'Datum': return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(n))).isoformat()
        if rubrik != 'Arbetstid (h)' and 0 <= n < 1: m = round(n * 1440) % 1440; return '%02d:%02d' % (m // 60, m % 60)
        return n
    return x.get('s', x.get('b'))
def satt_cell(pg, rubrik, varde, rad=1, flik=0, stampel=None):
    i = rubrik if isinstance(rubrik, int) else RUBRIKER.index(rubrik)
    pg.evaluate("""([t,r,c,v,k,ts])=>{var R=__sheet.tabs[t].rows[r];R[c]=v||undefined;if(ts){R[k]={s:ts};}__sheet.calc();__sheet.mt=new Date(Date.parse(__sheet.mt)+1000).toISOString();}""",
                [flik, rad, i, _cell(i, varde) if varde else None, RUBRIKER.index('Senast ändrad'), stampel])
def redigera(pg, js, id='e1'):
    """Öppnar evenemanget i redigeringsläge, kör js mot utkastet (d = evenemang, v = lokal, p(text) = schemapunkt) och sparar."""
    pg.evaluate("""([i,js])=>{__T.nav('event',{id:i,sel:__T.findEv(i).date});__T.A.edit();var d=__T.state.draftEv,v=d.venues[0],p=t=>v.schedule.filter(x=>x.text===t)[0];
      (new Function('d','v','p',js))(d,v,p);__T.state.dirty=true;__T.A['save-edit']();}""", [id, js]); vila(pg, 500)
def pdftext(pg, uttryck):
    d = bytes(pg.evaluate("(()=>{var d=%s;d=d.doc||d;return Array.from(new Uint8Array(d.output('arraybuffer')))})()" % uttryck))
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(d); f.flush(); return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, check=True).stdout

# ---------- bygget ----------
VERKTYGSFILER = ('build.py', 'kontroll.py', 'publicera.py', 'teknikervy.js')
def dagar(n): return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
def underlag(evs, listor, bilder=None, kod=None, last=None, rot=None, antal=None):
    """Lägger databasens export i en tillfällig kopia av verktygen, i samma format som den riktiga exporten. Ger mappen."""
    rot = rot or tempfile.mkdtemp(prefix='kk-bygge-'); v = os.path.join(rot, 'verktyg'); d = os.path.join(v, 'data'); shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, 'bilder'))
    for f in VERKTYGSFILER:
        if not os.path.exists(os.path.join(v, f)): shutil.copy(os.path.join(VERKTYG, f), v)
    def skriv(f, t): open(os.path.join(d, f), 'w', encoding='utf8').write(t)
    rader = {'events': {e['id']: e for e in evs}, 'lists': {k: {'items': x} for k, x in listor.items()}}
    for k, r in rader.items(): skriv(k + '.jsonl', ''.join(json.dumps({'notice': 'x', 'id': i, 'data': x, 'version': 1}, ensure_ascii=False) + '\n' for i, x in r.items()))
    skriv('antal.json', json.dumps(antal or {k: len(r) for k, r in rader.items()})); skriv('last.txt', str(int(last or time.time())))
    for i, b in (bilder or {}).items(): open(os.path.join(d, 'bilder', i), 'wb').write(b)
    open(os.path.join(v, 'orig.html'), 'w', encoding='utf8').write(kod or KOD); return rot
def kor_skript(rot, skript, *flaggor):
    r = subprocess.run([sys.executable, os.path.join(rot, 'verktyg', skript), *flaggor], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
def bygg(evs, listor, **k):
    """Ger (slutkod, utskrift, mapp)."""
    rot = underlag(evs, listor, **k); return (*kor_skript(rot, 'build.py'), rot)
def sida(rot): return las(os.path.join(rot, 'verktyg', 'dist', 'index.html'))
def bildfiler(rot):
    m = os.path.join(rot, 'verktyg', 'dist', 'bilder'); return {'bilder/' + f: open(os.path.join(m, f), 'rb').read() for f in os.listdir(m)} if os.path.isdir(m) else {}
def las_upp(html, kod):
    """Dekrypterar det en personlig länk ger tillgång till."""
    import base64, hashlib
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    D = json.loads(re.search(r'var PUB_DATA=(\{.*?\});</script>', html).group(1)); b = base64.b64decode
    r = D['b'][hashlib.sha256(('kk-pub-id:' + kod).encode()).hexdigest()[:24]]
    n = hashlib.pbkdf2_hmac('sha256', kod.encode(), b(r['s']), D['it'], 32); return json.loads(AESGCM(n).decrypt(b(r['iv']), b(r['c']), None))
