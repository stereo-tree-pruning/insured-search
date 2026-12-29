"""A second, disjoint sample of IPC tasks. The first sample (tasks.py, up to five tasks per domain) was used while the method was developed; here every domain gives up to PER further
tasks, spread evenly over the tasks that are not in the first sample. Searches, shares and limits are those of the main experiment and were fixed before these tasks were run.
usage: exp_fresh.py [list]   (list: only print the size of the sample)"""
import os, sys, tasks, runfd
from concurrent.futures import ThreadPoolExecutor
from exp_main import C
FIRST, PER, NEW = 5, 10, os.path.join(runfd.R, 'data', 'sas_fresh')
def spread(F, k): k = min(k, len(F)); return [F[round(i * (len(F) - 1) / max(1, k - 1))] for i in range(k)]
def sample():
    T = []
    for dom in tasks.suite(): F = tasks.files(dom); old = set(spread(F, FIRST)); T += [(dom, *f) for f in spread([f for f in F if f not in old], PER)]
    return sorted(set(T))
if __name__ == '__main__':
    T = sample(); print(len(T), 'tasks from', len({t[0] for t in T}), 'domains', flush=True)
    seen = {(d, os.path.basename(f)[:-5]) for d in os.listdir(tasks.SAS) for f in map(lambda x: x[:-4] + '.pddl', os.listdir(os.path.join(tasks.SAS, d))) if os.path.exists(os.path.join(tasks.SAS, d, f[:-5] + '.sas'))}
    assert not seen & {(t[0], os.path.basename(t[2])[:-5]) for t in T}, 'the samples overlap'
    if len(sys.argv) > 1: sys.exit()
    tasks.SAS = runfd.SAS = NEW
    with ThreadPoolExecutor(14) as ex: r = list(ex.map(lambda t: tasks.translate(*t, limit=90), T))
    G = [(t[0], os.path.basename(t[2])[:-5]) for t, o in zip(T, r) if o]; print('translated', len(G), flush=True)
    runfd.main({k: C[k] for k in ('ff', 'add', 'cg', 'cea', 'alt', 'ind_t', 'ins_t0.5', 'ins_t0.75')}, os.path.join(runfd.R, 'results', 'fresh.jsonl'), 30, 8, G)
