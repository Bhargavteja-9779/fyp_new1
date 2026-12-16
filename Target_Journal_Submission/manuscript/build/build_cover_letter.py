"""Builds manuscript/cover_letter.docx.  Numbers come from collect_numbers.build() (machine-generated result files); author identity, editor name, declarations
and suggested reviewers are placeholders that only the authors can complete.  No claim of acceptance or of editorial interest is made."""
import pathlib, re, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import collect_numbers, manuscript_text as MT
from docx_render import finalize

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
    ("Summary. Genome-based prediction of antibiotic susceptibility is usually validated with random cross-validation, which does not reflect how a deployed model is used: it meets "
     "isolates collected later, lineages it has not seen and resistance alleles that were absent from its training data. Using {{n_isolates}} public isolates and {{n_pairs}} species–drug pairs from "
     "eight bacterial groups (NCBI Pathogen Detection, AMRFinderPlus genotypes), we compared random, SNP-cluster-disjoint, temporal and controlled unseen-allele hold-outs. Allele-level "
     "models lost accuracy under shift, mostly as missed resistance (very major error rate {{vme_LR-A_RAND}} under random splits and {{vme_LR-A_NOVEL}} when the test isolates carried alleles withheld from training). "
     "Encoding each detected element with its position in the AMRFinderPlus mechanism hierarchy reduced that loss without cost on familiar data: the median paired gain in balanced accuracy over an allele-level logistic regression "
     "was {{conf_NOVEL_LR-A_hlci}} with unseen alleles and {{conf_TEMPORAL_LR-A_hlci}} under temporal hold-out.", None),
    ("Contribution and fit. The contribution is a quantification and a simple remedy, not a new class of model. The gain is concentrated in particular gene families "
     "(for example, {{fam_blaCMY_Proposed}}% of withheld bla<sub>CMY</sub> carriers were recovered, against {{fam_blaCMY_LR-A}}% for an allele-level model) and is small where related alleles were already well represented in training; it disappears when the hierarchy annotations are shuffled among elements (a negative control); and the catalogue rule "
     "recovers almost every withheld carrier but makes many false resistance calls that are concentrated in particular gene families (for example <i>Campylobacter</i> <i>rplV</i> A103V and <i>N. gonorrhoeae</i> <i>mtrR</i>). "
     "Isolates carrying an element unseen in training can be flagged from the genotype alone and had error rates of {{h4_Proposed_errflag}}% against {{h4_Proposed_errunfl}}% for other isolates under temporal hold-out, "
     "but in exploratory safeguard analyses the model’s own confidence was the better abstention signal (withholding the 10% least confident calls cut the balanced error of the retained calls from {{e4m_NOVEL_Proposed_NONE_100_ber}} to {{e4m_NOVEL_Proposed_CONF_90_ber}} under unseen-allele hold-out, and adding the novelty level did not help). "
     "Class-conditional conformal sets covered {{e5m_NOVEL_LR_A_RAND_mondrian_cov_R}} (allele-level model) and {{e5m_NOVEL_Proposed_RAND_mondrian_cov_R}} (proposed model) of resistant isolates under unseen-allele hold-out and {{e5m_TEMPORAL_Proposed_RAND_mondrian_cov_R}} under temporal hold-out against a nominal 0.90, and ten labelled carriers narrowed but did not close the gain over the allele-level model ({{e6gain_k0}} to {{e6gain_k10}}). "
     "We recognise that this is a methods and benchmarking study with microbiological content rather than a report of a new mechanism, and we leave the question of fit with the journal’s scope to the editors.", None),
    ("Limits of the evidence. The hypotheses, splits and statistics were fixed in a protocol committed before any model was evaluated; every later analysis is listed in a "
     "deviations log and labelled exploratory. Six pre-specified tests (two hypotheses, each against three comparators) were Holm-corrected, but the temporal gain over an allele-level "
     "logistic regression is small, and in a sensitivity analysis that keeps one pair per species and drug class its interval reaches zero. The three safeguard analyses (abstention, conformal prediction, adaptation) were specified with five primary tests before they were run; only the adaptation test supported the expectation recorded in advance, one abstention contrast went against it and both conformal contrasts were null, and all are exploratory. Tuning the baselines by cross-validation changed mean accuracy by at most {{e1_maxabs_tuning_effect}} and did not close the gap under unseen-allele hold-out. "
     "When whole gene families were withheld, the gain over the allele-level model shrank ({{e2c_NOVELFAM_Proposed_vs_LR-A_hlci}}) and the model was not distinguishable from the catalogue rule ({{e2c_NOVELFAM_Proposed_vs_R1_hlci}}). "
     "The unseen alleles are simulated by withholding catalogue alleles, not discovered in a new cohort, the data are retrospective surveillance records from a single database, and the models are not clinically validated. "
     "A first complete run was discarded and the whole pipeline re-run after a reproducibility audit showed that feature order depended on Python’s hash seed; both runs are reported in the Supplement. A second hash-seed dependence, in one exploratory robustness experiment, was found by a later fresh-clone re-run and corrected.", None),
    ("Related work. Structure-aware validation of resistance predictors has been studied (Yu et al., Hu et al., Lüftinger et al.), and the failure of rule-based and machine-learning predictors on novel variants and rare "
     "genes has been described in a small collection of isolates (Pesesky et al.). To our knowledge, the loss in accuracy has not been quantified across many species and drugs under controlled unseen-allele and temporal hold-outs, nor linked to the encoding of "
     "detected elements. Conformal prediction has been applied to patient-level resistance prediction from clinical data (Inda-Díaz et al.); we did not find abstention, conformal calibration or adaptation evaluated for genotype-based prediction under unseen-allele or temporal shift. "
     "We read abstracts only for much of this literature and searched PubMed only (the three safeguard analyses were also searched in OpenAlex and arXiv), so these statements are limited accordingly.", None),
    ("Originality and ethics. [To be confirmed by the authors: this manuscript is original, has not been published previously and is not under consideration by any other journal; all authors have approved the submission.] "
     "The study used only public, de-identified genome and susceptibility metadata and recruited no human participants or animals; [authors to confirm whether institutional ethics review was required]. "
     "[Author contributions, funding and competing-interest statements.] [Disclosure of the use of AI assistance in the analysis and writing, as required by the journal’s policy, which we could not retrieve.] "
     "[Suggested and excluded reviewers.] [Repository DOI and licence for code and data, to be created by the authors.]", None),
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
    out = TJS / "manuscript" / "cover_letter.docx"; finalize(d); d.save(out); print("wrote", out)

if __name__ == "__main__":
    main()
