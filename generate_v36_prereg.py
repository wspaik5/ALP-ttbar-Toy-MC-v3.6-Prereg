#!/usr/bin/env python3
"""v3.6 Pre-Registration PDF generator. Reads only: the published v3.5 per-seed file
(seeds 50-99), the v3.6 analytic expectation, the pre-freeze closure (G0) result, the
smoke log and the logic-test output. No v3.6 quantity on a registered seed is read."""
import os, io, json, csv, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

_DIR = os.path.dirname(os.path.abspath(__file__))
DOI = '10.5281/zenodo.24958008'
V35_POST = '10.5281/zenodo.24917540'
V35_PRE = '10.5281/zenodo.24857386'
V34_POST = '10.5281/zenodo.24827079'
V34_PRE = '10.5281/zenodo.24772514'
DATE = '2026-12-08'

# ── inputs ──
P35 = {}
with open(os.path.join(_DIR, 'v35_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        P35.setdefault((r['arm'], int(r['x'])), []).append(r)


def p35(arm, x, what, e=None):
    rs = P35[(arm, x)]
    if what == 'rho':
        v = [float(r[f'ul2s_{e}']) / float(r['ul_full']) for r in rs]
    elif what == 'pos2s':
        v = [float(r['ul_pos']) / float(r[f'ul2s_{e}']) for r in rs]
    else:
        v = [float(r[f'{what}_{e}']) for r in rs]
    return float(np.mean(v))


AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v36.json')))
AN35 = json.load(open(os.path.join(_DIR, 'analytic_expectations_v35.json')))
CLO = json.load(open(os.path.join(_DIR, 'v36_prefreeze_closure.json')))
SMOKE = open(os.path.join(_DIR, 'smoke_run.log')).read()
LT = re.search(r'(\d+)/(\d+) logic tests passed', open(os.path.join(_DIR, 'logic_tests_v36_output.txt')).read())

# ── styles ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sEq = ParagraphStyle('E', parent=sBody, alignment=TA_CENTER)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*"
ULf, UL2, ULp, rho, ell = "UL<sub>full</sub>", "UL<sub>2s</sub>", "UL<sub>pos</sub>", "ρ", "ℓ"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


# ── published v3.5 numbers used below ──
R99, R95, R90 = p35('M', 0, 'rho', '0.99'), p35('M', 0, 'rho', '0.95'), p35('M', 0, 'rho', '0.90')
F99, F95, F90 = p35('M', 0, 'ffit', '0.99'), p35('M', 0, 'ffit', '0.95'), p35('M', 0, 'ffit', '0.90')
A0 = AN['0']
lin98 = 1 + (R95 - 1) * (0.02 - 0.01) / 0.04 + (R99 - 1) * (0.05 - 0.02) / 0.04
lin97 = 1 + (R95 - 1) * (0.03 - 0.01) / 0.04 + (R99 - 1) * (0.05 - 0.03) / 0.04
sc99, sc95 = F99 / AN35['0']['q_f_fit_0.99'], F95 / AN35['0']['q_f_fit_0.95']


def fig():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), dpi=200)
    e = [0.99, 0.98, 0.97, 0.95, 0.90]
    a = ax[0]
    a.plot([1 - x for x in e], [A0[str(x)]['f_fit'] for x in e], ':', marker='o', mfc='none', color='#1f6fb4', lw=1.1,
           label='analytic (frozen formula, no toy)')
    a.plot([0.01, 0.05, 0.10], [F99, F95, F90], '-', marker='s', color='#d0611a', lw=1.5, label='published v3.5 (seeds 50–99)')
    for x, lim, lab in ((0.02, 0.50, 'C2'), (0.03, 0.30, 'C4')):
        a.plot([x], [lim], marker='v', color='#2a9d5c', ms=6)
        a.annotate(f'{lab} margin', (x, lim), textcoords='offset points', xytext=(6, 2), fontsize=6, color='#2a9d5c')
    a.set_yscale('log'); a.set_ylim(5e-4, 1.5)
    a.set_xlabel(r'stage-1 signal loss budget $1-\varepsilon^*$', fontsize=7.5)
    a.set_ylabel(r'$f_\mathrm{fit}$ (arm M, x = 0)', fontsize=7.5)
    a.set_title('(a) cost proxy', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.8, frameon=False, loc='lower left')
    a = ax[1]
    a.plot([0.01, 0.05, 0.10], [(R99 - 1) * 100, (R95 - 1) * 100, (R90 - 1) * 100], '-', marker='s', color='#d0611a',
           lw=1.5, label='published v3.5 (seeds 50–99)')
    for x, lim, lab in ((0.02, 0.5, 'C1'), (0.03, 1.0, 'C3')):
        a.plot([x], [lim], marker='v', color='#2a9d5c', ms=6)
        a.annotate(f'{lab} margin', (x, lim), textcoords='offset points', xytext=(6, 2), fontsize=6, color='#2a9d5c')
    a.axhline(1.0, color='#888888', lw=0.7, ls='--')
    a.set_xlabel(r'stage-1 signal loss budget $1-\varepsilon^*$', fontsize=7.5)
    a.set_ylabel(r'$(\mathrm{UL}_\mathrm{2s}/\mathrm{UL}_\mathrm{full}-1)\times100\,\%$', fontsize=7.5)
    a.set_title('(b) sensitivity cost', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.8, frameon=False, loc='upper left')
    fig.tight_layout()
    b = io.BytesIO(); fig.savefig(b, format='png'); plt.close(fig); b.seek(0)
    return b


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.6_Pre-Registration_Two-Stage-Loss-Budget-Scan-and-'
                   f'Location-of-the-Removed-Signal_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.6 Pre-Registration', author='W. S. Paik')
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.6 — Pre-Registration", sTitle))
S.append(P("Loss-Budget Scan of the Two-Stage Discriminator and Location of the Signal Removed by Stage 1", sSubMain))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {DOI}"
           f"&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Predecessor: v3.5 post-registration, DOI {V35_POST}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY)); S.append(Spacer(1, 4*mm))

