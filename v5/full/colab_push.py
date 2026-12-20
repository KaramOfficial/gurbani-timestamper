# Colab cell 4: sign in to GitHub (one-time code at github.com/login/device), set up the results push.
import os, subprocess, sys
WORK = os.environ.get('WORK', '/content/drive/MyDrive/gts_v5'); R = '/content/results'
if not os.path.exists('/usr/local/bin/gh'):
    subprocess.run("cd /tmp && curl -sL https://github.com/cli/cli/releases/download/v2.63.2/gh_2.63.2_linux_amd64.tar.gz | tar xz && cp gh_2.63.2_linux_amd64/bin/gh /usr/local/bin/", shell=True, check=True)
if subprocess.run(['gh', 'auth', 'status'], capture_output=True).returncode:
    print("Open https://github.com/login/device and enter the code below:", flush=True)
    p = subprocess.Popen(['gh', 'auth', 'login', '-h', 'github.com', '-p', 'https', '-w', '-s', 'repo'],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    p.stdin.write('\n'); p.stdin.flush()
    for line in p.stdout:
        print(line.rstrip(), flush=True)
    p.wait()
subprocess.run(['gh', 'auth', 'setup-git'], check=True)
if not os.path.exists(R):
    subprocess.run(f"git clone -q --depth 1 https://github.com/KaramOfficial/gurbani-timestamper {R} && cd {R} && "
                   "(git fetch -q --depth 1 origin v5-results && git checkout -q -b v5-results FETCH_HEAD || "
                   "(git checkout -q --orphan v5-results && git rm -rqf .))", shell=True, check=True)
subprocess.run(f'cd {R} && git config user.name gts-colab && git config user.email gts-colab@users.noreply.github.com', shell=True)
os.environ['PUSH_CMD'] = (f"mkdir -p {R}/sggs && cp {WORK}/timing/*.json {R}/sggs/ 2>/dev/null; cp {WORK}/lp/progress.json {R}/gpu_progress.json 2>/dev/null; "
                          f"cd {R} && git add -A && git commit -qm 'v5 results' && git push -q origin v5-results || true")
print("GitHub push ready:", subprocess.run(['gh', 'api', 'user', '-q', '.login'], capture_output=True, text=True).stdout.strip())
