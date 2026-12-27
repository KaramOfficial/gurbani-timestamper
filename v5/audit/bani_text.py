"""Does a Bani's page hold all that its recording sings, and nothing it doesn't?
Hears the whole recording once (greedy letters, one phase, ~14x faster than real time on 4 cores), lays the
heard consonants beside the page's, and lists every stretch where one side has 6 letters more than the other.
usage: GTS_MODEL=... bani_text.py CHECKER_REPO reader_id mp3   e.g. sohila data/kirtan-sohila/kirtan_sohila.mp3
Dec 27: found Kirtan Sohila's two missing opening saloks; all nine Banis clean after they were added."""
import sys, os, json, re, difflib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import numpy as np

FOLD = dict(zip('ਭਬਫਵਗਖਘਛਜਝਯਦਥਧਡਠਢੜਣਙਞ', 'ਪਪਪਪਕਕਕਚਚਚਚਤਤਤਟਟਟਰਨਨਨ'))


def skel(t):
    return ''.join(FOLD.get(c, c) for c in t if 'ਕ' <= c <= 'ਹ' or c == 'ੜ')


def hear(mp3, win=30, ctx=3):
    import detect_ic
    from refine import load_audio
    w = load_audio(mp3); sess = detect_ic.make_session(os.environ['GTS_MODEL']); tk = detect_ic.load_tokens()
    dur = len(w) / 16000; step = win - 2 * ctx; n = int(dur / .04); ids = np.full(n, 256); k = 0
    while k < n * .04:
        a, b = max(0, k - ctx), min(dur, k + step + ctx); seg = w[int(a * 16000):int(b * 16000)]
        if len(seg) < 4000: break
        f = detect_ic.featurize(seg)
        lp = sess.run(None, {'audio_signal': f[None], 'length': np.array([f.shape[1]], dtype=np.int64)})[0][0]
        j, s = round(k / .04), round((k - a) / .04); m = min(n - j, round(step / .04), lp.shape[0] - s)
        ids[j:j + m] = lp[s:s + m].argmax(1); k += step
    out, p = [], 256
    for j, i in enumerate(ids):
        if i != p and i != 256:
            c = tk[i]
            if c.startswith('▁') or not out: out.append([c.lstrip('▁'), round(j * .04, 2)])
            else: out[-1][0] += c
        p = i
    return out


def main():
    repo, bid, mp3 = sys.argv[1:4]
    d = json.load(open(f'{repo}/reader-v6fast/bani/{bid}.json')); lines = [l for g in d['g'] for l in g[1]]
    P, Pi, H, Hi = '', [], '', []
    for i, l in enumerate(lines):
        for w in l[3]:
            if w[0][0] in '॥।' and w[2] <= w[1]: continue
            s = skel(w[3] if len(w) > 3 and w[3] else w[0]); P += s; Pi += [(i, w[0])] * len(s)
    for w, t in hear(f'{repo}/{mp3}' if not os.path.isabs(mp3) else mp3):
        s = skel(w); H += s; Hi += [(w, t)] * len(s)
    bl = difflib.SequenceMatcher(None, P, H, autojunk=False).get_matching_blocks()
    print(f'{bid}: page {len(P)} letters, heard {len(H)}, the same {sum(b.size for b in bl)}')
    pa = pb = 0
    for b in bl:
        if b.size and b.size < 3: continue
        if abs((b.a - pa) - (b.b - pb)) >= 6:
            print('  page:', ' '.join(dict.fromkeys(f'{i}:{w}' for i, w in Pi[pa:b.a]))[:300], '| heard:',
                  ' '.join(dict.fromkeys(f'{w}@{t:.0f}' for w, t in Hi[pb:b.b]))[:600])
        pa, pb = b.a + b.size, b.b + b.size


if __name__ == '__main__':
    main()