# 1
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v3.5 (post-registration DOI {V35_POST}) tested a two-stage scheme: a cheap position-based pre-selection "
    f"{lp} ≥ t<sub>1</sub> that keeps a fraction {epss} of the signal, followed by the full material tag λ on the "
    f"survivors. Its verdict was NOT SUPPORTED: at {epss} = 0.95 only {F95 * 100:.1f}% of the conversion candidates "
    f"still needed the full fit, but the toy upper-limit (UL) proxy rose by {(R95 - 1) * 100:.2f}%, above the "
    f"registered 1% tolerance; at {epss} = 0.99 the cost was about {(R99 - 1) * 100:.3f}% while {F99 * 100:.0f}% "
    f"of the candidates still needed the fit. The trade between the two budgets was not measured, and the "
    f"location of the signal that stage 1 removes but the full tag would keep was not recorded."))
S.append(P(
    f"v3.6 measures both on 50 new seeds (i = 100–149), with the v3.5 code path unchanged: (i) the two-stage "
    f"scheme at {epss} = 0.98 and 0.97, alongside the v3.5 budgets 0.99, 0.95 and 0.90; (ii) the <b>lost signal</b>, "
    f"i.e. signal selected by the full-tag optimum whose {lp} lies below t<sub>1</sub>, and the share of it whose "
    f"true vertex lies inside a material band. Three gates, four Core, five Secondary and two Diagnostic predictions "
    f"are fixed below."))
S.append(P(
    f"<b>No pilot.</b> The registered seeds 100–149 have not been run. The only pre-freeze execution of the full v3.6 "
    f"code path was a smoke test on the unregistered seed i = 0, which printed PASS/FAIL only; its values were not "
    f"read and were not used for any prediction or margin. The predictions rest on the published v3.5 per-seed results (seeds 50–99) and "
    f"on an analytic calculation with the frozen tag formula that generates no toy sample. Before freezing, gate G0 "
    f"was run on seeds 50–99 and reproduced the {CLO['g0']['n_rows']} published v3.5 rows exactly, computing only "
    f"published quantities.", sBox))

# 2
S.append(P("2. Motivation", sH1))
rows = []
for x in (0, 200, 400):
    rows.append([P(str(x), sTD)] + [P(f"{p35('M', x, 'ffit', e):.3f}", sTD) for e in ('0.99', '0.95', '0.90')] +
                [P(f"{(p35('M', x, 'rho', e) - 1) * 100:.3f}" if e == '0.99' else f"{(p35('M', x, 'rho', e) - 1) * 100:.2f}", sTD)
                 for e in ('0.99', '0.95', '0.90')])
S.append(table(H(["x", f"{ffit} 0.99", f"{ffit} 0.95", f"{ffit} 0.90", "cost % 0.99", "cost % 0.95", "cost % 0.90"]),
               rows, [14*mm, 24*mm, 24*mm, 24*mm, 25*mm, 25*mm, 24*mm]))
S.append(P(f"Table 1. Published v3.5 values, arm M, means over seeds 50–99 (computed from v35_prereg_per_seed.csv, "
           f"included unchanged). Cost % = ({UL2}/{ULf} − 1) × 100 at the stated {epss}.", sCap))
S.append(P(
    f"Between {epss} = 0.99 and 0.95 the cost proxy falls by a factor of about {F99 / F95:.0f} while the sensitivity "
    f"cost rises from almost nothing to {(R95 - 1) * 100:.2f}%. Whether a budget in between keeps most of the saving "
    f"at a cost well under 1% decides whether the economic argument of v3.1 §7.12 survives the v3.5 refutation in "
    f"a narrower form. The v3.5 post-registration also corrected its own rationale: at least about 1.3% of the "
    f"full-tag signal lies below the stage-1 threshold at {epss} = 0.95, and whether that signal lies inside the "
    f"material bands was not recorded. v3.6 records it."))

