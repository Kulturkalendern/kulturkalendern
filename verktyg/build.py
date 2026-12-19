#!/usr/bin/env python3
"""Bygger den publika, skrivskyddade teknikervyn av kalenderns sida och databas.

Varje teknikers data krypteras med en nyckel som räknas fram ur den personliga länkkoden. Koden finns bara i länken
(#crew-<kod>) och skickas aldrig till servern. Resultatet hamnar i verktyg/dist. Se README.md.
"""
import base64, glob, hashlib, hmac, json, os, re, shutil, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HAR = os.path.dirname(os.path.abspath(__file__))
DATA, DIST = os.path.join(HAR, 'data'), os.path.join(HAR, 'dist')
TID = ZoneInfo('Europe/Stockholm')
VARV = 100000          # PBKDF2
DAGAR_BAKAT = 60       # så gamla pass följer med

# Bara de här fälten följer med till teknikerna. Ett nytt fält i kalendern syns inte förrän det läggs till här.
EVENEMANG = ('id', 'name', 'date', 'cat')
LOKAL = ('id', 'key', 'comment', 'desc', 'techinfo', 'folder', 'loger', 'middag', 'handsInfo', 'guests')
RADER = {'staff': ('id', 'cat', 'name'), 'schedule': ('id', 'time', 'text', 'ok'), 'rentals': ('id', 'text', 'qty', 'ok'), 'hands': ('id', 'text', 'qty', 'hours', 'ok')}
BARA_BEKRAFTAT = ('schedule', 'rentals', 'hands')
ARRANGOR, HUSET = ('id', 'company', 'name', 'phone', 'email'), ('name', 'phone', 'email')
PERSON, KATEGORI = ('name', 'phone', 'email'), ('k', 'n', 'col', 'src')
VENUE, BILD = ('k', 'codes', 'info', 'url'), ('id', 'cap')

def stopp(text, kod=1):
    print('STOPP: ' + text); sys.exit(kod)

def namn(n):
    return re.sub(r'\s+', ' ', str(n or '').strip().lower())

def plocka(d, falt):
    return {f: d[f] for f in falt if f in (d or {})}

def las_export(samling):
    """Läser databasens export: en JSON-rad per dokument, i en eller flera filer."""
    ut = {}
    for fil in sorted(glob.glob(os.path.join(DATA, samling + '*.jsonl'))):
        for rad in open(fil, encoding='utf8'):
            if rad.strip():
                o = json.loads(rad)
                if 'id' in o and 'data' in o: ut[o['id']] = o['data']
    antal = json.load(open(os.path.join(DATA, 'antal.json'), encoding='utf8')).get(samling)
    if len(ut) != antal: stopp('exporten av %s har %d dokument men databasen svarade %s' % (samling, len(ut), antal))
    return ut

# ---------- urval ----------
def personal(v):
    if isinstance(v.get('staff'), list): return v['staff']
    k = v.get('kont') or {}      # äldre format
    return [{'id': 'm%s%s' % (v.get('id'), c), 'cat': c, 'name': k[c]} for c in ('sound', 'light', 'video') if (k.get(c) or '').strip()]

def bokade(e):
    return {namn(s.get('name')) for v in e.get('venues') or [] for s in personal(v)} - {''}

def rensa(e):
    ut = plocka(e, EVENEMANG); ut['venues'] = []
    for v in e.get('venues') or []:
        n = plocka(v, LOKAL); k = v.get('kont') or {}
        for lista, falt in RADER.items():
            rader = personal(v) if lista == 'staff' else v.get(lista) or []
            n[lista] = [plocka(r, falt) for r in rader if lista not in BARA_BEKRAFTAT or r.get('ok')]
        n['kont'] = {'arr': [plocka(a, ARRANGOR) for a in k.get('arr') or []], 'house': plocka(k.get('house') or {}, HUSET)}
        ut['venues'].append(n)
    return ut

def listor_for(egna, listor, rad):
    """Egen länk, Venue-fliken (alltid, även utan pass) och kontakter till dem som är bokade på samma evenemang."""
    med = set().union(*[bokade(e) for e in egna]) if egna else set()
    ut = {'crew': [plocka(rad, ('name', 'tok'))]}
    ut['venueinfo'] = [dict(plocka(v, VENUE), imgs=[plocka(b, BILD) for b in v.get('imgs') or []]) for v in listor['venueinfo']]
    if listor.get('staffcats'): ut['staffcats'] = [plocka(c, KATEGORI) for c in listor['staffcats']]
    for k in ['sound', 'light', 'video'] + [c['k'] for c in listor.get('staffcats') or []]:
        ut[k] = [plocka(p, PERSON) for p in listor.get(k) or [] if namn(p.get('name')) in med]
    return ut

