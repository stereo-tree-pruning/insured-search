"""List the satisficing IPC tasks, translate them once and cache the SAS files."""
import os, sys, subprocess, glob, importlib.util, re
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BM = os.path.join(R, 'code_refs', 'fd_benchmarks'); FD = os.path.join(R, 'fd_ext'); SAS = os.path.join(R, 'data', 'sas')
def natural(s): return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]
def suite():
    sp = importlib.util.spec_from_file_location('suites', os.path.join(BM, 'suites.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return sorted(set(m.suite_satisficing()))
def files(dom):
    out = []
    for f in sorted(glob.glob(os.path.join(BM, dom, '*.pddl')), key=lambda f: natural(os.path.basename(f))):
        b = os.path.basename(f)
        if 'domain' in b: continue
        for d in ('domain.pddl', b[:3] + '-domain.pddl', 'domain_' + b, b[:-5] + '-domain.pddl', 'domain-' + b):
            if os.path.exists(os.path.join(BM, dom, d)): out.append((os.path.join(BM, dom, d), f)); break
    return out
def translate(dom, d, f, limit=90):
    o = os.path.join(SAS, dom, os.path.basename(f)[:-5] + '.sas'); bad = o + '.fail'
    if os.path.exists(o): return o
    if os.path.exists(bad): return None
    os.makedirs(os.path.dirname(o), exist_ok=True)
    try:
        r = subprocess.run([sys.executable, '-m', 'fast_downward.translate', d, f, '--sas-file', o + '.tmp'], capture_output=True, timeout=limit, env=dict(os.environ, PYTHONPATH=os.path.join(FD, 'src', 'translate')), cwd=os.path.dirname(o))
        if r.returncode == 0 and os.path.exists(o + '.tmp') and os.path.getsize(o + '.tmp') < 60e6: os.replace(o + '.tmp', o); return o
        open(bad, 'w').write((r.stderr or b'')[-300:].decode(errors='replace'))
    except subprocess.TimeoutExpired: open(bad, 'w').write('timeout')
    if os.path.exists(o + '.tmp'): os.remove(o + '.tmp')
    return None
if __name__ == '__main__':
    per = int(sys.argv[1]); T = []
    for dom in suite():
        F = files(dom); k = min(per, len(F)); T += [(dom, *F[round(i * (len(F) - 1) / max(1, k - 1))]) for i in range(k)]
    T = sorted(set(T)); print(len(suite()), 'domains', len(T), 'tasks', flush=True)
    with ThreadPoolExecutor(14) as ex: r = list(ex.map(lambda t: translate(*t, limit=int(sys.argv[2])), T))
    print('translated', sum(x is not None for x in r), 'of', len(T))
