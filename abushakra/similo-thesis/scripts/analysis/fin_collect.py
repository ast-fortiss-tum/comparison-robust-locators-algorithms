#!/usr/bin/env python3
"""Installs the final reruns (hybrid-work fin_lane*.sh) algorithm by algorithm: when an algorithm has finished on every benchmark (lines 'DONE <algo> <bench>' in hybrid-work/fin.progress),
its dumps replace the old ones in results/ (algorithm names mapped from the old jar names), the dashboard rows are recomputed, and the old-vs-new table is printed.
usage: fin_collect.py [--force ALGO,...]    state: hybrid-work/fin_reported.txt"""
import csv, os, sys, re
S = '/Users/stocco/repos/tools/comparison-robust-locators-algorithms/abushakra/similo-thesis'; R = S + '/results'; H = '/Users/stocco/repos/tools/hybrid-work'
REN = {'MultiLocator+repair': 'MultiLocator+full-repair', 'MultiLocator+VISTA+repair': 'MultiLocator+VISTA+full-repair',
       'MultiLocator+paper-repair': 'MultiLocator+repair', 'MultiLocator+VISTA+paper-repair': 'MultiLocator+VISTA+repair'}
ORDER = ['RobulaPlus', 'VonSimilo', 'OptimizedVonSimilo', 'MultiLocator', 'MultiLocator+selective-repair', 'MultiLocator+paper-repair', 'MultiLocator+repair', 'VISTA',
         'MultiLocator+VISTA', 'MultiLocator+VISTA+selective-repair', 'MultiLocator+VISTA+paper-repair', 'MultiLocator+VISTA+repair']
BENCH_DONE = ['pf', 'abk', 'dol', 'lb', 'wayback', 'ex', 'asg', 'bewtrb']
# benchmark -> (source dump dir (old jar name file), repo dump dir, site prefix filter, excluded sites)
excl = set(open(f'{H}/dol/out/excluded_sites.txt').read().split())
SRC = {'PHP-Fusion': (f'{H}/pf/out_fin/dump', f'{R}/phpfusion/dump', None, set()), 'Dolibarr': (f'{H}/dol/out_fin/dump', f'{R}/dolibarr/dump', None, excl),
       'AddressBook': (f'{H}/abk/out_fin/dump', f'{R}/addressbook/dump', None, set()), 'Excalidraw': (f'{H}/ob/out/dump_ex_fin', f'{R}/oracle_dumps/dump_ex_f2a', None, set()),
       'Slickgrid': (f'{H}/ob/out/dump_asg_fin', f'{R}/oracle_dumps/dump_asg_f2a', None, set()), 'Wayback': (f'{H}/dev/out/svx/F/dump', f'{R}/wayback_first_to_all/dump_final', None, set()),
       'BEWT': (f'{H}/similo-thesis/out/dump_fin', f'{R}/bewt_reprobreak_gaps', 'bewt_', set()), 'ReproBreak': (f'{H}/similo-thesis/out/dump_fin', f'{R}/bewt_reprobreak_gaps', 'rb_', set())}
EXPECT = {'Wayback': 12266, 'Slickgrid': 8276, 'Excalidraw': 529, 'AddressBook': 1958, 'BEWT': 337, 'ReproBreak': 350, 'Dolibarr': 4916, 'PHP-Fusion': 1916}
NOTE = {'RobulaPlus': 'Recomputed after the 2026-11-27 audit: attribute-set step enabled (first 8 attributes), FIFO queue, absolute-XPath fallback, attribute loop fixed',
        'VonSimilo': 'Recomputed after the audit: per-attribute maximum over the merged nodes (VON Similo paper)', 'OptimizedVonSimilo': 'Recomputed after the audit: per-attribute maximum over the merged nodes',
        'VISTA': 'Recomputed after the audit: paper-style matching (0.99 correlation threshold, non-maxima suppression, centre of the match, silent when no match); the SIFT presence gate is not applied'}
for k in ORDER:
    if k.startswith('MultiLocator'): NOTE[k] = 'Recomputed after the audit: bottom-up Montoto locator, corrected Robula+' + ('; VISTA with the paper-style matching' if 'VISTA' in k else '')