# ---------- kryptering ----------
def b64(b): return base64.b64encode(b).decode()

def las_in(kod, innehall):
    salt, iv = os.urandom(16), os.urandom(12)
    nyckel = hashlib.pbkdf2_hmac('sha256', kod.encode(), salt, VARV, 32)
    return hashlib.sha256(('kk-pub-id:' + kod).encode()).hexdigest()[:24], {'s': b64(salt), 'iv': b64(iv), 'c': b64(AESGCM(nyckel).encrypt(iv, json.dumps(innehall, ensure_ascii=False).encode(), None))}

def bildtyp(b):
    for start, typ in ((b'\xff\xd8\xff', 'image/jpeg'), (b'\x89PNG', 'image/png'), (b'GIF8', 'image/gif')):
        if b.startswith(start): return typ
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP': return 'image/webp'
    if b'<svg' in b[:2000]: return 'image/svg+xml'
    stopp('en bild i Venue-fliken har ett okänt format')

def bilder(ids, koder):
    """Varje bild krypteras en gång som en egen fil. Nyckeln räknas fram ur alla länkkoder, så filen är densamma från
    gång till gång, men byts när en länk byts ut."""
    ut, saknas = {}, []
    hemlig = hashlib.sha256('\n'.join(['kk-bilder'] + sorted(koder)).encode()).digest()
    os.makedirs(os.path.join(DIST, 'bilder'))
    for i in sorted(ids):
        nyckel, iv = hmac.new(hemlig, b'nyckel:' + i.encode(), 'sha256').digest(), hmac.new(hemlig, b'iv:' + i.encode(), 'sha256').digest()[:12]
        fil = 'bilder/%s.bin' % hmac.new(hemlig, b'namn:' + i.encode(), 'sha256').hexdigest()[:16]
        ra, klar = glob.glob(os.path.join(DATA, 'bilder', i + '*')), os.path.join(os.path.dirname(HAR), fil)
        if ra: oppen = open(ra[0], 'rb').read()
        elif os.path.exists(klar): b = open(klar, 'rb').read(); oppen = AESGCM(nyckel).decrypt(b[:12], b[12:], None)
        else: saknas.append(i); continue
        open(os.path.join(DIST, fil), 'wb').write(iv + AESGCM(nyckel).encrypt(iv, oppen, None))
        ut[i] = {'f': fil, 'k': b64(nyckel), 't': bildtyp(oppen)}
    for i in saknas: print('Saknar bild %s: hämta den och spara den som verktyg/data/bilder/%s' % (i, i))
    if saknas: stopp('%d bild(er) saknas' % len(saknas), 3)
    return ut

# ---------- sidan ----------
def ett(monster, nytt, s, vad, krav=True):
    s, n = re.subn(monster, lambda m: m.expand(nytt) if isinstance(nytt, str) else nytt(m), s)
    if n != 1:
        if krav: stopp('hittar inte %s i kalenderns kod (%d träffar)' % (vad, n))
        print('OBS: hittar inte %s i kalenderns kod. Teknikervyn fungerar ändå.' % vad)
    return s

def utan_priser(s):
    """Kalenderns reservvärden för gager, stagehands, påslag och transport ska inte synas i den publika koden."""
    def tom(m): return re.sub(r"\b(amount|kamount)(\s*:\s*)(['\"])[^'\"]*\3", r"\1\2\3\3", m.group(0))
    s = re.sub(r'\bRATE_DEF\s*=\s*\[.*?\]\s*;', tom, s, flags=re.S); s = re.sub(r'\bSH_DEF\s*=\s*\[.*?\]\s*;', tom, s, flags=re.S)
    s = re.sub(r'\bMK_DEF\s*=\s*\{.*?\}\s*;', lambda m: re.sub(r',(\s*)\d+(?:\.\d+)?(\s*\])', r',\g<1>0\2', m.group(0)), s, flags=re.S)
    return re.sub(r"\b(unit|icost|rate|krate|gage|otRate)(\s*:\s*)(['\"])\d[\d .,]*\3", r"\1\2\3\3", s)

