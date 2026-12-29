"""Pools of growing size, and shares chosen on the first sample.   usage: exp_grow.py pool [workers] | shares [workers] | same
pool  : 150 of the fresh tasks that the projections support (seed 0); 16 random projections (random_pattern, at most 100,000 abstract states, seeds 1-16; the first four are those of exp_pdb.py). Single searches, and for the first K = 2, 4, 8, 16 projections alternation, separate lanes and insured search with half of the time for the home lanes. 30 seconds per run, 8 runs at a time, nothing else on the machine
shares: insured search on all fresh tasks with the shares that analyse_domains.py chose on the first sample (alternation .2, ff .2, add .3, cg .3, cea 0), and equal shares again as a check of the load
same  : the new program with the option left out or with equal weights expands the same states as the program of the main experiment (accounting in expansions)
All settings were fixed before the first run."""
import os, sys, json, random, runfd; from concurrent.futures import ThreadPoolExecutor; from exp_fresh import NEW; from exp_main import C, H
R = os.path.join(runfd.R, 'results'); L = 30; M = f'max_time={L}'; NEWEXE = os.path.join(runfd.R, 'fd_ext', 'builds', 'lanesw', 'bin', 'downward.exe'); OLD = runfd.EXE
def pool():
    P = [f'pdb(pattern=random_pattern(max_pdb_size=100000, max_time=10, random_seed={i}))' for i in range(1, 17)]; X = {f'pdb{i + 1}': f'lanes([{p}], {M})' for i, p in enumerate(P)}
    for k in (2, 4, 8, 16): E = ', '.join(P[:k]); X |= {f'alt{k}': f'lanes([{E}], {M})', f'ins{k}': f'lanes([{E}], insurance=0.5, timed=true, {M})', f'ind{k}': f'lanes([{E}], insurance=1.0, timed=true, {M})'}
    return X
def tasks_(): return sorted(random.Random(0).sample(sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'pdb_fresh.jsonl'))) if r['code'] != 34}), 150))
if __name__ == '__main__':
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 8; runfd.SAS = NEW; runfd.EXE = NEWEXE; all_ = sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'fresh.jsonl')))}); E = ', '.join(f'{h}()' for h in H)
    if sys.argv[1] == 'pool': runfd.main(pool(), os.path.join(R, 'grow.jsonl'), L, w, tasks_())
    if sys.argv[1] == 'shares': runfd.main({'ins_w': f'lanes([{E}], insurance=0.8, weights=[{", ".join(str(dict(ff=2, add=3, cg=3, cea=0)[h]) + ".0" for h in H)}], timed=true, {M})', 'ins_e': f'lanes([{E}], insurance=0.8, timed=true, {M})'}, os.path.join(R, 'fresh_shares.jsonl'), L, w, all_)
    if sys.argv[1] == 'same':
        T = random.Random(1).sample(all_, 24); n = m = 0; o_ = lambda o: int(o['solved']); J = lambda e, x: (setattr(runfd, 'EXE', e), list(ThreadPoolExecutor(8).map(lambda k: runfd.run((*k, 'x', x, 10)), T)))[1]; lim = 'max_expansions=250'
        a = J(OLD, f'lanes([{E}], insurance=0.5, {lim})'); b = J(NEWEXE, f'lanes([{E}], insurance=0.5, {lim})'); c = J(NEWEXE, f'lanes([{E}], insurance=0.5, weights=[1.0, 1.0, 1.0, 1.0], {lim})'); d = J(NEWEXE, f'lanes([{E}], insurance=0.8, weights=[2.0, 3.0, 3.0, 0.0], {lim})')
        for x, y, z in zip(a, b, c): k = lambda o: (o['solved'], o['exp'], o['gen'], o['length'], o.get('stat', {}).get('home_real'), o.get('stat', {}).get('guest_real'), o['code']); assert k(x) == k(y) == k(z), (x, y, z); n += 1; m += o_(x)
        print(n, 'tasks: identical;', m, 'solved'); print('real expansions per home lane and of the guest, unequal weights:', *[(o['stat']['home_real'], o['stat']['guest']) for o in d if not o['solved'] and 'stat' in o][:4])
