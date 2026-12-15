"""AMRFinderPlus reference-gene hierarchy and multi-resolution ("mechanism-hierarchy") feature construction.

Resources (NCBI AMRFinderPlus database 2026-10-29.1, public domain):
  ReferenceGeneCatalog.txt  : allele -> gene family, class, subclass, scope (core/plus)
  ReferenceGeneHierarchy.txt: node -> parent node (gene family tree)
  AMRProt-mutation.tsv / AMR_DNA-*.tsv : point-mutation symbol -> class, subclass

Feature levels for one detected element e (token such as 'blaCTX-M-15', 'gyrA_S83L=POINT', 'ere(A)=PARTIAL'):
  A  allele level   : the exact token (symbol + status)                       e.g. A:blaCTX-M-15
  H  hierarchy level: ancestors of the symbol in the AMRFinderPlus gene tree   e.g. H:blaCTX-M, H:bla-A, H:bla
                      (point mutations: residue site and gene)                  e.g. H:gyrA_S83, H:gyrA
  K  attribute level: catalog class / subclass tokens                           e.g. K:CEPHALOSPORIN, C:BETA-LACTAM
"""
import re, pathlib
import pandas as pd

ROOT_NODES = {"ALL", "AMR", "STRESS", "VIRULENCE", "ROOT", ""}
TAXGROUP = {  # data-set folder -> AMRFinderPlus point-mutation taxgroup
    "Escherichia_coli_Shigella": "Escherichia", "Salmonella": "Salmonella", "Klebsiella": "Klebsiella_pneumoniae",
    "Campylobacter": "Campylobacter", "Staphylococcus_aureus": "Staphylococcus_aureus",
    "Pseudomonas_aeruginosa": "Pseudomonas_aeruginosa", "Neisseria_gonorrhoeae": "Neisseria_gonorrhoeae",
    "Acinetobacter": "Acinetobacter_baumannii", "Enterococcus_faecium": "Enterococcus_faecium",
    "Streptococcus_pneumoniae": "Streptococcus_pneumoniae"}
_PT = re.compile(r"^(?P<gene>.+?)_(?P<wt>[A-Za-z*]+?)(?P<pos>\d+)(?P<mut>.*)$")

def split_tokens(s):
    return [t.strip() for t in re.split(r"[/,]", s) if t.strip()]

class Catalog:
    def __init__(self, ref_dir):
        d = pathlib.Path(ref_dir)
        cat = pd.read_csv(d / "ReferenceGeneCatalog.txt", sep="\t", dtype=str, keep_default_na=False)
        hier = pd.read_csv(d / "ReferenceGeneHierarchy.txt", sep="\t", dtype=str, keep_default_na=False)
        self.parent = dict(zip(hier.node_id, hier.parent_node_id))
        # class / subclass attached to family-level and group-level nodes of the hierarchy file
        self.node_attr = {r["node_id"]: (r["class"], r["subclass"]) for r in hier.to_dict("records") if r["class"] and r["subclass"]}
        self.sym = {}
        for r in cat.to_dict("records"):
            if r["type"] != "AMR" and r["subtype"] not in ("AMR", "POINT"):
                continue
            key = r["allele"] if r["allele"] else r["gene_family"]
            if not key:
                continue
            self.sym[key] = dict(family=r["gene_family"], cls=r["class"], sub=r["subclass"], scope=r["scope"],
                                 node=r["hierarchy_node"] or key)
        # loss-of-function genes (stop-gain / frameshift calls): gene -> (class, subclass)
        self.disrupt = {}
        for r in cat.to_dict("records"):
            if r["subtype"] == "POINT_DISRUPT":
                self.disrupt.setdefault(r["allele"] or r["gene_family"], (r["class"], r["subclass"]))
        self.mut = {}
        m = pd.read_csv(d / "AMRProt-mutation.tsv", sep="\t", dtype=str, keep_default_na=False)
        for r in m.to_dict("records"):
            self.mut[(r["#taxgroup"], r["standard_mutation_symbol"])] = (r["mutation_position"], r["class"], r["subclass"])
        for f in d.glob("AMR_DNA-*.tsv"):
            tg = f.stem.replace("AMR_DNA-", "")
            x = pd.read_csv(f, sep="\t", dtype=str, keep_default_na=False)
            for r in x.to_dict("records"):
                self.mut[(tg, r["standard_mutation_symbol"])] = (r["mutation_position"], r["class"], r["subclass"])
        self._chain_cache = {}

    def chain(self, node):
        if node in self._chain_cache: return self._chain_cache[node]
        out, n, guard = [], node, 0
        while n in self.parent and guard < 20:
            n = self.parent[n]; guard += 1
            if n in ROOT_NODES: break
            out.append(n)
        self._chain_cache[node] = out
        return out

    COMPLETE = {"", "POINT"}  # statuses that denote a complete / full-function call

    def describe(self, token, taxgroup):
        """Return dict(symbol, status, complete, is_point, hier(list), sub(set), cls(set), core(bool), known(bool))."""
        symbol, _, status = token.partition("=")
        info = dict(symbol=symbol, status=status, complete=status in self.COMPLETE, is_point=False, hier=[],
                    sub=set(), cls=set(), core=True, known=False)
        looks_point = status == "POINT" or ((taxgroup, symbol) in self.mut and symbol not in self.sym)
        if looks_point:
            info["is_point"] = True
            m = _PT.match(symbol)
            gene = m["gene"] if m else symbol.split("_")[0]
            info["hier"] = ([f"{gene}_{m['wt']}{m['pos']}", gene] if m else [gene])
            mm = self.mut.get((taxgroup, symbol))
            if mm:
                info["sub"], info["cls"], info["known"] = set(split_tokens(mm[2])), set(split_tokens(mm[1])), True
            elif gene in self.disrupt and re.search(r"(Ter|fs|del|\*)", symbol):
                cl, sb = self.disrupt[gene]  # loss-of-function call in a gene catalogued as resistance-by-disruption
                info["sub"], info["cls"], info["known"] = set(split_tokens(sb)), set(split_tokens(cl)), True
            return info
        c = self.sym.get(symbol) or self.sym.get(re.sub(r"\.\d+$", "", symbol))
        if c is not None:
            info["known"] = True
            info["hier"] = [n for n in ([c["family"]] + self.chain(c["node"])) if n and n not in ROOT_NODES and n != symbol]
            info["sub"], info["cls"], info["core"] = set(split_tokens(c["sub"])), set(split_tokens(c["cls"])), (c["scope"] == "core")
            return info
        if symbol in self.parent:  # family-/group-level hit: allele unresolved (e.g. blaTEM, blaOXA, aac(3)=HMM)
            info["hier"] = [n for n in ([symbol] + self.chain(symbol)) if n and n not in ROOT_NODES]
            if symbol in self.node_attr:
                cl, sb = self.node_attr[symbol]
                info["sub"], info["cls"], info["known"] = set(split_tokens(sb)), set(split_tokens(cl)), True
        return info

def element_features(token, taxgroup, catalog):
    """Multi-resolution features of one detected element -> (allele_feats, hier_feats, attr_feats)."""
    d = catalog.describe(token, taxgroup)
    a = {f"A:{token}"}
    h = {f"H:{n}" for n in d["hier"]}
    pk, pc = ("K", "C") if d["complete"] else ("Kp", "Cp")  # incomplete hits (PARTIAL, MISTRANSLATION, HMM, ...) kept separate
    k = {f"{pk}:{t}" for t in d["sub"]} | {f"{pc}:{t}" for t in d["cls"]}
    return a, h, k, d