# 3
S.append(P("3. Experimental Design", sH1))
S.append(P("3.1 Configuration", sH2))
cfg = [
    ["Registered seeds", "i = 100–149 (new; data seeds 100i+5, 100i+11, pile-up 100i+77, 100i+78; not used in v3.0–v3.5)"],
    ["Arms, overlay", "T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.2 overlay unchanged"],
    ["Grid, trimming, UL proxy", "v3.4 threshold grid (96 values, max 100); 1% trimming; max(3, 2√B)/S over the registered mass windows"],
    ["Stage-1 budgets", f"{epss} ∈ {{0.99, 0.98, 0.97, 0.95, 0.90}}; integer rule ⌈{epss}·n⌉ as in v3.5"],
    ["Code path", "run_v35_prereg.py imported unchanged (tag arrays, scans, stage-1 rule); new code in run_v36_prereg.py"],
    ["Frozen modules", "endcap_sim.py, mtag_v24.py, mtag_v22.py (MD5-verified, unchanged since v3.0)"],
]
S.append(table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [40*mm, 130*mm]))
S.append(P("3.2 Two-Stage Scheme (unchanged from v3.5)", sH2))
S.append(P(
    f"{epss} is the target fraction of base signal kept by stage 1; the stage-1 <b>loss budget</b> is 1 − {epss}, so "
    f"{epss} = 0.98 and 0.97 are budgets of 2% and 3%. Stage 1 keeps {lp} ≥ t<sub>1</sub>({epss}), where t<sub>1</sub> is the largest base-signal {lp} value such that "
    f"at least ⌈{epss}·n⌉ of the n base signal vertices pass. Stage 2 applies the full-tag scan to the stage-1 "
    f"survivors of the trimmed sample. {ffit} is the fraction of base conversions with {lp} ≥ t<sub>1</sub>, a toy "
    f"proxy for the number of full vertex fits, not a CPU time. The sensitivity cost is "
    f"{rho}({epss}) = {UL2}({epss}) / {ULf}."))
S.append(P("3.3 Lost Signal and Its Location (new)", sH2))
S.append(P(
    f"The 1% trimming acts on the conversion (background) sample only, as in v3.2–v3.5; the signal sample is not "
    f"trimmed. Let K be the base signal selected by the full-tag optimum of the scan against the trimmed background: "
    f"the first minimising mass window at the selected threshold t<sub>full</sub>, with λ ≥ t<sub>full</sub>. The scan that identifies K repeats the published table "
    f"scan and must return the same limit and threshold (gate G1). The <b>lost signal</b> at {epss} is "
    f"K ∩ {{{lp} &lt; t<sub>1</sub>({epss})}}, and its weighted fraction of K is {ell}({epss}). A signal vertex is "
    f"<b>in-band</b> when its true z lies within Z<sub>d</sub> ± HW<sub>d</sub> of one of the 17 material bands of "
    f"mtag_v24. The in-band share of lost signal is pooled over seeds (sum of in-band lost weight over sum of lost "
    f"weight), so that seeds with no lost signal do not produce undefined ratios. The in-band share of all signal "
    f"removed by stage 1 is recorded alongside."))
S.append(P(
    f"Stage 2 scans the stage-1 survivors of the same trimmed background (the trimming mask of the full-tag scan, "
    f"restricted to {lp} ≥ t<sub>1</sub>). Applying the full-tag threshold and window to the stage-1 survivors is "
    f"therefore a feasible point of the two-stage scan with the same weights and a background no larger, so "
    f"{UL2}({epss}) ≤ {ULf} / (1 − {ell}({epss})) holds for every row with {ell} &lt; 1. G1 checks it on those rows; "
    f"when {ell} = 1 the bound is uninformative and is not checked.", sBody))
