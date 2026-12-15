"""Classification metrics for AST prediction (resistant = positive class)."""
import numpy as np
from sklearn.metrics import (roc_auc_score, average_precision_score, matthews_corrcoef, f1_score,
                             balanced_accuracy_score, brier_score_loss)

def confusion(y, pred):
    y = np.asarray(y).astype(int); pred = np.asarray(pred).astype(int)
    return dict(tp=int(((y == 1) & (pred == 1)).sum()), fp=int(((y == 0) & (pred == 1)).sum()),
                tn=int(((y == 0) & (pred == 0)).sum()), fn=int(((y == 1) & (pred == 0)).sum()))

def rates(c):
    """VME = R called S / all R ; ME = S called R / all S ; sensitivity/specificity; balanced accuracy."""
    P, N = c["tp"] + c["fn"], c["tn"] + c["fp"]
    sens = c["tp"] / P if P else np.nan
    spec = c["tn"] / N if N else np.nan
    return dict(sens=sens, spec=spec, vme=(1 - sens) if P else np.nan, me=(1 - spec) if N else np.nan,
                ba=np.nanmean([sens, spec]) if (P and N) else np.nan)

def ece(y, p, bins=10):
    y = np.asarray(y, float); p = np.asarray(p, float)
    edges = np.linspace(0, 1, bins + 1); tot = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p > lo) & (p <= hi) if lo > 0 else (p >= lo) & (p <= hi)
        if m.any(): tot += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(tot)

def compute_metrics(y, pred, prob=None):
    """pred: hard 0/1 calls; prob: probability of R (None for rule-based models -> threshold-free metrics = NaN)."""
    y = np.asarray(y).astype(int); pred = np.asarray(pred).astype(int)
    c = confusion(y, pred); r = rates(c)
    two = len(np.unique(y)) == 2
    out = dict(**c, sens=r["sens"], spec=r["spec"], vme=r["vme"], me=r["me"], ba=r["ba"],
               mcc=float(matthews_corrcoef(y, pred)) if two else np.nan,
               f1_macro=float(f1_score(y, pred, average="macro", zero_division=0)),
               auroc=np.nan, auprc=np.nan, brier=np.nan, ece=np.nan)
    if prob is not None and two:
        prob = np.asarray(prob, float)
        out.update(auroc=float(roc_auc_score(y, prob)), auprc=float(average_precision_score(y, prob)),
                   brier=float(brier_score_loss(y, prob)), ece=ece(y, prob))
    return out
