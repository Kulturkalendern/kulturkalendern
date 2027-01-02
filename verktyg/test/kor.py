#!/usr/bin/env python3
"""Kör testerna: python3 verktyg/test/kor.py [del av testnamn]"""
import importlib, os, sys, time, traceback
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigg
from tester import TESTER
for f in sorted(os.listdir(rigg.HAR)):
    if f.startswith('test_') and f.endswith('.py'): importlib.import_module(f[:-3])

urval = sys.argv[1].lower() if len(sys.argv) > 1 else ''
r = rigg.Rigg(); ok = 0; fel = []
for namn, fn in TESTER:
    if urval and urval not in namn.lower(): continue
    t = time.time()
    try: fn(r); ok += 1; print('OK    %-78s %4.1f s' % (namn, time.time() - t))
    except Exception as e:
        rad = traceback.extract_tb(e.__traceback__)[-1]; fel.append(namn)
        print('FEL   %s\n      %s rad %s: %s' % (namn, os.path.basename(rad.filename), rad.lineno, str(e).split('\n')[0][:300] or rad.line))
    for c in list(r.b.contexts): c.close()
r.stang(); print('\n%d godkända, %d fel' % (ok, len(fel))); sys.exit(1 if fel else 0)
