#!/usr/bin/env python3
"""Kontrollerar och publicerar verktyg/dist till repots huvudgren.

- Bara index.html och bilder/ byts ut. Allt annat på huvudgrenen lämnas som det är.
- Historiken ersätts av en enda commit, så att gamla krypterade versioner inte ligger kvar.
- Körningen med den senast lästa databasen vinner, oavsett vilken som startade eller blev klar först.
Flaggan --prova gör allt utom att skicka.
"""
import os, subprocess, sys, tempfile
import kontroll

ROT, DIST, GREN = kontroll.ROT, kontroll.DIST, 'main'

def git(*a, env=None, ok=True, data=None):
    r = subprocess.run(['git', '-C', ROT, *a], capture_output=True, input=data, env=dict(os.environ, **(env or {})))
    if ok and r.returncode: sys.exit('STOPP: git %s misslyckades: %s' % (a[0], r.stderr.decode(errors='replace').strip()[-300:]))
    return r.stdout.decode(errors='replace').strip() if ok else r

def last_tid(html):
    return int((kontroll.pub_data(html) or {}).get('last') or 0)

def nytt_trad(bas):
    """Huvudgrenens filer med ny index.html och nya bilder."""
    with tempfile.TemporaryDirectory() as t:
        env = {'GIT_INDEX_FILE': os.path.join(t, 'index')}; git('read-tree', bas, env=env)
        for f in git('ls-files', env=env).split('\n'):
            if f == 'index.html' or f.startswith('bilder/'): git('update-index', '--force-remove', f, env=env)
        for mapp, _, filer in os.walk(DIST):
            for f in filer:
                h = git('hash-object', '-w', os.path.join(mapp, f)); git('update-index', '--add', '--cacheinfo', '100644,%s,%s' % (h, os.path.relpath(os.path.join(mapp, f), DIST).replace(os.sep, '/')), env=env)
        for f in git('ls-files', env=env).split('\n'):
            if f.startswith(('verktyg/data/', 'verktyg/dist/')) or f.endswith(('orig.html', '.jsonl')): sys.exit('STOPP: %s får aldrig ligga i repot' % f)
        return git('write-tree', env=env)

def main():
    if subprocess.run([sys.executable, os.path.join(kontroll.HAR, 'kontroll.py')] + [a for a in sys.argv[1:] if a == '--godkann-minskning']).returncode: sys.exit('STOPP: kontrollen hittade fel. Inget är publicerat.')
    min_tid = last_tid(open(os.path.join(DIST, 'index.html'), encoding='utf8').read())
    for _ in range(5):
        git('fetch', '-q', '--depth', '1', 'origin', GREN); ute = git('rev-parse', 'FETCH_HEAD')
        for f in ('build.py', 'kontroll.py', 'teknikervy.js', 'publicera.py'):
            if git('hash-object', os.path.join(kontroll.HAR, f)) != git('rev-parse', '%s:verktyg/%s' % (ute, f), ok=False).stdout.decode().strip(): sys.exit('STOPP: verktyg/%s är ändrad på huvudgrenen. Hämta repot på nytt och börja om.' % f)
        if last_tid(git('show', ute + ':index.html')) > min_tid: print('En version med nyare data ligger redan ute. Inget behöver publiceras.'); return
        ny = git('commit-tree', nytt_trad(ute), '-m', 'Uppdatera teknikervyn')
        if '--prova' in sys.argv: print('Klar att publicera (provkörning).'); return
        r = git('push', '--force-with-lease=refs/heads/%s:%s' % (GREN, ute), 'origin', '%s:refs/heads/%s' % (ny, GREN), ok=False)
        if r.returncode == 0: print('Publicerat: %s' % ny[:7]); return
        sent = r.stderr.decode(errors='replace')
        if 'stale info' not in sent and 'rejected' not in sent: sys.exit('STOPP: det gick inte att publicera: ' + sent.strip()[-300:])
    sys.exit('STOPP: någon annan publicerade hela tiden samtidigt. Inget är publicerat.')

if __name__ == '__main__': main()
