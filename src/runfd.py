"""Run planner configurations on cached SAS tasks and append one JSON line per run."""
import os, sys, re, json, time, subprocess, glob, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EXE = os.path.join(R, 'fd_ext', 'builds', 'lanes', 'bin', 'downward.exe' if os.name == 'nt' else 'downward'); SAS = os.path.join(R, 'data', 'sas')
PAT = dict(exp=r'Expanded (\d+) state', eva=r'Evaluated (\d+) state', gen=r'Generated (\d+) state', length=r'Plan length: (\d+) step', time=r'Search time: ([\d.e-]+)s', mem=r'Peak memory: (\d+) KB')
def run(job):
    dom, task, name, search, limit = job; sas = os.path.join(SAS, dom, task + '.sas'); d = tempfile.mkdtemp(prefix='fd'); t = time.time()
    try:
        with open(sas, 'rb') as f: r = subprocess.run([EXE, '--search', search], stdin=f, capture_output=True, timeout=limit * 2 + 30, cwd=d); out = r.stdout.decode(errors='replace') + r.stderr.decode(errors='replace'); code = r.returncode
    except subprocess.TimeoutExpired as e: out, code = (e.stdout or b'').decode(errors='replace'), -9
    shutil.rmtree(d, ignore_errors=True); o = dict(dom=dom, task=task, cfg=name, code=code, wall=round(time.time() - t, 2), solved='Solution found' in out)
    for k, p in PAT.items(): m = re.findall(p, out); o[k] = float(m[-1]) if m else None
    m = re.findall(r'^STAT (.*)$', out, re.M); 
    if m: o['stat'] = json.loads(m[-1])
    if code not in (0, 12, 23, 22, 11, 24) : o['err'] = out[-200:]
    return o
def main(cfgs, out, limit, workers, tasks=None):
    done = set()
    if os.path.exists(out): done = {(r['dom'], r['task'], r['cfg']) for r in map(json.loads, open(out))}
    tasks = tasks or sorted((os.path.basename(os.path.dirname(f)), os.path.basename(f)[:-4]) for f in glob.glob(os.path.join(SAS, '*', '*.sas')))
    J = [(d, t, c, s, limit) for d, t in tasks for c, s in cfgs.items() if (d, t, c) not in done]; print(len(J), 'runs', flush=True)
    with open(out, 'a') as f, ThreadPoolExecutor(workers) as ex:
        for i, o in enumerate(ex.map(run, J)): f.write(json.dumps(o) + '\n'); f.flush(); (i + 1) % 200 or print(i + 1, flush=True)
    print('done', flush=True)
