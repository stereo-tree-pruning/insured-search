"""Five-minute limit: a random half of the fresh tasks (seed 0), one run of 300 s per task and search, at most 2.75 GB per process, eight runs at a time. Every count for a shorter limit is read from the same runs.
Tasks in random order, the seven searches of a task next to each other in random order, so that differences in load do not favour a search. usage: exp_300.py run [workers] | exp_300.py list"""
import os, sys, json, random, runfd, exp_long; from concurrent.futures import ThreadPoolExecutor; from exp_fresh import NEW; from exp_main import C
CFG = ['ff', 'add', 'cg', 'cea', 'alt', 'ins_t0.5', 'ins_t0.75']; L = 300; F = os.path.join(runfd.R, 'results', 'fresh.jsonl'); OUT = os.path.join(runfd.R, 'results', 'l300.jsonl')
def sample(): G = sorted({(r['dom'], r['task']) for r in map(json.loads, open(F))}); return sorted(random.Random(0).sample(G, (len(G) + 1) // 2))
def jobs():
    T = sample(); r = random.Random(1); r.shuffle(T); done = {(o['dom'], o['task'], o['cfg']) for o in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
    return [(d, t, c, C[c].replace('max_time=30', f'max_time={L}'), L) for d, t in T for c in r.sample(CFG, len(CFG)) if (d, t, c) not in done]
if __name__ == '__main__':
    J = jobs(); w = int(sys.argv[2]) if len(sys.argv) > 2 else 8; assert all(f'max_time={L}' in j[3] for j in J)
    old = {(o['dom'], o['task'], o['cfg']): o for o in map(json.loads, open(F))}; print(len(J), 'runs', len({j[:2] for j in J}), 'tasks', len({j[0] for j in J}), 'domains; at most', round(sum(o['time'] if o['solved'] and o['time'] and o['time'] <= 30 else L for o in (old[j[:3]] for j in J)) / 3600 / w, 1), 'hours', flush=True)
    if sys.argv[1] == 'run':
        runfd.SAS = NEW; exp_long.MEM = int(2.75 * 2 ** 30)
        with open(OUT, 'a') as g, ThreadPoolExecutor(w) as ex:
            for i, o in enumerate(ex.map(exp_long.run, J)): g.write(json.dumps(o) + '\n'); g.flush(); (i + 1) % 100 or print(i + 1, flush=True)
        print('done', flush=True)
