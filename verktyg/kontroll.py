#!/usr/bin/env python3
"""Kontrollerar en byggd teknikervy innan den publiceras.

Skriptet låser upp varje personlig länk och jämför innehållet med databasens export. Urvalet räknas ut här på nytt,
utan att använda build.py, så att ett fel i bygget inte också döljs i kontrollen. Avslutar med fel om något inte stämmer.
Inga namn, koder eller telefonnummer skrivs ut.
"""
import base64, glob, hashlib, json, os, re, subprocess, sys, tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HAR = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HAR, 'data'); DIST = os.path.join(HAR, 'dist'); ROT = os.path.dirname(HAR)
FEL = []
def fel(t):
    if t not in FEL: FEL.append(t)

TILLATET = {
    'evenemang': {'id', 'name', 'date', 'cat', 'venues'},
    'lokal': {'id', 'key', 'comment', 'desc', 'techinfo', 'folder', 'loger', 'middag', 'handsInfo', 'guests', 'staff', 'schedule', 'rentals', 'hands', 'kont'},
    'staff': {'id', 'cat', 'name'}, 'schedule': {'id', 'time', 'text', 'ok'}, 'rentals': {'id', 'text', 'qty', 'ok'}, 'hands': {'id', 'text', 'qty', 'hours', 'ok'},
    'arr': {'id', 'company', 'name', 'phone', 'email'}, 'house': {'name', 'phone', 'email'},
    'crew': {'name', 'tok'}, 'venueinfo': {'k', 'codes', 'info', 'url', 'imgs'}, 'staffcats': {'k', 'n', 'col', 'src'}, 'person': {'name', 'phone', 'email'}}

nm = lambda n: ' '.join(str(n or '').lower().split())

def export(samling):
    ut = {}
    for f in glob.glob(os.path.join(DATA, samling + '*.jsonl')):
        for rad in open(f, encoding='utf8'):
            if rad.strip():
                o = json.loads(rad)
                if 'data' in o and 'id' in o: ut[o['id']] = o['data']
    return ut

def folk(e):
    s = set()
    for v in e.get('venues') or []:
        if isinstance(v.get('staff'), list): s |= {nm(p.get('name')) for p in v['staff']}
        else: s |= {nm((v.get('kont') or {}).get(k)) for k in ('sound', 'light', 'video')}
    return s - {''}

def pub_data(html):
    m = re.search(r'<script>var PUB_DATA=(\{.*?\});</script>', html); return json.loads(m.group(1)) if m else None

def las_upp(D, kod):
    u = base64.b64decode; r = D['b'].get(hashlib.sha256(('kk-pub-id:' + kod).encode()).hexdigest()[:24])
    if not r: return None
    return json.loads(AESGCM(hashlib.pbkdf2_hmac('sha256', kod.encode(), u(r['s']), D['it'], 32)).decrypt(u(r['iv']), u(r['c']), None))

def falt(d, typ, var):
    extra = set(d) - TILLATET[typ]
    if extra: fel('otillåtna fält i %s: %s' % (var, ', '.join(sorted(extra))))

def kolla_lank(p, rad, evs, listor):
    ska = {i for i, e in evs.items() if nm(rad['name']) in folk(e)}
    if set(p['ev']) != ska: fel('en länk har %d pass men ska ha %d' % (len(p['ev']), len(ska)))
    med = set().union(*[folk(evs[i]) for i in ska]) if ska else set()
    for i, e in p['ev'].items():
        falt(e, 'evenemang', 'evenemang')
        if i in evs and len(e['venues']) != len(evs[i]['venues']): fel('en lokal saknas i ett evenemang')
        for v, orig in zip(e['venues'], evs.get(i, {}).get('venues', [])):
            falt(v, 'lokal', 'lokal')
            for l in ('staff', 'schedule', 'rentals', 'hands'):
                for r in v.get(l) or []:
                    falt(r, l, l)
                    if l != 'staff' and not r.get('ok'): fel('obekräftade rader i ' + l)
                if l != 'staff' and len(v.get(l) or []) != sum(bool(r.get('ok')) for r in orig.get(l) or []): fel('fel antal rader i ' + l)
            for a in v['kont']['arr']: falt(a, 'arr', 'arrangör')
            falt(v['kont']['house'], 'house', 'husansvarig')
    L = p['ls']
    if [(c.get('name'), c.get('tok')) for c in L.get('crew', [])] != [(rad['name'], rad['tok'])]: fel('en länk innehåller någon annans länkkod')
    if {v['k']: v.get('codes') or '' for v in L.get('venueinfo', [])} != {v['k']: v.get('codes') or '' for v in listor['venueinfo']}: fel('dörrkoderna saknas eller är fel i en länk')
    for k, rader in L.items():
        if k in ('org', 'house', 'rates', 'gear', 'hosp', 'archive'): fel('listan %s ska inte finnas i länkarna' % k)
        for r in rader:
            falt(r, k if k in ('crew', 'venueinfo', 'staffcats') else 'person', 'listan ' + k)
            if k not in ('crew', 'venueinfo', 'staffcats') and nm(r.get('name')) not in med: fel('en länk innehåller kontaktuppgifter till någon som inte är bokad på samma evenemang')
    # alla kontakter som finns i Teknikerlistan ska följa med, annars saknas telefonnummer i vyn
    for k in ('sound', 'light', 'video'):
        if {nm(r['name']) for r in L.get(k, [])} != {nm(r.get('name')) for r in listor.get(k) or []} & med: fel('kontaktuppgifter saknas i en länk')

