#!/usr/bin/env python3
"""After fin_collect.py has installed every rerun algorithm: removes the superseded Wayback dumps of those algorithms (dump_laneA/B, dump_repair_variants) and points the analysis scripts at dump_final."""
import os
R = '/Users/stocco/repos/tools/comparison-robust-locators-algorithms/abushakra/similo-thesis/results'
S = '/Users/stocco/repos/tools/comparison-robust-locators-algorithms/abushakra/similo-thesis/scripts/analysis'
NAMES = ['RobulaPlus', 'VonSimilo', 'OptimizedVonSimilo', 'MultiLocator', 'MultiLocator+selective-repair', 'MultiLocator+repair', 'MultiLocator+full-repair', 'VISTA', 'MultiLocator+VISTA',
         'MultiLocator+VISTA+selective-repair', 'MultiLocator+VISTA+repair', 'MultiLocator+VISTA+full-repair']
n = 0
for d in ('dump_laneA', 'dump_laneB', 'dump_repair_variants'):
    for a in NAMES:
        f = f'{R}/wayback_first_to_all/{d}/{a}.csv'
        if os.path.exists(f): os.remove(f); n += 1
print('removed', n, 'superseded Wayback dumps')
p = f'{S}/complementarity.py'; s = open(p).read()
s = s.replace("f'{R}/wayback_first_to_all/dump_laneA', f'{R}/wayback_first_to_all/dump_laneB', f'{R}/wayback_first_to_all/dump_repair_variants'", "f'{R}/wayback_first_to_all/dump_laneA', f'{R}/wayback_first_to_all/dump_laneB', f'{R}/wayback_first_to_all/dump_repair_variants', f'{R}/wayback_first_to_all/dump_final'")
open(p, 'w').write(s); print('complementarity.py updated')
