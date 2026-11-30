#!/usr/bin/env python3
"""Net repair savings of each algorithm on pairs whose baseline locator broke.
Cost model (one manual repair = 1): right +1, silent 0, wrong -D (D = extra cost of a false heal relative to one repair).
score(D) = (right - D*wrong) / broken pairs; an algorithm beats 'no tool' iff D < right/wrong (break-even D*).
Broken pairs: locator_class == LOCATOR_CHANGED (all baseline locators broke; --any adds XPATH_CHANGED).
Per-benchmark scores are averaged with equal weight (macro); benchmarks with fewer than 20 broken pairs are skipped.
usage: repair_cost.py [--any] [--out file.csv]"""
import csv, os, sys, collections
R = '/Users/stocco/repos/tools/comparison-robust-locators-algorithms/abushakra/similo-thesis/results'
H = '/Users/stocco/repos/tools/hybrid-work'
excl = set(open(f'{H}/dol/out/excluded_sites.txt').read().split())
W = f'{R}/wayback_first_to_all'
BENCH = {  # benchmark -> (dump dirs searched in order, site prefix, excluded sites)
    'Wayback': ([f'{W}/dump_final', f'{W}/dump_laneA', f'{W}/dump_laneB'], None, set()),
    'Slickgrid': ([f'{R}/oracle_dumps/dump_asg_f2a'], None, set()), 'Excalidraw': ([f'{R}/oracle_dumps/dump_ex_f2a'], None, set()),
    'AddressBook': ([f'{R}/addressbook/dump'], None, set()), 'BEWT': ([f'{R}/bewt_reprobreak_gaps'], 'bewt_', set()), 'ReproBreak': ([f'{R}/bewt_reprobreak_gaps'], 'rb_', set()),
    'Dolibarr': ([f'{R}/dolibarr/dump'], None, excl), 'PHP-Fusion': ([f'{R}/phpfusion/dump'], None, set())}
ALGOS = ['SeleniumIDE', 'SIDEREAL', 'Montoto', 'RobulaPlus', 'EAGL', 'absXPath', 'IDXPath', 'MultiLocator', 'MultiLocator+selective-repair', 'MultiLocator+repair', 'MultiLocator+full-repair',
         'MultiLocator+VISTA', 'MultiLocator+VISTA+selective-repair', 'MultiLocator+VISTA+repair', 'MultiLocator+VISTA+full-repair', 'LegacySimilo', 'OptimizedSimilo', 'VonSimilo', 'OptimizedVonSimilo',
         'COLOR', 'VISTA']
Ds = [1, 3, 5, 10]
classes = {'LOCATOR_CHANGED', 'XPATH_CHANGED'} if '--any' in sys.argv else {'LOCATOR_CHANGED'}
def load(b, a):
    dirs, pre, ex = BENCH[b]
    for d in dirs:
        f = f'{d}/{a}.csv'
        if os.path.exists(f):
            seen, out = set(), []
            for r in csv.DictReader(open(f, encoding='utf8')):
                if r['site'] in ex or (pre and not r['site'].startswith(pre)): continue
                k = (r['site'], r['date'], r['element'])
                if k in seen: continue
                seen.add(k); out.append(r)
            return out
    return None
res = {}
for a in ALGOS:
    per = {}
    for b in BENCH:
        rows = load(b, a)
        if rows is None: continue
        sub = [r for r in rows if r['locator_class'] in classes]
        if len(sub) < 20: continue
        c = collections.Counter(r['outcome'] for r in sub)
        per[b] = (len(sub), c['right'], c['wrong'], c['abstain'])
    res[a] = per
if '--common' in sys.argv:   # restrict every algorithm to the benchmarks that all algorithms (with at least 6) have
    common = set.intersection(*[set(v) for v in res.values() if len(v) >= 6])
    res = {a: {b: v for b, v in per.items() if b in common} for a, per in res.items()}
    print('common benchmarks:', sorted(common))
MINB = 5 if '--common' in sys.argv else 6
nb = {b: None for b in BENCH}
rows_out = []
for a, per in res.items():
    if len(per) < MINB: continue
    k = len(per)
    right = sum(v[1] / v[0] for v in per.values()) / k; wrong = sum(v[2] / v[0] for v in per.values()) / k; silent = sum(v[3] / v[0] for v in per.values()) / k
    sc = {D: sum((v[1] - D * v[2]) / v[0] for v in per.values()) / k for D in Ds}
    rows_out.append((sc[3], a, k, right, wrong, silent, right / wrong if wrong else float('inf'), sc))
rows_out.sort(reverse=True)
hdr = ['algorithm', 'benchmarks', 'right%', 'wrong%', 'silent%', 'break-even D (right/wrong)'] + [f'score D={D}' for D in Ds]
print(('broken pairs = ' + ' + '.join(sorted(classes))))
print('broken pairs per benchmark (from OptimizedSimilo):', {b: v[0] for b, v in res['OptimizedSimilo'].items()})
print(f'{"algorithm":36s} {"n":>2s} {"right%":>7s} {"wrong%":>7s} {"silent%":>8s} {"D*":>6s} ' + ' '.join(f'{"D="+str(D):>7s}' for D in Ds))
for s, a, k, r, w, si, be, sc in rows_out:
    print(f'{a:36s} {k:2d} {100*r:7.1f} {100*w:7.1f} {100*si:8.1f} {be:6.1f} ' + ' '.join(f'{sc[D]:7.3f}' for D in Ds))
out = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == '--out'), None)
if out:
    with open(out, 'w', newline='') as fh:
        w_ = csv.writer(fh); w_.writerow(hdr)
        for s, a, k, r, w, si, be, sc in rows_out: w_.writerow([a, k, round(100 * r, 1), round(100 * w, 1), round(100 * si, 1), round(be, 2)] + [round(sc[D], 3) for D in Ds])
# per benchmark detail at D=3
print('\nper-benchmark score at D=3 (columns:', ' '.join(res['OptimizedSimilo'].keys()), ')')
for s, a, k, *_ in rows_out:
    per = res[a]; print(f'{a:36s}', ' '.join(f'{(v[1]-3*v[2])/v[0]:6.2f}' if (b in per and (v:=per[b])) else '     -' for b in res['OptimizedSimilo'].keys()))
