TESTER = []
def test(namn):
    def d(fn): TESTER.append((namn, fn)); return fn
    return d
def lika(a, b, vad=''):
    assert a == b, '%s: fick %r, väntade %r' % (vad or 'värde', a, b)
