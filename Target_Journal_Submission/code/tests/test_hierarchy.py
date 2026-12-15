import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from src.preprocessing.hierarchy import Catalog, element_features
REF = pathlib.Path(__file__).resolve().parents[1] / "data" / "reference"
pytestmark = pytest.mark.skipif(not (REF / "ReferenceGeneCatalog.txt").exists(), reason="reference catalogue not downloaded")

@pytest.fixture(scope="module")
def cat(): return Catalog(REF)

def test_esbl_vs_narrow_spectrum_distinguished(cat):
    _, _, k1, _ = element_features("blaTEM-1", "Escherichia", cat); _, _, k52, _ = element_features("blaTEM-52", "Escherichia", cat)
    assert "K:CEPHALOSPORIN" in k52 and "K:CEPHALOSPORIN" not in k1

def test_siblings_share_family_node(cat):
    _, h15, _, _ = element_features("blaCTX-M-15", "Escherichia", cat); _, h27, _, _ = element_features("blaCTX-M-27", "Escherichia", cat)
    assert "H:blaCTX-M" in h15 & h27

def test_point_mutation_site_and_gene(cat):
    _, h, k, d = element_features("gyrA_S83L=POINT", "Escherichia", cat)
    assert {"H:gyrA", "H:gyrA_S83"} <= h and "K:QUINOLONE" in k and d["is_point"]

def test_frameshift_in_disruption_gene_resolves_to_class(cat):
    _, h, k, d = element_features("oprD_D286GfsTer32=POINT", "Pseudomonas_aeruginosa", cat)
    assert "H:oprD" in h and "K:CARBAPENEM" in k

def test_partial_hit_uses_separate_attribute_namespace(cat):
    _, _, k, _ = element_features("blaTEM=PARTIAL", "Escherichia", cat)
    assert any(x.startswith("Kp:") or x.startswith("Cp:") for x in k) and not any(x.startswith("K:") for x in k)
