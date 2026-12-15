"""Model registry: name -> spec, and a single fit/predict entry point used by every experiment."""
import time, warnings
import numpy as np, scipy.sparse as sp
from . import learners as L

SPECS = {
    "R1": dict(kind="rule1"), "R2": dict(kind="rule2"), "R1b": dict(kind="rule1b"),  # R1b: post-hoc, see DEVIATIONS.md D3.2
   
    "LR-A": dict(kind="lr", blocks="A"), "RF-A": dict(kind="rf", blocks="A"), "GBT-A": dict(kind="gbt", blocks="A"),
    "MLP-A": dict(kind="mlp", blocks="A"), "LR-H": dict(kind="lr", blocks="HK"), "GBT-MR": dict(kind="gbt", blocks="AHK"),
    "Proposed": dict(kind="masked_lr", blocks="AHK", p=0.3, K=5),
    # ablations (exploratory, pre-listed in PROTOCOL.md section 8)
    "LR-AH": dict(kind="lr", blocks="AH"), "LR-AK": dict(kind="lr", blocks="AK"), "LR-MR": dict(kind="lr", blocks="AHK"),
    "LR-Honly": dict(kind="lr", blocks="H"),
    "Proposed-p0.1": dict(kind="masked_lr", blocks="AHK", p=0.1, K=5), "Proposed-p0.5": dict(kind="masked_lr", blocks="AHK", p=0.5, K=5),
    "Proposed-p0.7": dict(kind="masked_lr", blocks="AHK", p=0.7, K=5),
    "Proposed-noH": dict(kind="masked_lr", blocks="AK", p=0.3, K=5), "Proposed-noK": dict(kind="masked_lr", blocks="AH", p=0.3, K=5),
    "Proposed-K1": dict(kind="masked_lr", blocks="AHK", p=0.3, K=1),
}
# regularisation-strength sensitivity (exploratory; fairness check for the unpenalised-tuning baseline)
for _c in (0.1, 0.3, 3.0, 10.0):
    SPECS[f"LR-A-C{_c:g}"] = dict(kind="lr", blocks="A", C=_c)
    SPECS[f"LR-H-C{_c:g}"] = dict(kind="lr", blocks="HK", C=_c)
    SPECS[f"Proposed-C{_c:g}"] = dict(kind="masked_lr", blocks="AHK", p=0.3, K=5, C=_c)
C_MODELS = [k for k in SPECS if "-C" in k]
STOCHASTIC = {"rf", "gbt", "mlp", "masked_lr"}

def is_stochastic(name):
    return SPECS[name]["kind"] in STOCHASTIC

def blocks_of(name):
    return SPECS[name].get("blocks", "")

def fit_predict(name, X_tr, y_tr, X_te, is_allele, seed=0, rule_pred=None, kcols=None, rcols=None):
    """Return (prob_or_None, pred, fit_seconds, predict_seconds, n_params). Rule models use `rule_pred`/`kcols` instead of X."""
    spec = SPECS[name]; kind = spec["kind"]
    warnings.filterwarnings("ignore")
    t0 = time.perf_counter()
    if kind == "rule1":
        return None, rule_pred.astype(int), 0.0, 0.0, 0
    if kind == "rule2":
        Xk_tr, Xk_te = kcols
        support = np.asarray(Xk_tr.sum(0)).ravel(); pos = np.asarray(Xk_tr.T @ y_tr).ravel()
        ppv = np.divide(pos, support, out=np.zeros_like(pos, dtype=float), where=support > 0)
        keep = np.where((support >= 5) & (ppv >= 0.5))[0]
        t1 = time.perf_counter()
        pred = (np.asarray(Xk_te[:, keep].sum(1)).ravel() > 0).astype(int) if len(keep) else np.zeros(Xk_te.shape[0], int)
        return None, pred, t1 - t0, time.perf_counter() - t1, len(keep)
    if kind == "rule1b":
        # R1 restricted by training evidence: a-priori mechanism-eligible allele columns are kept when unseen in training
        # (class-level prior) or when their training PPV >= 0.5; intrinsic / non-predictive elements are thereby ignored.
        Xr_tr, Xr_te, ytr = rcols
        support = np.asarray(Xr_tr.sum(0)).ravel(); pos = np.asarray(Xr_tr.T @ ytr).ravel()
        ppv = np.divide(pos, support, out=np.zeros_like(pos, dtype=float), where=support > 0)
        keep = np.where((support == 0) | (ppv >= 0.5))[0]
        t1 = time.perf_counter()
        pred = (np.asarray(Xr_te[:, keep].sum(1)).ravel() > 0).astype(int) if len(keep) else np.zeros(Xr_te.shape[0], int)
        return None, pred, t1 - t0, time.perf_counter() - t1, len(keep)
    if kind == "lr":
        m = L.make_lr(spec.get("C", 1.0)).fit(X_tr, y_tr); n_par = X_tr.shape[1] + 1
    elif kind == "masked_lr":
        m = L.fit_masked_lr(X_tr, y_tr, is_allele, p=spec["p"], K=spec["K"], C=spec.get("C", 1.0), seed=seed); n_par = X_tr.shape[1] + 1
    elif kind == "rf":
        m = L.make_rf(seed).fit(X_tr, y_tr); n_par = sum(e.tree_.node_count for e in m.estimators_)
    elif kind == "gbt":
        m = L.make_gbt(seed).fit(X_tr.astype(np.float32), y_tr); n_par = int(m.booster_.num_trees() * 15)
    elif kind == "mlp":
        m = L.TorchMLP(seed).fit(X_tr, y_tr); n_par = m.n_params
    else:
        raise ValueError(kind)
    t1 = time.perf_counter()
    Xt = X_te.astype(np.float32) if kind == "gbt" else X_te
    prob = m.predict_proba(Xt)[:, 1]
    t2 = time.perf_counter()
    return prob, (prob >= 0.5).astype(int), t1 - t0, t2 - t1, n_par
