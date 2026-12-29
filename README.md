<div align="center">

# Insured Search

**Islands and Insurance: Worst-Case Guarantees for Multi-Heuristic Greedy Best-First Search**

A Fast Downward plug-in that shares states among several heuristics and still guarantees a limit on the cost.

<img alt="python: 3.12" src="https://img.shields.io/badge/python-3.12-257de0">
<img alt="Fast Downward: plug-in" src="https://img.shields.io/badge/Fast%20Downward-plug--in-00b894">
<img alt="IPC tasks: 389 + 827" src="https://img.shields.io/badge/IPC%20tasks-389%20+%20827-f47230">
<a href="LICENSE"><img alt="code: GPL-3.0" src="https://img.shields.io/badge/code-GPL--3.0-555555"></a>

<a href="#idea">Idea</a> · <a href="#results">Results</a> · <a href="#quick-start">Quick start</a> · <a href="#reproduce">Reproduce</a> · <a href="#scripts-and-results">Scripts and results</a> · <a href="#data-and-licences">Data and licences</a>

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/headline-dark.png">
  <img alt="Tasks solved relative to the better of alternation and equal time slices, for five pools of heuristics: insured search stays within 4 percent" src="docs/headline-light.png">
</picture>

## Idea

Planners such as LAMA combine heuristics by **alternation**: every state enters the open list of each heuristic, and the lists take turns. Sharing states often helps. It can also hurt, because one heuristic may lead the search into *islands*, regions that look good to another heuristic and that this heuristic would never have reached alone.

Both effects can be exponential. **Insured search** runs the single searches and the shared search side by side over one state space. With an insured share $\lambda$ it expands at most

```math
\min\left(\frac{A}{1-\lambda},\; \frac{K\,T_{\min}}{\lambda}\right)+1
```

states, where $A$ is the cost of alternation, $T_{\min}$ the cost of the best single search and $K$ the number of heuristics. No algorithm has a better trade-off, even with random choices.

<p align="center"><img src="docs/example.png" alt="Two constructed tasks, gates and relay, and the number of expanded states measured in Fast Downward" width="100%"></p>

On the left task sharing states is exponentially worse than the best single heuristic, on the right one it is exponentially better. Insured search stays close to the better of the two on both.

### How it works

Each lane keeps its own open lists and replays one search. A state that another lane has expanded before is free; only new states count. The scheduler keeps the counts of the two sides at the ratio $\lambda : (1-\lambda)$.

<p align="center"><img src="docs/method.png" alt="Scheduler, home lanes, guest lane and the bound, with a complete run of 16 expansions" width="100%"></p>

<p align="right"><sub>Icons in the figure by <a href="https://icons8.com">Icons8</a></sub></p>

## Results

Tasks solved in 30 seconds per run on fresh IPC tasks that were not used during development:

| Pool of heuristics | Tasks | Alternation | Equal time slices | Insured, λ = .5 |
|:--|--:|--:|--:|--:|
| four hand-made | 827 | 394 | **418** | 403 |
| four hand-made, preferred operators | 827 | 370 | **443** | 437 |
| seven hand-made | 827 | 409 | **482** | 469 |
| four random projections | 657 | **181** | 158 | 174 |
| four written by a language model | 160 | 128 | 127 | **129** |

Compared with the better of alternation and equal time slices, alternation solves up to 16% fewer tasks, time slices up to 13% and insured search at most 4%.

**More heuristics.** On 150 of the 657 tasks we gave the searches 2 to 16 random projections. The order stays the same, and insured search is two or three tasks behind alternation:

| Projections | Best single one | Alternation | Equal time slices | Insured, λ = .5 |
|--:|--:|--:|--:|--:|
| 2 | 26 | **30** | 25 | 28 |
| 4 | 26 | **29** | 25 | 27 |
| 8 | 27 | **31** | 23 | 29 |
| 16 | 27 | **30** | 24 | 27 |

**Choosing the shares.** Every heuristic can have its own share (option `weights`), with a matching guarantee. Shares chosen on the first sample hardly help on the fresh tasks: 417 tasks against 414 with equal shares.

**LAMA as the guest.** With a share of λ = .1 for the four single searches, the first iteration of LAMA solves 602 instead of 594 of the 827 tasks in 30 seconds, and 334 instead of 331 of 414 tasks in 300 seconds. The second difference is within the noise, so we claim only that this insurance comes at no net loss of tasks.

<details>
<summary><b>Result figure</b></summary>
<br>

![Expansions against the best single search, tasks solved with five pools of heuristics, and tasks solved over time](docs/results.png)

(a) Expansions on the IPC tasks against those of the best single search. (b) Fresh tasks solved with each pool of heuristics, relative to the better of alternation and equal time slices. (c) Tasks solved within a given time.

</details>

> [!NOTE]
> With hand-made heuristics, equal time slices solve at least as many tasks as insured search. If you know which method suits your heuristics, run that one. Insured search is for the case in which you do not know. The guarantee is about search effort, not about plan quality.

## Quick start

**Without a planner** (Python only):

```bash
pip install -r requirements.txt
python examples/quickstart.py
```

```text
graph      n  best single  alternation  insured  bound
Gate       6            6          140       16     25
Gate       8            8          528       24     33
Gate      10           10         2068       32     41
Help       6          132            7       11     15
Help       8          773            9       15     19
Help      10         4102           11       19     23
```