S.append(P("3.4 Gates", sH2))
gates = [
    ["G0", "Reproduction", f"On seeds 50–99, the published v3.5 rows (full tag, {lp}, two-stage at {epss} = 0.99, 0.95, 0.90): "
     "relative 1e-9, thresholds identical. Only published quantities are computed on these seeds."],
    ["G1", "Structure", f"Seeds 100–149: ε<sub>1</sub> ≥ {epss}; {ffit} non-increasing as {epss} falls; window-tracking scan "
     f"equal to the published scan (relative 1e-12, same threshold); 0 ≤ {ell} ≤ 1; {UL2} ≤ {ULf}/(1 − {ell}) (relative 1e-9) on rows with {ell} &lt; 1."],
    ["G2", "Ceiling", f"For every arm, x and {epss}: at most 5% of seeds (≤ 2 of 50) with the two-stage optimum at λ = 100 and B &gt; 0."],
]
S.append(table(H(["ID", "Gate", "Criterion"]), [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [12*mm, 24*mm, 134*mm]))
S.append(P("3.5 Descriptive Quantities (No Prediction)", sH2))
S.append(P(
    f"For every arm, x and {epss}: {ffit}, {rho}, {ULp}/{UL2}, {ell}, t<sub>1</sub>, ε<sub>1</sub>, the in-band share of "
    f"lost and of removed signal, and the cost-only break-even ratio 1 − {ffit}: the two-stage scheme needs less "
    f"computation than the full tag alone whenever c<sub>pos</sub>/c<sub>fit</sub> &lt; 1 − {ffit}, with c<sub>pos</sub> "
    f"and c<sub>fit</sub> the per-candidate costs of the pre-selection and of the full fit. No cost ratio is assumed; "
    f"a cost model that combines cost and sensitivity is left to a later study."))

# 4
S.append(P("4. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("4.1 Analytic Expectation", sH2))
S.append(P(
    "analytic_expectations_v36.py reuses the published v3.5 analytic calculation (idealised flat signal and "
    "band-distributed conversions, frozen tag formula, numerical integration, no toy sample) and adds the "
    "budgets 0.98 and 0.97 and the in-band share of the removed signal. It does not model the full tag, so it "
    "says nothing directly about the lost signal."))
rows = []
for x in ('0', '200', '400'):
    for e in ('0.99', '0.98', '0.97', '0.95', '0.9'):
        a = AN[x][e]
        rows.append([P(x, sTD), P(e if e != '0.9' else '0.90', sTD), P(f"{a['t1']:+.2f}", sTD), P(f"{a['f_fit']:.3f}", sTD),
                     P(f"{a['inband_share_removed']:.2f}", sTD)])
S.append(table(H(["x", epss, "t<sub>1</sub>", f"{ffit}", "in-band share of removed signal"]), rows,
               [16*mm, 16*mm, 22*mm, 22*mm, 60*mm]))
S.append(P(f"Table 2. Analytic expectation (analytic_expectations_v36.json). In this model {AN['0']['signal_in_band_fraction'] * 100:.1f}% "
           f"of the signal lies inside a band.", sCap))
S.append(P(
    f"The analytic {ffit} overstated the toy in v3.5 by a factor {1 / sc99:.2f} at {epss} = 0.99 and {1 / sc95:.2f} at "
    f"0.95 (published values {F99:.3f} and {F95:.3f} against {AN35['0']['q_f_fit_0.99']:.3f} and "
    f"{AN35['0']['q_f_fit_0.95']:.3f}). Scaling the analytic values at 0.98 and 0.97 by those factors gives "
    f"{A0['0.98']['f_fit'] * sc95:.2f}–{A0['0.98']['f_fit'] * sc99:.2f} and {A0['0.97']['f_fit'] * sc95:.2f}–"
    f"{A0['0.97']['f_fit'] * sc99:.2f}."))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 3.1 / 7.2))
S.append(P("Figure 1. (a) Cost proxy and (b) sensitivity cost against the stage-1 loss budget, arm M, x = 0: "
           "published v3.5 values (squares), analytic expectation (open circles) and the Core margins at "
           "ε* = 0.98 and 0.97 (triangles). No v3.6 value is shown; no registered seed has been run.", sCap))
S.append(P("4.2 Other Pre-Freeze Runs", sH2))
smoke_ok = 'PASS' in SMOKE
for t in [
    f"• <b>G0 (closure mode, seeds 50–99):</b> {CLO['g0']['n_rows']} rows, {CLO['g0']['n_mismatches']} mismatches, maximum "
    f"relative deviation {CLO['g0']['max_rel_deviation']:g}. Only published v3.5 quantities were computed; seeds 100–149 "
    f"were not touched.",
    f"• <b>Smoke test (pre-freeze seed i = 0, not registered):</b> {'PASS' if smoke_ok else 'FAIL'}. It runs the full v3.6 "
    f"code path, so the new quantities are computed internally for seed 0, but only PASS/FAIL is printed; no value is "
    f"written, read or used for any prediction or margin.",
    f"• <b>Decision-logic tests:</b> {LT.group(1)}/{LT.group(2)} passed (synthetic inputs and the published v3.5 CSV), "
    f"including equality of the window-tracking scan with the published scan, the bound of Section 3.3, ties on "
    f"every margin and the verdict map.",
    "• <b>Data at freeze:</b> seeds 100–149 have not been run; no output exists for them.",
]:
    S.append(P(t, sBullet))

# 5
S.append(P("5. Hypothesis and Predictions", sH1))
S.append(P(
    f"<b>Hypothesis.</b> In this toy, the tested intermediate budgets ({epss} = 0.98 and 0.97, i.e. 2% and 3% signal "
    f"loss in stage 1) keep the sensitivity cost below 0.5% and 1% respectively while sending fewer than half and "
    f"fewer than 30% of the conversion candidates to the full fit.", sGreen))
PR = [
    ["C1", "Core", f"{rho}(0.98) &lt; 1.005", "M, x = 0"],
    ["C2", "Core", f"{ffit}(0.98) &lt; 0.50", "M, x = 0"],
    ["C3", "Core", f"{rho}(0.97) &lt; 1.01", "M, x = 0"],
    ["C4", "Core", f"{ffit}(0.97) &lt; 0.30", "M, x = 0"],
    ["S1", "Secondary", f"{rho}(0.95) &gt; 1.01 (the v3.5 C3 refutation replicates)", "M, x = 0"],
    ["S2", "Secondary", f"{ffit}(0.95) &lt; 0.25 (the v3.5 C2 result replicates)", "M, x = 0"],
    ["S3", "Secondary", f"{rho}(0.98) &lt; {rho}(0.97) &lt; {rho}(0.95)", "M, x = 0"],
    ["S4", "Secondary", "pooled in-band share of lost signal &gt; 0.5 at ε* = 0.95", "M, x = 0"],
    ["S5", "Secondary", "pooled in-band share of lost signal &gt; 0.5 at ε* = 0.97", "M, x = 0"],
    ["D1", "Diagnostic", f"{rho}(0.95, x = 400) &lt; {rho}(0.95, x = 0)", "M"],
    ["D2", "Diagnostic", f"{rho}(0.99) &lt; 1.001", "M, x = 0"],
]
S.append(table(H(["ID", "Tier", "Criterion (means over seeds 100–149 unless stated)", "Arm, x"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTD)] for a, b, c, d in PR], [12*mm, 22*mm, 110*mm, 26*mm]))
S.append(P(f"{rho} = {UL2}/{ULf}, {ffit} as in Section 3.2; S4 and S5 use the pooled share of Section 3.3.", sCap))
S.append(P("5.1 Rationale and Margins", sH2))
for t in [
    f"<b>C2, C4.</b> The scaled analytic values (Section 4.1) are {A0['0.98']['f_fit'] * sc95:.2f}–{A0['0.98']['f_fit'] * sc99:.2f} "
    f"at 0.98 and {A0['0.97']['f_fit'] * sc95:.2f}–{A0['0.97']['f_fit'] * sc99:.2f} at 0.97; the unscaled analytic values "
    f"{A0['0.98']['f_fit']:.2f} and {A0['0.97']['f_fit']:.2f} overstated the toy at both published budgets. The margins "
    f"0.50 and 0.30 lie above the scaled ranges and near the unscaled values.",
    f"<b>C1, C3.</b> Linear interpolation of the published cost in the removed fraction 1 − {epss} gives "
    f"{(lin98 - 1) * 100:.2f}% at 0.98 and {(lin97 - 1) * 100:.2f}% at 0.97, interpolating linearly between the published "
    f"values {(R99 - 1) * 100:.3f}% (0.99) and {(R95 - 1) * 100:.2f}% (0.95). The margins 0.5% and 1% are these values "
    f"rounded up.",
    f"<b>S1, S2, D2.</b> Replication of the published v3.5 values ({(R95 - 1) * 100:.2f}%, {F95:.3f}, "
    f"{(R99 - 1) * 100:.3f}%) on independent seeds; the seed-to-seed spread in v3.5 was small (all 50 seeds above 1.01 "
    f"at 0.95).",
    f"<b>S3.</b> More signal removed should cost more. The order is not guaranteed by construction, because stage 2 "
    f"re-optimises the cut and the mass window at each budget.",
    f"<b>S4, S5.</b> These test the in-band share of the lost signal at {epss} = 0.95 and 0.97; the amount of "
    f"lost signal that the full tag would have kept is reported separately as {ell}. In the analytic model {A0['0.95']['inband_share_removed']:.0%} (0.95) and "
    f"{A0['0.97']['inband_share_removed']:.0%} (0.97) of the removed signal lies inside a band. The lost signal is the "
    f"part of it that the full tag keeps, and a vertex just outside a band carries a larger longitudinal fit term than "
    f"one inside, so the full tag may keep out-of-band signal preferentially; the margin 0.5 allows for that. These "
    f"are hypotheses about location, the least certain predictions, and enter no verdict.",
    f"<b>D1.</b> The v3.5 trend (cost {(R95 - 1) * 100:.2f}% at x = 0, {(p35('M', 400, 'rho', '0.95') - 1) * 100:.2f}% at "
    f"x = 400) on new seeds.",
]:
    S.append(P(t, sBody))
