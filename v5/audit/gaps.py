"""Sung sound that no word owns (added 26 Dec after Karam heard the untimed 15 on 327:28).

For every Ang, between each pair of timed words in time order (and before the first and after
the last), find the longest run of voiced frames at sung level (level >= 0.7) inside the gap,
3 frames in from each edge. A run of 0.3 s or more is listed. Kinds, by where the run sits:
  held on        the run starts within 0.12 s of the word before's end: its held sound was cut short
  vowel/ਹ start  the word after begins with a vowel or ਹ: likely its own start, timed late
  final ੁ/ਿ      the word before ends in ੁ or ਿ: likely its last syllable, sung after a pause, left out
  header         next to ਮਃ, ਪਉੜੀ, ਸਲੋਕ, ੴ or a number: the heading's reading
  recording      before the first word or after the last: the neighbouring Ang's words
  foot number    the word before carries a small foot number
  other
usage: gaps.py DATA_DIR OUT.json      (files ang<N>.v6fast.json; reads v5/audit features)"""
import json, re, glob, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import cfg

VOW = 'ਅਆਇਈਉਊਏਐਓਔਹ'


def runs(F, s, e):
    n = len(F.voiced); lo, hi = int(round(s * 100)) + 3, min(n, int(round(e * 100)) - 3)
    if hi - lo < 30:
        return None
    m = (F.voiced[lo:hi] > 0) & (F.lvl[lo:hi] >= 0.7)
    best = cur = bs = 0
    for i, v in enumerate(m):
        cur = cur + 1 if v else 0
        if cur > best:
            best, bs = cur, i - cur + 1
    return (best / 100, (lo + bs) / 100) if best >= 30 else None


def kind(p, n, pend, at):
    if p == '<start>' or n == '<end>':
        return 'recording'
    if re.search('[₀-₉]', p):
        return 'foot number'
    if at - pend <= 0.12:
        return 'held on'
    if n in ('ਮਃ', 'ਪਉੜੀ', 'ਸਲੋਕ', 'ਸਲੋਕੁ', 'ੴ') or p == 'ਪਉੜੀ' or re.search('[੦-੯॥]', p):
        return 'header'
    if n[:1] in VOW:
        return 'vowel/ਹ start'
    if p.rstrip(';.,')[-1:] in 'ੁਿ':
        return 'final ੁ/ਿ'
    return 'other'


def main():
    src, out = sys.argv[1:3]; res = []
    for f in sorted(glob.glob(f'{src}/ang*.v6fast.json'), key=lambda p: int(re.findall(r'ang(\d+)', p)[0])):
        a = int(re.findall(r'ang(\d+)', f)[0]); d = json.load(open(f)); F = cfg.feat(a)
        W = sorted(((l['line'], w) for l in d['lines'] for w in l['words']
                    if w.get('start') is not None and w.get('end') is not None and w['end'] > w['start']),
                   key=lambda t: t[1]['start'])
        prev = (None, {'word': '<start>', 'end': 0.0})
        for ln, w in W + [(None, {'word': '<end>', 'start': d['duration']})]:
            r = runs(F, prev[1]['end'], w['start'])
            if r:
                res.append(dict(ang=a, line=prev[0], prev=prev[1]['word'], prev_end=prev[1]['end'], next_line=ln,
                                next=w['word'], next_start=w['start'], run=r[0], at=r[1],
                                kind=kind(prev[1]['word'], w['word'], prev[1]['end'], r[1])))
            prev = (ln, w)
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
    print(len(res), dict(collections.Counter(x['kind'] for x in res).most_common()))


if __name__ == '__main__':
    main()
