"""Per-species feature store: sparse indicator blocks for allele (A), hierarchy (H) and attribute (K) levels."""
import pathlib, pickle
import numpy as np, pandas as pd, scipy.sparse as sp
from .hierarchy import Catalog, TAXGROUP, element_features

class FeatureStore:
    """Holds everything needed to run experiments for one species.

    Attributes
      iso      : DataFrame, one row per isolate (target_acc, year, group, bioproject_acc, epi_type, ...)
      lab      : DataFrame, long labels (target_acc, drug, y)
      blocks   : dict name -> CSR (n_isolates x n_features) for 'A', 'H', 'K'
      names    : dict name -> list of feature names
      a_meta   : DataFrame indexed by A-column: token, symbol, sub (frozenset), core (bool)
      core_sub : CSR (n_isolates x n_subtokens) subclass tokens of *core-scope* elements present (for rule R1)
      core_sub_names : list of subclass-token names
    """
    def __init__(self, org, iso, lab, blocks, names, a_meta, core_sub, core_sub_names):
        self.org, self.iso, self.lab, self.blocks, self.names = org, iso, lab, blocks, names
        self.a_meta, self.core_sub, self.core_sub_names = a_meta, core_sub, core_sub_names
        self.acc_index = {a: i for i, a in enumerate(iso.target_acc)}

    @staticmethod
    def build(org, proc_dir, ref_dir, shuffle_hk_seed=None):
        """shuffle_hk_seed: negative control. When set, the hierarchy (H) and attribute (K) feature sets are randomly permuted among the
        elements that carry any, so H and K keep their sparsity but no longer encode which mechanism an element belongs to."""
        cat = Catalog(ref_dir)
        tg = TAXGROUP[org]
        iso = pd.read_pickle(f"{proc_dir}/{org}.isolates.pkl.gz").reset_index(drop=True)
        lab = pd.read_pickle(f"{proc_dir}/{org}.labels.pkl.gz")
        vocab = {"A": {}, "H": {}, "K": {}, "S": {}}
        rows = {"A": [], "H": [], "K": [], "S": []}
        cols = {"A": [], "H": [], "K": [], "S": []}
        a_info = {}
        cache = {}
        if shuffle_hk_seed is not None:
            uniq = sorted({t for toks in iso.tokens for t in set(toks)})
            for t in uniq: cache[t] = element_features(t, tg, cat)
            rng = np.random.RandomState(shuffle_hk_seed)
            with_hk = [t for t in uniq if cache[t][1] or cache[t][2]]
            perm = rng.permutation(len(with_hk))
            swapped = {t: (cache[t][0], cache[with_hk[j]][1], cache[with_hk[j]][2], cache[t][3]) for t, j in zip(with_hk, perm)}
            cache.update(swapped)
        for i, toks in enumerate(iso.tokens):
            for t in sorted(set(toks)):      # sorted: vocabulary order must not depend on Python's string-hash seed (PYTHONHASHSEED)
                if t not in cache:
                    a, h, k, d = element_features(t, tg, cat)
                    cache[t] = (a, h, k, d)
                a, h, k, d = cache[t]
                for blk, feats in (("A", a), ("H", h), ("K", k)):
                    for f in sorted(feats):
                        j = vocab[blk].setdefault(f, len(vocab[blk]))
                        rows[blk].append(i); cols[blk].append(j)
                a_info[f"A:{t}"] = (d["symbol"], frozenset(d["sub"]), bool(d["core"] and d["complete"]), bool(d["known"]))
                if d["core"] and d["complete"]:  # rule baseline R1 uses complete, core-scope elements only
                    for s in sorted(d["sub"]):
                        j = vocab["S"].setdefault(s, len(vocab["S"]))
                        rows["S"].append(i); cols["S"].append(j)
        n = len(iso)
        mats, names = {}, {}
        for blk in ("A", "H", "K", "S"):
            m = sp.csr_matrix((np.ones(len(rows[blk]), dtype=np.float32), (rows[blk], cols[blk])), shape=(n, len(vocab[blk])))
            m.data[:] = 1.0
            mats[blk] = m; names[blk] = [k for k, _ in sorted(vocab[blk].items(), key=lambda kv: kv[1])]
        a_meta = pd.DataFrame([(nm,) + a_info[nm] for nm in names["A"]], columns=["name", "symbol", "sub", "core", "known"])
        return FeatureStore(org, iso, lab, {b: mats[b] for b in ("A", "H", "K")}, {b: names[b] for b in ("A", "H", "K")},
                            a_meta, mats["S"], names["S"])

    def pair(self, drug):
        """Indices (into iso) and labels of isolates with an S/R call for `drug`."""
        l = self.lab[self.lab.drug == drug]
        idx = np.array([self.acc_index[a] for a in l.target_acc])
        return idx, l.y.values.astype(int)

    def save(self, path):
        pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f: pickle.dump(self, f, protocol=4)

    @staticmethod
    def load(path):
        with open(path, "rb") as f: return pickle.load(f)

def get_store(org, proc_dir="data/processed", ref_dir="data/reference", rebuild=False):
    p = pathlib.Path(proc_dir) / f"{org}.features.pkl"
    if p.exists() and not rebuild:
        return FeatureStore.load(p)
    s = FeatureStore.build(org, proc_dir, ref_dir); s.save(p); return s
