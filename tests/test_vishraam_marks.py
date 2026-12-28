"""Every Ang's text carries its vishraam marks (; , .). Angs 1 and 11 once lost all of theirs in the
text prep (app_data, from the first prototype), and every run after kept them out until Karam saw
it on 28 Dec. Checks the text prep here, and the live reader files when the checker repo sits beside."""
import json, os, glob, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE)
MARKS = set(';,.')


def bare_angs(paths, text_of):
    out = []
    for p in paths:
        if not any(c in MARKS for c in text_of(json.load(open(p)))):
            out.append(int(re.findall(r'ang/?(\d+)', p)[0]))
    return sorted(out)


def main():
    fails = 0
    prep = [p for p in glob.glob(f'{R}/app_data/ang*.json') if re.search(r'/ang\d+\.json$', p)]
    bad = bare_angs(prep, lambda d: ' '.join(l['text'] for l in d['lines']))
    print(f'text prep: {len(prep)} Angs, {len(bad)} with no vishraam marks {bad or ""}'); fails += bool(bad)
    ck = os.environ.get('CHECKER', os.path.join(os.path.dirname(R), 'gurbani-checker'))
    live = glob.glob(f'{ck}/reader-v6fast/ang/*.json')
    if live:
        bad = bare_angs(live, lambda d: ' '.join(l[2] for l in d['l']))
        print(f'live reader files: {len(live)} Angs, {len(bad)} with no vishraam marks {bad or ""}'); fails += bool(bad)
    if fails:
        sys.exit(1)
    print('ok: every Ang has its vishraam marks')


if __name__ == '__main__':
    main()
