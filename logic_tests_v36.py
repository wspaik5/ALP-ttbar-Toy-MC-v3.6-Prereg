#!/usr/bin/env python3
"""v3.6 decision-logic tests (synthetic inputs and the published v3.5 CSV only; no toy
sample is generated and no registered seed is touched)."""
import csv, os, copy
import numpy as np
import run_v36_prereg as R

PASS = []


def check(name, cond):
    PASS.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


# ── in_band ──
z0, h0 = R.BAND_Z[0], R.BAND_H[0]
check("in_band: centre, edge and just outside",
      list(R.in_band(np.array([z0, z0 + h0, z0 - h0, z0 + h0 + 1e-6, 210.0]))) == [True, True, True, False, False])

# ── scan1w equals the published scan, and its selection reproduces S ──
rng = np.random.default_rng(7)
def synth(n, shift):
    return dict(z=rng.uniform(200, 2500, n), m=rng.uniform(0, 3.5 * R.v32.M_ALP, n),
                w=rng.uniform(0.5, 1.5, n), base=rng.uniform(0, 1, n) < 0.9), rng.normal(shift, 12, n)
for trial in range(4):
    sig, ls = synth(500, 20.0)
    bkg, lc = synth(700, 0.0)
    ls[:4] = np.nan
    a, b = R.R35.scan1(sig, bkg, ls, lc), R.scan1w(sig, bkg, ls, lc)
    check(f"scan1w == published scan (trial {trial}): limit, threshold, S, B",
          a['limit'] == b['limit'] and a['t'] == b['t'] and a['S'] == b['S'] and a['B'] == b['B'])
    check(f"scan1w selection weight equals S (trial {trial})", abs(sig['w'][b['sel']].sum() - b['S']) <= 1e-9 * b['S'])

# ── UL_2s <= UL_full / (1 - ell): the stage-1 survivors of the full-tag selection are a
#    feasible point of the two-stage scan ──
for trial in range(4):
    sig, ls = synth(800, 15.0)
    bkg, lc = synth(900, 0.0)
    lps, lpc = rng.normal(0, 2, 800), rng.normal(-1, 2, 900)
    full = R.scan1w(sig, bkg, ls, lc)
    t1 = np.quantile(lps, 0.1)
    s2 = R.R35.scan1(R.R35.trimmed(sig, np.array([], int), lps >= t1), R.R35.trimmed(bkg, np.array([], int), lpc >= t1), ls, lc)
    ell = sig['w'][full['sel'] & (lps < t1)].sum() / sig['w'][full['sel']].sum()
    check(f"bound UL_2s <= UL_full/(1-ell) (trial {trial})", s2['limit'] <= full['limit'] / (1 - ell) * (1 + 1e-12))


# ── G0 on the published v3.5 rows ──
def per_seed_from_csv():
    ps = {}
    with open(os.path.join(R._DIR, 'v35_prereg_per_seed.csv')) as f:
        for r in csv.DictReader(f):
            row = dict(arm=r['arm'], x=int(r['x']))
            for k in R.G0_KEYS:
                row[k] = float(r[k])
            for k in R.G0_T:
                row[k] = R._tval(r[k])
            ps.setdefault(int(r['seed_i']), []).append(row)
    return [dict(seed_i=i, rows=rows) for i, rows in sorted(ps.items())]
ps = per_seed_from_csv()
ok, d = R.g0_check(ps)
check("G0 passes on the published v3.5 rows themselves (900 rows)", ok and d['n_rows'] == 900)
bad = copy.deepcopy(ps); bad[3]['rows'][5]['ul2s_0.95'] *= 1 + 1e-8
check("G0 fails on a 1e-8 relative change of one value", not R.g0_check(bad)[0])
bad = copy.deepcopy(ps); bad[0]['rows'][0]['t2s_0.99'] = 99.0
check("G0 fails on a changed threshold", not R.g0_check(bad)[0])
check("G0 fails with a missing seed", not R.g0_check(ps[:-1])[0])


# ── G1 / G2 ──
def g1_rows(**over):
    r = dict(arm='M', x=0, ul_full=1.0, scanw_dev=0.0, scanw_same_t=True)
    ff = dict(zip(R.EPS_TARGETS, (0.7, 0.4, 0.2, 0.03, 0.001)))
    for e in R.EPS_TARGETS:
        k = R.ek(e)
        r.update({f'eps1_{k}': e + 1e-5, f'ffit_{k}': ff[e], f'ell_{k}': 0.01, f'ul2s_{k}': 1.005})
    r.update(over)
    return [dict(seed_i=i, rows=[dict(r)]) for i in R.SEEDS]
check("G1 passes on a consistent input", R.g1_check(g1_rows())[0])
check("G1 fails when eps1 < eps*", not R.g1_check(g1_rows(**{'eps1_0.97': 0.9699}))[0])
check("G1 fails when f_fit is not ordered", not R.g1_check(g1_rows(**{'ffit_0.98': 0.8}))[0])
check("G1 fails when the bound is violated", not R.g1_check(g1_rows(**{'ul2s_0.95': 1.02}))[0])
check("G1 fails when scan1w deviates", not R.g1_check(g1_rows(scanw_dev=1e-9))[0])
check("G1 fails when ell is outside [0, 1]", not R.g1_check(g1_rows(**{'ell_0.90': -0.01}))[0])
d = R.g1_check(g1_rows(**{'eps1_0.98': 0.98}))
check("G1 accepts eps1 exactly equal to eps*", d[0])

