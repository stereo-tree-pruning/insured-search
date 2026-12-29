"""Further planning runs. usage: exp_long.py repeat|lambda|long [workers]
repeat: second run of the time-sharing searches with the same settings (how much do timed schedules vary?)
lambda: insured search by expansions with shares .25, .5 and .75 (.5 again, because the main experiment ran under a heavier load)
long  : every run of the main experiment that was not solved within 30 s, again with 120 s and at most 3 GB per process; runs that were solved stay solved"""
import runfd, os, sys, json, time, re, subprocess, tempfile, shutil, threading, psutil
from exp_main import C, E, M
MEM = 3 * 2 ** 30; R = os.path.join(runfd.R, 'results'); LONG = ['ff', 'add', 'cg', 'cea', 'alt', 'ind_t', 'ins_t0.5', 'ins_t0.75']
def run(job):
    """runfd.run with a memory limit"""
    dom, task, name, search, limit = job; d = tempfile.mkdtemp(prefix='fd'); t = time.time(); o = dict(dom=dom, task=task, cfg=name, limit=limit, oom=False)
    with open(os.path.join(runfd.SAS, dom, task + '.sas'), 'rb') as f, open(os.path.join(d, 'log'), 'wb') as g:
        p = subprocess.Popen([runfd.EXE, '--search', search], stdin=f, stdout=g, stderr=subprocess.STDOUT, cwd=d); q = psutil.Process(p.pid); peak = 0
        while p.poll() is None:
            time.sleep(.25)
            try: peak = max(peak, q.memory_info().rss)
            except psutil.Error: break
            if peak > MEM or time.time() - t > 2 * limit + 30: o['oom'] = peak > MEM; p.kill(); break
        p.wait()
    out = open(os.path.join(d, 'log'), errors='replace').read(); shutil.rmtree(d, ignore_errors=True); o.update(code=p.returncode, wall=round(time.time() - t, 2), solved='Solution found' in out, mb=round(peak / 2 ** 20))
    for k, r in runfd.PAT.items(): m = re.findall(r, out); o[k] = float(m[-1]) if m else None
    m = re.findall(r'^STAT (.*)$', out, re.M)
    if m: o['stat'] = json.loads(m[-1])
    return o
if __name__ == '__main__':
    nm = sys.argv[1]; w = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    if nm == 'repeat': runfd.main({k: C[k] for k in ('alt', 'ind_t', 'ins_t0.5')}, os.path.join(R, 'repeat.jsonl'), 30, w)
    elif nm == 'lambda': runfd.main({f'ins_e{l}': f'lanes([{E}], insurance={l}, {M})' for l in (.25, .5, .75)}, os.path.join(R, 'lambda.jsonl'), 30, w)
    else:
        from concurrent.futures import ThreadPoolExecutor
        L = 120; f = os.path.join(R, 'long.jsonl'); done = {(r['dom'], r['task'], r['cfg']) for r in map(json.loads, open(f))} if os.path.exists(f) else set(); D = {(r['dom'], r['task'], r['cfg']): r for r in map(json.loads, open(os.path.join(R, 'main.jsonl')))}
        J = [(d, t, c, C[c].replace('max_time=30', f'max_time={L}'), L) for (d, t, c), r in sorted(D.items()) if c in LONG and not (r['solved'] and r['time'] is not None and r['time'] <= 30) and (d, t, c) not in done]
        import random; random.Random(0).shuffle(J); print(len(J), 'runs', flush=True)      # random order, so that load differences do not favour a method
        with open(f, 'a') as g, ThreadPoolExecutor(w) as ex:
            for i, o in enumerate(ex.map(run, J)): g.write(json.dumps(o) + '\n'); g.flush(); (i + 1) % 100 or print(i + 1, flush=True)
        print('done', flush=True)
