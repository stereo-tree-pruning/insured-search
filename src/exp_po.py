"""Preferred operators on both samples, and Fast Downward's own alternation as a check of ours. usage: exp_po.py
First sample -> second_po.jsonl, disjoint sample of exp_fresh.py -> fresh_po.jsonl; 8 workers, the load of second.jsonl and fresh.jsonl. On the disjoint sample the four single searches with preferred
operators run as well, because equal time slices of these are the stronger simple competitor. fdalt and fdaltpo are the eager search of Fast Downward with one open list per heuristic (and one per heuristic
for states reached by preferred operators, boost 1000)."""
import runfd, os, json
from exp_main import C, H, M
from exp_fresh import NEW
R = os.path.join(runfd.R, 'results'); let = lambda b: ''.join(f'let({h},{h}(),' for h in H) + b + ')' * len(H); S1 = ','.join(f'single({h})' for h in H); S2 = ','.join(f'single({h},pref_only=true)' for h in H)
P = {k: C[k] for k in ('altpo', 'inspo_t0.5')} | {'fdalt': let(f'eager(alt([{S1}]),{M})'), 'fdaltpo': let(f'eager(alt([{S1},{S2}],boost=1000),preferred=[{",".join(H)}],{M})')}
Q = P | {h + 'po': f'lanes([{h}()], pref=true, {M})' for h in H}
if __name__ == '__main__':
    runfd.main(P, os.path.join(R, 'second_po.jsonl'), 30, 8); T = sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'fresh.jsonl')))}); runfd.SAS = NEW; runfd.main(Q, os.path.join(R, 'fresh_po.jsonl'), 30, 8, T); print('finished', flush=True)
