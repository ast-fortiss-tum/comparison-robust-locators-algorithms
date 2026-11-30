#!/usr/bin/env python3
"""Replaces the Montoto results by the bottom-up algorithm of Montoto et al. (DKE 2011, Fig. 4; Montoto-bu in the hybrid-work runs): dump files Montoto-bu.csv become Montoto.csv
(algorithm column renamed) in every results dump dir, and the Montoto rows of the dashboard results.csv are recomputed with the pair filters of replace_color.py."""
import csv, os
S = '/Users/stocco/repos/tools/comparison-robust-locators-algorithms/abushakra/similo-thesis'; R = S + '/results'; H = '/Users/stocco/repos/tools/hybrid-work'
SRC = {'phpfusion/dump': f'{H}/pf/out/dump', 'dolibarr/dump': f'{H}/dol/out/dump', 'addressbook/dump': f'{H}/abk/out/dump', 'oracle_dumps/dump_ex_f2a': f'{H}/ob/out/dump_ex_f2a',
       'oracle_dumps/dump_asg_f2a': f'{H}/ob/out/dump_asg_f2a', 'wayback_first_to_all/dump_laneA': f'{H}/dev/out/svx/R/dump', 'bewt_reprobreak_gaps': f'{H}/similo-thesis/out/dump_montotobu'}
for dst, src in SRC.items():
    rows = list(csv.reader(open(f'{src}/Montoto-bu.csv', encoding='utf8')))
    for r in rows[1:]: r[0] = 'Montoto'
    with open(f'{R}/{dst}/Montoto.csv', 'w', newline='', encoding='utf8') as fh: csv.writer(fh).writerows(rows)
    print(dst, len(rows) - 1, 'pairs')
excl = set(open(f'{H}/dol/out/excluded_sites.txt').read().split())
BM = {'Wayback': ('wayback_first_to_all/dump_laneA', None, set()), 'Slickgrid': ('oracle_dumps/dump_asg_f2a', None, set()), 'Excalidraw': ('oracle_dumps/dump_ex_f2a', None, set()),
      'AddressBook': ('addressbook/dump', None, set()), 'BEWT': ('bewt_reprobreak_gaps', 'bewt_', set()), 'ReproBreak': ('bewt_reprobreak_gaps', 'rb_', set()),
      'Dolibarr': ('dolibarr/dump', None, excl), 'PHP-Fusion': ('phpfusion/dump', None, set())}
NOTE = 'Bottom-up algorithm of Montoto et al. 2011 (Fig. 4), session-id removal omitted; MultiLocator still uses the earlier single-step generator (replaced 2026-11-27)'
res = f'{R}/dashboard_2026-11-20/results.csv'; old = list(csv.reader(open(res))); out = [old[0]]
for r in old[1:]:
    if r[1] != 'Montoto' or r[0] not in BM: out.append(r); continue
    d, pre, ex = BM[r[0]]; n = Rr = W = 0; seen = set()
    for x in csv.reader(open(f'{R}/{d}/Montoto.csv', encoding='utf8')):
        if x[0] != 'Montoto' or len(x) < 8 or x[1] in ex or (pre and not x[1].startswith(pre)) or (x[1], x[2], x[3]) in seen: continue
        seen.add((x[1], x[2], x[3])); n += 1; Rr += x[6] == 'right'; W += x[6] == 'wrong'
    new = [r[0], 'Montoto', r[2], r[3], n, Rr, W, n - Rr - W, round(100 * Rr / n, 1), round(100 * (Rr + W) / n, 1), round(100 * Rr / (Rr + W), 1) if Rr + W else '', NOTE]
    print(f'{r[0]:12s} old: {r[4]} pairs right {r[8]}% silent {r[7]}  ->  new: {n} pairs right {new[8]}% wrong {W} silent {n-Rr-W}'); out.append(new)
csv.writer(open(res, 'w', newline='')).writerows(out)
