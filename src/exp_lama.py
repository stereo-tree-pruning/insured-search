"""LAMA's first iteration (the alias lama-first of this Fast Downward revision, unchanged) on the 827 fresh tasks, 30 s of search per run, eight runs at a time, the conditions of fresh.jsonl.
Total time is kept as well, because the landmark graph is built before the search starts. usage: exp_lama.py run [workers] [output file] | exp_lama.py test"""
import os, sys, json, runfd; from exp_fresh import NEW
S = "let(hlm, eval_modify_costs(landmark_sum(lm_factory=lm_reasonable_orders_hps(lm_rhw()),pref=false),cost_type=one),let(hff, eval_modify_costs(ff(),cost_type=one),lazy_greedy([hff,hlm],preferred=[hff,hlm],cost_type=one,reopen_closed=false,max_time=30)))"
R = os.path.join(runfd.R, 'results'); runfd.PAT['total'] = r'Total time: ([\d.e-]+)s'
if __name__ == '__main__':
    T = sorted({(r['dom'], r['task']) for r in map(json.loads, open(os.path.join(R, 'fresh.jsonl')))}); runfd.SAS = NEW
    if sys.argv[1] == 'test':
        for d, t in T[::120]: o = runfd.run((d, t, 'lama', S, 30)); print(d, t, o['solved'], o['time'], o['total'], o['code'], o.get('err', '')[-150:])
    else: runfd.main({'lama': S}, os.path.join(R, sys.argv[3] if len(sys.argv) > 3 else 'lama.jsonl'), 30, int(sys.argv[2]) if len(sys.argv) > 2 else 8, T)
