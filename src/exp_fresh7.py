"""The pool of seven heuristics on the disjoint sample of exp_fresh.py: the three combined searches of exp_pool7.py and the three weak single searches, all settings unchanged."""
import runfd, os, json
from exp_pool7 import C
from exp_fresh import NEW
R = os.path.join(runfd.R, 'results'); Q = C | {k: f'lanes([{h}()], max_time=30)' for k, h in (('hmax', 'hmax'), ('gc', 'goalcount'), ('blind', 'blind'))}
if __name__ == '__main__':
    T = sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'fresh.jsonl')))}); runfd.SAS = NEW; runfd.main(Q, os.path.join(R, 'fresh7.jsonl'), 30, 8, T)
