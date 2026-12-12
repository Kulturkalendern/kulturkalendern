#!/usr/bin/env python3
"""Build the public, read-only technician view of Kulturkalendern.

Each technician's data (their booked events + venue info + contact lists) is
encrypted with a key derived from their personal link token, which lives only
in the URL fragment (#crew-<token>) and is never sent to the server.
"""
import base64, hashlib, json, os, re, sys
from datetime import datetime, timezone, timedelta
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'orig.html')
WEB = '--web' in sys.argv
OUT = os.path.join(HERE, 'dist/index.html' if WEB else 'public.html')
IT = 100000

events = json.load(open(os.path.join(HERE, 'data/events.json'), encoding='utf8'))
lists = json.load(open(os.path.join(HERE, 'data/lists.json'), encoding='utf8'))
img_map = json.load(open(os.path.join(HERE, 'data/img_map_web.json' if WEB else 'data/img_map.json'), encoding='utf8'))

def nm(n):
    return re.sub(r'\s+', ' ', str(n or '').strip().lower())

def has(e, name):
    k = nm(name)
    for v in e.get('venues') or []:
        names = [s.get('name') for s in v.get('staff') or []] if isinstance(v.get('staff'), list) \
            else [(v.get('kont') or {}).get(c) for c in ('sound', 'light', 'video')]
        if any(nm(x) == k for x in names if x):
            return True
    return False

def clean(e):
    e = json.loads(json.dumps(e))
    for v in e.get('venues') or []:
        v['budget'] = []
        for s in v.get('staff') or []:
            s.pop('c', None)
        # Tekniker ska inte se obekräftade schemapunkter, inte ens i den krypterade datan.
        v['schedule'] = [it for it in v.get('schedule') or [] if it.get('ok')]
    return e

def b64(b):
    return base64.b64encode(b).decode()

blobs = {}
report = []
for c in lists.get('crew', []):
    tok, name = c['tok'], c['name']
    evs = {e['id']: clean(e) for e in events if not e.get('del') and has(e, name)}
    ls = {k: v for k, v in lists.items() if k != 'crew'}
    ls['crew'] = [c]
    payload = json.dumps({'ev': evs, 'ls': ls, 'img': img_map}, ensure_ascii=False).encode()
    bid = hashlib.sha256(('kk-pub-id:' + tok).encode()).hexdigest()[:24]
    salt, iv = os.urandom(16), os.urandom(12)
    key = hashlib.pbkdf2_hmac('sha256', tok.encode(), salt, IT, 32)
    ct = AESGCM(key).encrypt(iv, payload, None)
    blobs[bid] = {'s': b64(salt), 'iv': b64(iv), 'c': b64(ct)}
    report.append((name, sorted(e['date'] + ' ' + e['name'] for e in evs.values())))

stamp = datetime.now(timezone(timedelta(hours=1))).strftime('%Y-%m-%d %H:%M')
pub = {'it': IT, 'at': stamp, 'b': blobs}

s = open(SRC, encoding='utf8').read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit('anchor found %d times: %r' % (n, old[:80]))
    s = s.replace(old, new)

# 1. No password logins in the public copy (and no password hashes exposed).
s, n = re.subn(r"var HASHES=\{admin:'[0-9a-f]{64}',tekniker:'[0-9a-f]{64}'\};", "var HASHES={admin:'-',tekniker:'-'};", s)
assert n == 1

# 2. Data comes from the encrypted snapshot, not the database.
a = s.index('function startDb(){')
b = s.index('function loadHtml(){')
s = s[:a] + r"""var PUB_IMG={};
function pubB64(x){var b=atob(x),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++){u[i]=b.charCodeAt(i);}return u;}
function pubHex(buf){return Array.prototype.map.call(new Uint8Array(buf),function(x){return ('0'+x.toString(16)).slice(-2);}).join('');}
function pubDone(p){SRV.ev=(p&&p.ev)||{};SRV.ls=(p&&p.ls)||{};SRV.pr={};SRV.pl={};PUB_IMG=(p&&p.img)||{};['ev','ls','pr','pl'].forEach(function(k){LOAD[k]=true;LOAD[k+'Ok']=true;});onData();}
function startDb(){
  var D=window.PUB_DATA,cs=window.crypto&&window.crypto.subtle;
  if(!state.crew||!D||!cs){pubDone(null);return;}
  var tok=state.crew,enc=new TextEncoder();
  cs.digest('SHA-256',enc.encode('kk-pub-id:'+tok)).then(function(h){
    var rec=D.b[pubHex(h).slice(0,24)];if(!rec){throw new Error('nolink');}
    return cs.importKey('raw',enc.encode(tok),'PBKDF2',false,['deriveKey']).then(function(k){
      return cs.deriveKey({name:'PBKDF2',salt:pubB64(rec.s),iterations:D.it,hash:'SHA-256'},k,{name:'AES-GCM',length:256},false,['decrypt']);
    }).then(function(key){return cs.decrypt({name:'AES-GCM',iv:pubB64(rec.iv)},key,pubB64(rec.c));});
  }).then(function(pt){pubDone(JSON.parse(new TextDecoder().decode(pt)));},function(){pubDone(null);});
}
function dlShim(){return {save:function(o){return new Promise(function(res,rej){try{var u=URL.createObjectURL(new Blob([o.data],{type:'application/pdf'})),a=document.createElement('a');a.href=u;a.download=o.filename||'schema.pdf';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(u);a.remove();},4000);res();}catch(e){rej(e);}});}};}
""" + s[b:]

# 3. Without a personal link: explain instead of showing the role picker.
rep("function loginHtml(){\n", "function loginHtml(){\n  return '<main class=\"login\"><div class=\"brand\">'+MARK+'<h1>Kulturkalendern</h1><p>Det här är teknikernas schemavy. Öppna den personliga länk du har fått av den som bokar dig.</p></div></main>';\n")

# 4. Start: only the personal-link path; PDF export works without Claude.
rep("    render();startDb();\n    if(window.claude&&window.claude.use){window.claude.use('downloads').then(function(d){state.dl=d||null;},function(){});}\n    return;\n  }\n",
    "    state.dl=dlShim();render();startDb();\n    if(window.claude&&window.claude.use){window.claude.use('downloads').then(function(d){if(d){state.dl=d;render();}},function(){});}\n    return;\n  }\n  state.auth='pw';render();return;\n")

# 5. Venue pictures copied into this artifact.
rep("function imgSrc(id){return '/_blob/'+encodeURIComponent(id);}",
    "function imgSrc(id){return PUB_IMG[id]||('/_blob/'+encodeURIComponent(id));}")

# 6. Say how fresh the snapshot is.
rep("Här ser du bara de dagar du är bokad.</p>';",
    "Här ser du bara de dagar du är bokad. Schemat uppdaterades '+esc(window.PUB_DATA.at)+'.</p>';")

# 7. Title and embedded snapshot (the admin calendar's own search text is replaced).
s = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', s)
rep('<title>Kulturkalendern</title>', '<title>Kulturkalendern – Tekniker</title><meta name="claude:search" content="Skrivskyddad schemavy för tekniker. Varje tekniker öppnar sin personliga länk och ser sina bokade pass i en månadskalender, detaljer per evenemang och lokalernas venue-information."><script>var PUB_DATA=' + json.dumps(pub) + ';</script>')

if WEB:
    rep('<title>Kulturkalendern – Tekniker</title>', '<title>Kulturkalendern – Tekniker</title><meta name="robots" content="noindex,nofollow">')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf8').write(s)
for name, evs in report:
    print(name, len(evs), evs)
print('built', OUT, len(s), 'bytes, at', stamp)
