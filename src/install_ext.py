"""Copies the two plug-ins into a Fast Downward checkout and registers them in its CMakeLists.txt; running it twice changes nothing. usage: install_ext.py [folder of the checkout, default ../fd_ext]"""
import os, sys, shutil
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, '..', 'fd_ext')), 'src', 'search'); C = os.path.join(F, 'CMakeLists.txt'); KEY = 'create_fast_downward_library(\n    NAME core_sources'
LIB = dict(
    lanes_search='create_fast_downward_library(\n    NAME lanes_search\n    HELP "Multi-heuristic search with lanes"\n    SOURCES\n        search_algorithms/lanes_search\n    DEPENDS\n        successor_generator\n        task_properties\n)\n\n',
    written_heuristic='create_fast_downward_library(\n    NAME written_heuristic\n    HELP "Heuristics written by a language model"\n    SOURCES\n        heuristics/written_heuristic\n)\n\n')
s = open(C, encoding='utf8').read(); assert s.count(KEY) == 1, 'unexpected CMakeLists.txt: use commit 456245aa4df67d644256e0cd7d9bd7197881107b'
for f, d in (('lanes_search.cc', 'search_algorithms'), ('written_heuristic.cc', 'heuristics'), ('written_heuristic.h', 'heuristics')): shutil.copy(os.path.join(H, f), os.path.join(F, d, f))
for n, t in LIB.items():
    if f'NAME {n}\n' not in s: s = s.replace(KEY, t + KEY)
open(C, 'w', encoding='utf8', newline='\n').write(s); print('plug-ins installed in', F)
