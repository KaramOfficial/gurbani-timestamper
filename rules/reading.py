"""The reading layer: the one place that decides what each written token is when sung.

Owner, 26 Dec 2026: "make sure your timer and the pre-prep text and everything, the rules like
they align with Balupdesh and Vishramputhi ... the rule system should be comprehensive and
accurate." Every later stage reads its answer here and has no reading rule of its own.

For every written token of a line, read_line() gives a Reading:
    form    the sung form (str), or None when the token is not read at all
    reason  why: 'plain', 'verse marker', a general rule, or an override with its source

A token that is not read keeps its place in the displayed text and holds zero time, the way
an unsung verse marker does; the aligner gives it no share of the line (annotate() marks it
read=False, and silent() is what every timing stage asks).

Sources, strongest first (owner's order, 26 Dec): the recording, the owner's word, a note in
the Vishraam Pothi at that Ang and line, a general rule (Baal Updesh, rules/<granth>.py).
Overrides live in rules/overrides_<granth>.json, one entry per token, each with its source;
an override from a weaker source never replaces one from a stronger source.

A number or symbol that no rule covers is never given a reading in silence: read_line raises
Unread (or, with strict=False, returns it with reason 'UNKNOWN' so a census can list it).
"""
import json, os, re, unicodedata
from collections import namedtuple

import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from markers import is_marker

Reading = namedtuple('Reading', 'form reason')
DIG = '੦੧੨੩੪੫੬੭੮੯'
FOOT = '₀₁₂₃₄₅₆₇₈₉'          # the pothi's foot digits: print aids, never read
PUNCT = set(';:,.·—-() ')
SOURCES = ('recording', 'owner', 'pothi', 'rule')   # strongest first
GURMUKHI = re.compile('^[\u0A00-\u0A7F]+$')


class Unread(ValueError):
    """A token no rule covers."""


_OVR = {}


def overrides(granth):
    if granth not in _OVR:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), f'overrides_{granth}.json')
        _OVR[granth] = json.load(open(p)) if os.path.exists(p) else {}
    return _OVR[granth]


def _bare(tok):
    """the token without punctuation, the dandas that close a verse on a word (ਦੇਵਗੰਧਾਰੀ੫॥),
    and stray private-use glyphs from the source font (two Asa di Vaar words carry U+F03D;
    nothing is read for them)."""
    return ''.join(c for c in unicodedata.normalize('NFC', tok)
                   if c not in PUNCT and c not in '॥।' and not '\ue000' <= c <= '\uf8ff')


def read_line(words, granth='sggs', where=None, strict=True):
    """words: the written tokens of one line (strings). where: 'ang23:21' style key for
    overrides (Ang or Bani stem, then the 1-based line). Returns one Reading per token."""
    from rules import get_rules
    R = get_rules(granth)
    out = []
    for j, tok in enumerate(words):
        if is_marker(tok):
            out.append(Reading(None, 'verse marker')); continue
        b = _bare(tok)
        prev = words[j - 1] if j >= 1 else None
        prev2 = words[j - 2] if j >= 2 else None
        nxt = words[j + 1] if j + 1 < len(words) else None
        try:
            if b and all(c in DIG for c in b):
                form, why = R.read_digit(b, prev, prev2, nxt)
            elif b and b.rstrip(FOOT) != b:
                head = b.rstrip(FOOT)
                form, why = (head if head else None), 'foot digit, not read (Vishraam Pothi print aid)'
                if head and not GURMUKHI.match(head):
                    raise Unread(f'{tok!r}: symbol with no rule')
            elif b and b[-1] in DIG and b.rstrip(DIG):
                head = b.rstrip(DIG)
                f2, why = R.read_digit(b[len(head):], head, prev, nxt)
                form = head + ' ' + f2 if f2 else head
                why = 'number written onto a word: ' + why
            elif b == 'ਮਃ':
                form, why = 'ਮਹਲਾ', 'ਮਃ is read ਮਹਲਾ'
            elif b == 'ੴ':
                form, why = 'ਇਕ ਓਅੰਕਾਰ', 'ੴ is read ਇਕ ਓਅੰਕਾਰ'
            elif b and GURMUKHI.match(b):
                form, why = b, 'plain'
            else:
                raise Unread(f'{tok!r}: symbol with no rule')
        except Unread:
            if strict:
                raise
            form, why = None, 'UNKNOWN'
        if where:
            o = overrides(granth).get(f'{where}:{j + 1}')
            if o and o.get('written') == tok:
                form, why = o['form'], f"{o['source']}: {o['why']}"
        out.append(Reading(form, why))
    return out


def lines_of(d):
    """every dict holding a 'words' list, in order: an Ang's lines, a Bani's lines inside its
    sections or paudis. Overrides count lines in this order, from 1."""
    if isinstance(d, dict):
        if isinstance(d.get('words'), list):
            return [d]
        return [L for v in d.values() for L in lines_of(v)]
    if isinstance(d, list):
        return [L for v in d for L in lines_of(v)]
    return []


def annotate(data, granth='sggs', stem=None, strict=True):
    """Mark every word dict of a job (app_data / v5 shape) with what read_line says:
    read=False on tokens that are not read (markers excepted: is_marker already says so),
    sung=<form> where the sung form differs from the written word, foot=<sung form> where an
    override says the word's small foot number is sung (its time is placed by v5/decide/foot.py,
    after the word's own cuts, which it never moves). Idempotent. Returns the
    number of unread tokens."""
    n = 0
    for li, L in enumerate(lines_of(data)):
        toks = [x['word'] for x in L['words']]
        rd = read_line(toks, granth, f'{stem}:{li + 1}' if stem else None, strict)
        for j, (x, r) in enumerate(zip(L['words'], rd)):
            o = overrides(granth).get(f'{stem}:{li + 1}:{j + 1}') if stem else None
            if o and o.get('written') == x['word'] and o.get('foot'):
                x['foot'] = o['foot']   # a foot number that is sung here: timed by v5/decide/foot.py
            if not stem and 'ovr' in x:
                continue  # an override set earlier with this line's key stands
            x.pop('read', None); x.pop('ovr', None)
            if r.reason.split(':')[0] in SOURCES[:3]:
                x['ovr'] = r.reason.split(':')[0]
            if r.reason == 'verse marker':
                continue
            if r.form is None:
                x['read'] = False; x.pop('sung', None); n += 1
            elif r.form != _bare(x['word']).rstrip(FOOT):
                x['sung'] = r.form
            else:
                x.pop('sung', None)
    return n


def silent(x):
    """True when a word dict holds no time: a verse marker, or a token the reading layer
    says is not read (annotate() must have run on the job)."""
    return is_marker(x['word']) or x.get('read') is False


def spoken(words):
    """Indices of a line's word dicts that are read and timed."""
    return [k for k, x in enumerate(words) if not silent(x) and x.get('start') is not None]
