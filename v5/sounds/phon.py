"""Gurmukhi word -> ordered sung sounds. Each sound: (symbol, optional?)."""
import unicodedata
C = {}
for chs, cl in [('ਕਚਟਤਪ', 'T'), ('ਖਛਠਥਫ', 'Th'), ('ਗਜਡਦਬ', 'D'), ('ਘਝਢਧਭ', 'Dh'),
                ('ਸ', 's'), ('ਹ', 'h'), ('ਮਨਣਙਞ', 'n'), ('ਰੜ', 'r'), ('ਲ', 'l'), ('ਵ', 'v'), ('ਯ', 'y')]:
    for c in chs: C[c] = cl
NUK = {'ਸ': 's', 'ਖ': 's', 'ਫ': 's', 'ਜ': 'z', 'ਗ': 'D', 'ਲ': 'l'}
IV = {'ਅ': 'a', 'ਆ': 'aa', 'ਇ': 'i', 'ਈ': 'i', 'ਉ': 'u', 'ਊ': 'u', 'ਏ': 'e', 'ਐ': 'ai', 'ਓ': 'o', 'ਔ': 'au'}
M = {'ਾ': 'aa', 'ਿ': 'i', 'ੀ': 'i', 'ੁ': 'u', 'ੂ': 'u', 'ੇ': 'e', 'ੈ': 'ai', 'ੋ': 'o', 'ੌ': 'au'}
PH = ['a', 'aa', 'i', 'u', 'e', 'ai', 'o', 'au', 'T', 'Th', 'D', 'Dh', 's', 'z', 'h', 'n', 'r', 'l', 'v', 'y']
def sounds(word):
    w = unicodedata.normalize('NFD', word)
    w = ''.join(ch for ch in w if ch not in '.;,॥' and not ch.isdigit())
    w = w.replace('ੴ', 'ਇਕਓਅੰਕਾਰ')
    out = []  # [sym, optional]
    i = 0; n = len(w)
    while i < n:
        c = w[i]
        if c in IV:
            out.append([IV[c], False]); i += 1
        elif c in C:
            cl = C[c]; i += 1
            if i < n and w[i] == '\u0a3c':
                cl = NUK.get(c, cl); i += 1
            out.append([cl, False])
            # pairin (subjoined) consonant
            while i + 1 < n and w[i] == '੍' and w[i + 1] in C:
                out.append([C[w[i + 1]], False]); i += 2
            if i < n and w[i] in M:
                out.append([M[w[i]], False]); i += 1
            elif i < n and w[i] in 'ੱ':
                i += 1; out.append(['a', True])
            else:
                fin = i >= n or not any(x in C or x in IV for x in w[i:])
                out.append(['a', True])  # inherent a: often sung, may be skipped
        elif c in 'ੰਂ':
            out.append(['n', True]); i += 1
        elif c == 'ੱ':
            i += 1
        elif c in M:  # matra after a carrier (ੲ, ੳ handled as vowels)
            out.append([M[c], False]); i += 1
        else:
            i += 1
    # merge identical neighbours
    r = []
    for s in out:
        if r and r[-1][0] == s[0]:
            r[-1][1] = r[-1][1] and s[1]; continue
        r.append(s)
    return r
if __name__ == '__main__':
    for x in ['ਆਪੇ', 'ਤਿਸ', 'ਹੀ', 'ਕੇ', 'ਹਾਰ', 'ਲਖ', 'ਸਭਸੁ', 'ਪ੍ਰਭ', 'ਮੁੰਦੜੇ', 'ੴ', 'ਸਤਿਗੁਰੁ']:
        print(x, sounds(x))
