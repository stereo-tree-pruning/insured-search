"""Runs that put two comparisons on one footing. usage: exp_rest.py weak|limits [workers]
weak  : h^max, goal count and blind search again, under the same light load as second.jsonl and pool7.jsonl. Before, the single searches of the pool of seven came from runs under
        a heavier load than the combined searches, which favoured the combined searches over equal time slices.
limits: the runs of the main experiment that were solved within 30 s, again with 120 s. Together with long.jsonl every search then has exactly one 120-second run per task, and the
        counts for all time limits come from these runs alone. Use six workers, as for long.jsonl. Before, a task unsolved in the main experiment had a second chance to be solved within 30 s."""
import runfd, os, sys, json, random
from exp_main import C
R = os.path.join(runfd.R, 'results')
if __name__ == '__main__':
    nm = sys.argv[1]; w = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    if nm == 'weak': runfd.main({k: f'lanes([{h}()], max_time=30)' for k, h in (('hmax', 'hmax'), ('gc', 'goalcount'), ('blind', 'blind'))}, os.path.join(R, 'weak.jsonl'), 30, w)
    else:
        from exp_long import run, LONG
        from concurrent.futures import ThreadPoolExecutor
        L = 120; f = os.path.join(R, 'long_rest.jsonl'); key = lambda r: (r['dom'], r['task'], r['cfg']); rd = lambda p: {key(r): r for r in map(json.loads, open(p))} if os.path.exists(p) else {}
        D, X, done = rd(os.path.join(R, 'main.jsonl')), rd(os.path.join(R, 'long.jsonl')), rd(f)
        J = [(d, t, c, C[c].replace('max_time=30', f'max_time={L}'), L) for d, t, c in sorted(D) if c in LONG and (d, t, c) not in X and (d, t, c) not in done]
        random.Random(1).shuffle(J); print(len(J), 'runs', flush=True)
        with open(f, 'a') as g, ThreadPoolExecutor(w) as ex:
            for i, o in enumerate(ex.map(run, J)): g.write(json.dumps(o) + '\n'); g.flush(); (i + 1) % 100 or print(i + 1, flush=True)
        print('done', flush=True)
