"""Pools of automatically generated projection heuristics, the class of heuristics of the family of Theorem 2, on the IPC tasks of the main experiment and of exp_fresh.py.
Four pattern databases per task from the planner's own generator: random_pattern with at most 100,000 abstract states, random seeds 1-4 (a random walk in the causal graph from a random goal).
Searches, shares and limits are those of the main experiment and were fixed, with the pools, before the first run. usage: exp_pdb.py main|fresh [workers]"""
import runfd, os, sys, json
from exp_fresh import NEW
P = [f'pdb(pattern=random_pattern(max_pdb_size=100000, max_time=10, random_seed={i}))' for i in (1, 2, 3, 4)]; E = ', '.join(P); L = 30; M = f'max_time={L}'
C = {f'pdb{i + 1}': f'lanes([{p}], {M})' for i, p in enumerate(P)}
C |= {'alt': f'lanes([{E}], {M})', 'ins_t0.5': f'lanes([{E}], insurance=0.5, timed=true, {M})', 'ins_t0.75': f'lanes([{E}], insurance=0.75, timed=true, {M})', 'ind_t': f'lanes([{E}], insurance=1.0, timed=true, {M})'}
if __name__ == '__main__':
    R = os.path.join(runfd.R, 'results'); w = int(sys.argv[2]) if len(sys.argv) > 2 else 8; T = None
    if sys.argv[1] == 'fresh': T = sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'fresh.jsonl')))}); runfd.SAS = NEW
    runfd.main(C, os.path.join(R, f'pdb_{sys.argv[1]}.jsonl'), L, w, T)