S.append(P("5.2 Interpretation Map", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", "In this toy the sensitivity cost is below 0.5% at ε* = 0.98 and below 1% at ε* = 0.97, and "
     "both full-fit fractions meet their margins (below 0.50 and 0.30): the economic argument survives in a narrower form."],
    ["C1 ✗ and C3 ✗", "NOT SUPPORTED", "Both tested intermediate budgets (ε* = 0.98 and 0.97) meet or exceed their sensitivity-cost "
     "margins in this toy. Budgets not tested are not covered."],
    ["otherwise", "PARTIAL", "One budget meets its cost margin, or the cost margins hold but the cost proxy does not fall as "
     "far as predicted (C2 or C4 ✗)."],
]
S.append(table(H(["Core outcome", "Verdict", "Reading"]), [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
               [32*mm, 30*mm, 108*mm]))
S.append(P("5.3 Decision Rules", sH2))
for t in [
    "• <b>Order.</b> G0 on seeds 50–99, then one pass over seeds 100–149; G1 and G2 are evaluated before any prediction.",
    "• <b>Gate failures.</b> G0 or G1 fails: every prediction NOT EVALUATED, run reported as a code failure. G2 fails: every "
    "prediction NOT EVALUABLE, verdict INDETERMINATE (ceiling); all values are still reported.",
    "• <b>Thresholds.</b> Means are rounded to 10 decimals; a value equal to a margin counts as REFUTED. S3 needs strict order.",
    "• <b>Non-finite values</b> give NOT EVALUABLE. A pooled share with no lost signal at all is NOT EVALUABLE.",
    "• <b>Overall verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; "
    "SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C1 and C3 are both refuted; PARTIAL otherwise.",
    "• <b>Reporting.</b> All budgets, arms and x are reported, including values no prediction uses.",
]:
    S.append(P(t, sBullet))

# 6
S.append(P("6. Interpretive Limits", sH1))
for t in [
    f"• {ffit} is a toy proxy for the number of full fits; it is not a CPU time, a trigger rate or a memory cost. The "
    f"break-even ratio 1 − {ffit} is a cost-only statement and ignores the sensitivity cost.",
    "• The UL proxy is not an analysis sensitivity; the overlay is the uncalibrated v3.2 overlay without fake vertices, "
    "and x is a toy label.",
    "• In-band is defined by the true vertex position and the toy band geometry; a real detector's material map differs.",
    "• Nothing here is calibrated to LHCb or any other detector.",
]:
    S.append(P(t, sBullet))

# 7
S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    "run_v36_prereg.py (registered runner: --closure, --smoke, full run), logic_tests_v36.py and output, "
    "analytic_expectations_v36.py with its JSON and output, v36_prefreeze_closure.json, closure_run.log, smoke_run.log, "
    "generate_v36_prereg.py; unchanged and MD5-verified: run_v35_prereg.py, v35_prereg_per_seed.csv, "
    "analytic_expectations_v35.py/.json, run_v34_prereg.py, run_v33_prereg.py, fitterm_v33.py, run_v32_prereg.py, "
    "pileup_v32.py, v34_prereg_per_seed.csv, v32_prereg_per_seed.csv, and frozen/ (endcap_sim.py, mtag_v24.py, "
    "mtag_v22.py). The registered run writes v36_prereg_results.json, v36_prereg_per_seed.csv and "
    "v36_prereg_prediction_scorecard.csv."))