**In Fast Downward:**

```bash
git clone https://github.com/aibasel/downward.git fd_ext
git -C fd_ext checkout 456245aa4df67d644256e0cd7d9bd7197881107b
python src/install_ext.py      # copies the plug-ins and registers them
# on Windows run src\build_fd.bat instead of the next two lines
cmake -S fd_ext/src -B fd_ext/builds/lanes -DCMAKE_BUILD_TYPE=Release -DUSE_LP=NO
cmake --build fd_ext/builds/lanes -j
```

Then translate a task and solve it:

```bash
# writes output.sas
PYTHONPATH=fd_ext/src/translate python -m fast_downward.translate domain.pddl problem.pddl
# solves it
fd_ext/builds/lanes/bin/downward < output.sas \
    --search "lanes([ff(), add(), cg(), cea()], insurance=0.5, timed=true)"
```

| Option | Meaning | Default |
|:--|:--|:--|
| `evals` | list of heuristics | |
| `insurance` | share λ of the single searches; 0 is alternation, 1 only the single searches | `0.0` |
| `timed` | charge seconds instead of expansions | `false` |
| `pref` | preferred operators in the shared search | `false` |
| `weights` | one number per heuristic: how the insured share is split among the single searches | equal |

The heuristics must depend on the state alone. We built and ran the plug-in on Windows only.

## Reproduce

The result tables and data figures can be rebuilt from the stored results. This takes less than a minute and needs no planner.

```bash
python reproduce.py          # rebuilds them and compares them with the shipped version
python reproduce.py --list   # shows the commands
```

Checks of the theorems that need no planner:

```bash
cd src
python theory.py structure 0 1000   # structure and upper bound on random graphs
python theory.py lower              # lower bound
python theory.py relay              # sharing helps exponentially
python theory_random.py             # lower bound with random choices
python theory_shares.py             # bounds with a separate share for every heuristic
```

The complete experiments, in order and with running times, are described in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

## Scripts and results

Scripts are in `src/`. Names without a folder are LaTeX tables in `tables/`; `tables_color/` holds the same tables with row colours and marked best values. `pairs_dom` and `grow` exist only in `tables_color/`.

| Result | Runs | Evaluation | Output |
|:--|:--|:--|:--|
| Constructed tasks | `family.py` | `fig1.py`, `analyse.py` | `figures/fig1_example`, `family` |
| Complete run of the algorithm | `gates_trace.py` | `fig0_workflow.py` | `figures/fig0_workflow` (needs icons that are not included) |
| IPC tasks, 30 seconds per run | `exp_main.py` | `analyse.py` | `figures/fig2_results`, `methods`, `domains` |
| All pools of heuristics | `exp_fresh.py`, `exp_fresh7.py`, `exp_po.py`, `exp_pdb.py`, `exp_written.py`, `exp_300.py` | `table_pools.py`, `table_pairs.py` | `pools`, `shortfall`, `pairs` |
| Fresh tasks, shares, repeated runs, time limits, preferred operators, separate lanes | `exp_fresh.py`, `exp_long.py`, `exp_second.py`, `exp_rest.py`, `exp_po.py` | `analyse_more.py` | `fresh`, `shares`, `second`, `limits`, `preferred`, `portfolio` |
| Seven heuristics | `exp_pool7.py`, `exp_fresh7.py` | `analyse.py`, `analyse_more.py` | `pool`, `pool_fresh` |
| Islands on IPC tasks | `exp_audit.py` | `analyse.py` | `islands` |
| Random projections and written heuristics | `exp_pdb.py`, `exp_written.py` | `analyse_pdb.py`, `table_written.py` | `projections`, `written`, `written_domains` |
| Pools of 2 to 16 random projections, chosen shares | `exp_grow.py` | `analyse_grow.py` | `grow` |
| All paired tests with tasks and with domains as units | | `analyse_domains.py`, `table_domains.py` | `pairs_dom` |
| 300 seconds per run | `exp_300.py` | `analyse_300.py` | `l300` |
| LAMA as the guest | `exp_lama.py`, `exp_lama300.py` | `analyse_lama.py`, `analyse_share.py` | `lama`, `share` |

The algorithm itself is in [`src/lanes_search.cc`](src/lanes_search.cc); [`src/theory.py`](src/theory.py) contains an independent implementation for small graphs.

## Layout

```text
insured-search
├── src/            plug-in (lanes_search.cc), written heuristics, experiments, analysis
├── examples/       quickstart.py, runs without a planner
├── results/        one JSON line per planner run, and summary numbers
├── figures/        figures as PDF and PNG
├── tables/         LaTeX tables, in tables_color/ with colours
├── docs/           list of all experiments, images of this page
└── reproduce.py    rebuilds all tables and figures
```

## Data and licences

* The code is published under the **GNU General Public License 3.0** (see [LICENSE](LICENSE)), since the plug-in extends [Fast Downward](https://www.fast-downward.org), which has this licence. Fast Downward is not included.
* The tasks are the satisficing suite of the [Downward benchmarks](https://github.com/aibasel/downward-benchmarks), commit `e21d49c2cb61d147a46c5966f2581bf6fd422b9f`, and are not included.
* `results/lama300_loaded.jsonl` is a first run of LAMA under a different load. It is kept for the record and enters no table.
