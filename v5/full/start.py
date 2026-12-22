"""Start the background workers detached from the notebook (safe to rerun: running ones are left alone).
usage in Colab:  !python v5/full/start.py gpu|timing FIRST LAST [N]"""
import sys, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
mode, first, last = sys.argv[1], sys.argv[2], sys.argv[3]
work = os.environ.get('WORK', '/content/drive/MyDrive/gts_v5')
ps = subprocess.run(['ps', 'aux'], capture_output=True, text=True).stdout


def launch(tag, env):
    if f'driver.py {mode} {work} {first} {last}' in ps and tag in ps_tags():
        print(tag, 'already running'); return
    log = open(f'{work}/{tag}.log', 'a')
    subprocess.Popen([sys.executable, f'{HERE}/driver.py', mode, work, first, last], env=dict(os.environ, **env, WTAG=tag),
                     stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    print('started', tag)


def ps_tags():
    out = set()
    for pid in os.listdir('/proc'):
        try:
            e = open(f'/proc/{pid}/environ', 'rb').read().split(b'\0')
            out |= {x[5:].decode() for x in e if x.startswith(b'WTAG=')}
        except Exception:
            pass
    return out


if mode == 'gpu':
    launch('gpu', {'BATCH': '20'})
else:
    n = int(sys.argv[4]) if len(sys.argv) > 4 else max(1, (os.cpu_count() or 2) - 1)
    for k in range(n):
        launch(f"{os.environ.get('LOGP', 'timing')}{k}", {'SHARD': f'{k}/{n}'})
