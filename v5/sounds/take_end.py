"""Put a Bani's last N lines from a new timing into the live file, leaving every other line as live has it.
usage: take_end.py LIVE.json NEW.json OUT.json N"""
import json, sys
live, new, out, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
L, Nw = json.load(open(live)), json.load(open(new))
ll = [l for s in L['sections'] for l in s['lines']]; nl = [l for s in Nw['sections'] for l in s['lines']]
for a, b in zip(ll[-n:], nl[-n:]):
    if a['text'] != b['text']: sys.exit(f'line text differs: {a["text"]} / {b["text"]}')
    a.update(start=b['start'], end=b['end'], words=b['words'])
json.dump(L, open(out, 'w'), ensure_ascii=False)
print(f'{out}: last {n} lines from {new}')
