"""Every pothi note on reading a title number, checked against the reading layer (rules/reading.py).
Run on every version: a failure here means the text prep reads a title differently from the Vishraam Pothi."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'lib')]
from rules.reading import read_line

NUM = lambda r: not (r.reason in ('plain', 'verse marker', 'ਮਃ is read ਮਹਲਾ', 'ੴ is read ਇਕ ਓਅੰਕਾਰ') or r.reason.startswith('foot'))


def numbers(toks):
    """sung form of each title number in the line, in order (a number written onto a word counts)"""
    out = []
    for tok, r in zip(toks, read_line(toks)):
        if not NUM(r):
            continue
        out.append(r.form.split(' ', 1)[1] if r.reason.startswith('number written onto') else r.form)
    return out


def run():
    T = json.load(open(os.path.join(HERE, 'pothi_notes.json')))['tests']
    bad = []
    for t in T:
        got = numbers(t['tokens'])
        exp = t['numbers']
        if got[len(got) - len(exp):] != exp if exp else False:
            bad.append((t['where'], ' '.join(t['tokens']), exp, got))
    for b in bad:
        print('DIFFERS', *b)
    print(f'{len(T) - len(bad)}/{len(T)} pothi title notes match the reading layer')
    return not bad


def test_pothi_notes():
    assert run()


if __name__ == '__main__':
    sys.exit(0 if run() else 1)