def g2_rows(nbad, e='0.97'):
    out = []
    for i in range(50):
        r = dict(arm='M', x=0)
        for ee in R.EPS_TARGETS:
            r.update({f't2s_{R.ek(ee)}': 20.0, f'B2s_{R.ek(ee)}': 1.0})
        if i < nbad:
            r[f't2s_{e}'] = 100.0
        out.append(dict(seed_i=i, rows=[r]))
    return out
saved = R.ARMS, R.X_GRID
R.ARMS, R.X_GRID = ('M',), [0]
check("G2 passes with 2/50 at the ceiling", R.g2_check(g2_rows(2))[0])
check("G2 fails with 3/50 at the ceiling", not R.g2_check(g2_rows(3))[0])
R.ARMS, R.X_GRID = saved


# ── Predictions and verdict ──
def agg_ok(over=None):
    a = {('M', 0): {'rho_0.98': 1.002, 'ffit_0.98': 0.4, 'rho_0.97': 1.006, 'ffit_0.97': 0.2,
                    'rho_0.95': 1.013, 'ffit_0.95': 0.03, 'inband_lost_0.95': 0.7,
                    'inband_lost_0.97': 0.7, 'rho_0.99': 1.0001},
         ('M', 400): {'rho_0.95': 1.007}}
    for (arm, x, k), v in (over or {}).items():
        a.setdefault((arm, x), {})[k] = v
    return {f'arm={arm},x={x}': v for (arm, x), v in a.items()}

def status(agg, gates_ok=True, g2_ok=True):
    p = R.evaluate_predictions(agg, gates_ok, g2_ok)
    return {q['id']: q['status'] for q in p}, p
G = dict(g0_passed=True, g1_passed=True, g2_passed=True)
st, p = status(agg_ok())
check("all predictions confirmed on a passing input", all(v == 'CONFIRMED' for v in st.values()))
check("verdict SUPPORTED when C1-C4 confirmed", R.overall_verdict(G, p) == 'SUPPORTED')
for key, val, pid in ((('M', 0, 'rho_0.98'), 1.005, 'C1'), (('M', 0, 'ffit_0.98'), 0.5, 'C2'),
                      (('M', 0, 'rho_0.97'), 1.01, 'C3'), (('M', 0, 'ffit_0.97'), 0.3, 'C4'),
                      (('M', 0, 'rho_0.95'), 1.01, 'S1'), (('M', 0, 'ffit_0.95'), 0.25, 'S2'),
                      (('M', 0, 'inband_lost_0.95'), 0.5, 'S4'), (('M', 0, 'inband_lost_0.97'), 0.5, 'S5'),
                      (('M', 0, 'rho_0.99'), 1.001, 'D2'), (('M', 400, 'rho_0.95'), 1.013, 'D1')):
    st, _ = status(agg_ok({key: val}))
    check(f"tie on the {pid} margin is REFUTED", st[pid] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'rho_0.97'): 1.002}))
check("S3 refuted when rho(0.97) equals rho(0.98)", st['S3'] == 'REFUTED')
st, _ = status(agg_ok({('M', 0, 'rho_0.97'): 1.0135}))
check("S3 refuted when rho(0.97) equals rho(0.95)", st['S3'] == 'REFUTED')
st, p = status(agg_ok({('M', 0, 'rho_0.98'): 1.006}))
check("C1 refuted alone -> PARTIAL", R.overall_verdict(G, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 0, 'ffit_0.98'): 0.6, ('M', 0, 'ffit_0.97'): 0.4}))
check("C2 and C4 refuted (cost proxy) -> PARTIAL", R.overall_verdict(G, p) == 'PARTIAL')
st, p = status(agg_ok({('M', 0, 'rho_0.98'): 1.006, ('M', 0, 'rho_0.97'): 1.02}))
check("C1 and C3 refuted -> NOT SUPPORTED", R.overall_verdict(G, p) == 'NOT SUPPORTED')
st, p = status(agg_ok({('M', 0, 'inband_lost_0.95'): 0.2}))
check("S4 refuted does not change a SUPPORTED verdict", st['S4'] == 'REFUTED' and R.overall_verdict(G, p) == 'SUPPORTED')
st, p = status(agg_ok({('M', 0, 'ffit_0.97'): float('nan')}))
check("non-finite Core input -> INDETERMINATE", st['C4'] == 'NOT EVALUABLE' and R.overall_verdict(G, p) == 'INDETERMINATE')
st, p = status(agg_ok({('M', 0, 'inband_lost_0.97'): float('nan')}))
check("no lost signal (pooled share undefined) -> S5 NOT EVALUABLE, verdict unchanged",
      st['S5'] == 'NOT EVALUABLE' and R.overall_verdict(G, p) == 'SUPPORTED')
st, p = status(agg_ok(), gates_ok=False)
check("gate failure -> NOT EVALUATED", all(v == 'NOT EVALUATED' for v in st.values())
      and R.overall_verdict(dict(G, g0_passed=False), p).startswith('NOT EVALUATED'))
st, p = status(agg_ok(), g2_ok=False)
check("ceiling failure -> INDETERMINATE", all(v == 'NOT EVALUABLE' for v in st.values())
      and R.overall_verdict(dict(G, g2_passed=False), p).startswith('INDETERMINATE'))
check("means are rounded to 10 decimals before comparison",
      status(agg_ok({('M', 0, 'rho_0.98'): 1.005 - 1e-12}))[0]['C1'] == 'REFUTED')

print(f"\n{sum(PASS)}/{len(PASS)} logic tests passed")
