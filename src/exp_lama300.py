"""LAMA's first iteration with 300 s on the random half of the fresh tasks of exp_300.py: same limit, memory cap (2.75 GB) and number of parallel runs. Output: results/lama300.jsonl. usage: exp_lama300.py run [workers] | list"""
import os, sys, json, random, runfd, exp_long; from concurrent.futures import ThreadPoolExecutor; from exp_fresh import NEW; from exp_300 import sample, L; from exp_lama import S
OUT = os.path.join(runfd.R, 'results', 'lama300.jsonl')
if __name__ == '__main__':
    T = sample(); random.Random(1).shuffle(T); done = {(o['dom'], o['task']) for o in map(json.loads, open(OUT))} if os.path.exists(OUT) else set(); s = S.replace('max_time=30', f'max_time={L}'); assert s != S
    J = [(d, t, 'lama', s, L) for d, t in T if (d, t) not in done]; print(len(J), 'runs', flush=True); runfd.SAS = NEW; exp_long.MEM = int(2.75 * 2 ** 30)
    if sys.argv[1] == 'run':
        with open(OUT, 'a') as g, ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as ex:
            for i, o in enumerate(ex.map(exp_long.run, J)): g.write(json.dumps(o) + '\n'); g.flush(); (i + 1) % 50 or print(i + 1, flush=True)
        print('done', flush=True)
