"""Builds manuscript/cover_letter.docx.  Numbers come from collect_numbers.build() (machine-generated result files); author identity, editor name, declarations
and suggested reviewers are placeholders that only the authors can complete.  No claim of acceptance or of editorial interest is made."""
import pathlib, re, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import collect_numbers, manuscript_text as MT

TJS = pathlib.Path(__file__).resolve().parents[2]
V, _ = collect_numbers.build()

def fill(t):
    def sub(m):
        k = m.group(1)
        if k not in V: raise KeyError(k)
        return str(V[k]).replace("-", "−") if re.match(r"^-\d", str(V[k])) else str(V[k])
    return re.sub(r"\{\{([^}]+)\}\}", sub, t)

PARAS = [
    ("Dear Editor,", None),
    ("We submit the manuscript “" + MT.TITLE + "” for consideration as a Research Article in mBio.", None),
    ("Genome-based prediction of antibiotic susceptibility is usually validated with random cross-validation, which does not reflect how a deployed model is used: it meets "
     "isolates collected later, lineages it has not seen and resistance alleles that were absent from its training data. Using {{n_isolates}} public isolates and {{n_pairs}} species–drug pairs from "
     "eight bacterial groups (NCBI Pathogen Detection, AMRFinderPlus genotypes), we compared random, SNP-cluster-disjoint, temporal and controlled unseen-allele hold-outs. Allele-level "
     "models lost accuracy under shift, mostly as missed resistance (very major error rate {{vme_LR-A_RAND}} under random splits and {{vme_LR-A_NOVEL}} when the test isolates carried alleles withheld from training). "
     "Encoding each detected element with its position in the AMRFinderPlus mechanism hierarchy reduced that loss without cost on familiar data.", None),
    ("We believe the paper will interest mBio readers for its microbiological content as well as its method. The gain is concentrated in gene families whose members are interchangeable "
     "for the drug (for example, {{fam_blaCMY_Proposed}}% of withheld bla<sub>CMY</sub> carriers were recovered, against {{fam_blaCMY_LR-A}}% for an allele-level model); it disappears when the hierarchy annotations are shuffled among elements (a negative control); and the catalogue rule "
     "that never misses a withheld allele does so by calling resistance for chromosomal elements that are common in susceptible isolates (for example <i>Campylobacter</i> <i>rplV</i> A103V and <i>N. gonorrhoeae</i> <i>mtrR</i> substitutions). "
     "We also show that isolates carrying an element unseen in training can be flagged from the genotype alone, and have error rates of {{h4_Proposed_errflag}}% against {{h4_Proposed_errunfl}}% for other isolates under temporal hold-out.", None),
    ("We have tried to make the limits of the evidence visible. The hypotheses, splits and statistics were fixed in a protocol committed before any model was evaluated; every later analysis is listed in a "
     "deviations log and labelled exploratory. Two pre-specified tests (unseen alleles and temporal hold-out, each against three comparators) were Holm-corrected, but the temporal gain over an allele-level "
     "logistic regression is small, and in a sensitivity analysis that keeps one pair per species and drug class its interval reaches zero. The unseen alleles are simulated by withholding catalogue alleles, not "
     "discovered in a new cohort, the data are retrospective surveillance records, and the models are not clinically validated. A first complete run was discarded and the whole pipeline re-run after we found that feature order depended "
     "on Python’s hash seed; both runs are reported in the Supplement.", None),
    ("Related work. Structure-aware validation of resistance predictors has been studied (Yu et al., Hu et al., Lüftinger et al.), and the failure of rule-based and machine-learning predictors on novel variants and rare "
     "genes has been described qualitatively (Pesesky et al.). To our knowledge, the loss in accuracy has not been quantified across many species and drugs under controlled unseen-allele and temporal hold-outs, nor linked to the encoding of "
     "detected elements. We read abstracts only for much of this literature, and the statement is limited to the searches described in the Supplement.", None),
    ("Declarations (to be completed by the authors before submission): [confirm that the work is original and not under consideration elsewhere]; [author contributions, funding and competing interests]; "
     "[disclosure of the use of AI assistance in the analysis and writing, as required by the journal’s policy, which we could not retrieve]; [suggested and excluded reviewers]; "
     "[repository DOI for code and data, to be created]. The input data are public and de-identified.", None),
    ("Thank you for considering this submission.", None),
    ("Sincerely,", None),
    ("[Corresponding author name]\n[Affiliation]\n[E-mail]", None),
]

def add_runs(p, text):
    for part in re.split(r"(<i>.*?</i>|<sub>.*?</sub>)", text):
        if part.startswith("<i>"): r = p.add_run(part[3:-4]); r.italic = True
        elif part.startswith("<sub>"): r = p.add_run(part[5:-6]); r.font.subscript = True
        elif part: p.add_run(part)

def main():
    d = Document(); s = d.sections[0]; s.page_width, s.page_height = Inches(8.5), Inches(11)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(s, m, Inches(1))
    st = d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(8); st.paragraph_format.line_spacing = 1.1
    p = d.add_paragraph(); r = p.add_run("[Date]"); p = d.add_paragraph("To: The Editor, mBio (American Society for Microbiology)\n[Handling editor’s name, if known]")
    for text, _ in PARAS:
        lines = fill(text).split("\n")
        p = d.add_paragraph(); add_runs(p, lines[0])
        for ln in lines[1:]: p.add_run().add_break(); add_runs(p, ln)
    out = TJS / "manuscript" / "cover_letter.docx"; d.save(out); print("wrote", out)

if __name__ == "__main__":
    main()
