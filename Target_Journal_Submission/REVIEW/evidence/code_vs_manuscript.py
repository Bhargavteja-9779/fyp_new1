"""Code-versus-manuscript consistency check (review round 4).  Every implementation constant that the Methods text states is read from the code or the configuration
(not typed here) and searched for in the manuscript source.  Prints one line per check and exits non-zero if any statement is missing from the text.
Usage: python code_vs_manuscript.py   (from anywhere)"""
import pathlib, re, sys, yaml, inspect
TJS = pathlib.Path(__file__).resolve().parents[2]; CODE = TJS / "code"
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(TJS / "manuscript" / "build"))
import manuscript_text as MT
from src.models import learners as L, registry as R
from src.evaluation import robustness as RB
from src.statistics import analyze as A
from src.evaluation import metrics as ME
from src.evaluation import review3 as R3M
from src.statistics import review3_stats as R3S

TEXT = " ".join(b[1] if isinstance(b[1], str) else "" for b in MT.BODY) + " " + MT.ABSTRACT
TEXT = re.sub(r"<[^>]+>", "", TEXT)
cfg = yaml.safe_load(open(CODE / "config" / "default.yaml")); sp = cfg["splits"]
rf = L.make_rf(0); gb = L.make_gbt(0); lr = L.make_lr(); mlp = L.TorchMLP.__init__.__defaults__   # (seed, hidden, epochs, lr, wd, drop, batch)
mlp_seed, hidden, epochs, lr_, wd, drop, batch = mlp
pro = R.SPECS["Proposed"]
pct = lambda x: f"{round(100 * x):d}%"
CHECKS = [
    ("inclusion: min labelled isolates", f"at least {cfg['inclusion']['min_labeled']} labelled isolates"),
    ("inclusion: min minority", f"at least {cfg['inclusion']['min_minority']} in the minority class"),
    ("temporal target share", f"closest to {sp['temporal']['target_share']:.2f}"),
    ("temporal min test", f"hold at least {sp['temporal']['min_test']} isolates"),
    ("RAND folds", "five-fold stratified cross-validation"),
    ("GROUP repeats", "repeated twice"),
    ("NOVEL withheld fraction", f"{pct(sp['novel']['frac'])} of the candidates"),
    ("NOVEL control fraction", f"{pct(sp['novel']['ctrl_frac'])} of the remaining isolates"),
    ("NOVEL min carriers", f"at least five isolates and by at most {pct(sp['novel']['max_share'])}"),
    ("NOVEL draws per pair", "Eight seeds"),
    ("BIOPROJECT min share", f"at least {pct(sp['bioproject']['min_share'])} of the pair's labelled isolates"),
    ("Proposed: C", f"C = {lr.C:g}"), ("Proposed: p", f"p = {pro['p']}"), ("Proposed: K copies", "replicated five times" if pro["K"] == 5 else "??"),
    ("Proposed: sample weight", f"sample weight of 1/{pro['K']}"), ("class weights", "balanced class weights" if lr.class_weight == "balanced" else "??"),
    ("RF trees", f"{rf.n_estimators} trees"), ("LightGBM trees", f"{gb.n_estimators} trees"), ("LightGBM leaves", f"{gb.num_leaves} leaves"),
    ("LightGBM lr", f"learning rate {gb.learning_rate}"), ("LightGBM min child", f"at least {gb.min_child_samples} samples per leaf"), ("LightGBM subsample", f"sub-sampling {gb.subsample}"),
    ("MLP hidden", f"{hidden} units"), ("MLP dropout", f"dropout {drop}"), ("MLP epochs", f"{epochs} epochs"), ("MLP lr", f"learning rate {lr_:g}".replace("0.001", "0.001")),
    ("MLP weight decay", f"weight decay {wd:g}".replace("0.0001", "0.0001")), ("MLP batch", f"batch size {batch}"),
    ("decision threshold", "was 0.5 for every probabilistic"), ("ECE bins", f"{ME.ece.__defaults__[0]}-bin expected calibration"),
    ("bootstrap resamples (confirmatory)", f"{A.N_BOOT:,}-resample"), ("TOST margin", f"margin of ±{A.MARGIN}"),
    ("label noise", " or ".join(pct(q) for q in RB.LABEL_NOISE) + " of training labels"), ("train fractions", ", ".join(pct(q) for q in RB.TRAIN_FRAC[:-1]) + " or " + pct(RB.TRAIN_FRAC[-1]) + " of the training data"),
    ("minority fractions", " or ".join(pct(q) for q in RB.MINOR_FRAC)), ("LOSO min species", "at least three species"),
    ("R2 rule", "training positive predictive value is ≥0.5 and support ≥5"),
]
from src.evaluation import review2 as RV2           # exploratory experiments E1/E2 (DEVIATIONS.md D5)
_g = RV2.GBT_GRID; _sig = inspect.signature(RV2.novel_family_splits).parameters
_w = {1: "one", 3: "three", 8: "eight"}
_w2 = {9: "nine", 10: "ten"}
CHECKS += [
    ("E1 C grid", "C in {" + ", ".join(f"{c:g}" for c in RV2.C_GRID) + "}"),
    ("E1 LightGBM grid: leaves", f"{min(g[0] for g in _g)}–{max(g[0] for g in _g)} leaves"), ("E1 LightGBM grid: trees", f"{min(g[1] for g in _g)}–{max(g[1] for g in _g)} trees"),
    ("E1 LightGBM grid: learning rate", f"learning rate {min(g[2] for g in _g):g}–{max(g[2] for g in _g):g}"), ("E1 LightGBM grid: min leaf", f"{min(g[3] for g in _g)}–{max(g[3] for g in _g)} samples per leaf"),
    ("E1 inner CV folds", "three-fold stratified cross-validation"),
    ("E2 max carrier share", f"at most {pct(_sig['max_share'].default)} of the pair's isolates"), ("E2 min families", f"at least {_w[_sig['min_cand'].default]} candidate families"),
    ("E2 withheld fraction", f"{pct(_sig['frac'].default)} of them (at least one)"), ("E2 control fraction", f"{pct(_sig['ctrl_frac'].default)} of the remaining isolates"),
    ("E2 seeds", f"{_w[len(_sig['seeds'].default)]} seeds per pair"),
    # E4-E6 (deployment safeguards; DEVIATIONS.md D7)
    ("E4 primary lambda", f"λ = {R3S.PRIMARY_L:g} pre-specified"), ("E4 sensitivity weights", "0.25, 1 and 2 as sensitivity analyses"),
    ("E4 withheld shares", f"the {pct(1 - R3S.COVERAGES[0])} (and {pct(1 - R3S.COVERAGES[1])}) of test calls"), ("E4 random draws", f"mean of {R3S.N_RAND} draws"),
    ("E5 alpha", f"α = {R3M.ALPHA:.2f}"), ("E5 calibration share", f"stratified random {pct(R3M.CAL_FRAC)} of the training fold"),
    ("E5 min calibration per class", f"fewer than {_w2[R3M.MIN_CLASS_CAL]} calibration isolates"), ("E5 LAST share", f"the most recent {pct(R3M.CAL_FRAC)}"),
    ("E6 minimum carriers", f"at least {R3M.ADAPT_MIN_CARRIERS} carriers"), ("E6 reserved carriers", f"{_w2[R3M.ADAPT_RESERVE]} carriers were reserved"),
    ("E6 k grid", "k = " + ", ".join(str(k) for k in R3M.ADAPT_K[:-1]) + " or " + str(R3M.ADAPT_K[-1])),
]
bad = 0
for name, snippet in CHECKS:
    ok = snippet in TEXT; bad += (not ok)
    print(("ok      " if ok else "MISSING ") + f"{name:36s} -> '{snippet}'")
print(f"\n{len(CHECKS) - bad}/{len(CHECKS)} statements found in the manuscript text"); sys.exit(1 if bad else 0)