def read_dump(path, pre, ex):
    out, seen = [], set()
    if not os.path.exists(path): return None, []
    rows = list(csv.reader(open(path, encoding='utf8')))
    for r in rows[1:]:
        if len(r) < 8 or r[1] in ex or (pre and not r[1].startswith(pre)): continue
        k = (r[1], r[2], r[3])
        if k in seen: continue
        seen.add(k); out.append(r)
    return rows[0], out

def stats(rows):
    n = len(rows); Rr = sum(r[6] == 'right' for r in rows); W = sum(r[6] == 'wrong' for r in rows)
    return n, Rr, W

def done_set():
    d = {}
    if os.path.exists(f'{H}/fin.progress'):
        for l in open(f'{H}/fin.progress'):
            m = re.search(r'DONE (\S+) (pf|abk|dol|lb|wayback|ex|asg|bewtrb)\b(.*)', l)
            if m: d.setdefault(m.group(1), {})[m.group(2)] = m.group(3).strip()
    return d

def install(a):
    new = REN.get(a, a); res = f'{R}/dashboard_2026-11-20/results.csv'; table = list(csv.reader(open(res))); hdr = table[0]
    index = {(r[0], r[1]): i for i, r in enumerate(table) if i}
    lines = []
    for b, (src, dst, pre, ex) in SRC.items():
        h, rows = read_dump(f'{src}/{a}.csv', pre, ex)
        if h is None: lines.append(f'{b:12s} no dump'); continue
        # repo dump: whole file renamed (all sites), dashboard stats: filtered
        os.makedirs(dst, exist_ok=True)
        allrows = [dict.fromkeys([0])]
        full = list(csv.reader(open(f'{src}/{a}.csv', encoding='utf8'))); fullbody = []
        seen = set()
        for r in full[1:]:
            if len(r) < 8: continue
            k = (r[1], r[2], r[3])
            if k in seen: continue
            seen.add(k); r = [new] + r[1:]; fullbody.append(r)
        if not (pre and os.path.exists(f'{dst}/{new}.csv') and b == 'ReproBreak'):   # BEWT and ReproBreak share one file
            with open(f'{dst}/{new}.csv', 'w', newline='', encoding='utf8') as fh: csv.writer(fh).writerows([full[0]] + fullbody)
        n, Rr, W = stats(rows)
        old = table[index[(b, new)]] if (b, new) in index else None
        note = NOTE.get(a, '')
        if n < EXPECT[b]: note += f'; PARTIAL: {n} of {EXPECT[b]} pairs'
        row = [b, new, old[2] if old else 'Multi-locator (voting)', old[3] if old else 'appendix', n, Rr, W, n - Rr - W, round(100 * Rr / n, 1) if n else '', round(100 * (Rr + W) / n, 1) if n else '',
               round(100 * Rr / (Rr + W), 1) if Rr + W else '', note.strip('; ')]
        if old: table[index[(b, new)]] = row
        else: table.append(row)
        lines.append(f'{b:12s} old {old[8] if old else "-":>6}% ({old[5] if old else "-"} right, {old[6] if old else "-"} wrong, {old[7] if old else "-"} silent)  ->  new {row[8]}% ({Rr} right, {W} wrong, {n-Rr-W} silent)  pairs {n}/{EXPECT[b]}')
    csv.writer(open(res, 'w', newline='')).writerows(table)
    return new, lines

if __name__ == '__main__':
    reported = set(open(f'{H}/fin_reported.txt').read().split()) if os.path.exists(f'{H}/fin_reported.txt') else set()
    force = set(sys.argv[2].split(',')) if len(sys.argv) > 2 and sys.argv[1] == '--force' else set()
    d = done_set(); changed = False
    for a in ORDER:
        if (a in reported and a not in force) or a not in d or not all(b in d[a] for b in BENCH_DONE): continue
        new, lines = install(a); changed = True
        print(f'\n=== {new} finished (old -> new, replaced in dumps and dashboard) ===')
        miss = d[a].get('wayback', '')
        if 'missing:' in miss and miss.split('missing:')[1].strip(): print('   Wayback missing sites:', miss.split('missing:')[1].strip())
        print('\n'.join(lines))
        open(f'{H}/fin_reported.txt', 'a').write(a + '\n')
    if not changed: print('nothing new')