def sidan(s, pub):
    s = utan_priser(s)
    s = re.sub(r"(['\"])[0-9a-f]{64}\1", r"\1-\1", s)       # gamla lösenordshashar
    if 'KK_BILD' not in s: s = ett(r'function imgSrc\((\w+)\)\s*\{', r'\g<0>if(window.KK_BILD){return window.KK_BILD(\1);}', s, 'bildfunktionen')
    if 'KK_STAMPEL' not in s:
        s = ett(r"(Här ser du bara de dagar du är bokad\.)(</p>')", r"\1'+(window.KK_STAMPEL?' Schemat uppdaterades '+esc(window.KK_STAMPEL)+'.':'')+'\2", s, 'texten om senaste uppdatering', krav=False)
    s = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', s)
    s = ett(r'<title>[^<]*</title>', '<title>Kulturkalendern – Tekniker</title><meta name="robots" content="noindex,nofollow">', s, 'sidans titel')
    m = re.search(r"\bMARK\s*=\s*'(<svg[^']*)'", s)
    start = '<script>var PUB_DATA=%s;</script>\n<script>var PUB_MARK=%s;</script>\n<script>\n%s</script>' % (
        json.dumps(pub), json.dumps(m.group(1) if m else '').replace('<', '\\u003c'), open(os.path.join(HAR, 'teknikervy.js'), encoding='utf8').read())
    return ett(r'(?s)<script id="pg-code">(.*?)</script>', lambda m: '<script id="pg-code" type="text/plain">' + m.group(1) + '</script>\n' + start, s, 'kalenderns kod') if s.count('<script id="pg-code">') == 1 else stopp('hittar inte kalenderns kod')

def main():
    for f in ('orig.html', 'data/last.txt', 'data/antal.json'):
        if not os.path.exists(os.path.join(HAR, f)): stopp('filen verktyg/%s saknas' % f)
    last = int(open(os.path.join(DATA, 'last.txt')).read().strip()); alder = datetime.now().timestamp() - last
    if not -60 <= alder <= 3 * 3600: stopp('databasen lästes inte nyss (verktyg/data/last.txt är %d minuter gammal)' % (alder // 60))
    evs, listor = las_export('events'), {k: v.get('items') for k, v in las_export('lists').items()}
    for k in ('crew', 'venueinfo'):
        if not listor.get(k): stopp('listan %s är tom eller saknas' % k)
    koder = [c.get('tok') for c in listor['crew']]
    if not all(re.fullmatch(r'[A-Za-z0-9]{8,40}', str(k or '')) for k in koder) or len(set(koder)) != len(koder): stopp('en länkkod saknas, är felaktig eller finns två gånger')
    if not all(namn(c.get('name')) for c in listor['crew']): stopp('en länk saknar namn')
    fran = (datetime.now(TID) - timedelta(days=DAGAR_BAKAT)).strftime('%Y-%m-%d')
    evs = {i: e for i, e in evs.items() if not e.get('del') and str(e.get('date') or '') >= fran}
    shutil.rmtree(DIST, ignore_errors=True); os.makedirs(DIST)
    img = bilder({b['id'] for v in listor['venueinfo'] for b in v.get('imgs') or [] if re.fullmatch(r'[A-Za-z0-9_-]{4,200}', str(b.get('id') or ''))}, koder)
    b, pass_ = {}, 0
    for c in listor['crew']:
        egna = {i: e for i, e in evs.items() if namn(c['name']) in bokade(e)}; pass_ += len(egna)
        bid, post = las_in(c['tok'], {'ev': {i: rensa(e) for i, e in egna.items()}, 'ls': listor_for(list(egna.values()), listor, c), 'img': img}); b[bid] = post
    pub = {'it': VARV, 'last': last, 'at': datetime.fromtimestamp(last, TID).strftime('%Y-%m-%d %H:%M'), 'b': b}
    html = sidan(open(os.path.join(HAR, 'orig.html'), encoding='utf8').read(), pub)
    open(os.path.join(DIST, 'index.html'), 'w', encoding='utf8').write(html)
    print('Byggt: %d länkar, %d pass, %d bild(er), %d kB. Databasen lästes %s.' % (len(b), pass_, len(img), len(html.encode()) // 1024, pub['at']))

if __name__ == '__main__': main()
