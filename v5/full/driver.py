"""Long-running worker for Colab. usage:
  driver.py gpu    WORK FIRST LAST     batches of BATCH Angs: fetch audio, gpu_pass, drop audio no longer needed
  driver.py timing WORK FIRST LAST     times every Ang whose log-probs exist; waits for the GPU worker; pushes every PUSH Angs
WORK holds lp/ (log-probs + progress), timing/ (results + progress), audio/, logs.
"""
import sys, os, json, time, subprocess, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
mode, work, first, last = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
BATCH = int(os.environ.get('BATCH', 20)); PUSH = int(os.environ.get('PUSH', 25))
LP, TM, AU = f'{work}/lp', os.environ.get('TIMING_DIR', f'{work}/timing'), os.environ.get('AUDIO', '/content/audio')
V4D = os.environ['V4D']
for d in (LP, TM, AU): os.makedirs(d, exist_ok=True)


def audio(n):
    p = f'{AU}/ang{n}.mp3'
    if not os.path.exists(p):
        shard = 1 if n <= 500 else 2 if n <= 1000 else 3
        # the Pages site first; the same file from the repo itself where Pages is out of reach
        urls = [f'https://karamofficial.github.io/gurbani-audio-{shard}/ang{n}.mp3',
                f'https://raw.githubusercontent.com/KaramOfficial/gurbani-audio-{shard}/main/ang{n}.mp3']
        for k in range(5):
            try:
                urllib.request.urlretrieve(urls[k % 2], p + '.part')
                os.replace(p + '.part', p); break
            except Exception as e:
                print('audio retry', n, e, flush=True); time.sleep(2 if k == 0 else 10)
    return p


def done(d):
    if d == TM:
        import glob
        return {int(os.path.basename(f)[3:].split('.')[0]) for f in glob.glob(f'{TM}/ang*.v5.json') + glob.glob(f'{TM}/ang*.error.json')}
    if d == LP:
        return {int(os.path.basename(f)[3:].split('.')[0]) for f in __import__('glob').glob(f'{LP}/ang*.lp.npz')}
    p = f'{d}/progress.json'
    return set(json.load(open(p))['done']) if os.path.exists(p) else set()


angs = list(range(first, last + 1))
SH = os.environ.get('SHARD')  # 'k/N': this timing worker takes Angs with a % N == k
if mode == 'timing' and SH:
    k, N = map(int, SH.split('/')); angs = [a for a in angs if a % N == k]
if mode == 'gpu':
    while True:
        todo = [a for a in angs if a not in done(LP)]
        if not todo: print('GPU pass finished', flush=True); break
        b = todo[:BATCH]
        for a in b: audio(a)
        r = subprocess.run([sys.executable, f'{HERE}/gpu_pass.py', LP, AU, *map(str, b)])
        if r.returncode: print('gpu_pass failed, retrying in 30 s', flush=True); time.sleep(30)
else:
    since = 0
    while True:
        have = done(LP); timed = done(TM)
        ready = [a for a in angs if a in have and a not in timed and (a == 1 or a - 1 in have or a == first)]
        if not ready:
            if all(a in timed for a in angs): break
            if os.environ.get('NOWAIT'):  # no GPU worker is filling lp/: stop, naming what lacks model output
                print('no model output for Angs', [a for a in angs if a not in timed], flush=True); break
            time.sleep(60); continue
        for a in ready[:PUSH]:
            audio(a); 
            if a > 1: audio(a - 1)
            r = subprocess.run([sys.executable, f'{HERE}/timing.py', LP, V4D, AU, TM, str(a)],
                               capture_output=True, text=True)
            print(r.stdout.strip()[-300:] if not r.returncode else f'Ang {a} FAILED: {r.stderr[-800:]}', flush=True)
            if r.returncode:
                json.dump({'ang': a, 'err': r.stderr[-3000:]}, open(f'{TM}/ang{a}.error.json', 'w'))
            since += 1
        if os.environ.get('PUSH_CMD') and (not SH or SH.startswith('0/')) and since >= PUSH:
            subprocess.run(os.environ['PUSH_CMD'], shell=True); since = 0
    if os.environ.get('PUSH_CMD') and (not SH or SH.startswith('0/')): subprocess.run(os.environ['PUSH_CMD'], shell=True)
    print('timing finished', flush=True)
