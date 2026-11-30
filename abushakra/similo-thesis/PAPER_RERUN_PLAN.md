# Plan: rerun the submitted paper protocol with the fixed implementations (pending, not started, 2026-11-29)


User asked whether the submitted paper (ast2027-paper100, "Robust Locator Generation Algorithms: A Comparative Benchmark") is now wrong. Answer: numbers not comparable to dashboard (paper = consecutive pairs, 30 sites, 10,376 pairs; dashboard = first-to-all, 36 sites, 12,266 pairs), and text mismatches what was run:
- VISTA: paper says 0.99 NCC threshold, code had none (79.26% w/o threshold); with threshold far more conservative (Wayback first-to-all 42.8 -> 22.3, wrong -90%).
- COLOR: paper Sec. II = weighted average over common properties, but run on Similo infrastructure (98.79%); faithful version ~72% on Wayback. Claim "COLOR among top similarity-based" at risk.
- ROBULA+: "authors' Java impl" vs our port (dead attribute-set step, queue order, no absolute fallback).
- MultiLocator: used single-step Montoto locator, not Montoto's algorithm.
- VON Similo: max of pair sums vs per-attribute max (<=0.5 pt effect).
Likely stable: Legacy/Optimized Similo (source-benchmark impl), OptimizedSimilo best on broken locators on archived benchmarks.

Feasibility (confirmed): data + pipeline exist; fixed code is in repo; consecutive is the default mode. Rerun needed for COLOR, Montoto, RobulaPlus, VonSimilo(+Optimized), VISTA and all MultiLocator variants (~12 configs). Reuse paper numbers for unchanged algos (Similo, SeleniumIDE, absXPath, IDXPath, SIDEREAL, EAGL) if same 30 sites/pairs. Old consecutive results: results/survivability_results, results/robustness_results; hybrid-work/dev/out/paper. Estimated 10-15 h total, VISTA the slow part (one site 1h50).

Plan (awaiting user go-ahead, NOT started): (1) COLOR, Montoto, Robula+, VON Similo on 30 sites (~1-2 h), compare to Table IV; (2) MultiLocator variants without VISTA; (3) VISTA last with per-site timeout. Option 1 instead: only fix paper descriptions.

