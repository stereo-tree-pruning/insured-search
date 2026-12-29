# All experiments

All results in `results/`, `tables/` and `figures/` come from these steps. Running a step again overwrites the stored results.

## Setup
Python 3.12 with numpy, pandas and matplotlib. Tested on one Windows laptop with 16 threads and 32 GB of memory. No GPU is used.

The search is a plugin for Fast Downward, commit 456245aa4df67d644256e0cd7d9bd7197881107b. Put a checkout in `fd_ext/` next to `src/`, run `python src/install_ext.py` (it copies the plug-in and the written heuristics into the checkout and registers them) and build: `src\build_fd.bat` on Windows (Visual Studio with the C++ tools), or `cmake -S fd_ext/src -B fd_ext/builds/lanes -DCMAKE_BUILD_TYPE=Release -DUSE_LP=NO` and `cmake --build fd_ext/builds/lanes -j` elsewhere (we built it on Windows only). (We ran steps 1 to 7 and 9 with a binary built before the second plug-in was written, and step 8 with a second build in `fd_ext/builds/written/`.) `src/runfd.py` contains the path of the binary; step 8 expects `fd_ext/builds/written/` (`src\build_written.bat`), which may be a copy of the first build.
The tasks are the satisficing suite of the Downward Lab benchmarks, commit e21d49c2cb61d147a46c5966f2581bf6fd422b9f, in `code_refs/fd_benchmarks/`.

## Checks that need no planner (run in `src`)
    python theory.py structure 0 1000
    python theory.py lower
    python theory_random.py
    python theory_shares.py
    python theory.py relay

## Checks and experiments with the planner
1. `python tasks.py 5 90` translates the tasks and caches them in `data/sas/`
2. `python family.py run` (constructed STRIPS tasks), `python check.py 40` (bounds on IPC tasks)
3. `python exp_main.py`, then `python exp_audit.py` and `python exp_pool7.py` (the pool of seven); all resume after an interruption
4. `python exp_long.py repeat` (three searches again), `python exp_long.py lambda` (shares by expansions), `python exp_second.py` (the eight main searches again, all under one load)
5. `python exp_long.py long 6` and `python exp_rest.py limits 6` (120 s: the tasks unsolved in the main experiment, then the others; needs psutil; about 8 hours), `python exp_rest.py weak` (weak heuristics under the load of the pool of seven)
6. `python exp_fresh.py` (a disjoint sample of 890 tasks, settings fixed beforehand; about 4 hours), then `python exp_po.py` (preferred operators and the alternation of Fast Downward itself, on both samples; about 5 hours) and `python exp_fresh7.py` (the pool of seven on the disjoint sample)
7. `python exp_pdb.py main` and `python exp_pdb.py fresh` (four automatically generated projection heuristics on both samples; about 6.5 hours)
8. `python exp_written.py main` and `python exp_written.py fresh` (four heuristics for each of 12 domains, written by a language model, `written_heuristic.cc`; about one hour)
9. `python exp_300.py run 8` (300 s on a random half of the disjoint sample, seed 0; about 15 hours)
10. `python exp_lama.py run 8 lama_clean.jsonl` (the first search of LAMA on the disjoint sample; about half an hour), then `python analyse_lama.py lama_clean.jsonl` (`tables/lama.tex`); `python exp_lama300.py run 8` (300 s on the tasks of step 9; about an hour), then `python analyse_share.py` (`tables/share.tex`)
11. `python analyse.py` (tables, numbers, `figures/fig2_results`; its panel (b) reads `results/numbers_shortfall.json`, which `table_pools.py` writes, so without that file run `analyse.py` once more after `table_pools.py`), `python analyse_more.py`, `python analyse_pdb.py` (once as it is and once with `POOL=written` in the environment), `python table_written.py`, `python table_pools.py`, `python table_pairs.py`, `python analyse_300.py`, `python fig1.py` and `python fig0_workflow.py` (`figures/fig0_workflow`; its icons are not included)
12. `python exp_grow.py same` (the plug-in with the option `weights` expands the same states as before; needs a build of the current plug-in in `fd_ext/builds/lanesw/`), `python exp_grow.py pool 8` (2, 4, 8 and 16 random projections on 150 of the fresh tasks; up to five hours) and `python exp_grow.py shares 8` (shares chosen on the first sample, on all fresh tasks; up to two hours), then `python analyse_grow.py` (`grow`)
13. `python analyse_domains.py` (all comparisons again with domains as units; the best shares on the first sample) and `python table_domains.py` (`pairs_dom`)

`run_queue.sh` runs a part of steps 3 to 5 one after the other. Nothing else should run on the machine meanwhile, since solved counts depend on the load.

`style_tables.py` adds the row colours and marks the best values of the finished tables; it changes no number.
