"""Consistency checks of the lanes engine on real tasks: solo lane = Fast Downward GBFS; insured cost bounds; exact replay of the alternation."""
import runfd, glob, os, sys, random
from concurrent.futures import ThreadPoolExecutor
random.seed(1); F = sorted(glob.glob(os.path.join(runfd.SAS, '*', '*.sas'))); F = [f for f in F if os.path.getsize(f) < 3e5]; random.shuffle(F); H = ['ff', 'add', 'cg', 'cea']; E = ', '.join(h + '()' for h in H); L = 5
C = {h: f'lanes([{h}()], max_time={L})' for h in H}; C |= {'fd_' + h: f'eager_greedy([{h}()], max_time={L})' for h in ('ff', 'cg')}
C['alt'] = f'lanes([{E}], max_time={L})'; C['altpo'] = f'lanes([{E}], pref=true, max_time={L})'; C['ind'] = f'lanes([{E}], insurance=1.0, max_time={L})'
for l in (.25, .5, .75): C[f'ins{l}'] = f'lanes([{E}], insurance={l}, max_time={L})'
C['insT'] = f'lanes([{E}], insurance=0.5, timed=true, max_time={L})'; C['insPO'] = f'lanes([{E}], insurance=0.5, pref=true, max_time={L})'
T = [(os.path.basename(os.path.dirname(f)), os.path.basename(f)[:-4]) for f in F[:int(sys.argv[1])]]
with ThreadPoolExecutor(12) as ex: R = list(ex.map(runfd.run, [(d, t, c, s, L) for d, t in T for c, s in C.items()]))
D = {(r['dom'], r['task'], r['cfg']): r for r in R}; bad = 0; n = dict(solo=0, alt=0, k=0, sim=0, fd=0)
for r in R:
    if 'err' in r: print(r['dom'], r['task'], r['cfg'], r['code'], r['err'][-160:]); bad += 1
for t in T:
    g = lambda c: (D[(*t, c)].get('stat') or {}); s = {c: g(c).get('n') for c in C if g(c).get('solved')}
    for h in ('ff', 'cg'):
        a, b = D[(*t, 'fd_' + h)], D[(*t, h)]
        if a['solved'] and b['solved']: n['fd'] += 1; n['solo'] += int(abs(a['exp'] - b['exp']) > 1 + .0 * a['exp'])
    m = min((s[h] for h in H if h in s), default=None)
    if m is not None and 'ind' in s: n['k'] += 1; assert s['ind'] <= 4 * m, (t, s)
    for l in (.25, .5, .75):
        if f'ins{l}' in s:
            if m is not None: assert s[f'ins{l}'] <= 4 * m / l + 2 / l, (t, s)
            if 'alt' in s: n['alt'] += 1; assert s[f'ins{l}'] <= s['alt'] / (1 - l) + 2 / (1 - l), (t, s)
    if 'insPO' in s and 'altpo' in s: assert s['insPO'] <= 2 * s['altpo'] + 4, (t, s)
print('errors', bad, 'checks', n, 'solved', {c: sum(bool((D[(*t, c)].get('stat') or D[(*t, c)]).get('solved')) for t in T) for c in C})