def kolla_bilder(p):
    for i, b in (p.get('img') or {}).items():
        f = os.path.join(DIST, b['f'])
        if not re.fullmatch(r'bilder/[0-9a-f]{16}\.bin', b['f']) or not os.path.exists(f): fel('en bildfil saknas'); continue
        d = open(f, 'rb').read()
        try: AESGCM(base64.b64decode(b['k'])).decrypt(d[:12], d[12:], None)
        except Exception: fel('en bild går inte att låsa upp')

def kolla_klartext(html, D, evs, listor):
    """Allt utanför den krypterade datan får läsas av vem som helst."""
    oppet = re.sub(r'<script>var PUB_DATA=\{.*?\};</script>', '', html).lower(); kalender = open(os.path.join(HAR, 'orig.html'), encoding='utf8').read().lower()
    personer = [r for k, v in listor.items() if k not in ('crew', 'venueinfo', 'staffcats') for r in v or [] if isinstance(r, dict)]
    personer += [a for e in evs.values() for v in e.get('venues') or [] for a in (v.get('kont') or {}).get('arr') or []] + [(v.get('kont') or {}).get('house') or {} for e in evs.values() for v in e.get('venues') or []]
    def sok(vad, varden, exakt):
        for x in {str(x).strip().lower() for x in varden if x}:
            # korta eller vanliga ord kan råka finnas i koden: då räknas bara det som har tillkommit i bygget
            if len(x) >= 4 and (oppet.count(x) if exakt and len(x) >= 6 else oppet.count(x) > kalender.count(x)): fel('%s ligger i klartext' % vad); return
    sok('en länkkod', [c.get('tok') for c in listor['crew']], True); sok('ett telefonnummer', [r.get('phone') for r in personer], True); sok('en e-postadress', [r.get('email') for r in personer], True)
    sok('ett namn', [r.get('name') for r in personer + listor['crew'] if ' ' in str(r.get('name') or '').strip()], True); sok('ett företag', [r.get('company') for r in personer], False)
    sok('en dörrkod', [w for v in listor['venueinfo'] for rad in re.split(r'[\n,;]', v.get('codes') or '') for w in [rad] + rad.split(':')[-1:]], False); sok('ett evenemangsnamn', [e.get('name') for e in evs.values()], False)
    if re.search(r"\b(amount|kamount|unit|icost|rate|krate|gage|otRate)\s*:\s*['\"]?[1-9]", oppet, re.I) or re.search(r"_mk_\w+\s*:\s*\[[^\]]*,\s*[1-9]", oppet): fel('ett pris eller påslag ligger i klartext i koden')
    if re.search(r"['\"][0-9a-f]{64}['\"]", oppet): fel('en lösenordshash ligger i klartext')
    if 'noindex' not in oppet: fel('sidan saknar noindex')

def kolla_kod(html):
    for attr, kod in re.findall(r'<script([^>]*)>(.*?)</script>', html, re.S):
        if 'application/json' in attr or ' src=' in attr: continue
        with tempfile.NamedTemporaryFile('w', suffix='.js', encoding='utf8') as f:
            f.write(kod); f.flush()
            if subprocess.run(['node', '--check', f.name], capture_output=True).returncode: fel('koden på sidan har ett syntaxfel')

def kolla_minskning(D, listor, evs, antal):
    """Jämför med det som ligger ute nu. Halveras antalet pass är det troligare att hämtningen gick fel."""
    ute = os.path.join(ROT, 'index.html'); gammal = pub_data(open(ute, encoding='utf8').read()) if os.path.exists(ute) else None
    if not gammal: return
    fran = (datetime.now(ZoneInfo('Europe/Stockholm')) - timedelta(days=60)).strftime('%Y-%m-%d'); fore = 0
    for c in listor['crew']:
        try: p = las_upp(gammal, c['tok'])
        except Exception: p = None
        fore += sum(e.get('date', '') >= fran for e in (p or {'ev': {}})['ev'].values())
    if fore >= 6 and antal * 2 < fore: fel('antalet pass har minskat från %d till %d. Stämmer det: kör igen med --godkann-minskning' % (fore, antal))

def main():
    html = open(os.path.join(DIST, 'index.html'), encoding='utf8').read(); D = pub_data(html)
    evs, listor = export('events'), {k: v.get('items') or [] for k, v in export('lists').items()}; antal = json.load(open(os.path.join(DATA, 'antal.json')))
    for s, n in (('events', len(evs)), ('lists', len(listor))):
        if antal.get(s) != n: fel('exporten av %s är inte komplett (%d av %s)' % (s, n, antal.get(s)))
    if not D: fel('sidan saknar data')
    elif not listor.get('crew') or not listor.get('venueinfo'): fel('listorna med länkar eller venue-information är tomma')
    else:
        fran = (datetime.now(ZoneInfo('Europe/Stockholm')) - timedelta(days=60)).strftime('%Y-%m-%d'); evs = {i: e for i, e in evs.items() if not e.get('del') and str(e.get('date') or '') >= fran}; pass_ = 0
        if len(D['b']) != len(listor['crew']): fel('sidan har %d länkar men databasen har %d' % (len(D['b']), len(listor['crew'])))
        for rad in listor['crew']:
            try: p = las_upp(D, rad['tok'])
            except Exception: p = None
            if not p: fel('en länk går inte att låsa upp'); continue
            pass_ += len(p['ev']); kolla_lank(p, rad, evs, listor); kolla_bilder(p)
        kolla_klartext(html, D, evs, listor); kolla_kod(html)
        if '--godkann-minskning' not in sys.argv: kolla_minskning(D, listor, evs, pass_)
        if not FEL: print('Kontrollen är godkänd: %d länkar upplåsta, %d pass, inget i klartext.' % (len(listor['crew']), pass_))
    for f in FEL: print('FEL: ' + f)
    sys.exit(1 if FEL else 0)

if __name__ == '__main__': main()