# 8
S.append(P("8. Future Directions", sH1))
S.append(P("8.1 Planned v4.0 Study Using the Run 3 LHCb VELO Upgrade I", sH2))
S.append(P("This subsection records the plan for the next study. The decision criteria, margins and validation "
           "procedure of v4.0 will be fixed in its own pre-registration, not here.", sBox))
for t in [
    "• <b>Detector baseline and sources.</b> v4.0 will use a simplified geometry based on the Run 3 LHCb VELO "
    "Upgrade I (hybrid pixel modules and the RF foil, in the configuration operated after the foil replacement that "
    "followed the 2023 vacuum incident). The module layout and RF-foil geometry are taken from the Upgrade I detector "
    "paper [V1]; the operation paper [V2] (Section 3.2 and Fig. 6, including the tomography of the replaced RF foil) is used to cross-check the shape. The Run 1–2 strip-VELO material map "
    "[V3] is cited for its method of locating material with secondary interactions, not as the v4.0 geometry. Every "
    "dimension taken from a public source and every modelling assumption will be listed with its source.",
    "• <b>First test: the effect of the geometry.</b> The one-dimensional z bands of v3.6 are replaced by a simplified "
    "three-dimensional material model containing the pixel modules and the RF foil. On the same toy samples the full "
    "tag alone is compared with the position-based stage 1 followed by the full tag. Signal that the full tag keeps "
    "but stage 1 removes is counted per material component, and its true and reconstructed vertex distributions are "
    "shown separately. Every selection score used is computed from reconstructable (measured) quantities.",
    "• <b>What carries over from v3.6 and what is new.</b> The v3.6 budgets ε* = 0.98 and 0.97 are carried as "
    "candidates for comparison; which condition becomes the primary test, and its pass criteria, are fixed in the "
    "v4.0 pre-registration after the v3.6 post-registration. In v4.0 the sample that sets the stage-1 threshold is "
    "separated from the sample on which performance is evaluated. The full tag alone is included in every comparison "
    "as the reference, whatever the v3.6 verdict on the intermediate budgets.",
    "• <b>Performance and cost reported together.</b> For each condition: signal efficiency, photon-conversion "
    "background pass rate, fraction of candidates sent to the full fit, and the change in the toy UL proxy. If run "
    "times can be compared, the reconstruction time needed for the stage-1 score is included; if only call counts are "
    "measured, that is what is reported. The sensitivity of the conclusions to the assumed material budget of the "
    "modules and the RF foil, and to the assumed vertex resolution, is checked.",
    "• <b>Upgrade II and dimuons later.</b> The public Upgrade II material scenarios [E12] (modules 0.8% X<sub>0</sub> "
    "with an RF foil of 75 μm or less; a Low scenario of 1.6% X<sub>0</sub> with 150 μm) and timing targets [E12, E13] "
    "are design scenarios; if used, they enter only as an exploratory test of the material assumptions after the Run 3 "
    "baseline. A study of the Upgrade II geometry with timing is planned once its design documents are available (the "
    "VELO Upgrade II TDR is expected in the first quarter of 2027 [E14]). The dimuon control channel "
    "(m ≥ 2m<sub>μ</sub>, with a strongly reduced photon-conversion background) follows the electron baseline.",
]:
    S.append(P(t, sBullet))
