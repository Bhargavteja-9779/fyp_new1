"""Learners. All take sparse CSR design matrices and return P(resistant)."""
import time
import numpy as np, scipy.sparse as sp
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from ..utils.device import get_device

def make_lr(C=1.0):
    return LogisticRegression(C=C, class_weight="balanced", solver="lbfgs", max_iter=2000)

def make_rf(seed, n=200):
    return RandomForestClassifier(n_estimators=n, class_weight="balanced_subsample", n_jobs=1, random_state=seed)

def make_gbt(seed, n=200):
    import lightgbm as lgb
    return lgb.LGBMClassifier(n_estimators=n, num_leaves=15, learning_rate=0.05, min_child_samples=5, subsample=0.9,
                              subsample_freq=1, colsample_bytree=0.9, class_weight="balanced", n_jobs=1,
                              random_state=seed, verbose=-1)

class TorchMLP:
    """1 hidden layer (64), dropout 0.2, weight decay 1e-4, 40 epochs; device auto (CUDA / MPS / CPU)."""
    def __init__(self, seed=0, hidden=64, epochs=40, lr=1e-3, wd=1e-4, drop=0.2, batch=256):
        self.seed, self.hidden, self.epochs, self.lr, self.wd, self.drop, self.batch = seed, hidden, epochs, lr, wd, drop, batch
        self.device = get_device()
    def _t(self, X):
        import torch
        return torch.tensor(X.toarray() if sp.issparse(X) else X, dtype=torch.float32, device=self.device)
    def fit(self, X, y):
        import torch, torch.nn as nn
        torch.manual_seed(self.seed); torch.set_num_threads(1)
        Xt, yt = self._t(X), torch.tensor(y, dtype=torch.float32, device=self.device)
        d = Xt.shape[1]
        self.net = nn.Sequential(nn.Linear(d, self.hidden), nn.ReLU(), nn.Dropout(self.drop), nn.Linear(self.hidden, 1)).to(self.device)
        pos = float(y.sum()); neg = float(len(y) - pos)
        lossf = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(neg / max(pos, 1.0), device=self.device))
        opt = torch.optim.Adam(self.net.parameters(), lr=self.lr, weight_decay=self.wd)
        g = torch.Generator().manual_seed(self.seed)
        for _ in range(self.epochs):
            self.net.train()
            perm = torch.randperm(len(yt), generator=g).to(self.device)
            for i in range(0, len(perm), self.batch):
                b = perm[i:i + self.batch]
                opt.zero_grad(); loss = lossf(self.net(Xt[b]).squeeze(1), yt[b]); loss.backward(); opt.step()
        self.n_params = sum(p.numel() for p in self.net.parameters())
        return self
    def predict_proba(self, X):
        import torch
        self.net.eval()
        with torch.no_grad():
            p = torch.sigmoid(self.net(self._t(X)).squeeze(1)).cpu().numpy()
        return np.c_[1 - p, p]

def mask_alleles(X, is_allele_col, p, rng):
    """Allele-masking augmentation: every non-zero allele-level entry is zeroed with probability p;
    hierarchy / attribute entries are left intact."""
    coo = X.tocoo()
    drop = is_allele_col[coo.col] & (rng.random(coo.nnz) < p)
    keep = ~drop
    return sp.csr_matrix((coo.data[keep], (coo.row[keep], coo.col[keep])), shape=X.shape)

def fit_masked_lr(X, y, is_allele_col, p=0.3, K=5, C=1.0, seed=0):
    """Proposed learner: logistic regression trained on 1 clean + (K-1) allele-masked copies of the training set,
    each copy weighted 1/K so that the effective regularisation equals that of LR-A."""
    rng = np.random.RandomState(seed)
    mats = [X] + [mask_alleles(X, is_allele_col, p, rng) for _ in range(K - 1)]
    XX = sp.vstack(mats, format="csr"); yy = np.tile(y, K); w = np.full(len(yy), 1.0 / K)
    m = make_lr(C)
    # balanced class weights are computed from the (replicated) label vector -> identical to the original ratio
    m.fit(XX, yy, sample_weight=w)
    return m
