"""Bygget, kontrollen och publiceringen av den publika teknikervyn."""
from rigg import *
from tester import test, lika
F = dagar(10)
def png():
    import struct, zlib
    def del_(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + del_(b'IHDR', struct.pack('>IIBBBBB', 3, 2, 8, 2, 0, 0, 0)) + del_(b'IDAT', zlib.compress(b''.join(b'\0' + b'\x33\x66\x99' * 3 for _ in range(2)))) + del_(b'IEND', b'')
def data(**lst):
    e = evenemang('e1', F, sch=schema(Get__in_Tekniker='10:00') + [{'id': 'u', 'time': '21:21', 'text': 'OKLARPUNKT', 'ok': False}], personal=[{'id': 'm', 'cat': 'sound', 'name': 'Anna Ljud'}, {'id': 'n', 'cat': 'light', 'name': 'Cia Ljus'}],
                  utr=[{'id': 'r1', 'text': 'Testpryl', 'qty': '2', 'ok': True}, {'id': 'r2', 'text': 'OKLARPRYL', 'qty': '1', 'ok': False}], hands=[{'id': 'h1', 'text': 'Testlast', 'qty': '2', 'hours': '4', 'ok': True}, {'id': 'h2', 'text': 'OKLARLAST', 'qty': '2', 'hours': '4', 'ok': False}])
    L = {k[6:]: v['items'] for k, v in databas([e]).items() if k.startswith('lists/')}; L.update(lst); return [e], L
def klar(*a, **k):
    kod, ut, rot = bygg(*(a or data()), **k); assert kod == 0, ut; return rot
def godkand(rot, *f): return kor_skript(rot, 'kontroll.py', *f)
def andra(rot, fn, kod=KOD_A):
    """Låser upp en länk, ändrar innehållet med fn och låser igen. För att prova att kontrollen slår till."""
    sys.path.insert(0, VERKTYG); import build
    h = sida(rot); p = las_upp(h, kod); fn(p); bid, post = build.las_in(kod, p); D = json.loads(re.search(r'var PUB_DATA=(\{.*?\});</script>', h).group(1)); D['b'][bid] = post
    open(rot + '/verktyg/dist/index.html', 'w', encoding='utf8').write(re.sub(r'var PUB_DATA=\{.*?\};</script>', lambda m: 'var PUB_DATA=' + json.dumps(D) + ';</script>', h))

# ---------- innehåll ----------
@test('Teknikervyn: bygget fungerar, kontrollen godkänner det och inget känsligt ligger i klartext')
def _(r):
    rot = klar(); h = sida(rot); lika([x for x in ('TESTKOD', KOD_A, KOD_B, 'Anna Ljud', '000-111', 'olle@example.com', 'Testkonsert', 'OKLARPUNKT') if x in h], []); assert 'noindex' in h
    kod, ut = godkand(rot); lika(kod, 0, ut)

@test('Teknikervyn: inga priser, påslag eller lösenordshashar i den publika koden')
def _(r):
    h = sida(klar())
    for namn in ('RATE_DEF', 'SH_DEF'): lika(re.findall(r"amount:'([^']+)'", re.search(r'var ' + namn + r'=\[.*?\];', h).group(0)), [], namn)
    lika(set(re.findall(r',(\d+)\]', re.search(r'var MK_DEF=\{.*?\};', h).group(0))), {'0'}); lika(re.findall(r"unit:'\d+'", h), []); lika(re.findall(r"'[0-9a-f]{64}'", h), [])

@test('Teknikervyn: länken ger egna pass, men inga priser och inget obekräftat')
def _(r):
    p = las_upp(sida(klar()), KOD_A); lika(list(p['ev']), ['e1']); s = json.dumps(p['ev'], ensure_ascii=False); assert 'Testpryl' in s and 'Testlast' in s
    lika([x for x in ('OKLARPUNKT', 'OKLARPRYL', 'OKLARLAST', '"unit"', '"icost"', '"supplier"', '"rate"', '"krate"', '"c"', 'budget') if x in s], [])

@test('Teknikervyn: länken har bara kontakter till dem som är bokade på samma evenemang')
def _(r):
    h = sida(klar()); s = json.dumps(las_upp(h, KOD_A)['ls'], ensure_ascii=False); assert '000-333' in s and '000-111' in s      # kollegan och en själv
    lika([x for x in ('000-222', 'Bo Ljud', '000-444', '000-555', KOD_B) if x in s], [])
    s = json.dumps(las_upp(h, KOD_B), ensure_ascii=False); lika([x for x in ('000-111', '000-222', '000-333', '000-444', '000-555', 'example.com', KOD_A) if x in s], [])

@test('Teknikervyn: en länk utan bokade pass visar ändå Venue-fliken och dörrkoderna')
def _(r):
    h = sida(klar()); lika(las_upp(h, KOD_B)['ev'], {}); pg = r.oppna_publik(h, '#crew-' + KOD_B); assert 'inga kommande pass' in pg.inner_text('#app'); pg.click('[data-act=venues]'); t = pg.inner_text('#app'); assert 'TESTKOD' in t and 'Testinfo' in t; lika(pg.fel, [])

@test('Teknikervyn: ett nytt, okänt fält i databasen följer inte med')
def _(r):
    evs, L = data(); e = evs[0]; v = e['venues'][0]
    for d in (e, v, v['staff'][0], v['schedule'][0], v['rentals'][0], v['hands'][0], v['kont']['house'], L['venueinfo'][0], L['sound'][0]): d['nyttfalt'] = 'SMYGVARDE'
    v['rentals'][0]['unit'] = 'SMYGVARDE'; v['budget'] = [{'id': 'b', 'text': 'SMYGVARDE'}]; L['nylista'] = [{'name': 'SMYGVARDE'}]
    rot = klar(evs, L); h = sida(rot); assert 'SMYGVARDE' not in json.dumps([las_upp(h, KOD_A), las_upp(h, KOD_B)]); lika(godkand(rot)[0], 0)

@test('Teknikervyn: äldre evenemang utan personallista fungerar')
def _(r):
    evs, L = data(); v = evs[0]['venues'][0]; del v['staff']; v['kont']['sound'] = 'anna  LJUD'; rot = klar(evs, L); lika(godkand(rot)[0], 0); pg = r.oppna_publik(sida(rot), '#crew-' + KOD_A); assert 'Testkonsert' in pg.inner_text('#app')

# ---------- sidan ----------
@test('Teknikervyn: sidan visar passet, kontakterna och när den uppdaterades, och daysheeten kan laddas ner')
def _(r):
    pg = r.oppna_publik(sida(klar()), '#crew-' + KOD_A); t = pg.inner_text('#app'); assert 'Testkonsert' in t and 'Get-in 10:00' in t and 'Schemat uppdaterades ' + dagar(0)[:8] in t, t[:300]
    pg.locator('.crewc').first.click(); t = pg.inner_text('#app'); assert 'Testpryl' in t and '000-333' in t and 'OKLAR' not in t
    pg.click('[data-act=xp-open]'); pg.click('[data-act=xp-save]'); pg.wait_for_selector('[data-act=pv-save]')
    with pg.expect_download() as d: pg.click('[data-act=pv-save]')
    assert d.value.suggested_filename.startswith('daysheet-'); lika(pg.fel, [])

@test('Teknikervyn: fel länk och ingen länk ger ett tydligt besked')
def _(r):
    h = sida(klar()); assert 'Länken fungerar inte' in r.oppna_publik(h, '#crew-FINNSINTE123').inner_text('#app'); pg = r.oppna_publik(h); assert 'personliga länk' in pg.inner_text('#app'); lika(pg.locator('#app svg').count(), 1)
    pg.evaluate("location.hash='crew-%s'" % KOD_A); pg.wait_for_selector('.crewc', timeout=8000); assert 'Testkonsert' in pg.inner_text('#app')

@test('Teknikervyn: klockslaget stämmer även under sommartid')
def _(r):
    sys.path.insert(0, VERKTYG); import build
    lika(datetime.datetime.fromtimestamp(1814436000, build.TID).strftime('%H:%M'), datetime.datetime.fromtimestamp(1814436000, datetime.timezone(datetime.timedelta(hours=2))).strftime('%H:%M'))

# ---------- kalenderns kod kan ändras ----------
@test('Teknikervyn: lösenordsinloggningen och andra rester finns inte kvar i kalendern')
def _(r):
    for t in ('HASHES', 'loginHtml', 'checkAdminPw', 'buildPdf', 'doExport', 'id="seed"', 'P.removed', 'SYNC.plan', 'kk-role', 'type="password"'): assert t not in KOD, t
    assert not re.search(r"['\"][0-9a-f]{64}['\"]", KOD); rot = klar(*data()); assert 'personliga länk' in r.oppna_publik(sida(rot)).inner_text('#app')

@test('Teknikervyn: bygget stannar med ett tydligt besked om kalenderns kod inte känns igen')
def _(r):
    kod, ut, _ = bygg(*data(), kod=KOD.replace('function imgSrc(', 'function bildAdress(')); assert kod and 'STOPP: hittar inte bildfunktionen' in ut, ut

# ---------- bilder ----------
def med_bild():
    evs, L = data(); L['venueinfo'][0]['imgs'] = [{'id': 'bildettest', 'cap': 'Testentre'}]; return evs, L
@test('Bilder: ligger krypterade i egna filer och visas i Venue-fliken')
def _(r):
    rot = klar(*med_bild(), bilder={'bildettest': png()}); f = bildfiler(rot); lika(len(f), 1); assert b'PNG' not in list(f.values())[0]; lika(godkand(rot)[0], 0); assert 'Testentre' not in sida(rot)
    pg = r.oppna_publik(sida(rot), '#crew-' + KOD_B, f); pg.click('[data-act=venues]'); pg.wait_for_function("(()=>{var i=document.querySelector('.vthumb img');i&&i.scrollIntoView();return i&&i.naturalWidth===3})()", timeout=8000)
    pg.click('[data-act=v-img]'); pg.wait_for_function("document.querySelector('.vbig img').naturalWidth===3"); lika(pg.fel, [])

@test('Bilder: samma fil nästa gång utan ny hämtning, men ny fil när en länk byts ut')
def _(r):
    evs, L = med_bild(); rot = klar(evs, L, bilder={'bildettest': png()}); f = bildfiler(rot); os.makedirs(rot + '/bilder')
    for n, b in f.items(): open(rot + '/' + n, 'wb').write(b)
    underlag(evs, L, rot=rot); kod, ut = kor_skript(rot, 'build.py'); lika(kod, 0, ut); lika(bildfiler(rot), f)
    L['crew'][1]['tok'] = 'NYTESTLANKEXEMPELC'; underlag(evs, L, rot=rot); kod, ut = kor_skript(rot, 'build.py'); lika(kod, 3); assert 'Saknar bild bildettest' in ut

# ---------- kontrollen ----------
def stoppas(rot, text, *f):
    kod, ut = godkand(rot, *f); assert kod == 1 and text in ut, 'kontrollen missade: %s (%s)' % (text, ut.strip()[:200]); lika([x for x in ('Anna', 'TESTKOD', '000-', KOD_A) if x in ut], [], 'uppgifter i utskriften')
@test('Kontrollen: stoppar tomma eller ofullständiga hämtningar')
def _(r):
    evs, L = data(); kod, ut, _ = bygg([], L, antal={'events': 1, 'lists': len(L)}); assert kod and 'exporten av events' in ut
    rot = klar(); p = rot + '/verktyg/data/events.jsonl'; open(p, 'w').close(); stoppas(rot, 'inte komplett')
    kod, ut, _ = bygg(evs, dict(L, venueinfo=[])); assert kod and 'venueinfo' in ut
    kod, ut, _ = bygg(evs, L, last=time.time() - 86400); assert kod and 'inte nyss' in ut

@test('Kontrollen: stoppar när ett pass, en länk eller dörrkoderna saknas')
def _(r):
    rot = klar(); andra(rot, lambda p: p['ev'].clear()); stoppas(rot, 'en länk har 0 pass men ska ha 1')
    rot = klar(); andra(rot, lambda p: p['ls'].update(venueinfo=[]), KOD_B); stoppas(rot, 'dörrkoderna saknas')
    rot = klar(); h = sida(rot); D = re.search(r'"b": \{"([0-9a-f]{24})"', h).group(1); open(rot + '/verktyg/dist/index.html', 'w').write(h.replace(D, '0' * 24)); stoppas(rot, 'en länk går inte att låsa upp')

@test('Kontrollen: stoppar priser, obekräftade rader och kontakter som inte ska vara med')
def _(r):
    v = lambda p: p['ev']['e1']['venues'][0]
    for fn, text in ((lambda p: v(p)['rentals'][0].update(unit='1'), 'otillåtna fält i rentals: unit'), (lambda p: v(p)['schedule'].append({'id': 'x', 'time': '10:00', 'text': 'x', 'ok': False}), 'obekräftade rader i schedule'),
                     (lambda p: v(p)['hands'].append({'id': 'x', 'ok': False}), 'obekräftade rader i hands'), (lambda p: p['ls']['sound'].append({'name': 'Bo Ljud', 'phone': '1'}), 'inte är bokad på samma evenemang'), (lambda p: p['ls'].update(org=[]), 'listan org')):
        rot = klar(); andra(rot, fn); stoppas(rot, text)

@test('Kontrollen: stoppar uppgifter i klartext')
def _(r):
    for rad, text in (('Anna Ljud', 'ett namn'), ('000-111', 'ett telefonnummer'), ('anna@example.com', 'en e-postadress'), (KOD_A, 'en länkkod'), ('TESTKOD', 'en dörrkod'), ('Testkonsert', 'ett evenemangsnamn'), ("<script>var x={amount:'1234'};</script>", 'ett pris')):
        rot = klar(); p = rot + '/verktyg/dist/index.html'; h = las(p); open(p, 'w').write(h.replace('</body>', rad + '</body>')); stoppas(rot, text)
    rot = klar(); p = rot + '/verktyg/dist/index.html'; h = las(p); open(p, 'w').write(h.replace('</body>', '<script>var x=;</script></body>')); stoppas(rot, 'syntaxfel')

@test('Kontrollen: stoppar om antalet pass halveras, men går att godkänna')
def _(r):
    evs, L = data(); many = [dict(copy.deepcopy(evs[0]), id='e%d' % i) for i in range(8)]; rot = klar(many, L); shutil.copy(rot + '/verktyg/dist/index.html', rot + '/index.html'); underlag(evs, L, rot=rot); lika(kor_skript(rot, 'build.py')[0], 0)
    stoppas(rot, 'har minskat från 8 till 1'); lika(godkand(rot, '--godkann-minskning')[0], 0)

# ---------- publiceringen ----------
def git(*a, cwd): return subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
def repo():
    """Ett låtsat GitHub: ett tomt repo på disken som bara testet når."""
    bas = tempfile.mkdtemp(prefix='kk-repo-'); git('init', '-q', '--bare', '-b', 'main', 'hub.git', cwd=bas); git('clone', '-q', 'hub.git', 'start', cwd=bas); s = bas + '/start'; os.makedirs(s + '/verktyg'); os.makedirs(s + '/bilder')
    for f in VERKTYGSFILER: shutil.copy(os.path.join(VERKTYG, f), s + '/verktyg/')
    shutil.copy(os.path.join(os.path.dirname(VERKTYG), '.gitignore'), s); open(s + '/index.html', 'w').write('gammal'); open(s + '/bilder/gammal.jpg', 'w').write('x'); open(s + '/README.md', 'w').write('läs mig')
    git('add', '-A', cwd=s); git('-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qm', 'start', cwd=s); git('push', '-q', 'origin', 'HEAD:main', cwd=s); return bas
def korning(bas, namn, last, evs=None):
    git('clone', '-q', 'hub.git', namn, cwd=bas); m = bas + '/' + namn; git('config', 'user.name', 't', cwd=m); git('config', 'user.email', 't@example.com', cwd=m); d = data(); underlag(evs or d[0], d[1], rot=m, last=last); kod, ut = kor_skript(m, 'build.py'); assert kod == 0, ut; return m
def ute(bas, f='index.html'): return git('show', 'main:' + f, cwd=bas + '/hub.git')

@test('Publicering: byter bara ut sidan och bilderna, i en enda commit utan historik')
def _(r):
    bas = repo(); m = korning(bas, 'a', time.time()); kod, ut = kor_skript(m, 'publicera.py', '--prova'); assert kod == 0 and ute(bas) == 'gammal', ut
    kod, ut = kor_skript(m, 'publicera.py'); assert kod == 0 and 'Publicerat' in ut, ut; f = git('ls-tree', '-r', '--name-only', 'main', cwd=bas + '/hub.git').split('\n')
    lika(sorted(f), sorted(['.gitignore', 'README.md', 'index.html'] + ['verktyg/' + x for x in VERKTYGSFILER])); lika(git('rev-list', '--count', 'main', cwd=bas + '/hub.git'), '1'); assert 'PUB_DATA' in ute(bas)

@test('Publicering: den senast lästa databasen vinner när två körningar överlappar')
def _(r):
    nu = time.time(); bas = repo(); d = data()[0]; ny = copy.deepcopy(d); ny[0]['name'] = 'Nyare namn'; a = korning(bas, 'a', nu - 600, d); b = korning(bas, 'b', nu - 420, ny)
    assert 'Publicerat' in kor_skript(a, 'publicera.py')[1]; assert 'Publicerat' in kor_skript(b, 'publicera.py')[1]; lika(las_upp(ute(bas), KOD_A)['ev']['e1']['name'], 'Nyare namn')      # A hann publicera efter att B startat
    bas = repo(); a = korning(bas, 'a', nu - 600, d); b = korning(bas, 'b', nu - 420, ny); kor_skript(b, 'publicera.py'); kod, ut = kor_skript(a, 'publicera.py'); assert kod == 0 and 'nyare data ligger redan ute' in ut, ut
    lika(las_upp(ute(bas), KOD_A)['ev']['e1']['name'], 'Nyare namn')

@test('Publicering: stannar om kontrollen inte är godkänd eller om verktygen har ändrats under tiden')
def _(r):
    bas = repo(); m = korning(bas, 'a', time.time()); andra(m, lambda p: p['ev'].clear()); kod, ut = kor_skript(m, 'publicera.py'); assert kod and 'Inget är publicerat' in ut; lika(ute(bas), 'gammal')
    m = korning(bas, 'b', time.time()); s = bas + '/start'; open(s + '/verktyg/build.py', 'a').write('\n# ny\n'); git('-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qam', 'nytt verktyg', cwd=s); git('push', '-q', 'origin', 'HEAD:main', cwd=s)
    kod, ut = kor_skript(m, 'publicera.py'); assert kod and 'ändrad på huvudgrenen' in ut, ut; lika(ute(bas), 'gammal')

@test('Repot: arbetsfilerna med riktig data ignoreras av git')
def _(r):
    bas = repo()
    for f in ('verktyg/orig.html', 'verktyg/data/events.jsonl', 'verktyg/data/bilder/x', 'verktyg/dist/index.html', 'verktyg/public.html', 'verktyg/__pycache__/x.pyc'): lika(subprocess.run(['git', 'check-ignore', '-q', f], cwd=bas + '/start').returncode, 0, f)