S.append(P("8.2 Material and Timing Programme (v4.x–v5.0)", sH2))
S.append(P("Plan only, carried forward from the timing-aware pile-up direction of v3.3–v3.4 and the FCC-ee scenario "
           "of v3.1 §7.9; each step needs its own pre-registration. For thin material the photon-conversion "
           "probability is approximately proportional to the X/X<sub>0</sub> traversed, so the material budget is the natural axis along which the two-stage trade "
           "(f<sub>fit</sub>, sensitivity cost, lost signal) should be followed.", sBox))
for t in [
    "• <b>Material axis.</b> Repeat the v3.6 quantities along a sequence of published material budgets: the Run 3 "
    "VELO Upgrade I baseline [V1, V2]; the LHCb Upgrade II scenarios (0.8% X<sub>0</sub> per module with an RF foil "
    "of 75 μm or less, and the Low scenario of 1.6% X<sub>0</sub> with 150 μm) [E12]; and an FCC-ee-like ultra-light "
    "vertex detector, with a requirement of at most 0.3% X<sub>0</sub> per layer, about 0.25% X<sub>0</sub> for the "
    "first IDEA barrel layer at 13.7 mm, about 2% X<sub>0</sub> for the full IDEA vertex detector, about 0.7% "
    "X<sub>0</sub> for the AlBeMet beam pipe, and 0.075% X<sub>0</sub> per layer for curved wafer-scale MAPS [F3, F4]. "
    "These numbers describe different components and are not directly comparable across experiments; within "
    "the FCC-ee design the comparable step is about 0.25% to 0.075% X<sub>0</sub> per layer (a factor of about 3.3), "
    "while the full vertex detector and the beam pipe are kept as separate items. The effect of material is tested "
    "by varying the X/X<sub>0</sub> traversed by a photon along its path at fixed geometry and incidence angle; the "
    "prediction to be registered is how f<sub>fit</sub>, the sensitivity cost and the in-band share of lost signal "
    "change under that variation.",
    "• <b>Timing axis, hadron collider.</b> At LHCb Upgrade II the role of timing is pile-up suppression: hit "
    "time-resolution target 50 ps and track time-stamp target about 20 ps [E12, E13, E14]; both are design goals. In the toy the overlay strength x acts on both the position "
    "smearing and the fit-term noise; the pile-up reduction from timing is approximated by an exploratory scan of "
    "an effective x, and converting a time resolution in ps to x requires a separate calibration. The study "
    "requires the Upgrade II design documents (TDR expected in the first quarter of 2027 [E14]).",
    "• <b>Timing axis, FCC-ee.</b> In the cited Z-pole operating scenario the bunch spacing is 20 ns, and an "
    "integration time of about 1 μs or less has been proposed so that several Z events do not fall in one "
    "integration window; sensor occupancy from beam-induced background is treated separately [F4]. Timing therefore "
    "enters mainly as time-of-flight. A simulation study of heavy neutral leptons with tens-of-GeV masses assumed a "
    "timing layer at a radius of about 2 m and a track TOF resolution of 30 ps (with 10–50 ps variations), "
    "reconstructed the decay-vertex time and estimated the mass [F5]. A v5.0 study would test separately whether "
    "the reconstructed time residual of ALP → e<super>+</super>e<super>−</super> candidates helps to discriminate "
    "against photon conversions; it is not a v4.0 item.",
    "• <b>Context.</b> The 2026 update of the European Strategy, adopted by the CERN Council on 22 May 2026, names "
    "FCC-ee as the preferred option for the next flagship collider at CERN; a decision on the project itself is "
    "targeted for 2028 [F6]; the FCC Feasibility Study Report describes "
    "the physics, detector concepts and accelerator [F1, F2]. None of this calibrates the toy; it fixes which "
    "material and timing values are worth scanning.",
]:
    S.append(P(t, sBullet))
