#!/bin/bash
# the remaining IPC runs, one after the other so that nothing disturbs the clock; every script skips the runs that are already on disk, so the queue can be started again after an interruption
P=${P:-python}; export PYTHONIOENCODING=utf-8
step() { n=$1; shift; echo "$(date +%m-%d\ %H:%M) start $n"; "$P" "$@" > results/$n.log 2>&1; grep -q '^done' results/$n.log && echo "$(date +%m-%d\ %H:%M) done $n" || { echo "$(date +%m-%d\ %H:%M) FAILED $n"; tail -3 results/$n.log; exit 1; }; }
step lambda src/exp_long.py lambda 8
step pool7 src/exp_pool7.py
step second src/exp_second.py
step long src/exp_long.py long 6
echo finished