S.append(P("8.3 Other Directions", sH2))
for t in [
    "• <b>Cost model.</b> A figure of merit combining a stated cost ratio c<sub>pos</sub>/c<sub>fit</sub> with the UL proxy, "
    "to be defined with the detector-level study rather than in the toy.",
    "• <b>Stage-1 criterion that spares the lost signal.</b> If S4/S5 identify where the lost signal lies, a measured-"
    "quantity stage-1 criterion that spares it can be designed and pre-registered separately.",
    f"• The directions carried in the v3.5 and v3.4 post-registrations (DOI {V35_POST}, {V34_POST}) stand.",
]:
    S.append(P(t, sBullet))

# 9
S.append(P("9. DOI Chain", sH1))
chain = [("<b>v3.6 prereg</b>", DOI, "Loss-Budget Scan of the Two-Stage Discriminator and Location of the Removed Signal (this document)"),
         ("v3.5 post-reg", V35_POST, "Combined and Two-Stage Discriminators with the Measured Fit Term — results (NOT SUPPORTED)"),
         ("v3.5 prereg", V35_PRE, "Combined and Two-Stage Discriminators with the Measured Fit Term"),
         ("v3.4 post-reg", V34_POST, "Measured-Quantity Fit Term on an Extended Threshold Grid — results (SUPPORTED)"),
         ("v3.4 prereg", V34_PRE, "Measured-Quantity Fit Term on an Extended Threshold Grid")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))
S.append(P("Earlier versions are listed in the DOI chains of the v3.1 and v3.4 records.", sCap))

# 10
REFS = ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
        "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
        "[E5] NumPy, numpy.org. [E6] ReportLab, reportlab.com. [E7] SciPy, scipy.org.",
        "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 (2025), "
        "https://doi.org/10.17181/CERN.2RXP.HDK0.",
        "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, arXiv:2504.03088 [hep-ex] (2025), "
        "https://arxiv.org/abs/2504.03088.",
        "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, LHCb-PROC-2026-002, "
        "arXiv:2611.35278 [hep-ex] (2026), https://arxiv.org/abs/2611.35278.",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515 [hep-ex], "
        "https://arxiv.org/abs/2305.10515.",
        "[V2] D. Friday, on behalf of LHCb, The LHCb VELO detector: Design, operation and first results, "
        "Nucl. Instrum. Meth. A 1070 (2025) 170028, https://doi.org/10.1016/j.nima.2024.170028.",
        "[V3] M. Alexander et al., Mapping the material in the LHCb vertex locator using secondary hadronic "
        "interactions, JINST 13 (2018) P06008, arXiv:1803.07466 [physics.ins-det], https://arxiv.org/abs/1803.07466 "
        "(Run 1–2 silicon-strip VELO; cited for the method).",
        "[F1] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 1: Physics, Experiments, "
        "Detectors, arXiv:2505.00272 (2025), https://arxiv.org/abs/2505.00272.",
        "[F2] FCC Collaboration, Future Circular Collider Feasibility Study Report, Volume 2: Accelerators, Technical "
        "Infrastructure and Safety, arXiv:2505.00274 (2025), https://arxiv.org/abs/2505.00274.",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, "
        "arXiv:2506.02675 (2025), https://arxiv.org/abs/2506.02675.",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025), "
        "https://arxiv.org/abs/2502.04071.",
        "[F5] R. Aleksan, E. Perez, G. Polesello, N. Valle, Timing-based mass measurement of exotic long-lived "
        "particles at the FCC-ee, arXiv:2406.05102 (2024), https://arxiv.org/abs/2406.05102.",
        "[F6] CERN Council, Resolution on the 2026 update of the European Strategy for Particle Physics (22 May 2026), "
        "https://council.web.cern.ch/sites/default/files/c-e-3997-Council%20Resolution%20on%20the%202026%20update%20of%20the%20European%20Strategy%20for%20Particle%20Physics.pdf; "
        "European Strategy Group, CERN-ESU-2025-002 (Dec. 2025), https://cds.cern.ch/record/2950671; CERN Courier, CERN Council updates the European Strategy (2026), "
        "https://cerncourier.com/a/cern-council-updates-the-european-strategy/.",
        "[F7] The IDEA detector concept for FCC-ee, arXiv:2502.21223 (2025), https://arxiv.org/abs/2502.21223; "
        "CLD – a detector concept for the FCC-ee, arXiv:1911.12230 (2019), https://arxiv.org/abs/1911.12230.",
        f"[I1] W. S. Paik, v3.5 post-registration, DOI: {V35_POST}.",
        f"[I2] W. S. Paik, v3.5 pre-registration, DOI: {V35_PRE}.",
        f"[I3] W. S. Paik, v3.4 post-registration, DOI: {V34_POST}."]
S.append(KeepTogether([P("10. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration DOI {DOI}.", sFoot))
doc.build(S)
print(OUT)
